"""Owner-scoped synthetic order record."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import FulfillmentType, OrderStatus


@dataclass(frozen=True, slots=True)
class Order:
    id: UUID
    order_code: str
    customer_id: UUID
    status: OrderStatus
    created_at: datetime
    estimated_ready_at: datetime | None
    fulfillment_type: FulfillmentType
