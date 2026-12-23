from fastapi.testclient import TestClient

from app.bootstrap import build_container
from app.core.config import Settings
from app.main import create_app


class StaticReadiness:
    def __init__(self, result: bool) -> None:
        self.result = result

    async def check(self) -> bool:
        return self.result


def make_settings() -> Settings:
    return Settings(_env_file=None, demo_api_token="synthetic-test-token-for-phase-one-1234")


def test_liveness_is_independent_of_database() -> None:
    container = build_container(make_settings(), StaticReadiness(False))
    with TestClient(create_app(make_settings(), container)) as client:
        response = client.get("/health/live", headers={"X-Request-ID": "invalid"})

    assert response.status_code == 200
    assert response.json() == {"status": "live"}
    assert response.headers["x-request-id"]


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
