"""Authenticated identity supplied by inbound adapters, never tool arguments."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AuthenticatedContext:
    customer_id: UUID
    session_id: UUID
