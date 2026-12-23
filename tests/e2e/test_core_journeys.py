from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.application.actions import PendingActionView
from app.application.agent.orchestrator import AgentResponse
from app.application.chat import ChatMessage
from app.application.tools.context import AuthenticatedContext
from app.core.config import Settings
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound
from app.main import create_app

TOKEN = "phase-six-synthetic-demo-token-0123456789"
SESSION_A = UUID("50000000-0000-4000-8000-000000000001")
SESSION_B = UUID("50000000-0000-4000-8000-000000000002")
CUSTOMER_A = UUID("20000000-0000-4000-8000-000000000001")
CUSTOMER_B = UUID("20000000-0000-4000-8000-000000000002")


class FakeHistory:
    def __init__(self):
        self.rows = {SESSION_A: [], SESSION_B: []}

    async def list(self, session_id, limit=100):
        return tuple(self.rows[session_id][-limit:])

    async def append_turn(self, session_id, user, assistant, metadata):
        now = datetime.now(UTC)
        self.rows[session_id].extend(
            [
                ChatMessage(uuid4(), session_id, "user", user, now, {}),
                ChatMessage(uuid4(), session_id, "assistant", assistant, now, metadata),
            ]
        )


class FailingHistory(FakeHistory):
    async def list(self, session_id, limit=100):
        raise OperationalError("select", {}, RuntimeError("database unavailable"))


class FakeActions:
    def __init__(self):
        self.rows = {}
        self.created_reservations = []

    async def execute(self, action_id, customer_id, session_id, timezone_name):
        action = self.rows.get(action_id)
        if (
            action is None
            or action["customer_id"] != customer_id
            or action["session_id"] != session_id
        ):
            raise ResourceNotFound("missing")
        return action["view"]

    async def confirm(self, action_id, customer_id, session_id, request_id):
        action = self.rows.get(action_id)
        if (
            action is None
            or action["customer_id"] != customer_id
            or action["session_id"] != session_id
        ):
            raise ResourceNotFound("missing")
        if action["status"] == "expired":
            raise InvalidBusinessData("Pending action has expired.")
        if action["status"] != "proposed":
            raise InvalidBusinessData("Pending action is not confirmable.")
        action["status"] = "executed"
        result = {"reservation_id": str(uuid4()), "reservation_code": "RSV-NEW123"}
        self.created_reservations.append(result)
        return result

    async def reject(self, action_id, customer_id, session_id):
        action = self.rows.get(action_id)
        if (
            action is None
            or action["customer_id"] != customer_id
            or action["session_id"] != session_id
        ):
            raise ResourceNotFound("missing")
        if action["status"] != "proposed":
            raise InvalidBusinessData("Pending action is no longer rejectable.")
        action["status"] = "rejected"

    def add_reservation_proposal(self, context):
        action_id = uuid4()
        view = PendingActionView(
            action_id,
            "create_reservation",
            "proposed",
            datetime.now(UTC).replace(microsecond=0),
            date="2027-01-05",
            local_time="19:00",
            timezone="Asia/Kolkata",
            party_size=4,
        )
        self.rows[action_id] = {
            "customer_id": context.customer_id,
            "session_id": context.session_id,
            "view": view,
            "status": "proposed",
        }
        return {"id": str(action_id)}


class FakeAgent:
    def __init__(self, actions):
        self.actions = actions

    async def execute(self, message, context):
        if "timeout" in message.casefold():
            return AgentResponse(
                "temporarily_unavailable", "The assistant timed out.", "order_status"
            )
        if "book" in message.casefold():
            pending = self.actions.add_reservation_proposal(context)
            return AgentResponse(
                "proposal_pending",
                "Reservation proposal ready.",
                "reservation_create_proposal",
                pending_action=pending,
            )
        if "ord-1001" in message.casefold():
            return AgentResponse("ok", "Order ORD-1001 is preparing.", "order_status")
        chunk_id = UUID("00000000-0000-0000-0000-000000000010")
        return AgentResponse(
            "ok",
            f"Lunch starts at noon. [chunk:{chunk_id}]",
            "menu_knowledge",
            citations=(
                {
                    "chunk_id": str(chunk_id),
                    "source_name": "hours.md",
                    "section": "Lunch",
                    "page_number": 2,
                    "score": 0.9,
                },
            ),
        )


