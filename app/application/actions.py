"""Safe presentation values for actions and restricted staff views."""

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


@dataclass(frozen=True, slots=True)
class StaffHandoffView:
    id: UUID
    status: str
    reason: str
    summary: str
    created_at: datetime
    assigned_staff_id: UUID | None
    reservation_code: str | None = None


@dataclass(frozen=True, slots=True)
class StaffReservationView:
    id: UUID
    reservation_code: str
    party_size: int
    starts_at: datetime
    status: str


@dataclass(frozen=True, slots=True)
class StaffOverview:
    handoffs_open: int
    handoffs_in_progress: int
    handoffs_resolved: int
    reservations_confirmed: int
    reservations_cancelled: int
