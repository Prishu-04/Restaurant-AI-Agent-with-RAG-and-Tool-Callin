"""Readiness use case, independent of FastAPI and SQLAlchemy."""

from app.application.ports.readiness import DatabaseReadiness


class CheckReadiness:
    def __init__(self, database: DatabaseReadiness) -> None:
        self._database = database

    async def execute(self) -> bool:
        return await self._database.check()
