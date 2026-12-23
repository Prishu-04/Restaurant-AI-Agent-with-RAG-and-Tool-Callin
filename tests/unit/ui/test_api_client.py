import httpx

from ui.api_client import ApiClient


def test_api_client_reports_readiness(monkeypatch) -> None:
    def fake_get(url: str, timeout: float) -> httpx.Response:
        assert url == "http://api:8000/health/ready"
        assert timeout == 2.0
        return httpx.Response(200, json={"status": "ready"})

    monkeypatch.setattr(httpx, "get", fake_get)
    assert ApiClient("http://api:8000/").readiness().status == "ready"


def test_api_client_reports_unreachable_api(monkeypatch) -> None:
    def fake_get(_url: str, timeout: float) -> httpx.Response:
        raise httpx.ConnectError("connection failed")

    monkeypatch.setattr(httpx, "get", fake_get)
    result = ApiClient("http://api:8000").readiness()
    assert result.reachable is False
    assert result.status == "unreachable"
