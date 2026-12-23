"""Authenticated typed tool dispatch and API-only confirmation endpoint."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from app.adapters.inbound.http.dependencies import Authenticated

router = APIRouter(prefix="/api/v1", tags=["tools and approvals"])


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    arguments: dict[str, object]


@router.post("/tools/{tool_name}")
async def invoke_tool(
    tool_name: str,
    body: ToolCall,
    request: Request,
    context: Authenticated,
) -> object:
    return await request.app.state.container.tool_registry.dispatch(
        tool_name, body.arguments, context
    )
