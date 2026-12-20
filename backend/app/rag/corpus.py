from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from app.utils import chunk_text, clean_text, now_iso

try:  # PyMuPDF is used for fast, layout-aware text extraction.
    import pymupdf
except Exception:  # pragma: no cover - fallback handled in extract_pdf_pages
    pymupdf = None  # type: ignore[assignment]


@dataclass(frozen=True)
class ActMeta:
    code: str
    name: str
    short_name: str
    status: str = "current"
    replaces: str | None = None
    replaced_by: str | None = None
    description: str = ""
    aliases: tuple[str, ...] = ()


ACT_REGISTRY: dict[str, ActMeta] = {
    "bns-2023": ActMeta(
        code="bns-2023",
        name="Bharatiya Nyaya Sanhita, 2023",
        short_name="BNS 2023",
        replaces="ipc-1860",
        description="India's current substantive criminal code, effective 1 July 2024. Replaces the Indian Penal Code, 1860.",
        aliases=("bns", "bharatiya nyaya sanhita", "new criminal law", "indian penal code replacement"),
    ),
    "bnss-2023": ActMeta(
        code="bnss-2023",
        name="Bharatiya Nagarik Suraksha Sanhita, 2023",
        short_name="BNSS 2023",
        replaces="crpc-1973",
        description="India's current criminal procedure code, effective 1 July 2024. Replaces the Code of Criminal Procedure, 1973.",
        aliases=("bnss", "bharatiya nagarik suraksha sanhita", "criminal procedure", "crpc replacement"),
    ),
    "bsa-2023": ActMeta(
        code="bsa-2023",
        name="Bharatiya Sakshya Adhiniyam, 2023",
        short_name="BSA 2023",
        replaces="iea-1872",
        description="India's current law of evidence, effective 1 July 2024. Replaces the Indian Evidence Act, 1872.",
        aliases=("bsa", "bharatiya sakshya adhiniyam", "evidence law", "evidence act replacement"),
    ),
    "constitution": ActMeta(
        code="constitution",
        name="Constitution of India",
        short_name="Constitution",
        description="The supreme law of India, including Fundamental Rights, Directive Principles and constitutional remedies.",
        aliases=("constitution", "fundamental rights", "writ", "article"),
    ),
    "contract-1872": ActMeta(
        code="contract-1872",
        name="Indian Contract Act, 1872",
        short_name="Contract Act 1872",
        description="Governs formation, performance, breach and remedies for contracts in India.",
        aliases=("contract act", "indian contract act", "agreement", "breach of contract"),
    ),
    "cpa-2019": ActMeta(
        code="cpa-2019",
        name="Consumer Protection Act, 2019",
        short_name="Consumer Protection Act 2019",
        description="Protects consumers and establishes consumer commissions and dispute redressal mechanisms.",
        aliases=("consumer protection", "consumer act", "consumer complaint", "consumer forum"),
    ),
    "cpc-1908": ActMeta(
        code="cpc-1908",
        name="Code of Civil Procedure, 1908",
        short_name="CPC 1908",
        description="Governs procedure in civil courts, including plaints, written statements, appeals and execution.",
        aliases=("cpc", "civil procedure", "civil suit", "plaint"),
    ),
    "crpc-1973": ActMeta(
        code="crpc-1973",
        name="Code of Criminal Procedure, 1973",
        short_name="CrPC 1973",
        status="repealed",
        replaced_by="bnss-2023",
        description="Former criminal procedure code, replaced by the Bharatiya Nagarik Suraksha Sanhita, 2023 from 1 July 2024.",
        aliases=("crpc", "criminal procedure code", "old criminal procedure"),
    ),
    "hma-1955": ActMeta(
        code="hma-1955",
        name="Hindu Marriage Act, 1955",
        short_name="Hindu Marriage Act 1955",
        description="Governs marriage, divorce, judicial separation, maintenance and related matters for Hindus.",
        aliases=("hindu marriage", "divorce", "judicial separation", "maintenance"),
    ),
    "hsa-1956": ActMeta(
        code="hsa-1956",
        name="Hindu Succession Act, 1956",
        short_name="Hindu Succession Act 1956",
        description="Governs intestate succession and inheritance among Hindus.",
        aliases=("hindu succession", "inheritance", "ancestral property", "succession"),
    ),
    "iea-1872": ActMeta(
        code="iea-1872",
        name="Indian Evidence Act, 1872",
        short_name="Evidence Act 1872",
        status="repealed",
        replaced_by="bsa-2023",
        description="Former Indian evidence law, replaced by the Bharatiya Sakshya Adhiniyam, 2023 from 1 July 2024.",
        aliases=("evidence act", "indian evidence act", "old evidence law"),
    ),
    "ipc-1860": ActMeta(
        code="ipc-1860",
        name="Indian Penal Code, 1860",
        short_name="IPC 1860",
        status="repealed",
        replaced_by="bns-2023",
        description="Former Indian penal code, replaced by the Bharatiya Nyaya Sanhita, 2023 from 1 July 2024.",
        aliases=("ipc", "indian penal code", "old criminal law"),
    ),
    "it-act-2000": ActMeta(
        code="it-act-2000",
        name="Information Technology Act, 2000",
        short_name="IT Act 2000",
        description="Governs electronic records, digital signatures, cyber offences and related matters.",
        aliases=("it act", "cyber law", "cyber crime", "online fraud", "electronic evidence"),
    ),
    "limitation-1963": ActMeta(
        code="limitation-1963",
        name="Limitation Act, 1963",
        short_name="Limitation Act 1963",
        description="Prescribes time limits for filing suits, appeals and applications.",
        aliases=("limitation", "time limit", "limitation period"),
    ),
    "ndps-1985": ActMeta(
        code="ndps-1985",
        name="Narcotic Drugs and Psychotropic Substances Act, 1985",
        short_name="NDPS Act 1985",
        description="Governs narcotic drugs and psychotropic substances, offences and penalties.",
        aliases=("ndps", "narcotics", "drug offence"),
    ),
    "ni-act-1881": ActMeta(
        code="ni-act-1881",
        name="Negotiable Instruments Act, 1881",
        short_name="NI Act 1881",
        description="Governs cheques, promissory notes and bills of exchange, including cheque dishonour under Section 138.",
        aliases=("negotiable instruments", "cheque bounce", "cheque dishonour", "section 138", "promissory note"),
    ),
    "pocso-2012": ActMeta(
        code="pocso-2012",
        name="Protection of Children from Sexual Offences Act, 2012",
        short_name="POCSO Act 2012",
        description="Protects children from sexual offences and provides special courts and procedures.",
        aliases=("pocso", "child sexual offence", "child protection"),
    ),
    "posh-2013": ActMeta(
        code="posh-2013",
        name="Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013",
        short_name="POSH Act 2013",
        description="Prevents and redresses sexual harassment of women at the workplace.",
        aliases=("posh", "sexual harassment", "workplace harassment", "internal committee"),
    ),
    "pwdva-2005": ActMeta(
        code="pwdva-2005",
        name="Protection of Women from Domestic Violence Act, 2005",
        short_name="PWDVA 2005",
        description="Protects women from domestic violence and provides protection, residence and monetary orders.",
        aliases=("domestic violence", "pwdva", "protection order", "residence order"),
    ),
    "registration-1908": ActMeta(
        code="registration-1908",
        name="Registration Act, 1908",
        short_name="Registration Act 1908",
        description="Governs registration of documents relating to immovable property and other instruments.",
        aliases=("registration", "property registration", "sale deed registration"),
    ),
    "rti-2005": ActMeta(
        code="rti-2005",
        name="Right to Information Act, 2005",
        short_name="RTI Act 2005",
        description="Gives citizens the right to seek information from public authorities, with timelines and appeal rights.",
        aliases=("rti", "right to information", "public information officer", "first appeal"),
    ),
    "scst-poa-1989": ActMeta(
        code="scst-poa-1989",
        name="Scheduled Castes and the Scheduled Tribes (Prevention of Atrocities) Act, 1989",
        short_name="SC/ST (PoA) Act 1989",
        description="Prevents atrocities against Scheduled Castes and Scheduled Tribes and provides special remedies.",
        aliases=("sc st act", "atrocities act", "caste atrocity"),
    ),
    "sra-1963": ActMeta(
        code="sra-1963",
        name="Specific Relief Act, 1963",
        short_name="Specific Relief Act 1963",
        description="Governs specific performance, injunctions, declaratory relief and recovery of possession.",
        aliases=("specific relief", "injunction", "specific performance", "possession"),
    ),
    "tpa-1882": ActMeta(
        code="tpa-1882",
        name="Transfer of Property Act, 1882",
        short_name="Transfer of Property Act 1882",
        description="Governs transfer of property, leases, mortgages, gifts and related rights.",
        aliases=("transfer of property", "lease", "rent", "tenancy", "mortgage", "eviction"),
    ),
}

