"""Owner-scoped synthetic reservation record."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import ReservationStatus
from app.domain.exceptions import InvalidBusinessData


@dataclass(frozen=True, slots=True)
class Reservation:
    id: UUID
    reservation_code: str
    customer_id: UUID
    customer_alias: str
    party_size: int
    starts_at: datetime
    status: ReservationStatus
    created_at: datetime

    def __post_init__(self) -> None:
        if not 1 <= self.party_size <= 20:
            raise InvalidBusinessData("Reservation party size must be between 1 and 20.")
        if self.starts_at.tzinfo is None or self.created_at.tzinfo is None:
            raise InvalidBusinessData("Reservation timestamps must be timezone-aware.")
