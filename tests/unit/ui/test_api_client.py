import httpx

from ui.api_client import ApiClient, ApiError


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


def test_api_client_sends_both_demo_credentials(monkeypatch) -> None:
    def fake_request(method, url, headers, timeout, **kwargs):
        assert method == "POST"
        assert url == "http://api:8000/api/v1/chat"
        assert headers["Authorization"] == "Bearer configured-token"
        assert headers["X-Demo-Session-ID"] == "session-id"
        assert kwargs["json"] == {"message": "hello"}
        return httpx.Response(200, json={"message": "Hi"})

    monkeypatch.setattr(httpx, "request", fake_request)
    client = ApiClient("http://api:8000", "configured-token", "session-id")
    assert client.chat("hello") == {"message": "Hi"}


def test_api_client_uses_safe_api_error_payload(monkeypatch) -> None:
    monkeypatch.setattr(
        httpx,
        "request",
        lambda *_args, **_kwargs: httpx.Response(
            409,
            json={"error": {"code": "action_conflict", "message": "Proposal is no longer active."}},
        ),
    )
    client = ApiClient("http://api:8000", "configured-token", "session-id")
    try:
        client.confirm("action-id")
    except ApiError as error:
        assert error.status_code == 409
        assert error.code == "action_conflict"
        assert str(error) == "Proposal is no longer active."
    else:
        raise AssertionError("ApiClient did not raise for an HTTP error")
