from __future__ import annotations

from typing import TYPE_CHECKING

from app.models.schemas import Source
from app.rag.corpus import get_act_meta
from app.rag.index import CorpusManager
from app.utils import chunk_text

if TYPE_CHECKING:
    from app.services.gemini import GeminiClient
    from app.services.sessions import DocumentSession

SNIPPET_CHARS = 420


def make_snippet(text: str, limit: int = SNIPPET_CHARS) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit]
    last_space = cut.rfind(" ")
    if last_space > limit * 0.7:
        cut = cut[:last_space]
    return cut.rstrip() + "…"


def source_from_chunk(chunk: dict, score: float = 0.0, include_text: bool = False) -> Source:
    source_type = chunk.get("source_type", "statute")
    return Source(
        id=str(chunk.get("id", "")),
        title=str(chunk.get("title") or chunk.get("act_name") or "Legal reference"),
        act=chunk.get("act_code"),
        act_name=str(chunk.get("act_name") or ""),
        section=chunk.get("section"),
        language=str(chunk.get("language") or "en"),
        source_type=source_type if source_type in ("statute", "qa", "user_document") else "statute",
        status=chunk.get("status") if chunk.get("status") in ("current", "repealed", "reference") else "reference",
        snippet=make_snippet(chunk.get("text", "")),
        score=round(float(score), 4),
        source=str(chunk.get("source") or ""),
        page=chunk.get("page"),
        text=chunk.get("text") if include_text else None,
    )


def build_document_chunks(text: str, language: str = "en", chunk_size: int = 900, overlap: int = 120) -> list[dict]:
    chunks: list[dict] = []
    for idx, piece in enumerate(chunk_text(text, chunk_size, overlap)):
        chunks.append(
            {
                "id": f"doc:{idx}",
                "text": piece,
                "source_type": "user_document",
                "act_code": "user-document",
                "act_name": "Uploaded document",
                "act_short": "Your document",
                "language": language,
                "status": "reference",
                "replaced_by": None,
                "replaces": None,
                "source": "Uploaded document",
                "page": None,
                "section": None,
                "title": f"Uploaded document - Excerpt {idx + 1}",
                "aliases": [],
            }
        )
    return chunks


async def search_law_chunks(
    corpus: CorpusManager,
    query: str,
    k: int = 6,
    language: str | None = None,
    min_score: float = 0.0,
    gemini: GeminiClient | None = None,
) -> list[dict]:
    query_vector = None
    if corpus.index.embeddings is not None and gemini is not None and gemini.live:
        query_vector = await gemini.embed_text(query)
    return corpus.search(
        query,
        k=k,
        language=language,
        min_score=min_score,
        query_vector=query_vector,
    )


async def retrieve_law_sources(
    corpus: CorpusManager,
    query: str,
    k: int = 6,
    language: str | None = None,
    min_score: float = 0.0,
    gemini: GeminiClient | None = None,
    include_text: bool = False,
) -> tuple[list[dict], list[Source]]:
    results = await search_law_chunks(
        corpus, query, k=k, language=language, min_score=min_score, gemini=gemini
    )
    sources = [
        source_from_chunk(item["chunk"], score=item["score"], include_text=include_text)
        for item in results
    ]
    return results, sources


def retrieve_document_chunks(session: DocumentSession, query: str, k: int = 4) -> list[dict]:
    if session.doc_index is None:
        return []
    return session.doc_index.search(query, k=k, min_score=0.0)


def act_display_name(act_code: str | None) -> str:
    if not act_code:
        return ""
    return get_act_meta(act_code).name
