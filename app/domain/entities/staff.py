"""Staff principal and server-managed session values."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class StaffRole(StrEnum):
    VIEWER = "staff_viewer"
    OPERATOR = "staff_operator"


@dataclass(frozen=True, slots=True)
class StaffUser:
    id: UUID
    username: str
    display_name: str
    password_hash: str
    role: StaffRole
    is_active: bool


@dataclass(frozen=True, slots=True)
class StaffSession:
    token_hash: str
    csrf_hash: str
    staff_id: UUID
    expires_at: datetime
    revoked_at: datetime | None


@dataclass(frozen=True, slots=True)
class StaffPrincipal:
    id: UUID
    username: str
    display_name: str
    role: StaffRole
    session_expires_at: datetime
