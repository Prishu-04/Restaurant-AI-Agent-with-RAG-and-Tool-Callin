"""Task-oriented repository contracts; no SQLAlchemy types cross this boundary."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.application.actions import StaffHandoffView, StaffReservationView
from app.application.chat import ChatMessage
from app.domain.entities.audit_event import AuditEvent
from app.domain.entities.handoff_ticket import HandoffTicket
from app.domain.entities.menu_item import MenuItem
from app.domain.entities.order import Order
from app.domain.entities.pending_action import PendingAction
from app.domain.entities.reservation import Reservation
from app.domain.entities.staff import StaffSession, StaffUser


class MenuRepository(Protocol):
    async def search(
        self,
        query: str | None = None,
        category: str | None = None,
        dietary_tag: str | None = None,
    ) -> list[MenuItem]: ...

    async def get_by_sku(self, sku: str) -> MenuItem | None: ...


class SessionRepository(Protocol):
    async def get_customer_id(self, session_id: UUID) -> UUID | None: ...

    async def get_customer_alias(self, customer_id: UUID) -> str | None: ...


class ChatMessageRepository(Protocol):
    async def add(self, message: ChatMessage) -> None: ...

    async def list_for_session(self, session_id: UUID, limit: int = 100) -> list[ChatMessage]: ...


class OrderRepository(Protocol):
    async def get_owned_by_code(self, order_code: str, customer_id: UUID) -> Order | None: ...


class ReservationRepository(Protocol):
    async def get_owned_by_code(
        self, reservation_code: str, customer_id: UUID
    ) -> Reservation | None: ...

    async def find_for_availability(self, starts_at: datetime, ends_at: datetime) -> list[int]: ...

    async def get_owned_by_id(
        self, reservation_id: UUID, customer_id: UUID
    ) -> Reservation | None: ...

    async def lock_slot(self, starts_at: datetime) -> None: ...

    async def add(self, reservation: Reservation) -> None: ...

    async def cancel(self, reservation_id: UUID) -> None: ...


class PendingActionRepository(Protocol):
    async def get_owned(
        self, action_id: UUID, customer_id: UUID, session_id: UUID
    ) -> PendingAction | None: ...

    async def get_by_idempotency_key(
        self, idempotency_key: str, customer_id: UUID
    ) -> PendingAction | None: ...

    async def add(self, action: PendingAction) -> None: ...

    async def save(self, action: PendingAction) -> None: ...


class HandoffTicketRepository(Protocol):
    async def get_owned(self, ticket_id: UUID, session_id: UUID) -> HandoffTicket | None: ...

    async def add(self, ticket: HandoffTicket) -> None: ...


class AuditEventRepository(Protocol):
    async def append(
        self,
        request_id: UUID,
        session_id: UUID | None,
        event_type: str,
        entity_type: str,
        entity_id: UUID | None,
        outcome: str,
        metadata: dict[str, object],
        actor_staff_id: UUID | None = None,
    ) -> None: ...

    async def list_for_session(self, session_id: UUID, limit: int = 100) -> list[AuditEvent]: ...


class StaffRepository(Protocol):
    async def get_user_by_username(self, username: str) -> StaffUser | None: ...
    async def get_user(self, staff_id: UUID) -> StaffUser | None: ...
    async def add_session(self, session: StaffSession) -> None: ...
    async def get_session(self, token_hash: str) -> StaffSession | None: ...
    async def revoke_session(self, token_hash: str, revoked_at: datetime) -> bool: ...
    async def list_handoffs(self, status: str | None, limit: int) -> list[StaffHandoffView]: ...
    async def get_handoff(
        self, ticket_id: UUID, for_update: bool = False
    ) -> StaffHandoffView | None: ...
    async def save_handoff(
        self, ticket_id: UUID, status: str, assigned_staff_id: UUID | None
    ) -> None: ...
    async def list_reservations(
        self, query: str | None, limit: int
    ) -> list[StaffReservationView]: ...

    async def get_reservation(self, reservation_id: UUID) -> StaffReservationView | None: ...
    async def overview(self) -> dict[str, int]: ...
    async def list_activity(self, limit: int) -> list[AuditEvent]: ...
