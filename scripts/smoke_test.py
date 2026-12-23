"""Check local API liveness and truthful database-backed readiness."""

import os
import sys
import urllib.error
import urllib.request


def get_status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main() -> int:
    base_url = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
    live_status = get_status(f"{base_url}/health/live")
    ready_status = get_status(f"{base_url}/health/ready")
    print(f"liveness HTTP status: {live_status}")
    print(f"readiness HTTP status: {ready_status}")
    return 0 if live_status == 200 and ready_status == 200 else 1


if __name__ == "__main__":
    sys.exit(main())
