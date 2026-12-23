"""Resolve authenticated session ownership through the application boundary."""

from uuid import UUID

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.application.tools.context import AuthenticatedContext
from app.domain.exceptions import ResourceNotFound


class AuthenticateDemoSession:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(self, session_id: UUID) -> AuthenticatedContext:
        async with self._factory() as uow:
            customer_id = await uow.sessions.get_customer_id(session_id)
        if customer_id is None:
            raise ResourceNotFound("Demo session was not found.")
        return AuthenticatedContext(customer_id, session_id)
