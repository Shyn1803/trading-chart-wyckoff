import asyncio
import json
import os
import time
from datetime import datetime, timezone
import httpx
import websockets
from app.models import Candle, INTERVALS


async def binance_bars(
    client: httpx.AsyncClient, timeframe: str, limit: int = 1000, end: int | None = None
) -> list[Candle]:
    params = {"symbol": "BTCUSDT", "interval": timeframe, "limit": min(limit, 1000)}
    if end:
        params["endTime"] = end * 1000 - 1
    errors = []
    for base in [
        os.getenv("BINANCE_BASE_URL", "https://data-api.binance.vision"),
        "https://api.binance.com",
    ]:
        try:
            response = await client.get(f"{base}/api/v3/klines", params=params)
            response.raise_for_status()
            rows = response.json()
            now = int(time.time() * 1000)
            return [
                Candle(
                    time=int(r[0]) // 1000,
                    open=float(r[1]),
                    high=float(r[2]),
                    low=float(r[3]),
                    close=float(r[4]),
                    volume=float(r[5]),
                    closed=int(r[6]) < now,
                )
                for r in rows
            ]
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as e:
            errors.append(type(e).__name__)
    raise RuntimeError("Binance unavailable: " + ", ".join(errors))


async def deriv_bars(
    timeframe: str, limit: int = 1000, end: int | None = None
) -> list[Candle]:
    url = os.getenv(
        "DERIV_WS_URL", "wss://api.derivws.com/trading/v1/options/ws/public"
    )
    # Public candle history; no login, account creation or trading requests.
    async with websockets.connect(
        url, open_timeout=12, close_timeout=2, max_size=4_000_000, proxy=None
    ) as ws:
        await ws.send(
            json.dumps(
                {
                    "ticks_history": "frxXAUUSD",
                    "end": end - 1 if end else "latest",
                    "count": min(limit, 1000),
                    "style": "candles",
                    "granularity": INTERVALS[timeframe],
                    "adjust_start_time": 1,
                }
            )
        )
        data = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
        if "error" in data:
            raise RuntimeError("Deriv: " + data["error"].get("code", "request failed"))
        now = int(time.time())
        return [
            Candle(
                time=int(r["epoch"]),
                open=float(r["open"]),
                high=float(r["high"]),
                low=float(r["low"]),
                close=float(r["close"]),
                volume=None,
                closed=int(r["epoch"]) + INTERVALS[timeframe] <= now,
            )
            for r in data.get("candles", [])
        ]


async def twelve_bars(
    client: httpx.AsyncClient, timeframe: str, limit: int = 1000, end: int | None = None
) -> list[Candle]:
    interval = {
        "1m": "1min",
        "5m": "5min",
        "15m": "15min",
        "30m": "30min",
        "1h": "1h",
        "4h": "4h",
        "1d": "1day",
    }[timeframe]
    params = {
        "symbol": "XAU/USD",
        "interval": interval,
        "outputsize": min(limit, 1000),
        "timezone": "UTC",
        "apikey": os.getenv("TWELVE_DATA_API_KEY", ""),
    }
    if end:
        params["end_date"] = datetime.fromtimestamp(end - 1, timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    response = await client.get("https://api.twelvedata.com/time_series", params=params)
    response.raise_for_status()
    data = response.json()
    if data.get("status") == "error":
        # Do not leak provider response strings that could contain credentials.
        raise RuntimeError(
            f"Twelve Data request denied ({data.get('code', 'unknown')})"
        )
    now = int(time.time())
    bars = []
    for r in reversed(data.get("values", [])):
        stamp = int(
            datetime.fromisoformat(r["datetime"])
            .replace(tzinfo=timezone.utc)
            .timestamp()
        )
        bars.append(
            Candle(
                time=stamp,
                open=float(r["open"]),
                high=float(r["high"]),
                low=float(r["low"]),
                close=float(r["close"]),
                volume=None,
                closed=stamp + INTERVALS[timeframe] <= now,
            )
        )
    return bars
