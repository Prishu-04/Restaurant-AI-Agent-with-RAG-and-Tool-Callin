"""Idempotent synthetic fixture loader, isolated in the persistence adapter."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.outbound.persistence.orm_models import (
    ChatSessionORM,
    DemoCustomerORM,
    MenuItemORM,
    OrderItemORM,
    OrderORM,
    ReservationORM,
)
from app.application.ports.seed_data import SeedSummary


def _uuid(value: str) -> UUID:
    return UUID(value)


def _datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value is not None else None


class SqlAlchemyDemoDataSeeder:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        fixture_path: Path = Path("data/synthetic/demo.json"),
    ) -> None:
        self._session_factory = session_factory
        self._fixture_path = fixture_path

    async def seed(self) -> SeedSummary:
        data: dict[str, Any] = json.loads(self._fixture_path.read_text(encoding="utf-8"))
        async with self._session_factory() as session, session.begin():
            for row in data["customers"]:
                await session.merge(DemoCustomerORM(id=_uuid(row["id"]), alias=row["alias"]))

            for row in data["menu_items"]:
                await session.merge(
                    MenuItemORM(
                        id=_uuid(row["id"]),
                        sku=row["sku"],
                        name=row["name"],
                        description=row["description"],
                        price_minor=row["price_minor"],
                        currency=row["currency"],
                        category=row["category"],
                        is_available=row["is_available"],
                        allergens=row["allergens"],
                        dietary_tags=row["dietary_tags"],
                    )
                )

            for row in data["orders"]:
                await session.merge(
                    OrderORM(
                        id=_uuid(row["id"]),
                        order_code=row["order_code"],
                        customer_id=_uuid(row["customer_id"]),
                        status=row["status"],
                        created_at=_datetime(row["created_at"]),
                        estimated_ready_at=_datetime(row["estimated_ready_at"]),
                        fulfilment_type=row["fulfilment_type"],
                    )
                )
                for item in row["items"]:
                    await session.merge(
                        OrderItemORM(
                            id=_uuid(item["id"]),
                            order_id=_uuid(row["id"]),
                            menu_item_id=_uuid(item["menu_item_id"]),
                            quantity=item["quantity"],
                            unit_price_minor=item["unit_price_minor"],
                        )
                    )

            for row in data["reservations"]:
                await session.merge(
                    ReservationORM(
                        id=_uuid(row["id"]),
                        reservation_code=row["reservation_code"],
                        customer_id=_uuid(row["customer_id"]),
                        customer_alias=row["customer_alias"],
                        party_size=row["party_size"],
                        starts_at=_datetime(row["starts_at"]),
                        status=row["status"],
                        created_at=_datetime(row["created_at"]),
                    )
                )

            session_row = data["demo_session"]
            await session.merge(
                ChatSessionORM(
                    id=_uuid(session_row["id"]),
                    demo_customer_id=_uuid(session_row["demo_customer_id"]),
                    created_at=_datetime(session_row["created_at"]),
                    last_seen_at=_datetime(session_row["last_seen_at"]),
                    language=session_row["language"],
                )
            )

        return SeedSummary(
            customers=len(data["customers"]),
            menu_items=len(data["menu_items"]),
            orders=len(data["orders"]),
            reservations=len(data["reservations"]),
            sessions=1,
        )
