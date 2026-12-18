"""Application configuration. All settings are configurable via environment
variables (see .env.example). API keys are never sent to the client."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ------------------------------------------------------------------ app
    app_name: str = "CiteFlow AI"
    app_version: str = "1.0.0"
    debug: bool = False

    # ------------------------------------------------------------------ server
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:3000"

    # ------------------------------------------------------------------ store
    # When True (default for local dev) the in-memory hybrid store is used so
    # the app runs without Docker/Postgres. Set False + DATABASE_URL for the
    # production pgvector path.
    use_in_memory_store: bool = True
    database_url: str = ""
    embedding_dimension: int = 1536  # text-embedding-3-small

    # ------------------------------------------------------------------ OpenAI
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    openai_llm_model: str = "gpt-4o-mini"
    openai_base_url: str = ""

    # ------------------------------------------------------------------ Cohere (optional reranker)
    cohere_api_key: str = ""
    cohere_rerank_model: str = "rerank-english-v3.0"

    # ------------------------------------------------------------------ local cross-encoder reranker
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # ------------------------------------------------------------------ ingestion
    max_file_size_mb: int = 25
    max_files_per_upload: int = 10
    chunk_size: int = 800
    chunk_overlap: int = 150
    allowed_extensions: str = ".pdf,.md,.markdown,.txt"

    # ------------------------------------------------------------------ retrieval
    dense_top_k: int = 20
    keyword_top_k: int = 20
    rerank_top_k: int = 5
    rrf_k: int = 60  # RRF constant

    # ------------------------------------------------------------------ rate limiting
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60

    # ------------------------------------------------------------------ evaluation
    eval_judge_model: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    """Clear the cached settings (mainly for tests)."""
    get_settings.cache_clear()  # type: ignore[attr-defined]
