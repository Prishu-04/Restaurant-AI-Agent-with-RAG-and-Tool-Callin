"""Ports for staff credentials, sessions and controlled workspace reads/writes."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.application.actions import StaffHandoffView, StaffReservationView
from app.domain.entities.audit_event import AuditEvent
from app.domain.entities.staff import StaffSession, StaffUser


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, encoded: str) -> bool: ...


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
