"""CLI inbound adapter for explicit seed and migration operations."""

import argparse
import asyncio
import getpass
import json
import re
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from app.adapters.outbound.persistence.orm_models import StaffUserORM
from app.adapters.outbound.security.pbkdf2_password_hasher import Pbkdf2PasswordHasher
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


async def _create_staff(username: str, display_name: str, role: str) -> int:
    normalized = username.strip().casefold()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,119}", normalized):
        raise SystemExit(
            "Username must be 3–120 lowercase letters, digits, dots, dashes or underscores."
        )
    password = getpass.getpass("New unique staff password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12 or password != confirmation:
        raise SystemExit("Password confirmation failed or password is too short.")
    container = build_container(Settings())
    try:
        async with container.session_factory() as session, session.begin():
            session.add(
                StaffUserORM(
                    id=uuid4(),
                    username=normalized,
                    display_name=display_name.strip(),
                    password_hash=Pbkdf2PasswordHasher().hash(password),
                    role=role,
                    is_active=True,
                )
            )
        print(f"Created staff account {normalized} with role {role}.")
        return 0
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
    staff_create = subparsers.add_parser("staff-create", help="provision one unique staff account")
    staff_create.add_argument("--username", required=True)
    staff_create.add_argument("--display-name", required=True)
    staff_create.add_argument("--role", required=True, choices=("staff_viewer", "staff_operator"))
    args = parser.parse_args()

    if args.command == "seed":
        return asyncio.run(_seed())
    if args.command == "ingest":
        return asyncio.run(_ingest(args.path, args.dry_run, args.report))
    if args.command == "staff-create":
        return asyncio.run(_create_staff(args.username, args.display_name, args.role))
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
