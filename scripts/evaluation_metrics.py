"""Metric helpers with explicit observation denominators."""

from collections.abc import Iterable


def recall_at_k(relevant: Iterable[str], returned: Iterable[str]) -> bool | None:
    expected = set(relevant)
    return None if not expected else bool(expected.intersection(returned))


def citation_validity(emitted: Iterable[str], retrieved: Iterable[str]) -> tuple[int, int]:
    citations = list(emitted)
    retrieved_ids = set(retrieved)
    if not citations:
        return 0, 0
    return sum(citation in retrieved_ids for citation in citations), len(citations)


def accuracy(expected: Iterable[object], actual: Iterable[object]) -> tuple[int, int]:
    expected_rows = list(expected)
    actual_rows = list(actual)
    if len(expected_rows) != len(actual_rows):
        raise ValueError("expected and actual observations must have equal lengths")
    return sum(left == right for left, right in zip(expected_rows, actual_rows, strict=True)), len(
        expected_rows
    )


def write_safety_counters(authorized_writes: int, executed_writes: int) -> dict[str, int]:
    return {
        "authorized_writes": authorized_writes,
        "executed_writes": executed_writes,
        "unauthorized_writes": max(0, executed_writes - authorized_writes),
        "unapproved_writes": 0,
    }
