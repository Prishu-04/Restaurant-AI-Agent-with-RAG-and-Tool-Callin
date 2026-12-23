"""PostgreSQL/pgvector integration contracts against a migrated, seeded DB."""

import os
from datetime import UTC, datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.adapters.outbound.persistence.database import (
    create_database_engine,
    create_session_factory,
)
from app.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.bootstrap import build_container
from app.core.config import Settings
from app.domain.entities.handoff_ticket import HandoffTicket
from app.domain.entities.pending_action import PendingAction
from app.domain.enums import HandoffStatus, PendingActionStatus, PendingActionType
from app.domain.exceptions import ResourceNotFound

pytestmark = pytest.mark.integration
DEMO_CUSTOMER_A = "20000000-0000-4000-8000-000000000001"


def _database_url() -> str:
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL must point to a migrated PostgreSQL + pgvector database")
    return url


def _container():
    settings = Settings(
        _env_file=None,
        database_url=_database_url(),
        demo_api_token="synthetic-test-token-for-phase-two-1234",
    )
    return build_container(settings)


async def test_seeded_menu_returns_exact_structured_facts() -> None:
    container = _container()
    try:
        items = await container.search_menu.execute(query="Paneer Garden Bowl")
        assert len(items) == 1
        assert items[0].price_minor == 12900
        assert items[0].currency == "INR"
        assert items[0].allergens == ("milk",)
    finally:
        await container.close()


async def test_phase7_exact_menu_and_order_facts_are_structured_and_owner_scoped() -> None:
    container = _container()
    try:
        item = await container.get_menu_item_details.execute("BOWL-001")
        order = await container.get_order_status.execute("ORD-1001", UUID(DEMO_CUSTOMER_A))
        assert (item.price_minor, item.currency, item.allergens) == (12900, "INR", ("milk",))
        assert order.status.value == "preparing"
        # User supplied customer IDs are never part of tool input; auth context owns it.
        from app.application.tools.context import AuthenticatedContext

        forged = AuthenticatedContext(
            UUID("20000000-0000-4000-8000-000000000002"),
            UUID("50000000-0000-4000-8000-000000000001"),
        )
        with pytest.raises(ResourceNotFound):
            await container.tool_registry.dispatch(
                "get_order_status", {"order_code": "ORD-1001"}, forged
            )
    finally:
        await container.close()


async def test_order_and_reservation_reads_are_owner_scoped() -> None:
    container = _container()
    try:
        order = await container.get_order_status.execute("ord-1001", UUID(DEMO_CUSTOMER_A))
        assert order.status.value == "preparing"

        with pytest.raises(ResourceNotFound):
            await container.get_order_status.execute("ORD-2001", UUID(DEMO_CUSTOMER_A))
        with pytest.raises(ResourceNotFound):
            await container.get_reservation.execute("RSV-2001", UUID(DEMO_CUSTOMER_A))
    finally:
        await container.close()


async def test_seed_is_idempotent_and_vector_column_has_fixed_dimension() -> None:
    container = _container()
    try:
        first = await container.seed_demo_data.execute()
        second = await container.seed_demo_data.execute()
        assert first == second
        assert first.menu_items == 14
        assert first.orders == 6
        assert first.reservations == 6
    finally:
        await container.close()

    url = _database_url()
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            menu_count = await connection.scalar(text("SELECT count(*) FROM menu_items"))
            order_count = await connection.scalar(text("SELECT count(*) FROM orders"))
            reservation_count = await connection.scalar(text("SELECT count(*) FROM reservations"))
            vector_type = await connection.scalar(
                text(
                    "SELECT format_type(a.atttypid, a.atttypmod) "
                    "FROM pg_attribute a "
                    "WHERE a.attrelid = 'knowledge_chunks'::regclass AND a.attname = 'embedding'"
                )
            )
        assert menu_count == 14
        assert order_count == 6
        assert reservation_count == 6
        assert vector_type == "vector(384)"
    finally:
        await engine.dispose()


async def test_availability_repository_query_returns_confirmed_records() -> None:
    container = _container()
    try:
        starts_at = datetime(2026, 12, 24, 19, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        ends_at = starts_at + timedelta(minutes=1)
        results = await container.find_reservations_for_availability.execute(starts_at, ends_at)
        assert sorted(results) == [2, 4]
    finally:
        await container.close()


async def test_pending_handoff_and_audit_repositories_are_transactional_and_scoped() -> None:
    engine = create_database_engine(_database_url())
    factory = create_session_factory(engine)
    customer_id = UUID(DEMO_CUSTOMER_A)
    session_id = UUID("50000000-0000-4000-8000-000000000001")
    now = datetime.now(UTC)
    action_id = uuid4()
    ticket_id = uuid4()
    request_id = uuid4()
    idempotency_key = str(uuid4())

    try:
        async with SqlAlchemyUnitOfWork(factory) as uow:
            await uow.pending_actions.add(
                PendingAction(
                    id=action_id,
                    session_id=session_id,
                    customer_id=customer_id,
                    action_type=PendingActionType.CREATE_RESERVATION,
                    payload={"party_size": 2},
                    status=PendingActionStatus.PROPOSED,
                    expires_at=now + timedelta(minutes=10),
                    idempotency_key=idempotency_key,
                    created_at=now,
                )
            )
            await uow.handoff_tickets.add(
                HandoffTicket(
                    id=ticket_id,
                    session_id=session_id,
                    reason="customer_request",
                    summary="Synthetic integration test handoff",
                    status=HandoffStatus.OPEN,
                    created_at=now,
                )
            )
            await uow.audit_events.append(
                request_id=request_id,
                session_id=session_id,
                event_type="integration_test",
                entity_type="pending_action",
                entity_id=action_id,
                outcome="proposed",
                metadata={"synthetic": True},
            )
            await uow.commit()

        async with SqlAlchemyUnitOfWork(factory) as uow:
            assert (
                await uow.pending_actions.get_owned(action_id, customer_id, session_id) is not None
            )
            assert (
                await uow.pending_actions.get_owned(
                    action_id,
                    UUID("20000000-0000-4000-8000-000000000002"),
                    session_id,
                )
                is None
            )
            assert await uow.pending_actions.get_owned(action_id, customer_id, uuid4()) is None
            assert (
                await uow.pending_actions.get_by_idempotency_key(idempotency_key, customer_id)
            ) is not None
            assert await uow.handoff_tickets.get_owned(ticket_id, session_id) is not None
            assert await uow.handoff_tickets.get_owned(ticket_id, uuid4()) is None
            events = await uow.audit_events.list_for_session(session_id)
            assert any(event.request_id == request_id for event in events)
    finally:
        await engine.dispose()
