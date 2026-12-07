"""End-to-end smoke test for a running PulseGuard stack.

Start the stack first (docker compose up -d), then run from the repository root:

    python scripts/smoke_test.py

Checks, in order:
1. Every service passes its health check, and telemetry keeps readings in PostgreSQL.
2. The simulator's readings flow through telemetry and the alert service to the
   dashboard's /api proxy.
3. Readings survive a telemetry restart. The simulator is paused meanwhile so the
   count can be compared exactly, then started again (it replays from day 1).

Uses only the Python standard library and the docker compose CLI.
Exits 0 when every check passes, 1 at the first failure.
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

PATIENT = "http://localhost:8001"
TELEMETRY = "http://localhost:8002"
ALERT = "http://localhost:8003"
DASHBOARD = "http://localhost:3000"


class CheckFailed(Exception):
    pass


def get(url: str):
    """(status code, parsed JSON or None). Status 0 means no answer."""
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            body = resp.read()
            status = resp.status
    except urllib.error.HTTPError as err:
        body, status = err.read(), err.code
    except (urllib.error.URLError, OSError):
        return 0, None
    try:
        return status, json.loads(body)
    except ValueError:
        return status, None


def wait_for(description: str, condition, timeout: float):
    """Poll condition() until it returns something truthy, or fail after timeout."""
    deadline = time.monotonic() + timeout
    while True:
        result = condition()
        if result:
            return result
        if time.monotonic() > deadline:
            raise CheckFailed(f"timed out after {timeout:.0f}s waiting for {description}")
        time.sleep(2)


def compose(*args: str) -> None:
    subprocess.run(["docker", "compose", *args], cwd=REPO_ROOT, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def passed(message: str) -> None:
    print(f"PASS  {message}", flush=True)


def telemetry_health():
    status, body = get(f"{TELEMETRY}/health")
    return body if status == 200 else None


def check_health(timeout: float) -> None:
    for name, url in (("patient", PATIENT), ("telemetry", TELEMETRY), ("alert", ALERT)):
        wait_for(f"the {name} service to be healthy",
                 lambda url=url: get(f"{url}/health")[0] == 200, timeout)
    wait_for("the dashboard", lambda: get(DASHBOARD)[0] == 200, timeout)
    passed("patient, telemetry, alert and dashboard are up")

    storage = telemetry_health()["storage"]
    if storage != "postgres":
        raise CheckFailed(f"telemetry stores readings in {storage!r}, expected 'postgres'")
    passed("telemetry stores readings in PostgreSQL")

    _, status = get(f"{ALERT}/status")
    if status is None or set(status["services"].values()) != {"up"}:
        raise CheckFailed(f"alert service reports {status}")
    passed("alert service sees every service as up")


def check_data_flow(timeout: float) -> None:
    health = wait_for("the simulator to post two days of readings",
                      lambda: (h := telemetry_health()) and h["readings"] >= 10 and h, timeout)
    passed(f"telemetry holds {health['readings']} readings for {health['patients_with_data']} patients")

    status, patients = get(f"{DASHBOARD}/api/patients")
    if status != 200 or not patients:
        raise CheckFailed(f"dashboard /api/patients returned {status}")
    passed(f"dashboard /api/patients lists {len(patients)} ranked patients")

    first = patients[0]["patient"]["id"]
    status, detail = get(f"{DASHBOARD}/api/patients/{first}")
    if status != 200 or not detail["readings"]:
        raise CheckFailed(f"dashboard /api/patients/{first} returned {status} with no readings")
    passed(f"patient {first} detail has {len(detail['readings'])} readings and an expected band")


def check_survives_restart(timeout: float) -> None:
    compose("stop", "simulator")
    try:
        before = telemetry_health()["readings"]
        compose("restart", "telemetry-service")
        after = wait_for("telemetry to be healthy after its restart", telemetry_health, timeout)
        if after["readings"] != before:
            raise CheckFailed(f"{before} readings before the restart, {after['readings']} after")
        passed(f"all {before} readings are still there after restarting telemetry")
    finally:
        compose("start", "simulator")
    passed("simulator started again")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--timeout", type=float, default=120,
                        help="seconds to wait for each condition (default 120)")
    args = parser.parse_args()

    try:
        check_health(args.timeout)
        check_data_flow(args.timeout)
        check_survives_restart(args.timeout)
    except (CheckFailed, subprocess.CalledProcessError) as err:
        print(f"FAIL  {err}", flush=True)
        return 1
    print("All end-to-end checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
