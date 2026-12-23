"""Application transaction boundary and repository bundle."""

from types import TracebackType
from typing import Protocol, Self

from app.application.ports.repositories import (
    AuditEventRepository,
    ChatMessageRepository,
    HandoffTicketRepository,
    MenuRepository,
    OrderRepository,
    PendingActionRepository,
    ReservationRepository,
    SessionRepository,
    StaffRepository,
)


class UnitOfWork(Protocol):
    menu_items: MenuRepository
    orders: OrderRepository
    reservations: ReservationRepository
    pending_actions: PendingActionRepository
    handoff_tickets: HandoffTicketRepository
    audit_events: AuditEventRepository
    sessions: SessionRepository
    chat_messages: ChatMessageRepository
    staff: StaffRepository

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None: ...

    async def commit(self) -> None: ...


class UnitOfWorkFactory(Protocol):
    def __call__(self) -> UnitOfWork: ...
