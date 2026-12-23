"""In-process request-size and per-client demo rate limits."""

import time
from collections import defaultdict, deque
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class DemoRequestLimits(BaseHTTPMiddleware):
    def __init__(self, app, max_request_bytes: int, requests_per_minute: int) -> None:
        super().__init__(app)
        self._max_bytes = max_request_bytes
        self._rate = requests_per_minute
        self._events: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = getattr(request.state, "request_id", None) or str(uuid4())
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit() and int(content_length) > self._max_bytes:
            return JSONResponse(
                status_code=413,
                headers={"X-Request-ID": request_id},
                content={
                    "error": {"code": "request_too_large", "message": "Request body is too large."},
                    "request_id": request_id or None,
                },
            )
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > self._max_bytes:
                return JSONResponse(
                    status_code=413,
                    headers={"X-Request-ID": request_id},
                    content={
                        "error": {
                            "code": "request_too_large",
                            "message": "Request body is too large.",
                        },
                        "request_id": request_id,
                    },
                )
        request._body = bytes(body)
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        events = self._events[client]
        while events and events[0] <= now - 60:
            events.popleft()
        if len(events) >= self._rate:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": "60", "X-Request-ID": request_id},
                content={
                    "error": {
                        "code": "rate_limited",
                        "message": "Too many requests. Try again shortly.",
                    },
                    "request_id": request_id or None,
                },
            )
        events.append(now)
        return await call_next(request)
