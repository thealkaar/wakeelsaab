from __future__ import annotations

import logging

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile

from app.models.schemas import (
    ActInfo,
    AnalyzeResponse,
    AnalyzeSampleRequest,
    AnalyzeTextRequest,
    ChatRequest,
    ChatResponse,
    CorpusResponse,
    CorpusStats,
    DraftRequest,
    DraftResponse,
    ExtractionInfo,
    HealthResponse,
    SampleInfo,
    SearchResponse,
    Source,
    WipeResponse,
)
from app.services.analysis import analyze_document
from app.services.chat import generate_chat
from app.services.document import DocumentExtractionError, extract_document
from app.services.draft import DRAFT_TYPES, generate_draft
from app.services.retrieval import (
    build_document_chunks,
    search_law_chunks,
    source_from_chunk,
)
from app.services.samples import get_sample, get_samples

logger = logging.getLogger("wakeelsaab.api")
router = APIRouter(prefix="/api", tags=["wakeelsaab"])


def _normalize_language(value: str | None) -> str:
    if value in ("en", "hi", "hinglish"):
        return value
    return "en"


def _corpus_stats(corpus) -> CorpusStats:
    stats = dict(corpus.stats)
    return CorpusStats(**{k: stats.get(k) for k in CorpusStats.model_fields if k in stats})


async def _run_analysis(
    request: Request,
    *,
    text: str,
    file_name: str,
    mime_type: str,
    language: str,
    extraction: ExtractionInfo,
) -> AnalyzeResponse:
    state = request.app.state
    settings = state.settings
    gemini = state.gemini
    corpus = state.corpus
    sessions = state.sessions

    analysis, sources, _raw, mode = await analyze_document(
        text=text,
        file_name=file_name,
        language=language,
        corpus=corpus,
        gemini=gemini,
        settings=settings,
    )
    warnings = list(extraction.warnings)
    if gemini.live and mode == "mock":
        warnings.append(
            "AI analysis was unavailable or invalid, so a retrieval-grounded preview was generated."
        )
    extraction = extraction.model_copy(update={"warnings": warnings})

    doc_chunks = build_document_chunks(text, language=language)
    session = sessions.create(
        file_name=file_name,
        mime_type=mime_type,
        extracted_text=text,
        analysis=analysis,
        language=language,
        mode=mode,
        extraction=extraction,
        sources=sources,
        doc_chunks=doc_chunks,
    )
    return AnalyzeResponse(
        session_id=session.session_id,
        mode=mode,  # type: ignore[arg-type]
        file_name=file_name,
        analysis=analysis,
        sources=sources,
        extraction=extraction,
        retrieval_mode=corpus.retrieval_mode,
    )


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    state = request.app.state
    settings = state.settings
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        live_ai=state.gemini.live,
        llm_provider="gemini" if state.gemini.live else "mock",
        retrieval=state.corpus.retrieval_mode,
        corpus=_corpus_stats(state.corpus),
        active_sessions=state.sessions.active_count,
        session_ttl_minutes=settings.session_ttl_minutes,
        max_upload_mb=settings.max_upload_mb,
    )


@router.get("/corpus", response_model=CorpusResponse)
async def corpus_info(request: Request) -> CorpusResponse:
    corpus = request.app.state.corpus
    acts = [ActInfo(**act) for act in corpus.acts]
    return CorpusResponse(stats=_corpus_stats(corpus), acts=acts)


@router.get("/samples")
async def samples() -> dict:
    return {"samples": get_samples()}


@router.get("/draft-types")
async def draft_types() -> dict:
    return {"draftTypes": DRAFT_TYPES}


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_file(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form("en"),
) -> AnalyzeResponse:
    state = request.app.state
    settings = state.settings
    gemini = state.gemini
    lang = _normalize_language(language)
    file_name = file.filename or "uploaded-document"
    mime_type = file.content_type or ""

    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large. Maximum size is {settings.max_upload_mb} MB.",
        )
    try:
        extraction_result = await extract_document(
            data=data,
            file_name=file_name,
            mime_type=mime_type,
            settings=settings,
            gemini=gemini,
        )
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        await file.close()

    extraction = ExtractionInfo(
        method=extraction_result.method,
        pages=extraction_result.pages,
        chars=extraction_result.chars,
        truncated=extraction_result.truncated,
        warnings=extraction_result.warnings,
    )
    return await _run_analysis(
        request,
        text=extraction_result.text,
        file_name=file_name,
        mime_type=mime_type or "application/octet-stream",
        language=lang,
        extraction=extraction,
    )


