"""Shared FastAPI dependencies; authentication always resolves ownership server-side."""

import hmac
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agent.orchestrator import RestaurantAgent
from app.application.tools.context import AuthenticatedContext
from app.core.config import Settings

bearer = HTTPBearer(auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_orchestrator(request: Request) -> RestaurantAgent:
    return request.app.state.container.agent


def get_request_id(request: Request) -> str:
    return request.state.request_id


async def get_database_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.container.session_factory() as session:
        yield session


async def get_authenticated_context(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
    session_header: Annotated[str | None, Header(alias="X-Demo-Session-ID")] = None,
) -> AuthenticatedContext:
    expected = settings.demo_api_token.get_secret_value()
    supplied = credentials.credentials if credentials else ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    try:
        session_id = UUID(session_header or "")
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized"
        ) from error
    if settings.demo_session_id is not None and session_id != settings.demo_session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return await request.app.state.container.authenticate_demo_session.execute(session_id)


Authenticated = Annotated[AuthenticatedContext, Depends(get_authenticated_context)]
SettingsDependency = Annotated[Settings, Depends(get_settings)]
AgentDependency = Annotated[RestaurantAgent, Depends(get_orchestrator)]
RequestIdDependency = Annotated[str, Depends(get_request_id)]
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]
