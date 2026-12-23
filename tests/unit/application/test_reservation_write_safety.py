from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.application.use_cases.confirm_pending_action import ConfirmPendingAction
from app.application.use_cases.propose_reservation import ProposeReservation
from app.application.use_cases.reject_pending_action import RejectPendingAction
from app.domain.entities.pending_action import PendingAction
from app.domain.enums import PendingActionStatus, PendingActionType
from app.domain.exceptions import InvalidBusinessData

CUSTOMER = UUID(int=10)
SESSION = UUID(int=20)


class FakeState:
    def __init__(self, action=None):
        self.action = action
        self.reservations = []
        self.events = []
        self.commits = 0
        self.occupied = []


class FakeUow:
    def __init__(self, state):
        self.state = state
        self.sessions = self
        self.pending_actions = self
        self.reservations = self
        self.audit_events = self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get_customer_id(self, session_id):
        return CUSTOMER if session_id == SESSION else None

    async def get_customer_alias(self, _customer_id):
        return "Demo Guest A"

    async def get_by_idempotency_key(self, *_args):
        return self.state.action

    async def get_owned(self, action_id, customer_id, session_id):
        action = self.state.action
        if action and (action.id, action.customer_id, action.session_id) == (
            action_id,
            customer_id,
            session_id,
        ):
            return action
        return None

    async def save(self, action):
        self.state.action = action

    async def lock_slot(self, _starts_at):
        return None

    async def find_for_availability(self, *_args):
        return self.state.occupied

    async def add(self, value):
        if isinstance(value, PendingAction):
            self.state.action = value
        else:
            self.state.reservations.append(value)

    async def append(self, *_args):
        self.state.events.append(_args)

    async def commit(self):
        self.state.commits += 1


@pytest.mark.asyncio
async def test_proposal_does_not_write_reservation_and_confirmation_replay_is_idempotent():
    state = FakeState()

    def factory():
        return FakeUow(state)

    starts_at = datetime.now(UTC) + timedelta(days=2)
    action = await ProposeReservation(factory).execute(
        CUSTOMER, SESSION, 2, starts_at, "idem-key-0001"
    )
    assert state.reservations == []
    assert action.status is PendingActionStatus.PROPOSED

    confirm = ConfirmPendingAction(factory)
    first = await confirm.execute(action.id, CUSTOMER, SESSION, uuid4())
    second = await confirm.execute(action.id, CUSTOMER, SESSION, uuid4())
    assert first == second
    assert len(state.reservations) == 1
    execution_events = [event for event in state.events if event[2] == "pending_action_executed"]
    assert len(execution_events) == 1


@pytest.mark.asyncio
async def test_expired_proposal_does_not_write_reservation():
    now = datetime.now(UTC)
    action = PendingAction(
        uuid4(),
        SESSION,
        CUSTOMER,
        PendingActionType.CREATE_RESERVATION,
        {"party_size": 2, "starts_at": (now + timedelta(days=1)).isoformat()},
        PendingActionStatus.PROPOSED,
        now - timedelta(seconds=1),
        "expired-key",
        now - timedelta(minutes=11),
    )
    state = FakeState(action)
    with pytest.raises(InvalidBusinessData):
        await ConfirmPendingAction(lambda: FakeUow(state)).execute(
            action.id, CUSTOMER, SESSION, uuid4()
        )
    assert state.reservations == []
    assert state.action.status is PendingActionStatus.EXPIRED


@pytest.mark.asyncio
async def test_rejection_and_stale_capacity_leave_business_record_unchanged():
    now = datetime.now(UTC)
    action = PendingAction(
        uuid4(),
        SESSION,
        CUSTOMER,
        PendingActionType.CREATE_RESERVATION,
        {"party_size": 8, "starts_at": (now + timedelta(days=1)).isoformat()},
        PendingActionStatus.PROPOSED,
        now + timedelta(minutes=10),
        "safety-key-0001",
        now,
    )
    state = FakeState(action)
    await RejectPendingAction(lambda: FakeUow(state)).execute(action.id, CUSTOMER, SESSION)
    assert state.action.status is PendingActionStatus.REJECTED
    assert state.reservations == []

    stale = PendingAction(
        uuid4(),
        SESSION,
        CUSTOMER,
        PendingActionType.CREATE_RESERVATION,
        {"party_size": 8, "starts_at": (now + timedelta(days=1)).isoformat()},
        PendingActionStatus.PROPOSED,
        now + timedelta(minutes=10),
        "safety-key-0002",
        now,
    )
    state = FakeState(stale)
    state.occupied = [20, 20]
    with pytest.raises(InvalidBusinessData):
        await ConfirmPendingAction(lambda: FakeUow(state)).execute(
            stale.id, CUSTOMER, SESSION, uuid4()
        )
    assert state.reservations == []
    assert state.commits == 0
