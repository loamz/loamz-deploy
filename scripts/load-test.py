#!/usr/bin/env python3
"""Measure pipeline and workflow list requests and model-free workflow admission."""

from __future__ import annotations

import argparse
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(url: str, token: str, body: dict | None = None) -> object:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    with build_opener(NoRedirects()).open(Request(url, data=data, headers=headers), timeout=10) as reply:
        return json.load(reply)


def percentile(samples: list[float], p: float) -> float:
    ordered = sorted(samples)
    return ordered[math.ceil(len(ordered) * p) - 1]


def is_model_free(definition: object) -> bool:
    if not isinstance(definition, dict):
        return False
    steps = definition.get("steps")
    return isinstance(steps, list) and bool(steps) and all(
        isinstance(step, dict) and step.get("kind") in {"set", "branch"} for step in steps
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--agents-prefix", default="/agents-api")
    parser.add_argument("--token", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--people", type=int, default=4)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--max-p95-ms", type=float, required=True)
    parser.add_argument("--max-p99-ms", type=float, required=True)
    parser.add_argument("--max-errors", type=int, default=0)
    args = parser.parse_args()
    if not (1 <= args.people <= 100 and 1 <= args.rounds <= 100):
        parser.error("--people and --rounds must each be between 1 and 100")
    if any(not math.isfinite(n) or n <= 0 for n in (args.max_p95_ms, args.max_p99_ms)) or args.max_errors < 0:
        parser.error("latency thresholds must be positive and --max-errors must be nonnegative")

    base = args.base_url.rstrip("/")
    origin = urlsplit(base)
    if (origin.scheme != "https" and not (origin.scheme == "http" and origin.hostname in {"localhost", "127.0.0.1", "::1"})) or not origin.hostname or origin.username or origin.password or origin.query or origin.fragment:
        parser.error("--base-url must be HTTPS, or HTTP on loopback, without credentials, query or fragment")
    prefix = args.agents_prefix.strip("/")
    workflows = f"{base}{'/' + prefix if prefix else ''}/api/v1/workflows"
    workflow = f"{workflows}/{quote(args.workflow, safe='')}"
    pipelines = f"{base}/api/v1/workspaces/{quote(args.workspace, safe='')}/pipelines"

    try:
        versions = request(f"{workflow}/versions", args.token)
        items = versions.get("items") if isinstance(versions, dict) else None
        latest = items[0] if isinstance(items, list) and items else None
        if not isinstance(latest, dict) or not is_model_free(latest.get("definition")) or type(latest.get("version")) is not int:
            parser.exit(2, "The latest published workflow must contain only set or branch steps.\n")
        version = latest["version"]
    except (URLError, OSError, ValueError):
        parser.exit(2, "Could not read the workflow's published definition.\n")

    operations = (
        ("list pipelines", pipelines, None),
        ("list workflows", workflows, None),
        ("start workflow", f"{workflow}/runs", {"version": version}),
    )

    def person(_: int) -> list[tuple[str, float, bool]]:
        measurements = []
        for _ in range(args.rounds):
            for name, url, body in operations:
                start = time.perf_counter()
                try:
                    request(url, args.token, body)
                    failed = False
                except (URLError, OSError, ValueError):
                    failed = True
                measurements.append((name, (time.perf_counter() - start) * 1000, failed))
        return measurements

    with ThreadPoolExecutor(max_workers=args.people) as workers:
        results = [sample for batch in workers.map(person, range(args.people)) for sample in batch]
    errors = sum(failed for _, _, failed in results)
    over = False
    for name, _, _ in operations:
        samples = [ms for operation, ms, _ in results if operation == name]
        p50, p95, p99 = (percentile(samples, p) for p in (0.50, 0.95, 0.99))
        failures = sum(failed for operation, _, failed in results if operation == name)
        print(f"{name}: p50={p50:.1f} ms p95={p95:.1f} ms p99={p99:.1f} ms errors={failures}")
        over |= p95 > args.max_p95_ms or p99 > args.max_p99_ms
    print(f"total errors={errors}")
    return int(over or errors > args.max_errors)


if __name__ == "__main__":
    raise SystemExit(main())
