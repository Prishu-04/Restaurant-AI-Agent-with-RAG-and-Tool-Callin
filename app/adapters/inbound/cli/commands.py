"""CLI inbound adapter for explicit seed and migration operations."""

import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from app.bootstrap import build_container
from app.core.config import Settings


async def _seed() -> int:
    container = build_container(Settings())
    try:
        summary = await container.seed_demo_data.execute()
        print(
            "Seeded synthetic demo data: "
            f"customers={summary.customers}, menu_items={summary.menu_items}, "
            f"orders={summary.orders}, reservations={summary.reservations}, "
            f"sessions={summary.sessions}"
        )
        return 0
    finally:
        await container.close()


async def _ingest(path: Path, dry_run: bool, report_path: Path | None) -> int:
    container = build_container(Settings())
    try:
        report = await container.ingest_documents.execute(path, dry_run=dry_run)
        payload = asdict(report)
        if report_path is not None:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 1 if report.errors else 0
    finally:
        await container.close()


def main() -> int:
    parser = argparse.ArgumentParser(prog="restaurant-ai")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("seed", help="idempotently load synthetic demo data")
    ingest = subparsers.add_parser("ingest", help="ingest supported knowledge documents")
    ingest.add_argument("--path", type=Path, default=Path("data/knowledge"))
    ingest.add_argument("--dry-run", action="store_true")
    ingest.add_argument("--report", type=Path)
    args = parser.parse_args()

    if args.command == "seed":
        return asyncio.run(_seed())
    if args.command == "ingest":
        return asyncio.run(_ingest(args.path, args.dry_run, args.report))
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
