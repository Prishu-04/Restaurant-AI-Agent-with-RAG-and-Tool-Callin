from datetime import UTC, datetime
from uuid import UUID

import pytest

from app.application.use_cases.get_order_status import GetOrderStatus
from app.application.use_cases.get_reservation import GetReservation
from app.domain.entities.order import Order
from app.domain.entities.reservation import Reservation
from app.domain.enums import FulfillmentType, OrderStatus, ReservationStatus
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound

CUSTOMER_ID = UUID("20000000-0000-4000-8000-000000000001")
OTHER_CUSTOMER_ID = UUID("20000000-0000-4000-8000-000000000002")


class FakeOrderRepository:
    def __init__(self) -> None:
        self.requested: tuple[str, UUID] | None = None

    async def get_owned_by_code(self, order_code: str, customer_id: UUID) -> Order | None:
        self.requested = (order_code, customer_id)
        if order_code != "ORD-1001" or customer_id != CUSTOMER_ID:
            return None
        return Order(
            id=UUID("30000000-0000-4000-8000-000000000001"),
            order_code=order_code,
            customer_id=customer_id,
            status=OrderStatus.PREPARING,
            created_at=datetime(2026, 12, 23, tzinfo=UTC),
            estimated_ready_at=None,
            fulfillment_type=FulfillmentType.PICKUP,
        )


class FakeReservationRepository:
    async def get_owned_by_code(
        self, reservation_code: str, customer_id: UUID
    ) -> Reservation | None:
        if reservation_code != "RSV-1001" or customer_id != CUSTOMER_ID:
            return None
        return Reservation(
            id=UUID("40000000-0000-4000-8000-000000000001"),
            reservation_code=reservation_code,
            customer_id=customer_id,
            customer_alias="Demo Guest A",
            party_size=4,
            starts_at=datetime(2026, 12, 24, 19, 0, tzinfo=UTC),
            status=ReservationStatus.CONFIRMED,
            created_at=datetime(2026, 12, 20, tzinfo=UTC),
        )


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.orders = FakeOrderRepository()
        self.reservations = FakeReservationRepository()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None


@pytest.mark.asyncio
async def test_order_lookup_passes_authenticated_owner_and_normalizes_code() -> None:
    uow = FakeUnitOfWork()
    order = await GetOrderStatus(lambda: uow).execute(" ord-1001 ", CUSTOMER_ID)
    assert order.status is OrderStatus.PREPARING
    assert uow.orders.requested == ("ORD-1001", CUSTOMER_ID)


@pytest.mark.asyncio
async def test_foreign_order_is_non_disclosing_not_found() -> None:
    uow = FakeUnitOfWork()
    with pytest.raises(ResourceNotFound):
        await GetOrderStatus(lambda: uow).execute("ORD-1001", OTHER_CUSTOMER_ID)


@pytest.mark.asyncio
async def test_foreign_reservation_is_non_disclosing_not_found() -> None:
    uow = FakeUnitOfWork()
    with pytest.raises(ResourceNotFound):
        await GetReservation(lambda: uow).execute("RSV-1001", OTHER_CUSTOMER_ID)


def test_reservation_domain_rejects_invalid_party_size_and_naive_time() -> None:
    with pytest.raises(InvalidBusinessData):
        Reservation(
            id=UUID("40000000-0000-4000-8000-000000000001"),
            reservation_code="RSV-1001",
            customer_id=CUSTOMER_ID,
            customer_alias="Demo Guest A",
            party_size=0,
            starts_at=datetime(2026, 12, 24, 19, 0),
            status=ReservationStatus.CONFIRMED,
            created_at=datetime(2026, 12, 20, tzinfo=UTC),
        )
