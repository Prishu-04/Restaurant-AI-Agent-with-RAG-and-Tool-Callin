"""Exact structured menu facts."""

from dataclasses import dataclass
from uuid import UUID

from app.domain.exceptions import InvalidBusinessData


@dataclass(frozen=True, slots=True)
class MenuItem:
    id: UUID
    sku: str
    name: str
    description: str
    price_minor: int
    currency: str
    category: str
    is_available: bool
    allergens: tuple[str, ...]
    dietary_tags: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.price_minor < 0:
            raise InvalidBusinessData("Menu price cannot be negative.")
        if (
            len(self.currency) != 3
            or not self.currency.isalpha()
            or self.currency != self.currency.upper()
        ):
            raise InvalidBusinessData("Currency must be an uppercase three-letter code.")
