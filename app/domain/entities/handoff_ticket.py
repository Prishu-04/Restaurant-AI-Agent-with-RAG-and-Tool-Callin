"""Minimal human escalation record."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import HandoffStatus


@dataclass(frozen=True, slots=True)
class HandoffTicket:
    id: UUID
    session_id: UUID
    reason: str
    summary: str
    status: HandoffStatus
    created_at: datetime
