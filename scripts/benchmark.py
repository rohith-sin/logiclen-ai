"""Measures how fast a LogicLens server answers. Uses only Python's standard library.

    python scripts/benchmark.py https://your-preview.vercel.app
    python scripts/benchmark.py https://your-preview.vercel.app --paid   # about 0.60 rupees

For a private preview, put its automation bypass secret in VERCEL_AUTOMATION_BYPASS_SECRET.
Run it once after the site has been idle, to see the slow first answer.
"""

import argparse
import json
import os
import statistics
import time
import urllib.error
import urllib.request
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "frontend" / "src"
LOGIC = json.loads((SRC / "fixtures" / "example-logic.json").read_text(encoding="utf-8"))
CODE = (SRC / "content.ts").read_text(encoding="utf-8").split("code: `")[1].split("`")[0]


def request(base: str, path: str, body: dict | None = None) -> tuple[float, int, int]:
    """Seconds, status and size of one answer."""
    headers = {"Content-Type": "application/json", "User-Agent": "logiclens-benchmark"}
    if secret := os.environ.get("VERCEL_AUTOMATION_BYPASS_SECRET"):
        headers["x-vercel-protection-bypass"] = secret
    data = json.dumps(body).encode() if body else None
    call = urllib.request.Request(base + path, data, headers)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(call, timeout=90) as answer:
            size, status = len(answer.read()), answer.status
    except urllib.error.HTTPError as error:
        size, status = len(error.read()), error.code
    return time.perf_counter() - start, status, size


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    options.add_argument("base", help="address of the server")
    options.add_argument("--paid", action="store_true", help="also call Sarvam, once each")
    options.add_argument("--rounds", type=int, default=5)
    chosen = options.parse_args()
    base = chosen.base.rstrip("/")

    def body(code: str = CODE, **more) -> dict:
        return {"intended_algorithm": LOGIC, "code": code, "confirmed": True, **more}

    def show(name: str, runs: list[tuple[float, int, int]]) -> None:
        times = [seconds for seconds, _, _ in runs]
        print(
            f"{name:<34}{statistics.median(times):>8.2f} s{max(times):>8.2f} s"
            f"{max(size for *_, size in runs) / 1024:>8.0f} KB   {sorted({s for _, s, _ in runs})}"
        )

    print(f"{'':<34}{'median':>10}{'slowest':>10}{'size':>11}   status")
    show("First answer", [request(base, "/api/v1/health")])
    rounds = range(chosen.rounds)
    stamp = time.time_ns()
    show("Health", [request(base, "/api/v1/health") for _ in rounds])
    # A comment makes each program new, so the server cannot reuse an earlier report.
    fresh = [body(f"{CODE}\n// {stamp} {number}") for number in rounds]
    show("Comparison, new", [request(base, "/api/v1/compare", one) for one in fresh])
    show("Comparison, again", [request(base, "/api/v1/compare", fresh[-1]) for _ in rounds])
    replayed = body(input={"a": [3, 5, 2, 9]})
    show("Replay", [request(base, "/api/v1/replay", replayed) for _ in rounds])
    if chosen.paid:
        said = "First element is max. From index 1 to n-1, if an element is greater than max, update max. Print max."
        show("Read an explanation (Sarvam)", [request(base, "/api/v1/intent", {"explanation": said})])
        show("Likely reason (Sarvam)", [request(base, "/api/v1/misconceptions", body(explanation=said))])
        spoken = body(kind="implementation", language="te-IN")
        show("Spoken in Telugu (Sarvam)", [request(base, "/api/v1/feedback", spoken)])


if __name__ == "__main__":
    main()
