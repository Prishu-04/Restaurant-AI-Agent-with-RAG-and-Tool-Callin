"""Create a minimal session-owned human handoff ticket."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.handoff_ticket import HandoffTicket
from app.domain.enums import HandoffStatus
from app.domain.exceptions import ResourceNotFound
from app.domain.services.handoff_policy import HandoffPolicy


class RequestHumanHandoff:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(self, session_id: UUID, reason: str, summary: str) -> HandoffTicket:
        HandoffPolicy.validate(reason, summary)
        ticket = HandoffTicket(
            uuid4(), session_id, reason, summary.strip(), HandoffStatus.OPEN, datetime.now(UTC)
        )
        async with self._factory() as uow:
            if await uow.sessions.get_customer_id(session_id) is None:
                raise ResourceNotFound("Demo session was not found.")
            await uow.handoff_tickets.add(ticket)
            await uow.audit_events.append(
                uuid4(),
                session_id,
                "human_handoff_requested",
                "handoff_ticket",
                ticket.id,
                "open",
                {"reason": reason},
            )
            await uow.commit()
        return ticket
