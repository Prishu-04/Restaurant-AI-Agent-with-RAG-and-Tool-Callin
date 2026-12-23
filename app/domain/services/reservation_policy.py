"""Reservation rules shared by proposal and approval workflows."""

from datetime import datetime

from app.domain.enums import PendingActionStatus, ReservationStatus
from app.domain.exceptions import InvalidBusinessData


class ReservationPolicy:
    MAX_PARTY_SIZE = 20
    MAX_CAPACITY = 40
    DURATION_MINUTES = 120

    @staticmethod
    def normalize_code(code: str) -> str:
        normalized = code.strip().upper()
        if not normalized or len(normalized) > 32 or not normalized.replace("-", "").isalnum():
            raise InvalidBusinessData("Reservation code is invalid.")
        return normalized

    @classmethod
    def validate_request(cls, party_size: int, starts_at: datetime) -> None:
        if not 1 <= party_size <= cls.MAX_PARTY_SIZE:
            raise InvalidBusinessData("Party size must be between 1 and 20.")
        if starts_at.tzinfo is None or starts_at.utcoffset() is None:
            raise InvalidBusinessData("Reservation time must include a timezone.")
        if starts_at <= datetime.now(starts_at.tzinfo):
            raise InvalidBusinessData("Reservation time must be in the future.")

    @staticmethod
    def can_confirm_action(
        status: PendingActionStatus, expires_at: datetime, now: datetime
    ) -> bool:
        return status is PendingActionStatus.PROPOSED and now < expires_at

    @staticmethod
    def can_cancel(status: ReservationStatus) -> bool:
        return status is ReservationStatus.CONFIRMED

    @classmethod
    def has_capacity(cls, party_size: int, occupied: list[int]) -> bool:
        return sum(occupied) + party_size <= cls.MAX_CAPACITY
