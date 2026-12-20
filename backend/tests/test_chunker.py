from __future__ import annotations

from app.utils import (
    chunk_text,
    clean_text,
    dedupe_preserve,
    find_section_numbers,
    safe_json_loads,
    tokenize,
    truncate_text,
)


def test_clean_text_normalizes_whitespace_and_line_endings() -> None:
    raw = "  Hello\r\n\r\n\r\nWorld\t\tagain  \n"
    assert clean_text(raw) == "Hello\n\nWorld again"


def test_tokenize_removes_stopwords_and_supports_hindi() -> None:
    tokens = tokenize("What is the punishment under Section 318 BNS? धारा 318 क्या है")
    assert "punishment" in tokens
    assert "section" in tokens
    assert "318" in tokens
    assert "what" not in tokens
    assert "क्या" not in tokens
    assert "धारा" in tokens


def test_chunk_text_returns_single_chunk_for_short_text() -> None:
    assert chunk_text("A short legal notice.") == ["A short legal notice."]
    assert chunk_text("   ") == []


def test_chunk_text_splits_long_text_with_overlap() -> None:
    text = " ".join(f"Sentence number {i} contains some legal text." for i in range(120))
    chunks = chunk_text(text, chunk_size=400, overlap=60)
    assert len(chunks) > 1
    assert all(chunk.strip() for chunk in chunks)
    assert all(len(chunk) <= 400 for chunk in chunks)
    assert chunks[0] in text
    assert chunks[-1] in text


def test_find_section_numbers_extracts_sections_and_articles() -> None:
    text = "Under Section 138 of the NI Act and sec. 420 IPC; also Article 21 and 318 BNS."
    found = find_section_numbers(text)
    assert "138" in found
    assert "420" in found
    assert "21" in found


def test_safe_json_loads_handles_code_fences_and_prose() -> None:
    raw = 'Here is the result:\n```json\n{"documentType": "Legal Notice", "urgencyLevel": "HIGH"}\n```\nDone.'
    parsed = safe_json_loads(raw)
    assert parsed["documentType"] == "Legal Notice"
    assert safe_json_loads("not json") == {}


def test_truncate_text_marks_truncation() -> None:
    text, truncated = truncate_text("word " * 500, 200)
    assert truncated is True
    assert "[Document truncated for processing.]" in text


def test_dedupe_preserve_keeps_first_occurrence() -> None:
    assert dedupe_preserve(["Rs. 100", "rs. 100", "Rs. 200"]) == ["Rs. 100", "Rs. 200"]
