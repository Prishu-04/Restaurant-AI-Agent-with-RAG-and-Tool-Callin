"""Owner-scoped order lookup."""

from uuid import UUID

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.order import Order
from app.domain.exceptions import ResourceNotFound
from app.domain.services.order_policy import OrderPolicy


class GetOrderStatus:
    def __init__(self, unit_of_work_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = unit_of_work_factory

    async def execute(self, order_code: str, authenticated_customer_id: UUID) -> Order:
        async with self._uow_factory() as uow:
            order = await uow.orders.get_owned_by_code(
                OrderPolicy.normalize_code(order_code), authenticated_customer_id
            )
        if order is None:
            raise ResourceNotFound("Order was not found.")
        OrderPolicy.validate_status_record(order)
        return order
