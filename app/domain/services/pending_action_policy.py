"""Allow-listed pending action lifecycle rules."""

from app.domain.enums import PendingActionStatus, PendingActionType
from app.domain.exceptions import InvalidBusinessData


class PendingActionPolicy:
    ALLOWED_TYPES = frozenset(PendingActionType)

    @classmethod
    def validate_type(cls, action_type: PendingActionType) -> None:
        if action_type not in cls.ALLOWED_TYPES:
            raise InvalidBusinessData("Action type is not allowed.")

    @staticmethod
    def can_reject(status: PendingActionStatus) -> bool:
        return status is PendingActionStatus.PROPOSED