_FILENAME_RE = re.compile(r"^(?P<code>.+)-(?P<lang>en|hi)$")
_SECTION_RE = re.compile(
    r"(?m)^[ \t]*(?:\d{1,2}\[)?(\d{1,4}[A-Za-z]?)\.\s+([A-Z][^\n]{2,160})"
)
_SECTION_INLINE_RE = re.compile(r"(?i)\bsection\s+(\d{1,4}[A-Za-z]?)")
_FOOTNOTE_MARKERS = (
    "ins. by",
    "subs. by",
    "w.e.f",
    "ibid",
    "omitted by",
    "rep. by",
    "added by",
    "amendment act",
    "s. 2,",
    "s. 3,",
    "s. 4,",
    "s. 5,",
)
_BAD_TITLE_PREFIXES = (
    "the explanation",
    "explanation",
    "ins.",
    "subs.",
    "omitted",
    "rep.",
    "w.e.f",
    "ibid",
)


def parse_act_filename(file_name: str) -> tuple[str, str]:
    stem = Path(file_name).stem
    match = _FILENAME_RE.match(stem)
    if match:
        return match.group("code"), match.group("lang")
    return stem, "en"


def get_act_meta(code: str) -> ActMeta:
    if code in ACT_REGISTRY:
        return ACT_REGISTRY[code]
    pretty = code.replace("-", " ").title()
    return ActMeta(code=code, name=pretty, short_name=pretty, description="Legal reference document.")


