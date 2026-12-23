"""Request correlation middleware."""

import logging
import time
from uuid import UUID, uuid4

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import request_id_context

logger = logging.getLogger("restaurant_api.request")


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        raw_request_id = request.headers.get("X-Request-ID", "")
        try:
            request_id = str(UUID(raw_request_id)) if raw_request_id else str(uuid4())
        except ValueError:
            request_id = str(uuid4())

        request.state.request_id = request_id
        token = request_id_context.set(request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            if request.url.path.startswith("/api/v1/staff"):
                response.headers["Cache-Control"] = "no-store"
            logger.info(
                "request_completed",
                extra={"total_latency_ms": round((time.perf_counter() - started) * 1000, 3)},
            )
            return response
        finally:
            request_id_context.reset(token)
