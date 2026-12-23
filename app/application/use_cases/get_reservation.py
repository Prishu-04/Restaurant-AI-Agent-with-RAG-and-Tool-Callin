"""Owner-scoped reservation lookup."""

from uuid import UUID

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.reservation import Reservation
from app.domain.exceptions import ResourceNotFound
from app.domain.services.reservation_policy import ReservationPolicy


class GetReservation:
    def __init__(self, unit_of_work_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = unit_of_work_factory

    async def execute(self, reservation_code: str, authenticated_customer_id: UUID) -> Reservation:
        async with self._uow_factory() as uow:
            reservation = await uow.reservations.get_owned_by_code(
                ReservationPolicy.normalize_code(reservation_code), authenticated_customer_id
            )
        if reservation is None:
            raise ResourceNotFound("Reservation was not found.")
        return reservation
