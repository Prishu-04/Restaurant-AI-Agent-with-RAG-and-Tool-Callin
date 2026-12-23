"""Structured menu lookup use case."""

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.menu_item import MenuItem
from app.domain.services.menu_policy import MenuPolicy


class SearchMenu:
    def __init__(self, unit_of_work_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = unit_of_work_factory

    async def execute(
        self,
        query: str | None = None,
        category: str | None = None,
        dietary_tag: str | None = None,
    ) -> list[MenuItem]:
        MenuPolicy.validate_search(query, category, dietary_tag)
        async with self._uow_factory() as uow:
            return await uow.menu_items.search(query, category, dietary_tag)