class FakeAuth:
    async def execute(self, session_id):
        if session_id == SESSION_A:
            return AuthenticatedContext(CUSTOMER_A, SESSION_A)
        if session_id == SESSION_B:
            return AuthenticatedContext(CUSTOMER_B, SESSION_B)
        raise ResourceNotFound("session missing")


class FakeHandoffs:
    def __init__(self):
        self.rows = {}

    async def execute(self, session_id, reason, summary):
        ticket_id = uuid4()
        ticket = SimpleNamespace(id=ticket_id, status=SimpleNamespace(value="open"))
        self.rows[ticket_id] = (session_id, ticket)
        return ticket

    async def get(self, ticket_id, session_id):
        row = self.rows.get(ticket_id)
        if not row or row[0] != session_id:
            raise ResourceNotFound("ticket missing")
        return row[1]


def build_test_client():
    history = FakeHistory()
    actions = FakeActions()
    handoffs = FakeHandoffs()
    container = SimpleNamespace(
        authenticate_demo_session=FakeAuth(),
        agent=FakeAgent(actions),
        chat_history=history,
        get_pending_action=actions,
        confirm_pending_action=SimpleNamespace(execute=actions.confirm),
        reject_pending_action=SimpleNamespace(execute=actions.reject),
        request_human_handoff=handoffs,
        get_handoff_status=SimpleNamespace(execute=handoffs.get),
        close=lambda: None,
    )

    async def close():
        return None

    container.close = close
    settings = Settings(_env_file=None, demo_api_token=TOKEN, demo_session_id=None)
    client = TestClient(create_app(settings, container))
    return client, actions


def headers(session_id=SESSION_A, token=TOKEN):
    return {"Authorization": f"Bearer {token}", "X-Demo-Session-ID": str(session_id)}


def test_http_smoke_policy_order_reservation_reject_confirm_and_handoff():
    client, actions = build_test_client()
    with client:
        policy = client.post(
            "/api/v1/chat", headers=headers(), json={"message": "What are your opening hours?"}
        )
        assert policy.status_code == 200
        assert policy.json()["citations"][0]["source_name"] == "hours.md"

        order = client.post(
            "/api/v1/chat", headers=headers(), json={"message": "Track order ORD-1001"}
        )
        assert order.status_code == 200 and "preparing" in order.json()["message"]

        first = client.post("/api/v1/chat", headers=headers(), json={"message": "Book a table"})
        action_id = first.json()["pending_action"]["id"]
        assert first.status_code == 200
        assert first.json()["pending_action"]["reservation"] == {
            "date": "2027-01-05",
            "local_time": "19:00",
            "timezone": "Asia/Kolkata",
            "party_size": 4,
        }
        cross_session = client.get(f"/api/v1/actions/{action_id}", headers=headers(SESSION_B))
        assert cross_session.status_code == 404
        cross_confirm = client.post(
            f"/api/v1/actions/{action_id}/confirm", headers=headers(SESSION_B)
        )
        assert cross_confirm.status_code == 404
        assert actions.created_reservations == []
        rejected = client.post(f"/api/v1/actions/{action_id}/reject", headers=headers())
        assert rejected.status_code == 204
        no_mutation = client.post(f"/api/v1/actions/{action_id}/confirm", headers=headers())
        assert no_mutation.status_code == 409
        assert actions.created_reservations == []

        second = client.post(
            "/api/v1/chat", headers=headers(), json={"message": "Book another table"}
        )
        confirmed = client.post(
            f"/api/v1/actions/{second.json()['pending_action']['id']}/confirm", headers=headers()
        )
        assert confirmed.status_code == 200
        assert confirmed.json()["reservation_code"] == "RSV-NEW123"
        assert len(actions.created_reservations) == 1

        handoff = client.post(
            "/api/v1/handoffs",
            headers=headers(),
            json={"reason": "customer_request", "summary": "Please connect me to staff."},
        )
        assert handoff.status_code == 201
        ticket_id = handoff.json()["ticket_reference"]
        assert (
            client.get(f"/api/v1/handoffs/{ticket_id}", headers=headers()).json()["status"]
            == "open"
        )
        assert (
            client.get(f"/api/v1/handoffs/{ticket_id}", headers=headers(SESSION_B)).status_code
            == 404
        )

        history = client.get("/api/v1/sessions/history", headers=headers())
        assert history.status_code == 200 and len(history.json()["messages"]) == 8
        assert client.get("/health/live").status_code == 200
        assert client.get("/openapi.json").status_code == 200


