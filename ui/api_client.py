"""Typed HTTP client for the FastAPI API; UI has no backend imports."""

from dataclasses import dataclass

import httpx


@dataclass(frozen=True, slots=True)
class ApiHealth:
    reachable: bool
    status: str


class ApiClient:
    def __init__(self, base_url: str, timeout_seconds: float = 2.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds

    def readiness(self) -> ApiHealth:
        try:
            response = httpx.get(f"{self._base_url}/health/ready", timeout=self._timeout)
            if response.status_code == 200:
                return ApiHealth(reachable=True, status="ready")
            return ApiHealth(reachable=True, status="not ready")
        except httpx.HTTPError:
            return ApiHealth(reachable=False, status="unreachable")
