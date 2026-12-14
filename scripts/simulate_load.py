"""Safe local load & latency probe script for SRE practice labs.

Usage:
    python scripts/simulate_load.py --url http://127.0.0.1:8000/health --requests 100 --concurrency 10
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from urllib.parse import urlparse

import httpx


def _send_one(client: httpx.Client, url: str) -> tuple[int, float]:
    start = time.perf_counter()
    try:
        resp = client.get(url, timeout=10.0)
        return resp.status_code, (time.perf_counter() - start) * 1000.0
    except Exception:
        return 0, (time.perf_counter() - start) * 1000.0


def main() -> None:
    parser = argparse.ArgumentParser(description="Safe local SRE load generator")
    parser.add_argument("--url", default="http://127.0.0.1:8000/health")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    args = parser.parse_args()

    host = urlparse(args.url).hostname or ""
    if host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Safety check: simulate_load.py only allows localhost / 127.0.0.1 targets.")

    status_counts: Counter[int] = Counter()
    latencies: list[float] = []

    t0 = time.perf_counter()
    with httpx.Client() as client:
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            futures = [pool.submit(_send_one, client, args.url) for _ in range(args.requests)]
            for fut in as_completed(futures):
                code, ms = fut.result()
                status_counts[code] += 1
                latencies.append(ms)

    elapsed = time.perf_counter() - t0
    latencies.sort()
    p50 = latencies[int(0.50 * len(latencies))] if latencies else 0.0
    p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))] if latencies else 0.0

    print(f"Target:      {args.url}")
    print(f"Requests:    {args.requests} (concurrency={args.concurrency}) in {elapsed:.2f}s")
    print(f"Throughput:  {args.requests / max(elapsed, 0.001):.1f} req/s")
    print(f"Latency p50: {p50:.1f} ms | p95: {p95:.1f} ms")
    print(f"Statuses:    {dict(status_counts)}")


if __name__ == "__main__":
    main()
