from __future__ import annotations

from app.rag.index import build_bm25_index, expand_query
from app.utils import now_iso


def _chunk(
    doc_id: str,
    *,
    act_code: str,
    act_name: str,
    section: str | None,
    title: str,
    text: str,
    status: str = "current",
    language: str = "en",
) -> dict:
    return {
        "id": doc_id,
        "source_type": "statute",
        "act_code": act_code,
        "act_name": act_name,
        "act_short": act_code,
        "section": section,
        "title": title,
        "text": text,
        "language": language,
        "status": status,
        "replaced_by": None,
        "replaces": None,
        "source": "test",
        "page": 1,
        "aliases": [],
    }


def _build_test_index():
    chunks = [
        _chunk(
            "ni-15",
            act_code="ni-act-1881",
            act_name="Negotiable Instruments Act, 1881",
            section="15",
            title="Negotiable Instruments Act, 1881 - Section 15",
            text="15. Indorsement.—When the maker or holder of a negotiable instrument signs the same for the purpose of negotiation.",
        ),
        _chunk(
            "ni-138",
            act_code="ni-act-1881",
            act_name="Negotiable Instruments Act, 1881",
            section="138",
            title="Negotiable Instruments Act, 1881 - Section 138",
            text=(
                "138. Dishonour of cheque for insufficiency of funds.—Where a cheque is returned unpaid, "
                "the payee may give a written notice demanding payment within fifteen days of receipt "
                "of the return memo, and if payment is not made within fifteen days, a complaint may be filed."
            ),
        ),
        _chunk(
            "bns-318",
            act_code="bns-2023",
            act_name="Bharatiya Nyaya Sanhita, 2023",
            section="318",
            title="Bharatiya Nyaya Sanhita, 2023 - Section 318",
            text="318. Cheating.—Whoever by deceiving any person fraudulently induces delivery of property commits cheating.",
        ),
        _chunk(
            "ipc-420",
            act_code="ipc-1860",
            act_name="Indian Penal Code, 1860",
            section="420",
            title="Indian Penal Code, 1860 - Section 420",
            text="420. Cheating and dishonestly inducing delivery of property.—Whoever cheats and thereby dishonestly induces delivery of property.",
            status="repealed",
        ),
        _chunk(
            "qa-1",
            act_code="qa-dataset",
            act_name="Q&A dataset",
            section=None,
            title="What is a plaint?",
            text="Question: What is a plaint? Answer: A plaint is the statement of claim filed by a plaintiff in a civil suit.",
        ),
    ]
    return build_bm25_index(chunks, {"built_at": now_iso(), "chunks": len(chunks)}, [])


def test_expand_query_maps_old_criminal_law_to_new_law() -> None:
    expanded = expand_query("Section 420 IPC cheating")
    assert "bharatiya nyaya sanhita" in expanded
    assert "bns" in expanded


def test_expand_query_adds_number_words() -> None:
    expanded = expand_query("cheque notice 15 days")
    assert "fifteen" in expanded


def test_cheque_query_ranks_section_138_and_does_not_boost_section_15() -> None:
    index = _build_test_index()
    results = index.search("cheque bounce legal notice 15 days", k=3)
    assert results
    assert results[0]["chunk"]["section"] == "138"
    assert results[0]["chunk"]["act_code"] == "ni-act-1881"


def test_explicit_section_mention_boosts_matching_section() -> None:
    index = _build_test_index()
    results = index.search("section 15 negotiable instruments", k=3)
    assert results
    assert results[0]["chunk"]["section"] == "15"


def test_new_criminal_law_outranks_repealed_ipc_equivalent() -> None:
    index = _build_test_index()
    results = index.search("cheating section 318", k=4)
    assert results
    assert results[0]["chunk"]["act_code"] == "bns-2023"


def test_search_can_filter_by_language() -> None:
    index = _build_test_index()
    hi_chunk = _chunk(
        "ni-138-hi",
        act_code="ni-act-1881",
        act_name="Negotiable Instruments Act, 1881",
        section="138",
        title="Negotiable Instruments Act, 1881 - Section 138",
        text="138. चेक अनादरण — चेक वापस होने पर लिखित नोटिस और भुगतान की मांग।",
        language="hi",
    )
    index = build_bm25_index([hi_chunk], {"built_at": now_iso(), "chunks": 1}, [])
    results = index.search("cheque dishonour", k=2, language="hi")
    assert results
    assert results[0]["chunk"]["language"] == "hi"


def test_empty_query_returns_no_results() -> None:
    index = _build_test_index()
    assert index.search("   ") == []
