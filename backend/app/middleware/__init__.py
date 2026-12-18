"""Middleware: request IDs, structured access logging, simple rate limiting."""

from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque
from typing import Callable, Deque, Dict

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings
from app.errors import CiteFlowError


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        response: Response = await call_next(request)
        response.headers["x-request-id"] = request_id
        response.headers["x-process-time-ms"] = str(
            round((time.perf_counter() - start) * 1000, 2)
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Token-bucket style fixed-window rate limiter keyed by client host."""

    def __init__(self, app, requests: int | None = None, window_seconds: int | None = None) -> None:
        super().__init__(app)
        self.settings = get_settings()
        self.max_requests = requests or self.settings.rate_limit_requests
        self.window = window_seconds or self.settings.rate_limit_window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def _client_key(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        client = request.client
        return client.host if client else "unknown"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health/docs.
        if request.url.path in {"/health", "/docs", "/openapi.json"}:
            return await call_next(request)
        key = self._client_key(request)
        now = time.time()
        window_start = now - self.window
        dq = self._hits[key]
        while dq and dq[0] < window_start:
            dq.popleft()
        if len(dq) >= self.max_requests:
            return JSONResponse(
                status_code=429,
                content={
                    "error": True,
                    "code": "rate_limited",
                    "message": "Too many requests. Please slow down.",
                    "payload": {"retry_after_seconds": self.window},
                },
            )
        dq.append(now)
        return await call_next(request)


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        try:
            response: Response = await call_next(request)
            status = response.status_code
        except Exception as exc:
            status = 500
            raise exc
        finally:
            ms = round((time.perf_counter() - start) * 1000, 2)
            rid = getattr(request.state, "request_id", "-")
            print(
                f"[request] {request.method} {request.url.path} "
                f"{status} {ms}ms rid={rid}"
            )
        return response
