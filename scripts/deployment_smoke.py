"""Exercise public API journeys using only the synthetic demo session."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from uuid import uuid4


def request(
    base_url: str,
    path: str,
    token: str | None = None,
    session: str | None = None,
    data: dict | None = None,
):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        headers["X-Demo-Session-ID"] = str(session)
    body = None
    if data is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(data).encode()
    req = urllib.request.Request(f"{base_url}{path}", data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=40) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as error:
        payload = error.read()
        detail = payload.decode(errors="replace")[:500]
        raise RuntimeError(f"{path} returned HTTP {error.code}: {detail}") from error


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--skip-provider-chat",
        action="store_true",
        help="Skip model-backed chat/citation checks when no provider credential is configured.",
    )
    args = parser.parse_args()
    base_url = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
    token = os.getenv("DEMO_API_TOKEN", "")
    session = os.getenv("DEMO_SESSION_ID", "")
    if not token or not session:
        print("Set DEMO_API_TOKEN and DEMO_SESSION_ID in the environment or secret manager.")
        return 2

    checks: list[str] = []
    for path in ("/health/live", "/health/ready"):
        status, _ = request(base_url, path)
        assert status == 200
        checks.append(path)

    if not args.skip_provider_chat:
        status, policy = request(
            base_url,
            "/api/v1/chat",
            token,
            session,
            {"message": "What are your opening hours?"},
        )
        assert status == 200 and policy.get("citations")
        returned_ids = {str(item["chunk_id"]) for item in policy["citations"]}
        cited_ids = set(re.findall(r"\[chunk:([0-9a-fA-F-]{36})\]", policy["message"]))
        assert cited_ids and cited_ids.issubset(returned_ids)
        checks.append("chat citations")

        status, order = request(
            base_url,
            "/api/v1/chat",
            token,
            session,
            {"message": "Track order ORD-1001"},
        )
        assert status == 200 and "preparing" in order["message"].casefold()
    else:
        status, order = request(
            base_url,
            "/api/v1/tools/get_order_status",
            token,
            session,
            {"arguments": {"order_code": "ORD-1001"}},
        )
        assert status == 200 and order["data"]["status"] == "preparing"
    checks.append("owned order status")

    starts_at = (datetime.now(UTC) + timedelta(days=1200)).replace(
        hour=18, minute=0, second=0, microsecond=0
    )
    proposal_data = {
        "party_size": 1,
        "starts_at": starts_at.isoformat(),
        "idempotency_key": f"deployment-smoke-{uuid4().hex}",
    }
    status, rejected_proposal = request(
        base_url,
        "/api/v1/tools/propose_reservation",
        token,
        session,
        {"arguments": proposal_data},
    )
    assert status == 200
    rejected_id = rejected_proposal["data"]["id"]
    status, _ = request(
        base_url,
        f"/api/v1/actions/{rejected_id}/reject",
        token,
        session,
        {},
    )
    assert status == 204
    checks.append("rejected proposal")

    proposal_data["idempotency_key"] = f"deployment-smoke-{uuid4().hex}"
    status, confirmed_proposal = request(
        base_url,
        "/api/v1/tools/propose_reservation",
        token,
        session,
        {"arguments": proposal_data},
    )
    assert status == 200
    confirmed_id = confirmed_proposal["data"]["id"]
    status, confirmed = request(
        base_url,
        f"/api/v1/actions/{confirmed_id}/confirm",
        token,
        session,
        {},
    )
    assert status == 200 and confirmed.get("reservation_code")
    checks.append("confirmed proposal")

    status, handoff = request(
        base_url,
        "/api/v1/handoffs",
        token,
        session,
        {"reason": "other", "summary": "Deployment smoke synthetic handoff"},
    )
    assert status == 201 and handoff["status"] == "open"
    checks.append("human handoff")

    print("Deployment smoke passed:")
    for check in checks:
        print(f"- {check}")
    if args.skip_provider_chat:
        print("- chat citations: not run (provider chat check skipped)")
    print(
        "Synthetic reservation created for confirmed-proposal smoke: "
        f"{confirmed['reservation_code']}"
    )
    print("Remove that synthetic reservation and the smoke handoff after verification if needed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, RuntimeError, urllib.error.URLError) as error:
        print(f"Deployment smoke failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
