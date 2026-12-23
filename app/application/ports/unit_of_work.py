"""Application transaction boundary and repository bundle."""

from types import TracebackType
from typing import Protocol, Self

from app.application.ports.repositories import (
    AuditEventRepository,
    HandoffTicketRepository,
    MenuRepository,
    OrderRepository,
    PendingActionRepository,
    ReservationRepository,
)


class UnitOfWork(Protocol):
    menu_items: MenuRepository
    orders: OrderRepository
    reservations: ReservationRepository
    pending_actions: PendingActionRepository
    handoff_tickets: HandoffTicketRepository
    audit_events: AuditEventRepository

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
