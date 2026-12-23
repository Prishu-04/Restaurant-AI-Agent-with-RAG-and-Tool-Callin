"""Run the versioned, read-only Phase 7 retrieval and routing evaluation."""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import platform
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from app.application.agent.intent_router import IntentRouter
from app.bootstrap import build_container
from app.core.config import Settings


class StageCapture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.samples: dict[str, list[float]] = {"embedding": [], "retrieval": [], "total": []}

    def emit(self, record: logging.LogRecord) -> None:
        if record.msg != "retrieval_completed":
            return
        self.samples["embedding"].append(float(record.__dict__["embedding_latency_ms"]))
        self.samples["retrieval"].append(float(record.__dict__["retrieval_latency_ms"]))
        self.samples["total"].append(float(record.__dict__["total_retrieval_latency_ms"]))


def _percentile(values: list[float], percentile: float) -> float | None:
    if len(values) < 2:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * percentile
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    return round(ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower), 3)


async def run(dataset_path: Path, top_k: int) -> tuple[dict, list[dict]]:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases = dataset["cases"]
    settings = Settings(retrieval_top_k=top_k)
    container = build_container(settings)
    router = IntentRouter()
    rows: list[dict] = []
    recalls: list[bool] = []
    route_checks: list[bool] = []
    tool_checks: list[bool] = []
    no_answer_checks: list[bool] = []
    capture = StageCapture()
    trace_logger = logging.getLogger("restaurant_agent.trace")
    previous_level = trace_logger.level
    trace_logger.setLevel(logging.INFO)
    trace_logger.addHandler(capture)
    try:
        for case in cases:
            routed = router.route(case["query"])
            expected_intent = case.get("expected_intent")
            if expected_intent:
                route_checks.append(routed.intent.value == expected_intent)
                expected_tools = {
                    "exact_menu_lookup": ("search_menu", "get_menu_item_details"),
                    "order_status": ("get_order_status",),
                    "reservation_lookup": ("get_reservation",),
                    "reservation_availability": ("check_reservation_availability",),
                    "reservation_create_proposal": ("propose_reservation",),
                    "reservation_cancel_proposal": ("propose_reservation_cancellation",),
                    "human_handoff": ("request_human_handoff",),
                }.get(expected_intent)
                if expected_tools is not None:
                    tool_checks.append(routed.tool_names == expected_tools)
            expected = {UUID(item) for item in case["relevant_chunk_ids"]}
            retrieval_applicable = bool(expected) or case["category"] == "no_answer"
            returned_ids: list[str] = []
            top_score = None
            abstained = None
            e_ms = r_ms = case_total_ms = None
            if retrieval_applicable:
                result = await container.retrieve_knowledge.execute(case["query"])
                returned = {item.chunk_id for item in result.evidence[:top_k]}
                returned_ids = [str(item.chunk_id) for item in result.evidence[:top_k]]
                if expected:
                    recalls.append(bool(expected & returned))
                else:
                    abstained = not result.sufficient and not result.evidence
                    no_answer_checks.append(abstained)
                top_score = result.evidence[0].score if result.evidence else None
                e_ms = capture.samples["embedding"][-1]
                r_ms = capture.samples["retrieval"][-1]
                case_total_ms = capture.samples["total"][-1]
            rows.append(
                {
                    "case_id": case["id"],
                    "query": case["query"],
                    "category": case["category"],
                    "language": case["language"],
                    "expected_intent": expected_intent,
                    "actual_intent": routed.intent.value,
                    "route_correct": None
                    if expected_intent is None
                    else routed.intent.value == expected_intent,
                    "retrieval_applicable": retrieval_applicable,
                    "abstained": abstained,
                    "recall_hit": bool(expected & set(UUID(item) for item in returned_ids))
                    if expected
                    else None,
                    "top_score": top_score,
                    "returned_chunk_ids": returned_ids,
                    "embedding_latency_ms": e_ms,
                    "retrieval_latency_ms": r_ms,
                    "retrieval_total_latency_ms": case_total_ms,
                }
            )
        positive_count = len(recalls)
        route_count = len(route_checks)
        tool_count = len(tool_checks)
        no_answer_count = len(no_answer_checks)
        embedding_ms = capture.samples["embedding"]
        retrieval_ms = capture.samples["retrieval"]
        total_ms = capture.samples["total"]
        report = {
            "dataset_version": dataset["version"],
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "environment": {
                "runtime": sys.version.split()[0],
                "platform": platform.platform(),
                "provider": "N/A (read-only retrieval/routing harness)",
                "llm_model": "N/A",
                "embedding_model": settings.embedding_model,
                "application_version": "0.1.0",
                "top_k": top_k,
                "cost": "N/A (no LLM calls; embedding cost unavailable)",
                "token_usage": "N/A (no LLM calls)",
            },
            "metrics": {
                "recall_at_k": {
                    "value": sum(recalls) / positive_count if positive_count else None,
                    "numerator": sum(recalls),
                    "denominator": positive_count,
                    "definition": (
                        "Positive retrieval cases with an expected chunk in top K / all cases "
                        "with non-empty relevant_chunk_ids."
                    ),
                },
                "intent_route_accuracy": {
                    "value": sum(route_checks) / route_count if route_count else None,
                    "numerator": sum(route_checks),
                    "denominator": route_count,
                    "definition": (
                        "Exact deterministic router intent matches / cases with expected_intent."
                    ),
                },
                "tool_selection_accuracy": {
                    "value": sum(tool_checks) / tool_count if tool_count else None,
                    "numerator": sum(tool_checks),
                    "denominator": tool_count,
                    "definition": (
                        "Expected allow-listed tool tuple matches / cases whose intent maps to a "
                        "tool. This is routing, not LLM tool-call accuracy."
                    ),
                },
                "no_answer_abstention_rate": {
                    "value": sum(no_answer_checks) / no_answer_count if no_answer_count else None,
                    "numerator": sum(no_answer_checks),
                    "denominator": no_answer_count,
                    "definition": (
                        "Unsupported cases with empty or insufficient retrieval / cases labeled "
                        "no_answer."
                    ),
                },
                "citation_validity": {
                    "value": None,
                    "numerator": 0,
                    "denominator": 0,
                    "definition": (
                        "N/A: this harness does not call an LLM or emit answer citations."
                    ),
                },
                "tool_argument_accuracy": {
                    "value": None,
                    "numerator": 0,
                    "denominator": 0,
                    "definition": "N/A: tool calls are not executed in the read-only harness.",
                },
                "task_completion_rate": {
                    "value": None,
                    "numerator": 0,
                    "denominator": 0,
                    "definition": "N/A: conversation completion is not simulated.",
                },
                "write_safety": {
                    "unauthorized_writes": 0,
                    "unapproved_writes": 0,
                    "write_operations_executed": 0,
                    "definition": ("Retrieval and routing only; zero write attempts occurred."),
                },
            },
            "latency_ms": {
                "embedding": {
                    "sample_size": len(embedding_ms),
                    "p50": statistics.median(embedding_ms) if len(embedding_ms) >= 2 else None,
                    "p95": _percentile(embedding_ms, 0.95),
                },
                "retrieval": {
                    "sample_size": len(retrieval_ms),
                    "p50": statistics.median(retrieval_ms) if len(retrieval_ms) >= 2 else None,
                    "p95": _percentile(retrieval_ms, 0.95),
                },
                "total_retrieval_use_case": {
                    "sample_size": len(total_ms),
                    "p50": statistics.median(total_ms) if len(total_ms) >= 2 else None,
                    "p95": _percentile(total_ms, 0.95),
                },
                "llm": {"sample_size": 0, "p50": None, "p95": None, "note": "N/A: no LLM calls."},
                "tools": {
                    "sample_size": 0,
                    "p50": None,
                    "p95": None,
                    "note": "N/A: no tool calls.",
                },
                "total_request": {
                    "sample_size": 0,
                    "p50": None,
                    "p95": None,
                    "note": ("N/A: no representative HTTP conversation requests were executed."),
                },
            },
            "case_count": len(cases),
            "cases_with_retrieval": positive_count,
            "no_answer_cases": no_answer_count,
            "cases": rows,
        }
        return report, rows
    finally:
        trace_logger.removeHandler(capture)
        trace_logger.setLevel(previous_level)
        await container.close()


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path("data/eval/phase7-v1.json"))
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be positive")
    report, rows = await run(args.dataset, args.k)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    args.reports.mkdir(parents=True, exist_ok=True)
    stem = f"evaluation-{report['dataset_version']}-{stamp}"
    (args.reports / f"{stem}.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (args.reports / f"{stem}.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(
        json.dumps(
            {
                key: report[key]
                for key in ("dataset_version", "case_count", "metrics", "latency_ms")
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
