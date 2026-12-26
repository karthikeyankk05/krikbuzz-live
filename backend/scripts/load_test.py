"""Connect many fans and measure delivery.

    python scripts/load_test.py ws://localhost:8000 --clients 50 --seconds 30

Latency = time received minus the ball's database timestamp, so it includes the commit.
Against a remote server it also includes any clock difference: keep both clocks synced.
"""
import argparse
import asyncio
import json
import statistics
import time
from datetime import datetime

import websockets


async def fan(url: str, seconds: float, latencies: list, seqs: list) -> None:
    async with websockets.connect(f"{url}/ws?matchId=demo") as socket:
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            try:
                message = json.loads(await asyncio.wait_for(socket.recv(), left))
            except TimeoutError:
                break
            if message["type"] == "ball":
                sent = datetime.fromisoformat(message["ball"]["created_at"]).timestamp()
                latencies.append((time.time() - sent) * 1000)
                seqs.append(message["seq"])


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()

    latencies: list[float] = []
    feeds = [[] for _ in range(args.clients)]
    await asyncio.gather(*(fan(args.url, args.seconds, latencies, feed) for feed in feeds))

    broken = sum(1 for f in feeds if not f or f != list(range(f[0], f[0] + len(f))))
    everyone = set().union(*map(set, feeds))
    # Balls at the very start or end may be missed by clients that joined or left a moment apart.
    inner = sorted(everyone)[1:-1]
    missing = sum(1 for f in feeds for s in inner if s not in set(f))
    print(f"clients={args.clients} balls={len(everyone)} deliveries={len(latencies)}")
    print(f"feeds_with_gaps_or_duplicates={broken} missing_inner_deliveries={missing}")
    if latencies:
        ordered = sorted(latencies)
        print(f"latency_ms p50={statistics.median(ordered):.0f} "
              f"p95={ordered[int(len(ordered) * 0.95)]:.0f} max={ordered[-1]:.0f}")
    if broken or missing or not latencies:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
