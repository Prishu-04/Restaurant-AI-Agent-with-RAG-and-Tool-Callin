"""Menu query invariants independent of persistence and transport schemas."""

from app.domain.exceptions import InvalidBusinessData


class MenuPolicy:
    @staticmethod
    def normalize_sku(sku: str) -> str:
        normalized = sku.strip().upper()
        valid_characters = normalized.replace("-", "").replace("_", "").isalnum()
        if not normalized or len(normalized) > 32 or not valid_characters:
            raise InvalidBusinessData("Menu SKU is invalid.")
        return normalized

    @staticmethod
    def validate_search(query: str | None, category: str | None, dietary_tag: str | None) -> None:
        if all(value is None for value in (query, category, dietary_tag)):
            raise InvalidBusinessData("Provide a menu search term, category, or dietary tag.")
