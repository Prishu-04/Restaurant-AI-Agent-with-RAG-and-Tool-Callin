"""Backend-enforced staff session, role and object-scoped workspace routes."""

from dataclasses import asdict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Request, Response, status

from app.adapters.inbound.http.dependencies import RequestIdDependency, SettingsDependency
from app.adapters.inbound.http.v1.schemas import (
    StaffActivityItem,
    StaffActivityResponse,
    StaffHandoffResponse,
    StaffHandoffsResponse,
    StaffLoginRequest,
    StaffOverviewResponse,
    StaffReservationResponse,
    StaffReservationsResponse,
    StaffSessionResponse,
)
from app.domain.entities.staff import StaffPrincipal

router = APIRouter(prefix="/api/v1/staff", tags=["staff workspace"])
SESSION_COOKIE = "staff_session"
COOKIE_TTL_SECONDS = 8 * 60 * 60


async def get_staff_principal(
    request: Request,
    request_id: RequestIdDependency,
    session_cookie: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> StaffPrincipal:
    csrf = request.headers.get("x-staff-csrf", "")
    principal = await request.app.state.container.staff_authentication.authenticate(
        session_cookie or "", csrf, UUID(request_id)
    )
    if principal is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "staff_session_invalid", "message": "Staff sign-in is required."},
        )
    return principal


StaffAuth = Annotated[StaffPrincipal, Depends(get_staff_principal)]


def _session_response(
    principal: StaffPrincipal, request_id: str, csrf_token: str | None = None
) -> StaffSessionResponse:
    return StaffSessionResponse(
        staff_id=principal.id,
        username=principal.username,
        display_name=principal.display_name,
        role=principal.role.value,
        expires_at=principal.session_expires_at,
        csrf_token=csrf_token,
        request_id=UUID(request_id),
    )


@router.post("/session", response_model=StaffSessionResponse)
async def login(
    body: StaffLoginRequest,
    request: Request,
    response: Response,
    request_id: RequestIdDependency,
    settings: SettingsDependency,
) -> StaffSessionResponse:
    result = await request.app.state.container.staff_authentication.login(
        body.username, body.password, UUID(request_id)
    )
    if result is None:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "invalid_staff_credentials",
                "message": "Username or password was not accepted.",
            },
        )
    response.set_cookie(
        SESSION_COOKIE,
        result.session_token,
        max_age=COOKIE_TTL_SECONDS,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="strict",
        path="/api/v1/staff",
    )
    response.headers["Cache-Control"] = "no-store"
    return _session_response(result.principal, request_id, result.csrf_token)


@router.get("/session", response_model=StaffSessionResponse)
async def session(principal: StaffAuth, request_id: RequestIdDependency) -> StaffSessionResponse:
    return _session_response(principal, request_id)


@router.delete("/session", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    principal: StaffAuth,
    request_id: RequestIdDependency,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> None:
    del principal
    await request.app.state.container.staff_authentication.logout(token or "", UUID(request_id))
    response.delete_cookie(
        SESSION_COOKIE,
        path="/api/v1/staff",
        httponly=True,
        secure=request.app.state.settings.app_env == "production",
        samesite="strict",
    )


@router.get("/overview", response_model=StaffOverviewResponse)
async def overview(
    request: Request, principal: StaffAuth, request_id: RequestIdDependency
) -> StaffOverviewResponse:
    result = await request.app.state.container.staff_workspace.overview(principal)
    return StaffOverviewResponse(**asdict(result), request_id=UUID(request_id))


@router.get("/handoffs", response_model=StaffHandoffsResponse)
async def handoffs(
    request: Request,
    principal: StaffAuth,
    request_id: RequestIdDependency,
    handoff_status: Annotated[str | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> StaffHandoffsResponse:
    rows = await request.app.state.container.staff_workspace.handoffs(
        principal, handoff_status, limit
    )
    return StaffHandoffsResponse(
        items=[StaffHandoffResponse(**asdict(row)) for row in rows], request_id=UUID(request_id)
    )


@router.get("/handoffs/{ticket_id}", response_model=StaffHandoffResponse)
async def handoff(ticket_id: UUID, request: Request, principal: StaffAuth) -> StaffHandoffResponse:
    row = await request.app.state.container.staff_workspace.handoff(principal, ticket_id)
    return StaffHandoffResponse(**asdict(row))


@router.post("/handoffs/{ticket_id}/assign", response_model=StaffHandoffResponse)
async def assign_handoff(
    ticket_id: UUID, request: Request, principal: StaffAuth, request_id: RequestIdDependency
) -> StaffHandoffResponse:
    row = await request.app.state.container.staff_workspace.assign_handoff(
        principal, ticket_id, UUID(request_id)
    )
    return StaffHandoffResponse(**asdict(row))


@router.post("/handoffs/{ticket_id}/resolve", response_model=StaffHandoffResponse)
async def resolve_handoff(
    ticket_id: UUID, request: Request, principal: StaffAuth, request_id: RequestIdDependency
) -> StaffHandoffResponse:
    row = await request.app.state.container.staff_workspace.resolve_handoff(
        principal, ticket_id, UUID(request_id)
    )
    return StaffHandoffResponse(**asdict(row))


@router.get("/reservations", response_model=StaffReservationsResponse)
async def reservations(
    request: Request,
    principal: StaffAuth,
    request_id: RequestIdDependency,
    query: Annotated[str | None, Query(max_length=32)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> StaffReservationsResponse:
    rows = await request.app.state.container.staff_workspace.reservations(principal, query, limit)
    return StaffReservationsResponse(
        items=[StaffReservationResponse(**asdict(row)) for row in rows], request_id=UUID(request_id)
    )


@router.get("/reservations/{reservation_id}", response_model=StaffReservationResponse)
async def reservation(
    reservation_id: UUID, request: Request, principal: StaffAuth
) -> StaffReservationResponse:
    row = await request.app.state.container.staff_workspace.reservation(principal, reservation_id)
    return StaffReservationResponse(**asdict(row))


@router.get("/activity", response_model=StaffActivityResponse)
async def activity(
    request: Request,
    principal: StaffAuth,
    request_id: RequestIdDependency,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> StaffActivityResponse:
    rows = await request.app.state.container.staff_workspace.activity(principal, limit)
    return StaffActivityResponse(
        items=[
            StaffActivityItem(
                id=row.id,
                event_type=row.event_type,
                entity_type=row.entity_type,
                entity_id=row.entity_id,
                outcome=row.outcome,
                created_at=row.created_at,
            )
            for row in rows
        ],
        request_id=UUID(request_id),
    )
