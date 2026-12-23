"""Immutable security-relevant audit event value."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: UUID
    request_id: UUID
    session_id: UUID | None
    event_type: str
    entity_type: str
    entity_id: UUID | None
    outcome: str
    created_at: datetime
    metadata: dict[str, Any]
