"""Minimal persisted chat message values exposed by application use cases."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ChatMessage:
    id: UUID
    session_id: UUID
    role: str
    content: str
    created_at: datetime
    metadata: dict[str, Any]
