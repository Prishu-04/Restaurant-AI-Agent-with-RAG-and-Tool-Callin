from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


class RejectStaffAuthentication:
    async def authenticate(self, _session_token, _csrf_token, _request_id):
        return None


def build_client():
    async def close():
        return None

    container = SimpleNamespace(staff_authentication=RejectStaffAuthentication(), close=close)
    settings = Settings(
        _env_file=None, demo_api_token="customer-demo-token-with-more-than-32-chars"
    )
    return TestClient(create_app(settings, container))


def test_staff_api_rejects_anonymous_customer_and_shared_demo_bearer():
    with build_client() as client:
        anonymous = client.get("/api/v1/staff/overview")
        customer = client.get(
            "/api/v1/staff/overview",
            headers={"Authorization": "Bearer customer-demo-token-with-more-than-32-chars"},
        )

    assert anonymous.status_code == 401
    assert customer.status_code == 401
