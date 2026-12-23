"""Return a handoff status only to its originating session."""

from uuid import UUID

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.handoff_ticket import HandoffTicket
from app.domain.exceptions import ResourceNotFound


class GetHandoffStatus:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(self, ticket_id: UUID, session_id: UUID) -> HandoffTicket:
        async with self._factory() as uow:
            ticket = await uow.handoff_tickets.get_owned(ticket_id, session_id)
        if ticket is None:
            raise ResourceNotFound("Handoff ticket was not found.")
        return ticket
