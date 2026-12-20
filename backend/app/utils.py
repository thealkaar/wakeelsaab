from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "so", "of", "to", "in",
    "on", "at", "by", "for", "from", "with", "as", "is", "are", "was", "were", "be",
    "been", "being", "am", "do", "does", "did", "doing", "have", "has", "had", "having",
    "i", "me", "my", "myself", "we", "our", "ours", "you", "your", "yours", "he", "him",
    "his", "she", "her", "hers", "it", "its", "they", "them", "their", "this", "that",
    "these", "those", "what", "which", "who", "whom", "whose", "when", "where", "why",
    "how", "can", "could", "will", "would", "shall", "should", "may", "might", "must",
    "not", "no", "nor", "about", "into", "over", "under", "again", "further", "once",
    "here", "there", "all", "any", "both", "each", "few", "more", "most", "other",
    "some", "such", "only", "own", "same", "too", "very", "just", "also", "please",
    "tell", "explain", "know", "want", "need", "give", "regarding", "related",
    "क्या", "कैसे", "कब", "कहाँ", "कौन", "की", "का", "के", "को", "में", "से", "पर",
    "और", "या", "है", "हैं", "था", "थी", "थे", "यह", "वह", "एक", "लिए", "बारे",
}

TOKEN_RE = re.compile(r"[a-z0-9]+|[\u0900-\u097F]+", re.UNICODE)
WHITESPACE_RE = re.compile(r"[ \t]+")
MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def now_iso() -> str:
    return utcnow().isoformat()


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\u00ad", "").replace("\ufeff", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = WHITESPACE_RE.sub(" ", text)
    text = MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def tokenize(text: str) -> list[str]:
    tokens = TOKEN_RE.findall((text or "").lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def token_counts(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for tok in tokenize(text):
        counts[tok] = counts.get(tok, 0) + 1
    return counts


def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 150) -> list[str]:
    """Split text into overlapping chunks, preferring sentence/paragraph boundaries."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            window = cleaned[start:end]
            boundary = max(
                window.rfind("\n\n"),
                window.rfind(". "),
                window.rfind("। "),
                window.rfind("? "),
                window.rfind("! "),
                window.rfind("; "),
            )
            if boundary >= int(chunk_size * 0.55):
                end = start + boundary + 1
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


def truncate_text(text: str, max_chars: int) -> tuple[str, bool]:
    if len(text) <= max_chars:
        return text, False
    cut = text[:max_chars]
    last_break = max(cut.rfind("\n"), cut.rfind(". "))
    if last_break > int(max_chars * 0.8):
        cut = cut[: last_break + 1]
    return cut.rstrip() + "\n\n[Document truncated for processing.]", True


def safe_json_loads(raw: str) -> dict[str, Any]:
    """Parse a JSON object from an LLM response, tolerating code fences and prose."""
    if not raw:
        return {}
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL | re.IGNORECASE)
    if fence:
        text = fence.group(1)
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def dedupe_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def find_section_numbers(text: str) -> list[str]:
    patterns = [
        r"(?i)\bsection\s+(\d{1,4}[A-Za-z]?)",
        r"(?i)\bsec\.?\s*(\d{1,4}[A-Za-z]?)",
        r"(?m)^\s*(\d{1,4}[A-Za-z]?)\.\s+[A-Z]",
        r"(?i)\b(?:article|art\.?)\s*(\d{1,3}[A-Za-z]?)",
    ]
    found: list[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, text or ""):
            value = match.group(1).upper()
            if value not in found:
                found.append(value)
    return found
