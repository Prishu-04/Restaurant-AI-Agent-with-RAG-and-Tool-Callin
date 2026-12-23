"""API-only approval workflow; business mutation and audit share one UoW."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.reservation import Reservation
from app.domain.enums import PendingActionStatus, PendingActionType, ReservationStatus
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound
from app.domain.services.pending_action_policy import PendingActionPolicy
from app.domain.services.reservation_policy import ReservationPolicy


class ConfirmPendingAction:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(
        self, action_id: UUID, customer_id: UUID, session_id: UUID, request_id: UUID
    ) -> dict[str, object]:
        async with self._factory() as uow:
            action = await uow.pending_actions.get_owned(action_id, customer_id, session_id)
            if action is None:
                raise ResourceNotFound("Pending action was not found.")
            now = datetime.now(UTC)
            if action.status is PendingActionStatus.EXECUTED and action.result is not None:
                return action.result
            if now >= action.expires_at:
                await uow.pending_actions.save(replace(action, status=PendingActionStatus.EXPIRED))
                await uow.audit_events.append(
                    request_id,
                    session_id,
                    "pending_action_expired",
                    "pending_action",
                    action.id,
                    "expired",
                    {},
                )
                await uow.commit()
                raise InvalidBusinessData("Pending action has expired.")
            if action.status is not PendingActionStatus.PROPOSED:
                raise InvalidBusinessData("Pending action is not confirmable.")

            PendingActionPolicy.validate_type(action.action_type)
            result: dict[str, object]
            if action.action_type is PendingActionType.CREATE_RESERVATION:
                starts_at = datetime.fromisoformat(str(action.payload["starts_at"]))
                party_size = int(action.payload["party_size"])
                ReservationPolicy.validate_request(party_size, starts_at)
                await uow.reservations.lock_slot(starts_at)
                ends_at = starts_at + timedelta(minutes=ReservationPolicy.DURATION_MINUTES)
                occupied = await uow.reservations.find_for_availability(starts_at, ends_at)
                if not ReservationPolicy.has_capacity(party_size, occupied):
                    raise InvalidBusinessData(
                        "The requested reservation slot is no longer available."
                    )
                customer_alias = await uow.sessions.get_customer_alias(customer_id)
                if customer_alias is None:
                    raise ResourceNotFound("Demo customer was not found.")
                reservation = Reservation(
                    uuid4(),
                    f"RSV-{uuid4().hex[:10].upper()}",
                    customer_id,
                    customer_alias,
                    party_size,
                    starts_at,
                    ReservationStatus.CONFIRMED,
                    now,
                )
                await uow.reservations.add(reservation)
                result = {
                    "reservation_id": str(reservation.id),
                    "reservation_code": reservation.reservation_code,
                }
            elif action.action_type is PendingActionType.CANCEL_RESERVATION:
                reservation_id = UUID(str(action.payload["reservation_id"]))
                reservation = await uow.reservations.get_owned_by_id(reservation_id, customer_id)
                if reservation is None:
                    raise ResourceNotFound("Reservation was not found.")
                if not ReservationPolicy.can_cancel(reservation.status):
                    raise InvalidBusinessData("This reservation cannot be cancelled.")
                await uow.reservations.cancel(reservation.id)
                result = {"reservation_id": str(reservation.id), "status": "cancelled"}
            else:
                raise InvalidBusinessData("Action type is not allowed.")

            await uow.pending_actions.save(
                replace(action, status=PendingActionStatus.EXECUTED, executed_at=now, result=result)
            )
            await uow.audit_events.append(
                request_id,
                session_id,
                "pending_action_executed",
                "pending_action",
                action.id,
                "executed",
                result,
            )
            await uow.commit()
            return result
