import json
from pathlib import Path


def test_demo_fixture_is_stable_and_contains_two_owners() -> None:
    data = json.loads(Path("data/synthetic/demo.json").read_text(encoding="utf-8"))
    customer_ids = {row["id"] for row in data["customers"]}
    assert len(customer_ids) == 2
    assert len(data["menu_items"]) == 14
    assert 5 <= len(data["orders"]) <= 8
    assert 5 <= len(data["reservations"]) <= 8
    assert len({row["order_code"] for row in data["orders"]}) == len(data["orders"])
    assert len({row["reservation_code"] for row in data["reservations"]}) == len(
        data["reservations"]
    )
    assert {row["customer_id"] for row in data["orders"]} == customer_ids
    assert {row["customer_id"] for row in data["reservations"]} == customer_ids


def test_prices_are_integer_minor_units_and_allergens_are_explicit() -> None:
    data = json.loads(Path("data/synthetic/demo.json").read_text(encoding="utf-8"))
    for item in data["menu_items"]:
        assert isinstance(item["price_minor"], int)
        assert isinstance(item["allergens"], list)
