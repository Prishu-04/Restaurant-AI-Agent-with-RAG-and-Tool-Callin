"""Persist a reservation proposal without touching the reservation table."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.pending_action import PendingAction
from app.domain.enums import PendingActionStatus, PendingActionType
from app.domain.services.pending_action_policy import PendingActionPolicy
from app.domain.services.reservation_policy import ReservationPolicy


class ProposeReservation:
    def __init__(self, factory: UnitOfWorkFactory, ttl_minutes: int = 10) -> None:
        self._factory, self._ttl = factory, ttl_minutes

    async def execute(
        self,
        customer_id: UUID,
        session_id: UUID,
        party_size: int,
        starts_at: datetime,
        idempotency_key: str,
    ) -> PendingAction:
        ReservationPolicy.validate_request(party_size, starts_at)
        action_type = PendingActionType.CREATE_RESERVATION
        PendingActionPolicy.validate_type(action_type)
        async with self._factory() as uow:
            if await uow.sessions.get_customer_id(session_id) != customer_id:
                from app.domain.exceptions import ResourceNotFound

                raise ResourceNotFound("Demo session was not found.")
            existing = await uow.pending_actions.get_by_idempotency_key(
                idempotency_key, customer_id
            )
            if existing is not None:
                if existing.session_id != session_id or existing.action_type is not action_type:
                    from app.domain.exceptions import ResourceNotFound

                    raise ResourceNotFound("Pending action was not found.")
                return existing
            now = datetime.now(UTC)
            action = PendingAction(
                uuid4(),
                session_id,
                customer_id,
                action_type,
                {"party_size": party_size, "starts_at": starts_at.isoformat()},
                PendingActionStatus.PROPOSED,
                now + timedelta(minutes=self._ttl),
                idempotency_key,
                now,
            )
            await uow.pending_actions.add(action)
            await uow.audit_events.append(
                uuid4(),
                session_id,
                "reservation_proposed",
                "pending_action",
                action.id,
                "proposed",
                {},
            )
            await uow.commit()
            return action
