import argparse
import sys

import requests


def check(name: str, condition: bool, detail: str) -> tuple[bool, str]:
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}: {detail}")
    return condition, name


def main():
    parser = argparse.ArgumentParser(description="Smoke test a deployed Clause backend")
    parser.add_argument("--base-url", required=True, help="Backend base URL, e.g. https://api.example.com")
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    failures = []

    health = requests.get(f"{base_url}/health", timeout=20)
    ok, _ = check("health", health.status_code == 200, f"status_code={health.status_code}")
    if not ok:
        failures.append("health")

    live = requests.get(f"{base_url}/health/live", timeout=20)
    ok, _ = check("health/live", live.status_code == 200, f"status_code={live.status_code}")
    if not ok:
        failures.append("health/live")

    ready = requests.get(f"{base_url}/health/ready", timeout=30)
    ready_payload = ready.json()
    ok, _ = check(
        "health/ready",
        ready.status_code in {200, 503},
        f"status_code={ready.status_code} overall={ready_payload.get('status')}",
    )
    if not ok:
        failures.append("health/ready")

    ai = requests.get(f"{base_url}/api/ai/overview", timeout=20)
    ok, _ = check("api/ai/overview", ai.status_code == 200, f"status_code={ai.status_code}")
    if not ok:
        failures.append("api/ai/overview")

    if failures:
        print("\nSmoke test failed:", ", ".join(failures))
        sys.exit(1)

    print("\nSmoke test passed.")


if __name__ == "__main__":
    main()