def is_page_readable(text: str) -> bool:
    """Filter out PDFs whose legacy fonts extract as garbled glyphs."""
    if not text or len(text.strip()) < 30:
        return False
    devanagari = sum(1 for ch in text if "\u0900" <= ch <= "\u097F")
    ascii_letters = sum(1 for ch in text if ("a" <= ch <= "z") or ("A" <= ch <= "Z"))
    allowed = ascii_letters + devanagari
    if allowed < 8:
        return False
    weird = sum(
        1
        for ch in text
        if ("\u0180" <= ch <= "\u036F") or ("\u0370" <= ch <= "\u03FF")
    )
    if weird / max(len(text), 1) > 0.03 and devanagari < 0.05 * len(text):
        return False
    other = 0
    for ch in text:
        if ch.isalnum() or ch.isspace():
            continue
        if ch in ".,;:!?()[]{}'\"-/\\%&@#*+=<>|_~`$₹।॥‘’“”–—…":
            continue
        if "\u0900" <= ch <= "\u097F":
            continue
        other += 1
    if other / max(len(text), 1) > 0.18:
        return False
    return True


def _is_valid_heading(number: str, title: str) -> bool:
    lower = title.lower().strip()
    if any(lower.startswith(prefix) for prefix in _BAD_TITLE_PREFIXES):
        return False
    if any(marker in lower for marker in _FOOTNOTE_MARKERS):
        return False
    if lower.startswith("the ") and len(lower) < 35 and "s." in lower:
        return False
    return True


def find_section_headings(text: str) -> list[tuple[int, str]]:
    """Return (start_offset, section_number) for plausible statutory headings."""
    headings: list[tuple[int, str]] = []
    for match in _SECTION_RE.finditer(text or ""):
        number = match.group(1).upper()
        title = match.group(2).strip()
        if not _is_valid_heading(number, title):
            continue
        # Avoid matching amendment footnotes such as "3. The Explanation III, ins. by s. 2".
        if match.start() > 0 and text[match.start() - 1] not in "\n \t":
            continue
        headings.append((match.start(), number))
    return headings


def detect_section(text: str) -> str | None:
    headings = find_section_headings(text)
    if headings:
        return headings[0][1]
    match = _SECTION_INLINE_RE.search(text)
    if match:
        return match.group(1).upper()
    return None


def _is_toc_segment(segment: str) -> bool:
    if re.search(r"\.{4,}", segment):
        return True
    if len(segment) < 220 and re.search(r"\b\d{1,3}\s*$", segment.strip()):
        return True
    return False


def _extract_pdf_pages(path: Path) -> Iterable[tuple[int, str]]:
    if pymupdf is None:  # pragma: no cover
        raise RuntimeError("PyMuPDF is required to read PDF files.")
    doc = pymupdf.open(str(path))
    try:
        for index, page in enumerate(doc):
            try:
                text = page.get_text("text")
            except Exception:
                text = ""
            yield index + 1, text
    finally:
        doc.close()


