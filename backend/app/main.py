from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import ROOT_DIR, get_settings
from app.rag.index import CorpusManager
from app.services.gemini import GeminiClient
from app.services.sessions import SessionStore

logger = logging.getLogger("wakeelsaab")


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


async def _purge_loop(sessions: SessionStore, interval_seconds: int = 60) -> None:
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            purged = sessions.purge_expired()
            if purged:
                logger.info("Purged %s expired transient session(s).", purged)
        except Exception:  # pragma: no cover - defensive
            logger.exception("Session purge loop failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)

    corpus = CorpusManager(
        corpus_dir=settings.corpus_dir,
        index_dir=settings.index_dir,
        auto_build=settings.auto_build_index,
    )
    try:
        await asyncio.to_thread(lambda: corpus.index)
        logger.info(
            "Corpus ready: %s chunks | retrieval=%s | live_ai=%s",
            len(corpus.index.chunks),
            corpus.retrieval_mode,
            settings.live_ai,
        )
    except Exception:
        logger.exception(
            "Corpus index could not be loaded. Run 'python scripts/build_index.py' in backend/."
        )
        raise

    sessions = SessionStore(
        ttl_minutes=settings.session_ttl_minutes,
        max_sessions=settings.max_sessions,
    )
    gemini = GeminiClient(settings)

    app.state.settings = settings
    app.state.corpus = corpus
    app.state.sessions = sessions
    app.state.gemini = gemini

    purge_task = asyncio.create_task(_purge_loop(sessions))
    try:
        yield
    finally:
        purge_task.cancel()
        try:
            await purge_task
        except (asyncio.CancelledError, Exception):
            pass
        wiped = sessions.wipe_all()
        logger.info("Shutdown complete. Wiped %s transient session(s).", wiped)


app = FastAPI(
    title="WakeelSaab API",
    version="2.0.0",
    description=(
        "Educational Indian legal information and document-simplification RAG API. "
        "Not legal advice. Uploaded documents are processed in memory only and wiped on demand."
    ),
    lifespan=lifespan,
)

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(router)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": detail, "detail": detail},
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(part) for part in first.get("loc", []) if part != "body")
    message = first.get("msg", "Invalid request.")
    detail = f"Invalid input{f' ({loc})' if loc else ''}: {message}"
    return JSONResponse(status_code=422, content={"error": detail, "detail": detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": "An unexpected server error occurred. Please try again.",
            "detail": "An unexpected server error occurred. Please try again.",
        },
    )


WEB_DIST = ROOT_DIR / "client" / "dist"


@app.get("/", response_model=None)
async def root() -> dict | FileResponse:
    if (WEB_DIST / "index.html").is_file():
        return FileResponse(WEB_DIST / "index.html")
    return {
        "service": "WakeelSaab API",
        "version": _settings.app_version,
        "docs": "/docs",
        "health": "/api/health",
        "disclaimer": "Educational legal information only; not legal advice.",
    }


if WEB_DIST.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=_settings.host,
        port=_settings.port,
        reload=_settings.environment == "development",
    )
