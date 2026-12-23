from sqlalchemy.ext.asyncio import create_async_engine

from app.adapters.outbound.persistence.database import SqlAlchemyDatabaseReadiness


async def test_database_readiness_returns_false_when_database_cannot_connect() -> None:
    engine = create_async_engine(
        "postgresql+asyncpg://app:app_password@127.0.0.1:1/restaurant_ai",
        connect_args={"timeout": 0.2},
        pool_pre_ping=True,
    )
    try:
        assert await SqlAlchemyDatabaseReadiness(engine).check() is False
    finally:
        await engine.dispose()
