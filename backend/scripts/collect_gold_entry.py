"""Fetch resumable, month-sharded public Deriv XAUUSD history for entry research."""

import argparse
import asyncio
import json
from datetime import date, datetime, time, timezone
from pathlib import Path

from app.market.providers import deriv_bars
from app.models import INTERVALS

FRAMES = ("1m", "5m", "15m", "1h", "4h")


def months(start, end):
    while start < end:
        next_month = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
        boundary = min(next_month, end)
        yield start, boundary
        start = boundary


def epoch(day):
    return int(datetime.combine(day, time(), timezone.utc).timestamp())


async def capture(root, frame, start, end, requests):
    path = root / frame / f"{start}_{end}.json"
    if path.is_file():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    step = INTERVALS[frame]
    floor, cursor = epoch(start), epoch(end)
    rows = {}
    while cursor > floor:
        for attempt in range(5):
            try:
                async with requests:
                    bars = await deriv_bars(frame, 1000, cursor)
                break
            except (OSError, TimeoutError, RuntimeError):
                if attempt == 4:
                    raise
                await asyncio.sleep(2 ** attempt)
        aligned = [b for b in bars if b.closed and b.time % step == 0 and b.time + step <= cursor]
        if not aligned:
            raise ValueError(f"Deriv returned no closed aligned {frame} candles before {cursor}")
        for b in aligned:
            if b.time >= floor:
                rows[b.time] = b.model_dump()
        cursor = min(b.time for b in aligned)
    payload = dict(source="deriv", symbol="XAUUSD", timeframe=frame,
                   start=start.isoformat(), end=end.isoformat(), bars=[rows[k] for k in sorted(rows)])
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)
    print(frame, start, end, len(rows), flush=True)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2024, 11, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 12, 9))
    parser.add_argument("--output", type=Path, default=Path("data/study/gold-entry-two-years"))
    parser.add_argument("--parallel", type=int, default=10)
    args = parser.parse_args()
    requests = asyncio.Semaphore(args.parallel)
    jobs = [capture(args.output, frame, start, end, requests)
            for start, end in reversed(list(months(args.start, args.end))) for frame in FRAMES]
    results = await asyncio.gather(*jobs, return_exceptions=True)
    errors = [str(result) for result in results if isinstance(result, Exception)]
    if errors:
        raise SystemExit("; ".join(errors))


if __name__ == "__main__":
    asyncio.run(main())
