from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.models.schemas import DocumentAnalysis, ExtractionInfo, Source
from app.rag.index import BM25Index, build_bm25_index
from app.utils import now_iso, utcnow


@dataclass
class DocumentSession:
    session_id: str
    file_name: str
    mime_type: str
    extracted_text: str
    analysis: DocumentAnalysis
    language: str
    mode: str
    extraction: ExtractionInfo
    sources: list[Source] = field(default_factory=list)
    doc_chunks: list[dict] = field(default_factory=list)
    doc_index: BM25Index | None = None
    history: list[dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=utcnow)
    last_accessed: datetime = field(default_factory=utcnow)


class SessionStore:
    """Transient in-memory session store. Nothing is written to disk."""

    def __init__(self, ttl_minutes: int = 30, max_sessions: int = 200) -> None:
        self.ttl = timedelta(minutes=ttl_minutes)
        self.max_sessions = max_sessions
        self._sessions: dict[str, DocumentSession] = {}
        self._lock = threading.RLock()

    def create(
        self,
        *,
        file_name: str,
        mime_type: str,
        extracted_text: str,
        analysis: DocumentAnalysis,
        language: str,
        mode: str,
        extraction: ExtractionInfo,
        sources: list[Source],
        doc_chunks: list[dict],
    ) -> DocumentSession:
        session_id = uuid.uuid4().hex
        doc_index = None
        if doc_chunks:
            doc_index = build_bm25_index(
                doc_chunks,
                stats={"built_at": now_iso(), "chunks": len(doc_chunks)},
                acts=[],
            )
        session = DocumentSession(
            session_id=session_id,
            file_name=file_name,
            mime_type=mime_type,
            extracted_text=extracted_text,
            analysis=analysis,
            language=language,
            mode=mode,
            extraction=extraction,
            sources=sources,
            doc_chunks=doc_chunks,
            doc_index=doc_index,
        )
        with self._lock:
            self._purge_locked()
            while len(self._sessions) >= self.max_sessions:
                oldest_id = min(self._sessions, key=lambda sid: self._sessions[sid].last_accessed)
                self._sessions.pop(oldest_id, None)
            self._sessions[session_id] = session
        return session

    def get(self, session_id: str, touch: bool = True) -> DocumentSession | None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            if utcnow() - session.last_accessed > self.ttl:
                self._sessions.pop(session_id, None)
                return None
            if touch:
                session.last_accessed = utcnow()
            return session

    def wipe(self, session_id: str) -> bool:
        with self._lock:
            session = self._sessions.pop(session_id, None)
            if session is None:
                return False
            session.extracted_text = ""
            session.doc_chunks = []
            session.doc_index = None
            session.history = []
            return True

    def purge_expired(self) -> int:
        with self._lock:
            return self._purge_locked()

    def _purge_locked(self) -> int:
        now = utcnow()
        expired = [sid for sid, s in self._sessions.items() if now - s.last_accessed > self.ttl]
        for sid in expired:
            self._sessions.pop(sid, None)
        return len(expired)

    def wipe_all(self) -> int:
        with self._lock:
            count = len(self._sessions)
            for session in self._sessions.values():
                session.extracted_text = ""
                session.doc_chunks = []
                session.doc_index = None
                session.history = []
            self._sessions.clear()
            return count

    @property
    def active_count(self) -> int:
        with self._lock:
            self._purge_locked()
            return len(self._sessions)
