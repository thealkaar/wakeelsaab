from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field
from functools import lru_cache

from PIL import Image, UnidentifiedImageError

from app.config import Settings
from app.prompts import VISION_TRANSCRIBE_PROMPT
from app.rag.corpus import extract_pdf_chunks_from_bytes, render_pdf_pages
from app.services.gemini import GeminiClient, LLMError
from app.utils import clean_text, truncate_text

logger = logging.getLogger("wakeelsaab.document")

PDF_MIME = "application/pdf"
IMAGE_MIMES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
SUPPORTED_MIMES = {PDF_MIME, "text/plain"} | IMAGE_MIMES


class DocumentExtractionError(RuntimeError):
    """Raised when text cannot be extracted from an uploaded file."""


@dataclass
class ExtractionResult:
    text: str
    method: str
    pages: int | None = None
    chars: int = 0
    truncated: bool = False
    warnings: list[str] = field(default_factory=list)


@lru_cache(maxsize=1)
def tesseract_status() -> tuple[bool, str]:
    try:
        import pytesseract

        version = pytesseract.get_tesseract_version()
        return True, str(version)
    except Exception as exc:  # pragma: no cover - depends on host install
        return False, str(exc)


def _tesseract_ocr(image: Image.Image, languages: str) -> str:
    import pytesseract

    candidates = [languages, "eng", None]
    last_error: Exception | None = None
    for lang in candidates:
        try:
            if lang:
                return pytesseract.image_to_string(image, lang=lang)
            return pytesseract.image_to_string(image)
        except Exception as exc:
            last_error = exc
    raise DocumentExtractionError(f"OCR failed: {last_error}")


def _normalize_image(data: bytes) -> tuple[Image.Image, bytes, str]:
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise DocumentExtractionError("The uploaded image could not be opened or is corrupted.") from exc
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    max_dim = 2400
    if max(image.size) > max_dim:
        image.thumbnail((max_dim, max_dim))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=88, optimize=True)
    return image, buffer.getvalue(), "image/jpeg"


async def _ocr_or_vision_image(
    image: Image.Image,
    image_bytes: bytes,
    mime_type: str,
    gemini: GeminiClient,
    settings: Settings,
    warnings: list[str],
) -> tuple[str, str]:
    if gemini.live:
        try:
            text = await gemini.generate_with_image(
                image_bytes,
                mime_type,
                VISION_TRANSCRIBE_PROMPT,
                temperature=0.05,
                max_tokens=4096,
            )
            return clean_text(text), "image-vision"
        except LLMError as exc:
            warnings.append(f"Gemini vision failed; trying local OCR. ({exc})")

    available, _ = tesseract_status()
    if available:
        try:
            text = clean_text(_tesseract_ocr(image, settings.ocr_languages))
            if text:
                return text, "image-ocr"
        except DocumentExtractionError as exc:
            warnings.append(str(exc))
    raise DocumentExtractionError(
        "Could not read text from this image. Add GEMINI_API_KEY for AI vision OCR, "
        "or install Tesseract OCR (with English/Hindi language data) on the server."
    )


