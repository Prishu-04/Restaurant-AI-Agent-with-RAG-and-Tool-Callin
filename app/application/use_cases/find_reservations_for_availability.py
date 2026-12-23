"""Read-only query supporting a later reservation availability workflow."""

from datetime import datetime

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.exceptions import InvalidBusinessData


class FindReservationsForAvailability:
    def __init__(self, unit_of_work_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = unit_of_work_factory

    async def execute(self, starts_at: datetime, ends_at: datetime) -> list[int]:
        if starts_at.tzinfo is None or ends_at.tzinfo is None:
            raise InvalidBusinessData("Reservation times must include a timezone.")
        if ends_at <= starts_at:
            raise InvalidBusinessData("Availability window end must follow its start.")
        async with self._uow_factory() as uow:
            return await uow.reservations.find_for_availability(starts_at, ends_at)
