from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

LanguageMode = Literal["en", "hi", "hinglish"]
Mode = Literal["live", "mock"]
UrgencyLevel = Literal["HIGH", "MEDIUM", "LOW"]
SourceType = Literal["statute", "qa", "user_document"]
ActStatus = Literal["current", "repealed", "reference"]


class ApiModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class PartiesInvolved(ApiModel):
    sender: str = "Not clearly stated"
    recipient: str = "Not clearly stated"


class CriticalDeadline(ApiModel):
    date_or_timeframe: str
    action_required: str


class RedFlag(ApiModel):
    clause_or_issue: str
    explanation: str
    severity: Literal["HIGH", "MEDIUM"] = "MEDIUM"


class RelevantIndianLaw(ApiModel):
    act_and_section: str
    context: str
    source_id: str | None = None


class DocumentAnalysis(ApiModel):
    document_type: str
    urgency_level: UrgencyLevel = "MEDIUM"
    plain_summary: str
    parties_involved: PartiesInvolved = Field(default_factory=PartiesInvolved)
    critical_deadlines: list[CriticalDeadline] = Field(default_factory=list)
    red_flags: list[RedFlag] = Field(default_factory=list)
    relevant_indian_laws: list[RelevantIndianLaw] = Field(default_factory=list)
    next_steps_checklist: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Educational information only; consult an enrolled advocate before taking legal action."
    )


class Source(ApiModel):
    id: str
    title: str
    act: str | None = None
    act_name: str = ""
    section: str | None = None
    language: str = "en"
    source_type: SourceType = "statute"
    status: ActStatus = "current"
    snippet: str = ""
    score: float = 0.0
    source: str = ""
    page: int | None = None
    text: str | None = None


class ExtractionInfo(ApiModel):
    method: str = "text"
    pages: int | None = None
    chars: int = 0
    truncated: bool = False
    warnings: list[str] = Field(default_factory=list)


class AnalyzeResponse(ApiModel):
    session_id: str
    mode: Mode
    file_name: str
    analysis: DocumentAnalysis
    sources: list[Source] = Field(default_factory=list)
    extraction: ExtractionInfo = Field(default_factory=ExtractionInfo)
    retrieval_mode: str = "bm25"


class AnalyzeTextRequest(ApiModel):
    text: str = Field(min_length=20, max_length=120000)
    title: str = "Pasted legal text"
    language: LanguageMode = "en"


class AnalyzeSampleRequest(ApiModel):
    sample_id: str
    language: LanguageMode = "en"


class ChatTurn(ApiModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(ApiModel):
    session_id: str | None = None
    message: str = Field(min_length=2, max_length=4000)
    language: LanguageMode = "en"
    history: list[ChatTurn] = Field(default_factory=list)


class ChatResponse(ApiModel):
    reply: str
    mode: Mode
    sources: list[Source] = Field(default_factory=list)
    suggest_draft: bool = False
    suggested_draft_type: str | None = None


class DraftRequest(ApiModel):
    session_id: str | None = None
    draft_type: str = Field(min_length=3, max_length=160)
    instructions: str | None = Field(default=None, max_length=2000)
    language: LanguageMode = "en"


class DraftResponse(ApiModel):
    title: str
    content: str
    placeholders: list[str] = Field(default_factory=list)
    disclaimer: str
    mode: Mode


class SampleInfo(ApiModel):
    id: str
    label: str
    file_name: str
    category: str
    description: str = ""


class ActInfo(ApiModel):
    code: str
    name: str
    short_name: str
    language: str
    status: ActStatus
    replaced_by: str | None = None
    replaces: str | None = None
    description: str = ""
    pages: int = 0
    chunks: int = 0
    readable: bool = True


class CorpusStats(ApiModel):
    built_at: str = ""
    chunks: int = 0
    statute_chunks: int = 0
    qa_chunks: int = 0
    qa_pairs: int = 0
    acts: int = 0
    languages: list[str] = Field(default_factory=list)
    retrieval: str = "bm25"
    embedding_dim: int | None = None
    skipped_files: list[str] = Field(default_factory=list)


class CorpusResponse(ApiModel):
    stats: CorpusStats
    acts: list[ActInfo]


class SearchResponse(ApiModel):
    query: str
    results: list[Source]


class HealthResponse(ApiModel):
    status: str
    service: str
    version: str
    live_ai: bool
    llm_provider: str
    retrieval: str
    corpus: CorpusStats
    active_sessions: int
    session_ttl_minutes: int
    max_upload_mb: int


class WipeResponse(ApiModel):
    wiped: bool
    existed: bool
    message: str