async def _extract_pdf(
    data: bytes,
    gemini: GeminiClient,
    settings: Settings,
) -> ExtractionResult:
    warnings: list[str] = []
    try:
        text, pages, truncated = extract_pdf_chunks_from_bytes(
            data,
            "upload.pdf",
            max_pages=settings.max_pdf_pages,
            max_chars=settings.max_doc_chars,
        )
    except Exception as exc:
        raise DocumentExtractionError(
            "The PDF could not be read. It may be encrypted, corrupted, or unsupported."
        ) from exc

    method = "pdf-text"
    if len(text.strip()) < 120:
        # Scanned / image-only PDF: render pages and OCR them.
        page_numbers = list(range(1, min(pages, settings.max_ocr_pages) + 1))
        rendered = render_pdf_pages(data, page_numbers)
        ocr_parts: list[str] = []
        if rendered:
            for page_no, png_bytes in rendered:
                try:
                    image = Image.open(io.BytesIO(png_bytes))
                    page_text, page_method = await _ocr_or_vision_image(
                        image, png_bytes, "image/png", gemini, settings, warnings
                    )
                    if page_text:
                        ocr_parts.append(f"[Page {page_no}]\n{page_text}")
                        method = "pdf-vision" if page_method == "image-vision" else "pdf-ocr"
                except DocumentExtractionError as exc:
                    warnings.append(f"Page {page_no}: {exc}")
        ocr_text = clean_text("\n\n".join(ocr_parts))
        if ocr_text:
            text = ocr_text
            if pages > settings.max_ocr_pages:
                warnings.append(
                    f"Only the first {settings.max_ocr_pages} scanned pages were OCR-processed."
                )
                truncated = True
        else:
            raise DocumentExtractionError(
                "This PDF appears to be scanned and no readable text could be extracted. "
                "Add GEMINI_API_KEY for AI vision OCR or upload clearer photos/pages."
            )

    text = clean_text(text)
    if not text:
        raise DocumentExtractionError("No readable text was found in this PDF.")
    text, cut = truncate_text(text, settings.max_doc_chars)
    return ExtractionResult(
        text=text,
        method=method,
        pages=pages,
        chars=len(text),
        truncated=truncated or cut,
        warnings=warnings,
    )


async def _extract_image(
    data: bytes,
    mime_type: str,
    gemini: GeminiClient,
    settings: Settings,
) -> ExtractionResult:
    warnings: list[str] = []
    image, normalized_bytes, normalized_mime = _normalize_image(data)
    text, method = await _ocr_or_vision_image(
        image, normalized_bytes, normalized_mime, gemini, settings, warnings
    )
    if not text or len(text.strip()) < 10:
        raise DocumentExtractionError(
            "No readable text was detected in the image. Try a clearer, well-lit photo of the document."
        )
    text, cut = truncate_text(text, settings.max_doc_chars)
    return ExtractionResult(
        text=text,
        method=method,
        pages=1,
        chars=len(text),
        truncated=cut,
        warnings=warnings,
    )


async def extract_document(
    data: bytes,
    file_name: str,
    mime_type: str | None,
    settings: Settings,
    gemini: GeminiClient,
) -> ExtractionResult:
    if not data:
        raise DocumentExtractionError("The uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise DocumentExtractionError(
            f"File is too large. Maximum size is {settings.max_upload_mb} MB."
        )
    mime = (mime_type or "").lower().split(";")[0].strip()
    lower_name = file_name.lower()
    if not mime or mime == "application/octet-stream":
        if lower_name.endswith(".pdf"):
            mime = PDF_MIME
        elif lower_name.endswith((".png",)):
            mime = "image/png"
        elif lower_name.endswith((".jpg", ".jpeg")):
            mime = "image/jpeg"
        elif lower_name.endswith(".webp"):
            mime = "image/webp"
        elif lower_name.endswith(".txt"):
            mime = "text/plain"

    if mime == "image/jpg":
        mime = "image/jpeg"

    if mime == PDF_MIME or lower_name.endswith(".pdf"):
        return await _extract_pdf(data, gemini, settings)
    if mime in IMAGE_MIMES:
        return await _extract_image(data, mime, gemini, settings)
    if mime == "text/plain":
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("utf-8", errors="replace")
        text = clean_text(text)
        if not text:
            raise DocumentExtractionError("The uploaded text file is empty.")
        text, cut = truncate_text(text, settings.max_doc_chars)
        return ExtractionResult(
            text=text, method="text", pages=None, chars=len(text), truncated=cut
        )
    raise DocumentExtractionError(
        "Unsupported file type. Upload a PDF, PNG, JPG, WEBP image, or plain text file."
    )
