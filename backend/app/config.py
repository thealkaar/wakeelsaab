from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime configuration. All secrets are loaded from environment variables."""

    app_name: str = "WakeelSaab API"
    app_version: str = "2.0.0"
    environment: str = "development"

    # LLM / vision / embeddings (Google Gemini)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_vision_model: str = ""
    gemini_embed_model: str = "gemini-embedding-001"
    gemini_api_base: str = "https://generativelanguage.googleapis.com/v1beta"
    llm_provider: str = "auto"  # auto | gemini | mock
    llm_timeout_seconds: float = 90.0

    # Corpus & retrieval
    corpus_dir: Path = ROOT_DIR / "laws and acts pdf and dataset"
    index_dir: Path = BACKEND_DIR / "data" / "index"
    auto_build_index: bool = True
    retrieval_top_k: int = 6
    retrieval_min_score: float = 0.15

    # Uploads & transient sessions
    session_ttl_minutes: int = 30
    max_sessions: int = 200
    max_upload_mb: int = 15
    max_pdf_pages: int = 40
    max_ocr_pages: int = 6
    max_doc_chars: int = 60000
    max_chat_history: int = 8
    ocr_languages: str = "eng+hin"

    # HTTP
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"
    host: str = "127.0.0.1"
    port: int = 8000

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def live_ai(self) -> bool:
        if self.llm_provider.lower() == "mock":
            return False
        return bool(self.gemini_api_key.strip())

    @property
    def effective_vision_model(self) -> str:
        return self.gemini_vision_model.strip() or self.gemini_model

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
