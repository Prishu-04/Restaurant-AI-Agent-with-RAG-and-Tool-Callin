"""Strict public HTTP DTOs. Internal application/domain payloads never cross directly."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class HttpModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChatRequest(HttpModel):
    message: str = Field(min_length=1, max_length=4000)


class CitationResponse(HttpModel):
    chunk_id: UUID
    source_name: str = Field(max_length=256)
    section: str | None
    page_number: int | None
    score: float = Field(ge=0, le=1)


class ReservationActionDetails(HttpModel):
    date: str
    local_time: str
    timezone: str
    party_size: int = Field(ge=1, le=20)


class ActionCard(HttpModel):
    id: UUID
    action: Literal["create_reservation", "cancel_reservation"]
    status: str
    expires_at: datetime
    reservation: ReservationActionDetails | None = None
    reservation_code: str | None = None


class HandoffState(HttpModel):
    ticket_reference: UUID
    status: Literal["open", "in_progress", "resolved"]


class ChatResponse(HttpModel):
    message: str
    language: Literal["en", "hi"]
    citations: list[CitationResponse] = Field(default_factory=list)
    request_id: UUID
    pending_action: ActionCard | None = None
    handoff_state: HandoffState | None = None


class HistoryMessage(HttpModel):
    id: UUID
    role: Literal["user", "assistant"]
    message: str
    created_at: datetime
    citations: list[CitationResponse] = Field(default_factory=list)
    pending_action_id: UUID | None = None


class HistoryResponse(HttpModel):
    messages: list[HistoryMessage]
    request_id: UUID


class PublicMenuItemResponse(HttpModel):
    sku: str
    name: str
    description: str
    price_minor: int = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    category: str
    is_available: bool
    allergens: list[str]
    dietary_tags: list[str]


class PublicMenuResponse(HttpModel):
    categories: list[str]
    items: list[PublicMenuItemResponse]
    total: int = Field(ge=0)
    request_id: UUID


class ActionResponse(HttpModel):
    action: ActionCard
    request_id: UUID


class ConfirmResponse(HttpModel):
    status: Literal["confirmed", "cancelled"]
    reservation_id: UUID
    reservation_code: str | None = None
    request_id: UUID


class HandoffRequest(HttpModel):
    reason: Literal["customer_request", "allergy_question", "service_issue", "other"] = (
        "customer_request"
    )
    summary: str = Field(min_length=3, max_length=500)


class HandoffResponse(HttpModel):
    ticket_reference: UUID
    status: Literal["open", "in_progress", "resolved"]
    request_id: UUID


class ErrorBody(HttpModel):
    code: str
    message: str


class ErrorResponse(HttpModel):
    error: ErrorBody
    request_id: UUID | None = None
