"""Composition root for application services and concrete adapters."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.outbound.persistence.database import (
    SqlAlchemyDatabaseReadiness,
    create_database_engine,
)
from app.application.ports.readiness import DatabaseReadiness
from app.application.use_cases.check_readiness import CheckReadiness
from app.core.config import Settings


@dataclass(slots=True)
class Container:
    check_readiness: CheckReadiness
    engine: AsyncEngine | None = None

    async def close(self) -> None:
        if self.engine is not None:
            await self.engine.dispose()


def build_container(settings: Settings, readiness: DatabaseReadiness | None = None) -> Container:
    if readiness is not None:
        return Container(check_readiness=CheckReadiness(readiness))

    engine = create_database_engine(settings.database_url)
    adapter = SqlAlchemyDatabaseReadiness(engine)
    return Container(check_readiness=CheckReadiness(adapter), engine=engine)