@router.post("/analyze/text", response_model=AnalyzeResponse)
async def analyze_text(request: Request, body: AnalyzeTextRequest) -> AnalyzeResponse:
    text = body.text.strip()
    if len(text) < 20:
        raise HTTPException(status_code=422, detail="Please paste at least a few lines of legal text.")
    extraction = ExtractionInfo(method="text", pages=None, chars=len(text), truncated=False)
    return await _run_analysis(
        request,
        text=text,
        file_name=body.title.strip() or "Pasted legal text",
        mime_type="text/plain",
        language=_normalize_language(body.language),
        extraction=extraction,
    )


@router.post("/analyze/sample", response_model=AnalyzeResponse)
async def analyze_sample(request: Request, body: AnalyzeSampleRequest) -> AnalyzeResponse:
    sample = get_sample(body.sample_id)
    if sample is None:
        raise HTTPException(status_code=404, detail="Sample document not found.")
    text = sample["text"].strip()
    extraction = ExtractionInfo(method="sample", pages=None, chars=len(text), truncated=False)
    return await _run_analysis(
        request,
        text=text,
        file_name=sample["file_name"],
        mime_type="text/plain",
        language=_normalize_language(body.language),
        extraction=extraction,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    state = request.app.state
    session = None
    if body.session_id:
        session = state.sessions.get(body.session_id)
        if session is None:
            raise HTTPException(
                status_code=404,
                detail="Session expired or cleared. Please upload the document again or start a new question.",
            )
    return await generate_chat(
        message=body.message.strip(),
        language=_normalize_language(body.language),
        history=body.history,
        session=session,
        corpus=state.corpus,
        gemini=state.gemini,
        settings=state.settings,
    )


@router.post("/draft", response_model=DraftResponse)
async def draft(request: Request, body: DraftRequest) -> DraftResponse:
    state = request.app.state
    session = None
    if body.session_id:
        session = state.sessions.get(body.session_id)
        if session is None:
            raise HTTPException(
                status_code=404,
                detail="Session expired or cleared. Please upload the document again.",
            )
    return await generate_draft(
        draft_type=body.draft_type.strip(),
        instructions=body.instructions.strip() if body.instructions else None,
        language=_normalize_language(body.language),
        session=session,
        corpus=state.corpus,
        gemini=state.gemini,
        settings=state.settings,
    )


@router.delete("/session/{session_id}", response_model=WipeResponse)
async def wipe_session(request: Request, session_id: str) -> WipeResponse:
    existed = request.app.state.sessions.wipe(session_id)
    return WipeResponse(
        wiped=True,
        existed=existed,
        message="Session memory, document text, chunks and chat history have been permanently wiped.",
    )


@router.get("/session/{session_id}")
async def session_status(request: Request, session_id: str) -> dict:
    session = request.app.state.sessions.get(session_id, touch=False)
    if session is None:
        return {"sessionId": session_id, "active": False}
    return {
        "sessionId": session_id,
        "active": True,
        "fileName": session.file_name,
        "language": session.language,
        "createdAt": session.created_at.isoformat(),
        "lastAccessed": session.last_accessed.isoformat(),
        "messageCount": len(session.history),
    }


@router.get("/search", response_model=SearchResponse)
async def search(
    request: Request,
    q: str = Query(min_length=2, max_length=500),
    k: int = Query(default=6, ge=1, le=20),
    language: str = Query(default="en"),
) -> SearchResponse:
    state = request.app.state
    lang = _normalize_language(language)
    results = await search_law_chunks(
        state.corpus,
        q,
        k=k,
        language=lang if lang in ("en", "hi") else None,
        min_score=0.0,
        gemini=state.gemini,
    )
    sources: list[Source] = [
        source_from_chunk(item["chunk"], score=item["score"]) for item in results
    ]
    return SearchResponse(query=q, results=sources)
