"""PostgreSQL locking and atomic write safety contracts for Phase 4."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select

from app.adapters.outbound.persistence.database import create_session_factory
from app.adapters.outbound.persistence.orm_models import (
    AuditEventORM,
    PendingActionORM,
    ReservationORM,
)
from app.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.bootstrap import build_container
from app.core.config import Settings
from app.domain.entities.reservation import Reservation
from app.domain.enums import ReservationStatus
from app.domain.exceptions import InvalidBusinessData

pytestmark = pytest.mark.integration
CUSTOMER = UUID("20000000-0000-4000-8000-000000000001")
SESSION = UUID("50000000-0000-4000-8000-000000000001")


def _container():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL must point to a migrated PostgreSQL + pgvector database")
    return build_container(
        Settings(
            _env_file=None,
            database_url=database_url,
            demo_api_token="synthetic-test-token-for-phase-four-1234",
        )
    )


async def test_capacity_race_commits_at_most_one_proposal_and_one_execution_audit():
    container = _container()
    baseline_id, first_id, second_id = uuid4(), None, None
    slot = datetime.now(UTC) + timedelta(days=1200)
    slot = slot.replace(hour=19, minute=0, second=0, microsecond=0)
    try:
        baseline = Reservation(
            baseline_id,
            f"RSV-{uuid4().hex[:10]}",
            CUSTOMER,
            "Demo Guest A",
            20,
            slot,
            ReservationStatus.CONFIRMED,
            datetime.now(UTC),
        )
        async with SqlAlchemyUnitOfWork(create_session_factory(container.engine)) as uow:
            await uow.reservations.add(baseline)
            await uow.commit()

        first = await container.propose_reservation.execute(
            CUSTOMER, SESSION, 11, slot, f"race-a-{uuid4().hex}"
        )
        second = await container.propose_reservation.execute(
            CUSTOMER, SESSION, 11, slot, f"race-b-{uuid4().hex}"
        )
        first_id, second_id = first.id, second.id
        outcomes = await asyncio.gather(
            container.confirm_pending_action.execute(first.id, CUSTOMER, SESSION, uuid4()),
            container.confirm_pending_action.execute(second.id, CUSTOMER, SESSION, uuid4()),
            return_exceptions=True,
        )
        assert sum(isinstance(item, dict) for item in outcomes) == 1
        assert sum(isinstance(item, InvalidBusinessData) for item in outcomes) == 1
        async with container.engine.connect() as connection:
            execution_audits = await connection.scalar(
                select(func.count())
                .select_from(AuditEventORM)
                .where(
                    AuditEventORM.entity_id.in_([first.id, second.id]),
                    AuditEventORM.event_type == "pending_action_executed",
                )
            )
        assert execution_audits == 1
    finally:
        async with container.engine.begin() as connection:
            action_ids = [action_id for action_id in (first_id, second_id) if action_id]
            if action_ids:
                await connection.execute(
                    delete(AuditEventORM).where(AuditEventORM.entity_id.in_(action_ids))
                )
                await connection.execute(
                    delete(PendingActionORM).where(PendingActionORM.id.in_(action_ids))
                )
            await connection.execute(delete(ReservationORM).where(ReservationORM.id == baseline_id))
        await container.close()
