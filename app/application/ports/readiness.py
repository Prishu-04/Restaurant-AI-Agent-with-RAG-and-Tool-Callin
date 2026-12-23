"""Application-owned health/readiness dependency contract."""

from typing import Protocol


class DatabaseReadiness(Protocol):
    async def check(self) -> bool:
        """Return whether the configured database accepts a simple query."""
