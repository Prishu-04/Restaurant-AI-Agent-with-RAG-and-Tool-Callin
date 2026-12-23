from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.application.use_cases.browse_public_menu import PublicMenuCatalogue
from app.core.config import Settings
from app.domain.entities.menu_item import MenuItem
from app.main import create_app

TOKEN = "public-menu-test-token-with-at-least-32-characters"


class FakeBrowseMenu:
    async def execute(self, query=None, category=None, dietary_tag=None, limit=100):
        all_items = (
            MenuItem(
                uuid4(),
                "BOWL-001",
                "Paneer Bowl",
                "Demo description",
                12900,
                "INR",
                "Bowls",
                True,
                ("milk",),
                ("vegetarian",),
            ),
            MenuItem(uuid4(), "DRINK-001", "Lime Water", "", 0, "INR", "Drinks", False, (), ()),
        )
        items = all_items
        if category:
            items = tuple(
                item for item in all_items if item.category.casefold() == category.casefold()
            )
        if query:
            items = tuple(item for item in items if query.casefold() in item.name.casefold())
        return PublicMenuCatalogue(
            tuple(sorted({item.category for item in all_items})), items[:limit], len(items)
        )


def build_client():
    async def close():
        return None

    container = SimpleNamespace(browse_public_menu=FakeBrowseMenu(), close=close)
    settings = Settings(_env_file=None, demo_api_token=TOKEN)
    return TestClient(create_app(settings, container))


def test_public_menu_has_typed_operational_fields_without_authentication():
    with build_client() as client:
        response = client.get("/api/v1/menu")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=30"
    payload = response.json()
    assert payload["categories"] == ["Bowls", "Drinks"]
    assert payload["total"] == 2
    assert payload["items"][0] == {
        "sku": "BOWL-001",
        "name": "Paneer Bowl",
        "description": "Demo description",
        "price_minor": 12900,
        "currency": "INR",
        "category": "Bowls",
        "is_available": True,
        "allergens": ["milk"],
        "dietary_tags": ["vegetarian"],
    }
    assert payload["request_id"]


def test_public_menu_filters_but_preserves_complete_category_list():
    with build_client() as client:
        response = client.get("/api/v1/menu", params={"category": "Drinks"})

    assert response.status_code == 200
    assert response.json()["categories"] == ["Bowls", "Drinks"]
    assert [item["sku"] for item in response.json()["items"]] == ["DRINK-001"]


def test_public_menu_validates_limits():
    with build_client() as client:
        response = client.get("/api/v1/menu", params={"limit": 0})

    assert response.status_code == 422
