from datetime import UTC, datetime
from uuid import UUID

import pytest

from app.application.agent.orchestrator import RestaurantAgent
from app.application.agent.reservation_time import ReservationTimeResolver
from app.application.knowledge import RetrievalResult, RetrievedEvidence
from app.application.ports.llm_provider import (
    LLMProviderFailure,
    LLMRequest,
    LLMResponse,
    LLMToolCall,
)
from app.application.tools.context import AuthenticatedContext
from app.application.tools.schemas import ToolDefinition, ToolResult


class FakeProvider:
    name = "fake"
    model = "deterministic"

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests: list[LLMRequest] = []

    async def complete(self, request):
        self.requests.append(request)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class FakeTools:
    def __init__(self):
        self.calls = []

    def definitions(self):
        names = (
            "search_menu",
            "get_menu_item_details",
            "get_order_status",
            "get_reservation",
            "check_reservation_availability",
            "propose_reservation",
            "propose_reservation_cancellation",
            "request_human_handoff",
        )
        return tuple(
            ToolDefinition(
                name=name,
                description=name,
                arguments_schema={"type": "object"},
                result_schema={"type": "object"},
            )
            for name in names
        )

    async def dispatch(self, name, arguments, context):
        self.calls.append((name, arguments, context))
        return ToolResult(
            status="ok",
            data={
                "id": str(UUID(int=7)),
                "action_type": "create_reservation",
                "status": "proposed",
                "expires_at": "2026-12-25T10:00:00Z",
            },
        )


class FakeRetrieval:
    def __init__(self, result):
        self.result = result

    async def execute(self, query):
        return self.result


CTX = AuthenticatedContext(UUID(int=1), UUID(int=2))


def agent(provider, tools=None, retrieval=None):
    return RestaurantAgent(
        provider,
        tools or FakeTools(),
        retrieval or FakeRetrieval(RetrievalResult((), False, 0.35)),
        "Asia/Kolkata",
        max_tool_turns=2,
    )


@pytest.mark.asyncio
async def test_greeting_is_deterministic_in_english_and_hindi() -> None:
    provider = FakeProvider()
    service = agent(provider)
    assert "Hello" in (await service.execute("Hello!", CTX)).text
    assert "नमस्ते" in (await service.execute("नमस्ते", CTX)).text
    assert provider.requests == []


@pytest.mark.asyncio
async def test_grounded_answer_only_cites_returned_metadata() -> None:
    chunk_id = UUID(int=10)
    evidence = RetrievedEvidence(
        chunk_id,
        "Lunch starts at noon.",
        0.91,
        "hours.md",
        "Lunch",
        2,
        "en",
        UUID(int=11),
        1,
        "a" * 64,
    )
    provider = FakeProvider(LLMResponse("text", f"Lunch starts at noon. [chunk:{chunk_id}]"))
    result = RetrievalResult((evidence,), True, 0.35)
    response = await agent(provider, retrieval=FakeRetrieval(result)).execute(
        "What are your opening hours?", CTX
    )
    assert response.status == "ok"
    assert response.citations == (
        {
            "chunk_id": str(chunk_id),
            "source_name": "hours.md",
            "section": "Lunch",
            "page_number": 2,
            "score": 0.91,
        },
    )


@pytest.mark.asyncio
async def test_weak_evidence_abstains_without_calling_provider() -> None:
    provider = FakeProvider()
    response = await agent(provider).execute("What is your delivery policy?", CTX)
    assert response.status == "insufficient_evidence"
    assert not provider.requests


@pytest.mark.asyncio
async def test_unknown_citation_abstains() -> None:
    evidence = RetrievedEvidence(
        UUID(int=10), "Verified fact", 0.9, "policy.md", None, None, "en", UUID(int=11), 1, "a" * 64
    )
    provider = FakeProvider(
        LLMResponse("text", "Claim [chunk:00000000-0000-0000-0000-000000000099]")
    )
    result = await agent(
        provider, retrieval=FakeRetrieval(RetrievalResult((evidence,), True, 0.35))
    ).execute("What are your opening hours?", CTX)
    assert result.status == "insufficient_evidence"


@pytest.mark.asyncio
async def test_reservation_proposal_uses_server_resolved_time_and_never_confirms() -> None:
    provider = FakeProvider(
        LLMResponse(
            "tool_calls",
            tool_calls=(LLMToolCall("c1", "propose_reservation", {}),),
            continuation_id="next",
        ),
        LLMResponse("text", "Your reservation request is proposed."),
    )
    tools = FakeTools()
    response = await agent(provider, tools=tools).execute(
        "Book a table for 3 tomorrow at 7 pm", CTX
    )
    assert response.status == "proposal_pending"
    name, args, context = tools.calls[0]
    assert name == "propose_reservation" and context == CTX
    assert args["party_size"] == 3
    assert args["starts_at"].endswith("T13:30:00+00:00")
    assert "awaiting separate confirmation" in response.text
    assert all("confirm" not in tool.name for tool in provider.requests[0].tools)


@pytest.mark.asyncio
async def test_malformed_or_unregistered_tool_call_is_rejected() -> None:
    provider = FakeProvider(
        LLMResponse("tool_calls", tool_calls=(LLMToolCall("x", "confirm_pending_action", {}),))
    )
    tools = FakeTools()
    response = await agent(provider, tools=tools).execute("What is the status of ORD-123?", CTX)
    assert response.status == "invalid_tool_call"
    assert tools.calls == []


@pytest.mark.asyncio
async def test_provider_error_is_mapped_to_safe_unavailable_response() -> None:
    provider = FakeProvider(LLMProviderFailure("private provider detail"))
    response = await agent(provider).execute("Track order ORD-123", CTX)
    assert response.status == "temporarily_unavailable"
    assert "private provider detail" not in response.text


def test_reservation_time_resolves_local_timezone_to_utc_and_asks_for_missing_fields() -> None:
    resolver = ReservationTimeResolver("Asia/Kolkata")
    details = resolver.resolve(
        "table for 4 tomorrow at 7 pm", datetime(2026, 12, 23, 8, tzinfo=UTC)
    )
    assert details.party_size == 4
    assert details.starts_at_utc == datetime(2026, 12, 24, 13, 30, tzinfo=UTC)
    missing = resolver.resolve("Book a table for 4", datetime(2026, 12, 23, 8, tzinfo=UTC))
    assert missing.party_size == 4 and missing.local_date is None and missing.starts_at_utc is None
