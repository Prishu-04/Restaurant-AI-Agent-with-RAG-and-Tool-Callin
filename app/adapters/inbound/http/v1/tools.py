"""Authenticated typed tool dispatch and API-only confirmation endpoint."""

import hmac
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict

from app.application.tools.context import AuthenticatedContext

router = APIRouter(prefix="/v1", tags=["tools and approvals"])
bearer = HTTPBearer(auto_error=False)


async def authenticated_context(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session_id: Annotated[UUID, Header(alias="X-Demo-Session-ID")],
) -> AuthenticatedContext:
    expected = request.app.state.settings.demo_api_token.get_secret_value()
    supplied = credentials.credentials if credentials else ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return await request.app.state.container.authenticate_demo_session.execute(session_id)


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    arguments: dict[str, object]


@router.post("/tools/{tool_name}")
async def invoke_tool(
    tool_name: str,
    body: ToolCall,
    request: Request,
    context: Annotated[AuthenticatedContext, Depends(authenticated_context)],
) -> object:
    return await request.app.state.container.tool_registry.dispatch(
        tool_name, body.arguments, context
    )


@router.post("/actions/{action_id}/confirm")
async def confirm_action(
    action_id: UUID,
    request: Request,
    context: Annotated[AuthenticatedContext, Depends(authenticated_context)],
) -> dict[str, object]:
    return await request.app.state.container.confirm_pending_action.execute(
        action_id,
        context.customer_id,
        context.session_id,
        UUID(request.state.request_id) if request.state.request_id else uuid4(),
    )


@router.post("/actions/{action_id}/reject", status_code=204)
async def reject_action(
    action_id: UUID,
    request: Request,
    context: Annotated[AuthenticatedContext, Depends(authenticated_context)],
) -> None:
    await request.app.state.container.reject_pending_action.execute(
        action_id, context.customer_id, context.session_id
    )
