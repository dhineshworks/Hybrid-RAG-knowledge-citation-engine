"""CiteFlow AI FastAPI application.

Wires together config, exception handlers, middleware, providers, store, and
API routers. Designed to start with zero external services (in-memory store +
local providers) and upgrade to PostgreSQL + pgvector + OpenAI via .env.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings, reset_settings_cache
from app.errors import install_exception_handlers
from app.middleware import LoggingMiddleware, RateLimitMiddleware, RequestIDMiddleware
from app.api import documents, chat, eval as eval_api, debug

settings = get_settings()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,
        redoc_url=None,
    )

    # Exception handlers
    install_exception_handlers(app)

    # Middleware (order: outermost runs first)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()]
        or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(documents.router, prefix="/documents", tags=["documents"])
    app.include_router(chat.router, prefix="/chat", tags=["chat"])
    app.include_router(eval_api.router, prefix="/eval", tags=["eval"])
    app.include_router(debug.router, prefix="/debug", tags=["debug"])

    @app.get("/health", tags=["system"])
    async def health():
        return {
            "status": "ok",
            "app": settings.app_name,
            "version": settings.app_version,
            "store": "in-memory" if settings.use_in_memory_store else "pgvector",
            "provider": "openai" if settings.openai_api_key else "local",
        }

    return app


app = create_app()
