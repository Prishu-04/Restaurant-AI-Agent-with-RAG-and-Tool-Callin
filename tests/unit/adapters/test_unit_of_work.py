from unittest.mock import AsyncMock, Mock

import pytest

from app.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWork


@pytest.mark.asyncio
async def test_unit_of_work_rolls_back_when_not_explicitly_committed() -> None:
    session = AsyncMock()
    uow = SqlAlchemyUnitOfWork(Mock(return_value=session))

    async with uow:
        pass

    session.rollback.assert_awaited_once()
    session.close.assert_awaited_once()
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_unit_of_work_commits_only_when_requested() -> None:
    session = AsyncMock()
    uow = SqlAlchemyUnitOfWork(Mock(return_value=session))

    async with uow:
        await uow.commit()

    session.commit.assert_awaited_once()
    session.rollback.assert_not_awaited()
    session.close.assert_awaited_once()
