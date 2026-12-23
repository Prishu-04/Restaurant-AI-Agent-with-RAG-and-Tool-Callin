"""Minimal human handoff ticket rules."""

from app.domain.exceptions import InvalidBusinessData


class HandoffPolicy:
    ALLOWED_REASONS = frozenset({"customer_request", "allergy_question", "service_issue", "other"})

    @classmethod
    def validate(cls, reason: str, summary: str) -> None:
        if reason not in cls.ALLOWED_REASONS:
            raise InvalidBusinessData("Handoff reason is not allowed.")
        if not 3 <= len(summary.strip()) <= 500:
            raise InvalidBusinessData("Handoff summary must be between 3 and 500 characters.")
