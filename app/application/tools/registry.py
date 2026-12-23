"""Explicit allow-list of typed tools; dispatch reaches use cases only."""

import json
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ValidationError

from app.application.tools.context import AuthenticatedContext
from app.application.tools.schemas import (
    AvailabilityArgs,
    AvailabilityResult,
    HandoffArgs,
    HandoffResult,
    MenuItemResult,
    MenuSearchResult,
    MenuSkuArgs,
    OrderStatusArgs,
    OrderStatusResult,
    ProposalResult,
    ProposeCancellationArgs,
    ProposeReservationArgs,
    ReservationCodeArgs,
    ReservationResult,
    SearchMenuArgs,
    ToolDefinition,
    ToolResult,
)
from app.domain.exceptions import InvalidBusinessData


class ToolRegistry:
    def __init__(self, container: Any) -> None:
        self._handlers: dict[
            str, tuple[type[BaseModel], type[BaseModel], Callable[..., Awaitable[Any]]]
        ] = {
            "search_menu": (SearchMenuArgs, MenuSearchResult, self._search_menu),
            "get_menu_item_details": (MenuSkuArgs, MenuItemResult, self._get_menu),
            "get_order_status": (OrderStatusArgs, OrderStatusResult, self._get_order),
            "get_reservation": (ReservationCodeArgs, ReservationResult, self._get_reservation),
            "check_reservation_availability": (
                AvailabilityArgs,
                AvailabilityResult,
                self._availability,
            ),
            "propose_reservation": (ProposeReservationArgs, ProposalResult, self._propose),
            "propose_reservation_cancellation": (
                ProposeCancellationArgs,
                ProposalResult,
                self._cancel,
            ),
            "request_human_handoff": (HandoffArgs, HandoffResult, self._handoff),
        }
        self._container = container

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._handlers)

    def definitions(self) -> tuple[ToolDefinition, ...]:
        return tuple(
            ToolDefinition(
                name=name,
                description=name.replace("_", " "),
                arguments_schema=schema.model_json_schema(),
                result_schema=result.model_json_schema(),
            )
            for name, (schema, result, _) in self._handlers.items()
        )

    async def dispatch(
        self, name: str, arguments: dict[str, object], context: AuthenticatedContext
    ) -> ToolResult:
        if name not in self._handlers:
            raise InvalidBusinessData("Tool is not allow-listed.")
        schema, result_schema, handler = self._handlers[name]
        try:
            parsed = schema.model_validate_json(json.dumps(arguments))
        except (ValidationError, TypeError, ValueError) as error:
            raise InvalidBusinessData("Tool arguments failed validation.") from error
        value = await handler(parsed, context)
        if name == "search_menu":
            result = result_schema.model_validate({"items": [_menu_data(item) for item in value]})
            return ToolResult(status="ok", data=result.model_dump(mode="json"))
        result = result_schema.model_validate(_result_data(name, value)).model_dump(mode="json")
        return ToolResult(status="ok", data=result)

    async def _search_menu(self, a: SearchMenuArgs, _: AuthenticatedContext) -> object:
        items = await self._container.search_menu.execute(a.query, a.category, a.dietary_tag)
        return items[: a.limit]

    async def _get_menu(self, a: MenuSkuArgs, _: AuthenticatedContext) -> object:
        return await self._container.get_menu_item_details.execute(a.sku)

    async def _get_order(self, a: OrderStatusArgs, c: AuthenticatedContext) -> object:
        return await self._container.get_order_status.execute(a.order_code, c.customer_id)

    async def _get_reservation(self, a: ReservationCodeArgs, c: AuthenticatedContext) -> object:
        return await self._container.get_reservation.execute(a.reservation_code, c.customer_id)

    async def _availability(self, a: AvailabilityArgs, _: AuthenticatedContext) -> object:
        return {
            "available": await self._container.check_reservation_availability.execute(
                a.starts_at, a.party_size
            )
        }

    async def _propose(self, a: ProposeReservationArgs, c: AuthenticatedContext) -> object:
        return await self._container.propose_reservation.execute(
            c.customer_id, c.session_id, a.party_size, a.starts_at, a.idempotency_key
        )

    async def _cancel(self, a: ProposeCancellationArgs, c: AuthenticatedContext) -> object:
        return await self._container.propose_reservation_cancellation.execute(
            c.customer_id, c.session_id, a.reservation_code, a.idempotency_key
        )

    async def _handoff(self, a: HandoffArgs, c: AuthenticatedContext) -> object:
        return await self._container.request_human_handoff.execute(
            c.session_id, a.reason, a.summary
        )


def _menu_data(item: Any) -> dict[str, object]:
    return {
        "sku": item.sku,
        "name": item.name,
        "description": item.description,
        "price_minor": item.price_minor,
        "currency": item.currency,
        "category": item.category,
        "is_available": item.is_available,
        "allergens": list(item.allergens),
        "dietary_tags": list(item.dietary_tags),
    }


def _result_data(name: str, value: Any) -> dict[str, object]:
    if name == "get_menu_item_details":
        return _menu_data(value)
    if name == "get_order_status":
        return {
            "order_code": value.order_code,
            "status": value.status.value,
            "estimated_ready_at": value.estimated_ready_at,
            "fulfillment_type": value.fulfillment_type.value,
        }
    if name == "get_reservation":
        return {
            "reservation_code": value.reservation_code,
            "party_size": value.party_size,
            "starts_at": value.starts_at,
            "status": value.status.value,
        }
    if name == "check_reservation_availability":
        return value
    if name == "request_human_handoff":
        return {"id": value.id, "status": value.status.value}
    return {
        "id": value.id,
        "action_type": value.action_type.value,
        "status": value.status.value,
        "expires_at": value.expires_at,
    }
