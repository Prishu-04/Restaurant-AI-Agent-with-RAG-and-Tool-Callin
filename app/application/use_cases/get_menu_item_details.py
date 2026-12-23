"""Read one menu item by stable SKU."""

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.menu_item import MenuItem
from app.domain.exceptions import ResourceNotFound
from app.domain.services.menu_policy import MenuPolicy


class GetMenuItemDetails:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(self, sku: str) -> MenuItem:
        async with self._factory() as uow:
            item = await uow.menu_items.get_by_sku(MenuPolicy.normalize_sku(sku))
        if item is None:
            raise ResourceNotFound("Menu item was not found.")
        return item
