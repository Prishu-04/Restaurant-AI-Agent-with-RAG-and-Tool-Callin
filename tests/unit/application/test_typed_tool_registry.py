from datetime import UTC, datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.application.tools.context import AuthenticatedContext
from app.application.tools.registry import ToolRegistry
from app.application.tools.schemas import (
    AvailabilityArgs,
    HandoffArgs,
    MenuSkuArgs,
    OrderStatusArgs,
    ProposeReservationArgs,
    ReservationCodeArgs,
    SearchMenuArgs,
)
from app.domain.entities.order import Order
from app.domain.enums import FulfillmentType, OrderStatus
from app.domain.exceptions import InvalidBusinessData


def test_tool_schemas_reject_extra_fields_and_invalid_values() -> None:
    with pytest.raises(ValidationError):
        SearchMenuArgs.model_validate({"query": "bowl", "customer_id": "caller-controlled"})
    with pytest.raises(ValidationError):
        AvailabilityArgs.model_validate({"starts_at": "2026-12-24T19:00:00", "party_size": 4})
    with pytest.raises(ValidationError):
        AvailabilityArgs.model_validate({"starts_at": datetime.now(UTC), "party_size": 21})
    with pytest.raises(ValidationError):
        MenuSkuArgs.model_validate({"sku": "bad sku"})
    with pytest.raises(ValidationError):
        OrderStatusArgs.model_validate({"order_code": "x", "customer_id": "..."})
    with pytest.raises(ValidationError):
        ReservationCodeArgs.model_validate({"reservation_code": "!!!"})
    with pytest.raises(ValidationError):
        ProposeReservationArgs.model_validate(
            {"party_size": 4, "starts_at": datetime.now(UTC), "idempotency_key": "short"}
        )
    HandoffArgs.model_validate({"reason": "other", "summary": "Please connect me"})


@pytest.mark.asyncio
async def test_registry_exposes_only_allow_list_and_injects_context() -> None:
    class UseCase:
        async def execute(self, *args):
            if args and args[0] == "ORD-1":
                return Order(
                    UUID(int=3),
                    "ORD-1",
                    args[1],
                    OrderStatus.PREPARING,
                    datetime.now(UTC),
                    None,
                    FulfillmentType.PICKUP,
                )
            return {"args": [str(arg) for arg in args]}

    class Container:
        search_menu = UseCase()
        get_menu_item_details = UseCase()
        get_order_status = UseCase()
        get_reservation = UseCase()
        check_reservation_availability = UseCase()
        propose_reservation = UseCase()
        propose_reservation_cancellation = UseCase()
        request_human_handoff = UseCase()

    registry = ToolRegistry(Container())
    assert set(registry.names) == {
        "search_menu",
        "get_menu_item_details",
        "get_order_status",
        "get_reservation",
        "check_reservation_availability",
        "propose_reservation",
        "propose_reservation_cancellation",
        "request_human_handoff",
    }
    assert all("confirm" not in item.name for item in registry.definitions())
    context = AuthenticatedContext(UUID(int=1), UUID(int=2))
    result = await registry.dispatch("get_order_status", {"order_code": "ORD-1"}, context)
    assert result.status == "ok"
    assert result.data["order_code"] == "ORD-1"
    with pytest.raises(InvalidBusinessData):
        await registry.dispatch("execute_sql", {}, context)
    with pytest.raises(InvalidBusinessData):
        await registry.dispatch(
            "get_order_status",
            {"order_code": "ORD-1", "customer_id": "forged-customer-id"},
            context,
        )
