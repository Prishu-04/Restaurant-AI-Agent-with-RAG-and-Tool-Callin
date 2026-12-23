"""Bounded capacity query for one reservation slot."""

from datetime import datetime, timedelta

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.services.reservation_policy import ReservationPolicy


class CheckReservationAvailability:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(self, starts_at: datetime, party_size: int) -> bool:
        ReservationPolicy.validate_request(party_size, starts_at)
        ends_at = starts_at + timedelta(minutes=ReservationPolicy.DURATION_MINUTES)
        async with self._factory() as uow:
            occupied = await uow.reservations.find_for_availability(starts_at, ends_at)
        return ReservationPolicy.has_capacity(party_size, occupied)
