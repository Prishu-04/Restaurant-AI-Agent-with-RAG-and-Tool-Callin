from datetime import UTC, datetime, timedelta

import pytest

from app.domain.enums import PendingActionStatus, ReservationStatus
from app.domain.exceptions import InvalidBusinessData
from app.domain.services.reservation_policy import ReservationPolicy


def test_reservation_capacity_and_cancel_policy() -> None:
    assert ReservationPolicy.has_capacity(4, [8, 20])
    assert not ReservationPolicy.has_capacity(13, [8, 20])
    assert ReservationPolicy.can_cancel(ReservationStatus.CONFIRMED)
    assert not ReservationPolicy.can_cancel(ReservationStatus.COMPLETED)


def test_reservation_policy_rejects_naive_timestamp_and_impossible_party_size() -> None:
    with pytest.raises(InvalidBusinessData):
        ReservationPolicy.validate_request(21, datetime.now(UTC))
    with pytest.raises(InvalidBusinessData):
        ReservationPolicy.validate_request(2, datetime.now())


def test_expiry_policy_is_strict_and_proposed_only() -> None:
    now = datetime.now(UTC)
    assert ReservationPolicy.can_confirm_action(
        PendingActionStatus.PROPOSED, now + timedelta(seconds=1), now
    )
    assert not ReservationPolicy.can_confirm_action(PendingActionStatus.PROPOSED, now, now)
    assert not ReservationPolicy.can_confirm_action(
        PendingActionStatus.EXECUTED, now + timedelta(seconds=1), now
    )
