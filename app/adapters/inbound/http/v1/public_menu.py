"""Public, read-only catalogue contract for synthetic menu facts."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from app.adapters.inbound.http.dependencies import RequestIdDependency
from app.adapters.inbound.http.v1.schemas import PublicMenuItemResponse, PublicMenuResponse

router = APIRouter(prefix="/api/v1", tags=["public menu"])


@router.get("/menu", response_model=PublicMenuResponse)
async def browse_menu(
    request: Request,
    response: Response,
    request_id: RequestIdDependency,
    query: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    category: Annotated[str | None, Query(min_length=1, max_length=80)] = None,
    dietary_tag: Annotated[str | None, Query(min_length=1, max_length=40)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> PublicMenuResponse:
    catalogue = await request.app.state.container.browse_public_menu.execute(
        query=query,
        category=category,
        dietary_tag=dietary_tag,
        limit=limit,
    )
    response.headers["Cache-Control"] = "public, max-age=30"
    return PublicMenuResponse(
        categories=list(catalogue.categories),
        items=[
            PublicMenuItemResponse(
                sku=item.sku,
                name=item.name,
                description=item.description,
                price_minor=item.price_minor,
                currency=item.currency,
                category=item.category,
                is_available=item.is_available,
                allergens=list(item.allergens),
                dietary_tags=list(item.dietary_tags),
            )
            for item in catalogue.items
        ],
        total=catalogue.total,
        request_id=UUID(request_id),
    )
