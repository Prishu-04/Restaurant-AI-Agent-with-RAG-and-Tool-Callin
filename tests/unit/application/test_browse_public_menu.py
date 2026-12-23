from uuid import uuid4

import pytest

from app.application.use_cases.browse_public_menu import BrowsePublicMenu
from app.domain.entities.menu_item import MenuItem
from app.domain.exceptions import InvalidBusinessData

ITEMS = [
    MenuItem(
        uuid4(),
        "BOWL-001",
        "Paneer Bowl",
        "A demo bowl",
        12900,
        "INR",
        "Bowls",
        True,
        ("milk",),
        ("vegetarian",),
    ),
    MenuItem(uuid4(), "DRINK-001", "Lime Water", "", 0, "INR", "Drinks", False, (), ()),
]


class MenuRepository:
    async def search(self, query=None, category=None, dietary_tag=None):
        rows = ITEMS
        if query:
            rows = [item for item in rows if query.casefold() in item.name.casefold()]
        if category:
            rows = [item for item in rows if item.category.casefold() == category.casefold()]
        if dietary_tag:
            rows = [item for item in rows if dietary_tag.casefold() in item.dietary_tags]
        return rows


class UnitOfWork:
    menu_items = MenuRepository()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None


@pytest.mark.asyncio
async def test_public_menu_returns_categories_and_exact_filtered_items() -> None:
    catalogue = await BrowsePublicMenu(UnitOfWork).execute(category="Bowls")

    assert catalogue.categories == ("Bowls", "Drinks")
    assert catalogue.total == 1
    assert catalogue.items == (ITEMS[0],)
    assert catalogue.items[0].price_minor == 12900
    assert catalogue.items[0].allergens == ("milk",)


@pytest.mark.asyncio
async def test_public_menu_allows_browse_and_bounds_result_limit() -> None:
    catalogue = await BrowsePublicMenu(UnitOfWork).execute()
    assert catalogue.total == 2
    assert catalogue.categories == ("Bowls", "Drinks")
    with pytest.raises(InvalidBusinessData):
        await BrowsePublicMenu(UnitOfWork).execute(limit=201)
