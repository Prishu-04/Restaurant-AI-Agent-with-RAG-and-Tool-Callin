"""Pending write proposal metadata; it is not a business record."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.enums import PendingActionStatus, PendingActionType


@dataclass(frozen=True, slots=True)
class PendingAction:
    id: UUID
    session_id: UUID
    customer_id: UUID
    action_type: PendingActionType
    payload: dict[str, Any]
    status: PendingActionStatus
    expires_at: datetime
    idempotency_key: str
    created_at: datetime
    executed_at: datetime | None = None
