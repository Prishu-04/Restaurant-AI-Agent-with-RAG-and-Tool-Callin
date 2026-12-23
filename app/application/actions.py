"""Safe presentation values for customer-owned pending actions."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class PendingActionView:
    id: UUID
    action: str
    status: str
    expires_at: datetime
    date: str | None = None
    local_time: str | None = None
    timezone: str | None = None
    party_size: int | None = None
    reservation_code: str | None = None