def test_api_errors_are_structured_and_authentication_is_required():
    client, _ = build_test_client()
    with client:
        unauthorized = client.get("/api/v1/sessions/history", headers=headers(token="wrong"))
        assert unauthorized.status_code == 401
        assert unauthorized.json()["error"]["code"] == "unauthorized"
        invalid = client.post("/api/v1/chat", headers=headers(), json={"unexpected": "field"})
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "invalid_request"
        schema = client.get("/openapi.json").json()
        assert "/api/v1/chat" in schema["paths"]
        assert "/api/v1/actions/{action_id}/confirm" in schema["paths"]


def test_demo_token_is_bound_to_configured_session():
    async def close():
        return None

    settings = Settings(
        _env_file=None,
        demo_api_token=TOKEN,
        demo_session_id=SESSION_A,
    )
    container = SimpleNamespace(authenticate_demo_session=FakeAuth(), close=close)
    with TestClient(create_app(settings, container)) as client:
        denied = client.get("/api/v1/sessions/history", headers=headers(SESSION_B))
    assert denied.status_code == 401
    assert denied.json()["error"]["code"] == "unauthorized"


def test_request_size_limit_returns_consistent_413():
    history = FakeHistory()
    container = SimpleNamespace(
        authenticate_demo_session=FakeAuth(),
        chat_history=history,
        agent=FakeAgent(FakeActions()),
        close=lambda: None,
    )

    async def close():
        return None

    container.close = close
    settings = Settings(_env_file=None, demo_api_token=TOKEN, max_request_bytes=1024)
    with TestClient(create_app(settings, container)) as client:
        response = client.post("/api/v1/chat", headers=headers(), json={"message": "x" * 1500})
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_too_large"


def test_per_client_rate_limit_returns_consistent_429():
    async def close():
        return None

    container = SimpleNamespace(close=close)
    settings = Settings(_env_file=None, demo_api_token=TOKEN, rate_limit_per_minute=1)
    with TestClient(create_app(settings, container)) as client:
        assert client.get("/health/live").status_code == 200
        limited = client.get("/health/live")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "rate_limited"


def test_cors_uses_configured_allow_list():
    async def close():
        return None

    settings = Settings(
        _env_file=None,
        demo_api_token=TOKEN,
        cors_origins=["https://demo.example"],
    )
    with TestClient(create_app(settings, SimpleNamespace(close=close))) as client:
        allowed = client.options(
            "/api/v1/chat",
            headers={
                "Origin": "https://demo.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type,x-demo-session-id",
            },
        )
        blocked = client.options(
            "/api/v1/chat",
            headers={
                "Origin": "https://other.example",
                "Access-Control-Request-Method": "POST",
            },
        )
    assert allowed.headers.get("access-control-allow-origin") == "https://demo.example"
    assert "x-demo-session-id" in allowed.headers.get("access-control-allow-headers", "").lower()
    assert "access-control-allow-origin" not in blocked.headers


def test_provider_timeout_database_failure_and_expired_proposal_are_safe():
    client, actions = build_test_client()
    with client:
        timeout = client.post("/api/v1/chat", headers=headers(), json={"message": "timeout please"})
        assert timeout.status_code == 503
        assert timeout.json()["error"]["code"] == "provider_unavailable"

        proposed = client.post("/api/v1/chat", headers=headers(), json={"message": "Book a table"})
        action_id = UUID(proposed.json()["pending_action"]["id"])
        actions.rows[action_id]["status"] = "expired"
        expired = client.post(f"/api/v1/actions/{action_id}/confirm", headers=headers())
        assert expired.status_code == 410
        assert expired.json()["error"]["code"] == "proposal_expired"

    container = SimpleNamespace(
        authenticate_demo_session=FakeAuth(),
        chat_history=FailingHistory(),
        close=lambda: None,
    )

    async def close():
        return None

    container.close = close
    with TestClient(
        create_app(Settings(_env_file=None, demo_api_token=TOKEN), container)
    ) as client:
        database = client.get("/api/v1/sessions/history", headers=headers())
    assert database.status_code == 503
    assert database.json()["error"]["code"] == "database_unavailable"
