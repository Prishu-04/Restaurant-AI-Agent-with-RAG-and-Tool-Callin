import json
import io
import logging

from fastapi.testclient import TestClient

from app.bootstrap import build_container
from app.core.config import Settings
from app.core.logging import JsonFormatter
from app.main import create_app


class StaticReadiness:
    def __init__(self, result: bool) -> None:
        self.result = result

    async def check(self) -> bool:
        return self.result


def make_settings() -> Settings:
    return Settings(_env_file=None, demo_api_token="synthetic-test-token-for-phase-one-1234")


def test_liveness_is_independent_of_database_and_correlates_trace() -> None:
    container = build_container(make_settings(), StaticReadiness(False))
    request_id = "11111111-1111-4111-8111-111111111111"
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("restaurant_api.request")
    logger.addHandler(handler)
    try:
        with TestClient(create_app(make_settings(), container)) as client:
            response = client.get("/health/live", headers={"X-Request-ID": request_id})
    finally:
        logger.removeHandler(handler)

    assert response.status_code == 200
    assert response.json() == {"status": "live"}
    assert response.headers["x-request-id"] == request_id
    completed = next(line for line in stream.getvalue().splitlines() if "request_completed" in line)
    caplog_json = json.loads(completed)
    assert caplog_json["trace_id"] == request_id


def test_readiness_reports_database_failure() -> None:
    container = build_container(make_settings(), StaticReadiness(False))
    with TestClient(create_app(make_settings(), container)) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready"}


def test_readiness_reports_database_success() -> None:
    container = build_container(make_settings(), StaticReadiness(True))
    with TestClient(create_app(make_settings(), container)) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_typed_tool_endpoint_requires_server_authenticated_context() -> None:
    container = build_container(make_settings(), StaticReadiness(True))
    with TestClient(create_app(make_settings(), container)) as client:
        response = client.post(
            "/api/v1/tools/get_order_status",
            headers={"X-Demo-Session-ID": "50000000-0000-4000-8000-000000000001"},
            json={"arguments": {"order_code": "ORD-1001"}},
        )
    assert response.status_code == 401
