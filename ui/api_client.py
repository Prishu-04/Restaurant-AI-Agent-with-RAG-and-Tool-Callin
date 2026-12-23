"""Typed HTTP client for the FastAPI API; UI has no backend imports."""

from dataclasses import dataclass

import httpx


@dataclass(frozen=True, slots=True)
class ApiHealth:
    reachable: bool
    status: str


class ApiError(Exception):
    def __init__(self, message: str, status_code: int, code: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class ApiClient:
    def __init__(
        self,
        base_url: str,
        token: str = "",
        session_id: str = "",
        timeout_seconds: float = 20.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._session_id = session_id
        self._timeout = timeout_seconds

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "X-Demo-Session-ID": self._session_id,
        }

    def readiness(self) -> ApiHealth:
        try:
            response = httpx.get(f"{self._base_url}/health/ready", timeout=2)
            if response.status_code == 200:
                return ApiHealth(reachable=True, status="ready")
            return ApiHealth(reachable=True, status="not ready")
        except httpx.HTTPError:
            return ApiHealth(reachable=False, status="unreachable")

    def _request(self, method: str, path: str, **kwargs: object) -> dict[str, object]:
        try:
            response = httpx.request(
                method,
                f"{self._base_url}{path}",
                headers={**self.headers, **kwargs.pop("headers", {})},
                timeout=self._timeout,
                **kwargs,
            )
        except httpx.HTTPError as error:
            raise ApiError(
                "The API is unreachable. Please try again.", 503, "api_unavailable"
            ) from error
        if response.status_code >= 400:
            payload = (
                response.json()
                if response.headers.get("content-type", "").startswith("application/json")
                else {}
            )
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            raise ApiError(
                str(error.get("message", "The request could not be completed.")),
                response.status_code,
                str(error.get("code", "request_failed")),
            )
        return response.json() if response.content else {}

    def chat(self, message: str) -> dict[str, object]:
        return self._request("POST", "/api/v1/chat", json={"message": message})

    def history(self, limit: int = 100) -> dict[str, object]:
        return self._request("GET", f"/api/v1/sessions/history?limit={limit}")

    def action(self, action_id: str) -> dict[str, object]:
        return self._request("GET", f"/api/v1/actions/{action_id}")

    def confirm(self, action_id: str) -> dict[str, object]:
        return self._request("POST", f"/api/v1/actions/{action_id}/confirm")

    def reject(self, action_id: str) -> None:
        self._request("POST", f"/api/v1/actions/{action_id}/reject")

    def handoff(self, reason: str, summary: str) -> dict[str, object]:
        return self._request(
            "POST", "/api/v1/handoffs", json={"reason": reason, "summary": summary}
        )

    def handoff_status(self, ticket_id: str) -> dict[str, object]:
        return self._request("GET", f"/api/v1/handoffs/{ticket_id}")
