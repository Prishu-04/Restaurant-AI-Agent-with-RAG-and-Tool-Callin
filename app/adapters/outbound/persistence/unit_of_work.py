"""SQLAlchemy session lifecycle and explicit transaction boundary."""

from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.outbound.persistence.knowledge_repository import SqlAlchemyKnowledgeRepository
from app.adapters.outbound.persistence.repositories import (
    SqlAlchemyAuditEventRepository,
    SqlAlchemyChatMessageRepository,
    SqlAlchemyHandoffTicketRepository,
    SqlAlchemyMenuRepository,
    SqlAlchemyOrderRepository,
    SqlAlchemyPendingActionRepository,
    SqlAlchemyReservationRepository,
    SqlAlchemySessionRepository,
    SqlAlchemyStaffRepository,
)


class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None
        self._committed = False

    async def __aenter__(self) -> Self:
        self._session = self._session_factory()
        self._committed = False
        self.menu_items = SqlAlchemyMenuRepository(self._session)
        self.orders = SqlAlchemyOrderRepository(self._session)
        self.reservations = SqlAlchemyReservationRepository(self._session)
        self.pending_actions = SqlAlchemyPendingActionRepository(self._session)
        self.handoff_tickets = SqlAlchemyHandoffTicketRepository(self._session)
        self.audit_events = SqlAlchemyAuditEventRepository(self._session)
        self.sessions = SqlAlchemySessionRepository(self._session)
        self.chat_messages = SqlAlchemyChatMessageRepository(self._session)
        self.staff = SqlAlchemyStaffRepository(self._session)
        self.knowledge = SqlAlchemyKnowledgeRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        if self._session is None:
            return None
        try:
            if exc_type is not None or not self._committed:
                await self._session.rollback()
        finally:
            await self._session.close()
            self._session = None
        return None

    async def commit(self) -> None:
        if self._session is None:
            raise RuntimeError("Unit of Work must be entered before commit")
        await self._session.commit()
        self._committed = True
