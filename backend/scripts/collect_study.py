"""Bounded public market history collection; raw files stay in ignored data/."""
import asyncio
import hashlib
import json
import argparse
from pathlib import Path
from datetime import datetime, timezone
import httpx
from app.market.providers import binance_bars, deriv_bars

ROOT = Path(__file__).resolve().parents[2]
END = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())


async def collect(symbol, pages=12, until=END, suffix=""):
    path = ROOT / "data/study" / f"{symbol}-15m{suffix}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows, receipts, end = {}, [], until
    async with httpx.AsyncClient(timeout=25) as client:
        for page in range(pages):
            error = None
            for attempt in range(3):
                try:
                    bars = await (binance_bars(client, "15m", 1000, end) if symbol == "BTCUSDT" else deriv_bars("15m", 1000, end))
                    error = None
                    break
                except Exception as exc:
                    error = type(exc).__name__ + ": " + str(exc)[:120]
                    await asyncio.sleep(1 + attempt)
            if error:
                receipts.append({"page": page, "error": error})
                break
            accepted = [b for b in bars if b.closed and b.time < end and b.time < END]
            if not accepted:
                receipts.append({"page": page, "returned": len(bars), "accepted": 0})
                break
            before = len(rows)
            for b in accepted:
                if b.time in rows and rows[b.time] != b.model_dump():
                    raise ValueError("Conflicting duplicate candle")
                rows[b.time] = b.model_dump()
            earliest = min(b.time for b in accepted)
            receipts.append({"page": page, "returned": len(bars), "accepted": len(accepted), "new": len(rows)-before,
                             "from": earliest, "to": max(b.time for b in accepted)})
            print(f"{symbol} page{page+1} bars={len(rows)} oldest={earliest}", flush=True)
            if earliest >= end or len(rows) == before:
                break
            end = earliest
            await asyncio.sleep(.25)
    payload = dict(symbol=symbol, source="binance" if symbol == "BTCUSDT" else "deriv",
                    timeframe="15m", requested_end_exclusive=until, bars=sorted(rows.values(), key=lambda b:b["time"]))
    encoded = (json.dumps(payload, separators=(",", ":"), sort_keys=True)+"\n").encode()
    path.write_bytes(encoded)
    bars = payload["bars"]
    return dict(symbol=symbol, source=payload["source"], file=str(path.relative_to(ROOT)).replace("\\", "/"),
                sha256=hashlib.sha256(encoded).hexdigest(), bars=len(bars), from_time=bars[0]["time"] if bars else None,
                to_time=bars[-1]["time"] if bars else None, pages=receipts,
                gap_intervals=sum(b["time"]-a["time"]>900 for a,b in zip(bars,bars[1:])),
                volume="exchange" if symbol == "BTCUSDT" else "unavailable")


async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--capture", action="store_true", help="Initial capture only; refuses to overwrite manifest")
    parser.add_argument("--warmup", action="store_true", help="Backfill context before frozen datasets without replacing their hashes")
    args=parser.parse_args()
    target=ROOT / "docs/verification/study-manifest.json"
    if target.exists():
        existing=json.loads(target.read_text())
        for d in existing["datasets"]:
            if hashlib.sha256((ROOT/d["file"]).read_bytes()).hexdigest()!=d["sha256"]:
                raise ValueError("Committed capture hash mismatch; no evidence was replaced")
        if args.capture:
            raise ValueError("Manifest already exists; initial capture refuses overwrite")
        if args.warmup and "warmup" not in existing:
            existing["warmup"]=await asyncio.gather(*(collect(d["symbol"],8,d["from_time"],"-warmup") for d in existing["datasets"]))
            target.write_text(json.dumps(existing,indent=2)+"\n",encoding="utf-8")
        else:
            for d in existing.get("warmup",[]):
                if hashlib.sha256((ROOT/d["file"]).read_bytes()).hexdigest()!=d["sha256"]:
                    raise ValueError("Warmup capture hash mismatch")
            print("Verified frozen capture hashes; no data replaced")
        return
    if not args.capture:
        raise ValueError("No frozen manifest; use --capture for initial acquisition")
    result = await asyncio.gather(collect("BTCUSDT"), collect("XAUUSD"))
    manifest = dict(collected_at=datetime.now(timezone.utc).isoformat(), end_exclusive=END,
                    note="Public historical reference candles; gaps retained, Gold closures not filled; pre-Dec1 excludes inspected Dec9 example.", datasets=result)
    target.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"datasets":[{k:v for k,v in r.items() if k!='pages'} for r in result]},indent=2))


if __name__ == "__main__":
    asyncio.run(main())
