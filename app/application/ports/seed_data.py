"""Port for deterministic demo fixture persistence."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SeedSummary:
    customers: int
    menu_items: int
    orders: int
    reservations: int
    sessions: int


class DemoDataSeeder(Protocol):
    async def seed(self) -> SeedSummary: ...