def extract_pdf_chunks(
    path: Path,
    meta: ActMeta,
    language: str,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> tuple[list[dict], int, bool]:
    chunks: list[dict] = []
    pages = 0
    readable_pages = 0
    current_section: str | None = None
    in_schedule = False
    in_orders = False

    for page_no, raw in _extract_pdf_pages(path):
        pages += 1
        text = clean_text(raw)
        if not is_page_readable(text):
            continue
        readable_pages += 1

        # Skip table-of-contents pages: they would pollute section metadata.
        lower_page = text.lower()
        if len(re.findall(r"\.{4,}", text)) >= 3:
            continue
        if re.search(r"\barr\w*ment\s+of\s+(sections|rules|schedule)", lower_page):
            continue
        # Table-of-contents pages list many section headings with short lines and no body.
        heading_lines = re.findall(r"(?m)^[ \t]*(?:\d{1,2}\[)?\d{1,4}[A-Za-z]?\.\s+\S", text)
        nonempty_lines = [line for line in text.splitlines() if line.strip()]
        if (
            len(heading_lines) >= 8
            and len(heading_lines) / max(len(nonempty_lines), 1) > 0.4
            and len(text) / max(len(nonempty_lines), 1) < 85
        ):
            continue

        if re.search(
            r"(?m)^[\s*\[\(]*(?:THE\s+)?(?:FIRST\s+|SECOND\s+|THIRD\s+|FOURTH\s+|FIFTH\s+|SIXTH\s+|SEVENTH\s+)?SCHEDULE(?:\s|$)",
            text,
        ):
            in_schedule = True
            current_section = None
        if meta.code == "cpc-1908" and re.search(
            r"(?m)^[\s*\[\(]*ORDER\s+[IVXLCDM]+\b", text
        ):
            in_orders = True
            current_section = None

        headings = find_section_headings(text)
        # Orders/Schedules use their own numbering; do not mislabel them as principal sections.
        if in_schedule or (meta.code == "cpc-1908" and in_orders):
            headings = []
            current_section = None
        segments: list[tuple[str | None, str]] = []
        if headings:
            first_pos = headings[0][0]
            if first_pos > 0:
                segments.append((current_section, text[:first_pos]))
            for h_idx, (pos, sec) in enumerate(headings):
                end = headings[h_idx + 1][0] if h_idx + 1 < len(headings) else len(text)
                segments.append((sec, text[pos:end]))
            current_section = headings[-1][1]
        else:
            segments.append((current_section, text))

        chunk_counter = 0
        for seg_section, seg_text in segments:
            seg_text = seg_text.strip()
            if len(seg_text) < 40 or _is_toc_segment(seg_text):
                continue
            section = seg_section or current_section
            for piece in chunk_text(seg_text, chunk_size, overlap):
                if len(piece) < 30 and not section:
                    continue
                title = (
                    f"{meta.name} - Section {section}"
                    if section
                    else f"{meta.name} - Page {page_no}"
                )
                chunks.append(
                    {
                        "id": f"statute:{meta.code}:{language}:p{page_no}:c{chunk_counter}",
                        "text": piece,
                        "source_type": "statute",
                        "act_code": meta.code,
                        "act_name": meta.name,
                        "act_short": meta.short_name,
                        "language": language,
                        "status": meta.status,
                        "replaced_by": meta.replaced_by,
                        "replaces": meta.replaces,
                        "source": path.name,
                        "page": page_no,
                        "section": section,
                        "title": title,
                        "aliases": list(meta.aliases),
                    }
                )
                chunk_counter += 1
    readable = readable_pages > 0
    return chunks, pages, readable


def extract_pdf_chunks_from_bytes(
    data: bytes, file_name: str, max_pages: int = 40, max_chars: int = 60000
) -> tuple[str, int, bool]:
    """Extract readable text from a user-uploaded PDF, page by page."""
    if pymupdf is None:  # pragma: no cover
        raise RuntimeError("PyMuPDF is required to read PDF files.")
    doc = pymupdf.open(stream=data, filetype="pdf")
    texts: list[str] = []
    pages_processed = 0
    truncated = False
    total_chars = 0
    try:
        for index, page in enumerate(doc):
            if index >= max_pages:
                truncated = True
                break
            pages_processed += 1
            raw = page.get_text("text")
            text = clean_text(raw)
            if not is_page_readable(text):
                continue
            header = f"[Page {index + 1}]\n"
            remaining = max_chars - total_chars
            if remaining <= 0:
                truncated = True
                break
            piece = header + text
            if len(piece) > remaining:
                piece = piece[:remaining]
                truncated = True
            texts.append(piece)
            total_chars += len(piece)
    finally:
        doc.close()
    return "\n\n".join(texts), pages_processed, truncated


def render_pdf_pages(data: bytes, page_numbers: list[int], zoom: float = 2.0) -> list[tuple[int, bytes]]:
    """Render selected PDF pages to PNG bytes for OCR/vision fallback."""
    if pymupdf is None:  # pragma: no cover
        return []
    doc = pymupdf.open(stream=data, filetype="pdf")
    rendered: list[tuple[int, bytes]] = []
    try:
        for page_no in page_numbers:
            if page_no < 1 or page_no > doc.page_count:
                continue
            page = doc[page_no - 1]
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            rendered.append((page_no, pix.tobytes("png")))
    finally:
        doc.close()
    return rendered


def load_qa_chunks(
    path: Path,
    chunk_size: int = 1500,
    overlap: int = 120,
) -> tuple[list[dict], int]:
    if not path.exists():
        return [], 0
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict):
        data = data.get("data") or data.get("items") or []
    if not isinstance(data, list):
        return [], 0

    chunks: list[dict] = []
    seen: set[str] = set()
    pair_count = 0
    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            continue
        instruction = clean_text(str(item.get("Instruction") or item.get("instruction") or ""))
        response = clean_text(str(item.get("Response") or item.get("response") or item.get("output") or ""))
        if len(instruction) < 8 or len(response) < 20:
            continue
        digest = hashlib.sha1(f"{instruction}\n{response}".encode("utf-8")).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        pair_count += 1
        body = f"Question: {instruction}\n\nAnswer: {response}"
        pieces = chunk_text(body, chunk_size, overlap) or [body]
        for part_idx, piece in enumerate(pieces):
            chunks.append(
                {
                    "id": f"qa:{idx}:{part_idx}",
                    "text": piece,
                    "source_type": "qa",
                    "act_code": "qa-dataset",
                    "act_name": "WakeelSaab Legal Q&A Reference",
                    "act_short": "Legal Q&A",
                    "language": "en",
                    "status": "reference",
                    "replaced_by": None,
                    "replaces": None,
                    "source": path.name,
                    "page": None,
                    "section": None,
                    "title": instruction,
                    "aliases": [],
                }
            )
    return chunks, pair_count


