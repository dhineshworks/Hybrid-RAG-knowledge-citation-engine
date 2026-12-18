"""Structured error handling for the CiteFlow AI backend."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class CiteFlowError(Exception):
    """Base application error with a stable code and optional payload."""

    def __init__(
        self,
        message: str,
        code: str = "citeflow_error",
        status_code: int = 500,
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.payload = payload or {}


class ValidationError(CiteFlowError):
    def __init__(self, message: str, payload: Optional[Dict[str, Any]] = None):
        super().__init__(message, code="validation_error", status_code=400, payload=payload)


class NotFoundError(CiteFlowError):
    def __init__(self, message: str, payload: Optional[Dict[str, Any]] = None):
        super().__init__(message, code="not_found", status_code=404, payload=payload)


class IngestionError(CiteFlowError):
    def __init__(self, message: str, payload: Optional[Dict[str, Any]] = None):
        super().__init__(message, code="ingestion_error", status_code=422, payload=payload)


class RetrievalError(CiteFlowError):
    def __init__(self, message: str, payload: Optional[Dict[str, Any]] = None):
        super().__init__(message, code="retrieval_error", status_code=500, payload=payload)


class GenerationError(CiteFlowError):
    def __init__(self, message: str, payload: Optional[Dict[str, Any]] = None):
        super().__init__(message, code="generation_error", status_code=500, payload=payload)


class ProviderError(CiteFlowError):
    def __init__(self, message: str, payload: Optional[Dict[str, Any]] = None):
        super().__init__(message, code="provider_error", status_code=502, payload=payload)


def citeflow_exception_handler(request: Request, exc: CiteFlowError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "code": exc.code,
            "message": exc.message,
            "payload": exc.payload,
        },
    )


def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "code": "internal_error",
            "message": "An unexpected error occurred.",
            "payload": {},
        },
    )


def install_exception_handlers(app) -> None:
    from fastapi import FastAPI

    if not isinstance(app, FastAPI):
        return
    app.add_exception_handler(CiteFlowError, citeflow_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
