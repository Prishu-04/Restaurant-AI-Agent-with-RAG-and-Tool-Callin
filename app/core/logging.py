"""Small JSON logging setup with defensive value redaction."""

import json
import logging
import re
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(api[_-]?key|token|password|secret|authorization)(\s*[=:]\s*)([^\s,;]+)"
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*")
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
request_id_context: ContextVar[str | None] = ContextVar("request_id", default=None)


def _redact(value: str) -> str:
    value = _BEARER.sub("Bearer [REDACTED]", value)
    value = _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", value)
    return _EMAIL.sub("[REDACTED_EMAIL]", value)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact(record.getMessage()),
        }
        request_id = getattr(record, "request_id", None) or request_id_context.get()
        if request_id:
            payload["request_id"] = request_id
            payload["trace_id"] = request_id
        safe_fields = (
            "intent",
            "tool",
            "validation",
            "result",
            "reason",
            "provider",
            "model",
            "input_tokens",
            "output_tokens",
            "latency_ms",
            "embedding_latency_ms",
            "retrieval_latency_ms",
            "total_retrieval_latency_ms",
            "llm_latency_ms",
            "tool_latency_ms",
            "total_latency_ms",
            "retrieved_count",
            "accepted_count",
            "tool_status",
        )
        for field in safe_fields:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
