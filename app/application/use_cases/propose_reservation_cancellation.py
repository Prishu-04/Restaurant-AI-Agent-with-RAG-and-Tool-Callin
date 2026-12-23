"""Create an owner-scoped cancellation proposal only."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.pending_action import PendingAction
from app.domain.enums import PendingActionStatus, PendingActionType
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound
from app.domain.services.pending_action_policy import PendingActionPolicy
from app.domain.services.reservation_policy import ReservationPolicy


class ProposeReservationCancellation:
    def __init__(self, factory: UnitOfWorkFactory, ttl_minutes: int = 10) -> None:
        self._factory, self._ttl = factory, ttl_minutes

    async def execute(
        self, customer_id: UUID, session_id: UUID, code: str, idempotency_key: str
    ) -> PendingAction:
        action_type = PendingActionType.CANCEL_RESERVATION
        PendingActionPolicy.validate_type(action_type)
        async with self._factory() as uow:
            if await uow.sessions.get_customer_id(session_id) != customer_id:
                raise ResourceNotFound("Demo session was not found.")
            existing = await uow.pending_actions.get_by_idempotency_key(
                idempotency_key, customer_id
            )
            if existing is not None:
                if existing.session_id != session_id or existing.action_type is not action_type:
                    raise ResourceNotFound("Pending action was not found.")
                return existing
            reservation = await uow.reservations.get_owned_by_code(
                ReservationPolicy.normalize_code(code), customer_id
            )
            if reservation is None:
                raise ResourceNotFound("Reservation was not found.")
            if not ReservationPolicy.can_cancel(reservation.status):
                raise InvalidBusinessData("This reservation cannot be cancelled.")
            now = datetime.now(UTC)
            action = PendingAction(
                uuid4(),
                session_id,
                customer_id,
                action_type,
                {
                    "reservation_id": str(reservation.id),
                    "reservation_code": reservation.reservation_code,
                },
                PendingActionStatus.PROPOSED,
                now + timedelta(minutes=self._ttl),
                idempotency_key,
                now,
            )
            await uow.pending_actions.add(action)
            await uow.audit_events.append(
                uuid4(),
                session_id,
                "reservation_cancellation_proposed",
                "pending_action",
                action.id,
                "proposed",
                {},
            )
            await uow.commit()
            return action
