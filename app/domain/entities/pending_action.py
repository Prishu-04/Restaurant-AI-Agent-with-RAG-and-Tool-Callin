"""Pending write proposal metadata; it is not a business record."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.enums import PendingActionStatus, PendingActionType
from app.domain.exceptions import InvalidBusinessData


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
    result: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.expires_at.tzinfo is None or self.created_at.tzinfo is None:
            raise InvalidBusinessData("Pending action timestamps must be timezone-aware.")
        if not self.idempotency_key or len(self.idempotency_key) > 128:
            raise InvalidBusinessData("Pending action idempotency key is invalid.")
