"""Idempotent synthetic seed use case."""

from app.application.ports.seed_data import DemoDataSeeder, SeedSummary


class SeedDemoData:
    def __init__(self, seeder: DemoDataSeeder) -> None:
        self._seeder = seeder

    async def execute(self) -> SeedSummary:
        return await self._seeder.seed()