def build_corpus(
    corpus_dir: Path,
    log: Callable[[str], None] = print,
) -> tuple[list[dict], dict, list[dict]]:
    """Build all corpus chunks and metadata from PDFs + Q&A dataset."""
    corpus_dir = Path(corpus_dir)
    all_chunks: list[dict] = []
    acts: list[dict] = []
    skipped_files: list[str] = []
    languages: set[str] = set()

    pdf_files = sorted(corpus_dir.glob("*.pdf"))
    for pdf_path in pdf_files:
        code, language = parse_act_filename(pdf_path.name)
        meta = get_act_meta(code)
        log(f"  extracting {pdf_path.name} ...")
        try:
            chunks, pages, readable = extract_pdf_chunks(pdf_path, meta, language)
        except Exception as exc:  # pragma: no cover - defensive
            log(f"  ! failed {pdf_path.name}: {exc}")
            skipped_files.append(pdf_path.name)
            acts.append(
                {
                    "code": code,
                    "name": meta.name,
                    "short_name": meta.short_name,
                    "language": language,
                    "status": meta.status,
                    "replaced_by": meta.replaced_by,
                    "replaces": meta.replaces,
                    "description": meta.description,
                    "pages": 0,
                    "chunks": 0,
                    "readable": False,
                }
            )
            continue
        if not readable:
            log(f"  ! skipped {pdf_path.name} (unreadable font encoding / scanned)")
            skipped_files.append(pdf_path.name)
        all_chunks.extend(chunks)
        if chunks:
            languages.add(language)
        acts.append(
            {
                "code": code,
                "name": meta.name,
                "short_name": meta.short_name,
                "language": language,
                "status": meta.status,
                "replaced_by": meta.replaced_by,
                "replaces": meta.replaces,
                "description": meta.description,
                "pages": pages,
                "chunks": len(chunks),
                "readable": readable,
            }
        )

    qa_path = corpus_dir / "train.jsonl"
    qa_chunks, qa_pairs = load_qa_chunks(qa_path)
    if qa_chunks:
        log(f"  loaded {qa_pairs} Q&A pairs -> {len(qa_chunks)} chunks")
    all_chunks.extend(qa_chunks)

    statute_chunks = sum(1 for c in all_chunks if c["source_type"] == "statute")
    stats = {
        "built_at": now_iso(),
        "chunks": len(all_chunks),
        "statute_chunks": statute_chunks,
        "qa_chunks": len(qa_chunks),
        "qa_pairs": qa_pairs,
        "acts": len(acts),
        "languages": sorted(languages),
        "retrieval": "bm25",
        "embedding_dim": None,
        "skipped_files": skipped_files,
    }
    return all_chunks, stats, acts
