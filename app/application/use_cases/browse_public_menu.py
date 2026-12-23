"""Browse the public synthetic menu without requiring a customer session."""

from dataclasses import dataclass

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.menu_item import MenuItem
from app.domain.exceptions import InvalidBusinessData
from app.domain.services.menu_policy import MenuPolicy


@dataclass(frozen=True, slots=True)
class PublicMenuCatalogue:
    categories: tuple[str, ...]
    items: tuple[MenuItem, ...]
    total: int


class BrowsePublicMenu:
    def __init__(self, unit_of_work_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = unit_of_work_factory

    async def execute(
        self,
        query: str | None = None,
        category: str | None = None,
        dietary_tag: str | None = None,
        limit: int = 100,
    ) -> PublicMenuCatalogue:
        if query is not None or category is not None or dietary_tag is not None:
            MenuPolicy.validate_search(query, category, dietary_tag)
        if not 1 <= limit <= 200:
            raise InvalidBusinessData("Menu result limit must be between 1 and 200.")

        async with self._uow_factory() as uow:
            all_items = await uow.menu_items.search()
            if query is None and category is None and dietary_tag is None:
                matching_items = all_items
            else:
                matching_items = await uow.menu_items.search(query, category, dietary_tag)

        categories = tuple(sorted({item.category for item in all_items}, key=str.casefold))
        return PublicMenuCatalogue(
            categories=categories,
            items=tuple(matching_items[:limit]),
            total=len(matching_items),
        )
