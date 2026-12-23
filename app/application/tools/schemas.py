"""Strict argument and result contracts for the bounded tool registry."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ToolModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SearchMenuArgs(ToolModel):
    query: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    dietary_tag: str | None = Field(default=None, min_length=1, max_length=40)
    limit: int = Field(default=10, ge=1, le=50)


class MenuSkuArgs(ToolModel):
    sku: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")


class OrderStatusArgs(ToolModel):
    order_code: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")


class ReservationCodeArgs(ToolModel):
    reservation_code: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")


class AvailabilityArgs(ToolModel):
    starts_at: datetime
    party_size: int = Field(ge=1, le=20)

    @field_validator("starts_at")
    @classmethod
    def aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("starts_at must include a timezone")
        return value


class ProposeReservationArgs(AvailabilityArgs):
    idempotency_key: str = Field(min_length=8, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$")


class ProposeCancellationArgs(ToolModel):
    reservation_code: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    idempotency_key: str = Field(min_length=8, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$")


class HandoffArgs(ToolModel):
    reason: Literal["customer_request", "allergy_question", "service_issue", "other"]
    summary: str = Field(min_length=3, max_length=500)


class ConfirmationArgs(ToolModel):
    action_id: UUID


class ToolResult(ToolModel):
    status: str
    data: dict[str, object] = Field(default_factory=dict)


class MenuItemResult(ToolModel):
    sku: str
    name: str
    description: str
    price_minor: int
    currency: str
    category: str
    is_available: bool
    allergens: list[str]
    dietary_tags: list[str]


class MenuSearchResult(ToolModel):
    items: list[MenuItemResult]


class OrderStatusResult(ToolModel):
    order_code: str
    status: Literal["received", "preparing", "ready", "completed", "cancelled"]
    estimated_ready_at: datetime | None
    fulfillment_type: Literal["pickup", "delivery"]


class ReservationResult(ToolModel):
    reservation_code: str
    party_size: int = Field(ge=1, le=20)
    starts_at: datetime
    status: Literal["confirmed", "cancelled", "completed", "no_show"]


class AvailabilityResult(ToolModel):
    available: bool


class ProposalResult(ToolModel):
    id: UUID
    action_type: Literal["create_reservation", "cancel_reservation"]
    status: Literal["proposed"]
    expires_at: datetime


class HandoffResult(ToolModel):
    id: UUID
    status: Literal["open", "in_progress", "resolved"]


class ToolDefinition(ToolModel):
    name: str
    description: str
    arguments_schema: dict[str, object]
    result_schema: dict[str, object]
