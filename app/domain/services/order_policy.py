"""Safe order status projection policy."""

from app.domain.entities.order import Order
from app.domain.exceptions import InvalidBusinessData


class OrderPolicy:
    @staticmethod
    def normalize_code(code: str) -> str:
        normalized = code.strip().upper()
        if not normalized or len(normalized) > 32 or not normalized.replace("-", "").isalnum():
            raise InvalidBusinessData("Order code is invalid.")
        return normalized

    @staticmethod
    def validate_status_record(order: Order) -> None:
        if order.estimated_ready_at is not None and (
            order.estimated_ready_at.tzinfo is None or order.estimated_ready_at.utcoffset() is None
        ):
            raise InvalidBusinessData("Order estimate must include a timezone.")
