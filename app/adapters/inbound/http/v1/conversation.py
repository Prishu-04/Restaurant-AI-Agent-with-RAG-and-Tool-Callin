"""Thin authenticated transport routes for conversation and customer actions."""

import re
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.adapters.inbound.http.dependencies import (
    AgentDependency,
    Authenticated,
    RequestIdDependency,
    SettingsDependency,
)
from app.adapters.inbound.http.v1.schemas import (
    ActionCard,
    ActionResponse,
    ChatRequest,
    ChatResponse,
    CitationResponse,
    ConfirmResponse,
    HandoffRequest,
    HandoffResponse,
    HandoffState,
    HistoryMessage,
    HistoryResponse,
    ReservationActionDetails,
)
from app.application.actions import PendingActionView
from app.domain.exceptions import InvalidBusinessData

router = APIRouter(prefix="/api/v1", tags=["conversation"])


def _citations(
    rows: tuple[dict[str, object], ...] | list[dict[str, object]],
) -> list[CitationResponse]:
    return [CitationResponse.model_validate(row) for row in rows]


def _action_card(action: PendingActionView) -> ActionCard:
    reservation = None
    if action.date is not None:
        reservation = ReservationActionDetails(
            date=action.date,
            local_time=str(action.local_time),
            timezone=str(action.timezone),
            party_size=int(action.party_size),
        )
    return ActionCard(
        id=action.id,
        action=action.action,
        status=action.status,
        expires_at=action.expires_at,
        reservation=reservation,
        reservation_code=action.reservation_code,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
    context: Authenticated,
    agent: AgentDependency,
    request_id: RequestIdDependency,
    settings: SettingsDependency,
) -> ChatResponse:
    result = await agent.execute(body.message, context)
    if result.status == "temporarily_unavailable":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "provider_unavailable",
                "message": "The assistant is temporarily unavailable.",
            },
        )
    if result.status == "invalid_request":
        raise HTTPException(
            status_code=413,
            detail={"code": "request_too_large", "message": "The request is too large."},
        )
    language = "hi" if re.search(r"[\u0900-\u097f]", body.message) else "en"
    pending_action = None
    if result.pending_action and result.pending_action.get("id"):
        action = await request.app.state.container.get_pending_action.execute(
            UUID(str(result.pending_action["id"])),
            context.customer_id,
            context.session_id,
            settings.timezone,
        )
        pending_action = _action_card(action)
    handoff_state = None
    if result.handoff_state and result.handoff_state.get("id"):
        handoff_state = HandoffState(
            ticket_reference=UUID(str(result.handoff_state["id"])),
            status=str(result.handoff_state["status"]),
        )
    response = ChatResponse(
        message=result.text,
        language=language,
        citations=_citations(result.citations),
        request_id=UUID(request_id),
        pending_action=pending_action,
        handoff_state=handoff_state,
    )
    await request.app.state.container.chat_history.append_turn(
        context.session_id,
        body.message,
        response.message,
        {
            "language": response.language,
            "citations": [item.model_dump(mode="json") for item in response.citations],
            "pending_action_id": str(pending_action.id) if pending_action else None,
        },
    )
    return response


@router.get("/sessions/history", response_model=HistoryResponse)
async def history(
    request: Request,
    context: Authenticated,
    request_id: RequestIdDependency,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> HistoryResponse:
    messages = await request.app.state.container.chat_history.list(context.session_id, limit)
    items = [
        HistoryMessage(
            id=item.id,
            role=item.role,
            message=item.content,
            created_at=item.created_at,
            citations=_citations(item.metadata.get("citations", [])),
            pending_action_id=item.metadata.get("pending_action_id"),
        )
        for item in messages
        if item.role in {"user", "assistant"}
    ]
    return HistoryResponse(messages=items, request_id=UUID(request_id))


@router.get("/actions/{action_id}", response_model=ActionResponse)
async def get_action(
    action_id: UUID,
    request: Request,
    context: Authenticated,
    request_id: RequestIdDependency,
    settings: SettingsDependency,
) -> ActionResponse:
    action = await request.app.state.container.get_pending_action.execute(
        action_id, context.customer_id, context.session_id, settings.timezone
    )
    return ActionResponse(action=_action_card(action), request_id=UUID(request_id))


@router.post("/actions/{action_id}/confirm", response_model=ConfirmResponse)
async def confirm_action(
    action_id: UUID,
    request: Request,
    context: Authenticated,
    request_id: RequestIdDependency,
) -> ConfirmResponse:
    try:
        result = await request.app.state.container.confirm_pending_action.execute(
            action_id, context.customer_id, context.session_id, UUID(request_id)
        )
    except InvalidBusinessData as error:
        message = str(error).casefold()
        code = "proposal_expired" if "expired" in message else "action_conflict"
        status_code = 410 if code == "proposal_expired" else 409
        raise HTTPException(
            status_code=status_code,
            detail={"code": code, "message": "The proposal can no longer be confirmed."},
        ) from error
    reservation_id = UUID(str(result["reservation_id"]))
    reservation_code = str(result["reservation_code"]) if result.get("reservation_code") else None
    result_status = "cancelled" if result.get("status") == "cancelled" else "confirmed"
    return ConfirmResponse(
        status=result_status,
        reservation_id=reservation_id,
        reservation_code=reservation_code,
        request_id=UUID(request_id),
    )


@router.post("/actions/{action_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
async def reject_action(action_id: UUID, request: Request, context: Authenticated) -> None:
    try:
        await request.app.state.container.reject_pending_action.execute(
            action_id, context.customer_id, context.session_id
        )
    except InvalidBusinessData as error:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "action_conflict",
                "message": "The proposal can no longer be rejected.",
            },
        ) from error


@router.post("/handoffs", response_model=HandoffResponse, status_code=status.HTTP_201_CREATED)
async def submit_handoff(
    body: HandoffRequest,
    request: Request,
    context: Authenticated,
    request_id: RequestIdDependency,
) -> HandoffResponse:
    ticket = await request.app.state.container.request_human_handoff.execute(
        context.session_id, body.reason, body.summary
    )
    return HandoffResponse(
        ticket_reference=ticket.id, status=ticket.status.value, request_id=UUID(request_id)
    )


@router.get("/handoffs/{ticket_id}", response_model=HandoffResponse)
async def handoff_status(
    ticket_id: UUID,
    request: Request,
    context: Authenticated,
    request_id: RequestIdDependency,
) -> HandoffResponse:
    ticket = await request.app.state.container.get_handoff_status.execute(
        ticket_id, context.session_id
    )
    return HandoffResponse(
        ticket_reference=ticket.id, status=ticket.status.value, request_id=UUID(request_id)
    )
