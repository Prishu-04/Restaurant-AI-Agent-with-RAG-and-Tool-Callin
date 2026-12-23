"""Return an owned pending action for a confirmation card."""

from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.application.actions import PendingActionView
from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.exceptions import ResourceNotFound


class GetPendingAction:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(
        self, action_id: UUID, customer_id: UUID, session_id: UUID, timezone_name: str
    ) -> PendingActionView:
        async with self._factory() as uow:
            action = await uow.pending_actions.get_owned(action_id, customer_id, session_id)
            reservation = None
            if action is not None and action.action_type.value == "cancel_reservation":
                reservation_id = UUID(str(action.payload["reservation_id"]))
                reservation = await uow.reservations.get_owned_by_id(reservation_id, customer_id)
        if action is None:
            raise ResourceNotFound("Pending action was not found.")
        if action.action_type.value in {"create_reservation", "cancel_reservation"}:
            if action.action_type.value == "create_reservation":
                starts_at = datetime.fromisoformat(str(action.payload["starts_at"]))
                party_size = int(action.payload["party_size"])
            else:
                if reservation is None:
                    raise ResourceNotFound("Reservation was not found.")
                starts_at = reservation.starts_at
                party_size = reservation.party_size
            local = starts_at.astimezone(ZoneInfo(timezone_name))
            return PendingActionView(
                action.id,
                action.action_type.value,
                action.status.value,
                action.expires_at,
                date=local.date().isoformat(),
                local_time=local.strftime("%H:%M"),
                timezone=timezone_name,
                party_size=party_size,
                reservation_code=(
                    str(action.payload["reservation_code"])
                    if action.action_type.value == "cancel_reservation"
                    else None
                ),
            )
        raise ResourceNotFound("Pending action was not found.")
