"""Security middleware: localhost-only access, rate limiting, request size limits."""

import logging
import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from datalens.config import settings

logger = logging.getLogger(__name__)

LOCALHOST_ADDRS = {"127.0.0.1", "::1", "localhost", "testclient"}


class LocalhostOnlyMiddleware(BaseHTTPMiddleware):
    """Reject any request not originating from localhost.

    Also allows 'testclient' for FastAPI TestClient compatibility.
    """

    async def dispatch(self, request: Request, call_next):
        client_host = request.client.host if request.client else None
        if client_host not in LOCALHOST_ADDRS:
            logger.warning("Blocked non-localhost request from %s", client_host)
            return JSONResponse(
                status_code=403,
                content={"success": False, "data": None, "error": "Accesso consentito solo da localhost"},
            )
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple sliding-window rate limiter per client IP."""

    def __init__(self, app, max_requests: int | None = None, window_seconds: int | None = None):
        super().__init__(app)
        self.max_requests = max_requests or settings.rate_limit_requests
        self.window_seconds = window_seconds or settings.rate_limit_window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = self._requests[client_ip]

        # Purge timestamps outside the sliding window
        cutoff = now - self.window_seconds
        while window and window[0] < cutoff:
            window.popleft()

        if len(window) >= self.max_requests:
            logger.warning("Rate limit exceeded for %s", client_ip)
            return JSONResponse(
                status_code=429,
                content={"success": False, "data": None, "error": "Troppe richieste, riprova tra poco"},
            )

        window.append(now)
        return await call_next(request)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests whose Content-Length exceeds the configured limit."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.max_upload_bytes:
            logger.warning(
                "Request too large: %s bytes (limit: %s)",
                content_length,
                settings.max_upload_bytes,
            )
            return JSONResponse(
                status_code=413,
                content={
                    "success": False,
                    "data": None,
                    "error": f"File troppo grande. Limite massimo: {settings.max_upload_bytes // (1024 * 1024)} MB",
                },
            )
        return await call_next(request)
