"""CLI inbound adapter for explicit seed and migration operations."""

import argparse
import asyncio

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


def main() -> int:
    parser = argparse.ArgumentParser(prog="restaurant-ai")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("seed", help="idempotently load synthetic demo data")
    args = parser.parse_args()

    if args.command == "seed":
        return asyncio.run(_seed())
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
