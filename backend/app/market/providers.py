import asyncio
import json
import os
import time
from datetime import datetime, timezone
import httpx
import websockets
from app.models import Candle, INTERVALS, SYMBOL_META


def _deriv_history_candles(rows: list[dict], seconds: int, now: int) -> list[Candle]:
    """Drop partial history boundary bars whose epoch is not a candle open.

    Deriv can return an off-grid first row when a history request starts in the
    middle of a candle. Persisting it as a full bar creates a second, short bar
    next to the regular candle and can distort next-open backtests.
    """
    return [
        Candle(
            time=stamp,
            open=float(r["open"]),
            high=float(r["high"]),
            low=float(r["low"]),
            close=float(r["close"]),
            volume=None,
            closed=stamp + seconds <= now,
        )
        for r in rows
        if (stamp := int(r["epoch"])) % seconds == 0
    ]


async def binance_bars(
    client: httpx.AsyncClient,
    timeframe: str,
    limit: int = 1000,
    end: int | None = None,
    symbol: str = "BTCUSDT",
) -> list[Candle]:
    upstream = SYMBOL_META.get(symbol, {}).get("upstream", symbol)
    params = {"symbol": upstream, "interval": timeframe, "limit": min(limit, 1000)}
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
    timeframe: str,
    limit: int = 1000,
    end: int | None = None,
    symbol: str = "XAUUSD",
) -> list[Candle]:
    url = os.getenv(
        "DERIV_WS_URL", "wss://api.derivws.com/trading/v1/options/ws/public"
    )
    upstream = SYMBOL_META.get(symbol, {}).get("upstream", "frxXAUUSD")
    # Public candle history; no login, account creation or trading requests.
    async with websockets.connect(
        url, open_timeout=12, close_timeout=2, max_size=4_000_000, proxy=None
    ) as ws:
        await ws.send(
            json.dumps(
                {
                    "ticks_history": upstream,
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
        return _deriv_history_candles(data.get("candles", []), INTERVALS[timeframe], now)


async def yahoo_bars(
    client: httpx.AsyncClient,
    timeframe: str,
    limit: int = 1000,
    end: int | None = None,
    symbol: str = "WTIUSD",
) -> list[Candle]:
    """Lấy dữ liệu nến công khai từ Yahoo Finance (dùng cho dầu WTI/Brent)."""
    upstream = SYMBOL_META.get(symbol, {}).get("upstream", symbol)
    resample_4h = timeframe == "4h"
    y_interval = "1h" if resample_4h else timeframe
    span_seconds = {
        "1m": 7 * 86400,
        "5m": 30 * 86400,
        "15m": 58 * 86400,
        "30m": 58 * 86400,
        "1h": 180 * 86400,
        "1d": 730 * 86400,
    }[y_interval]
    now = int(time.time())
    period2 = (end - 1) if end else now
    period1 = max(1, period2 - span_seconds)
    params = {"interval": y_interval, "period1": period1, "period2": period2}
    headers = {"User-Agent": "Mozilla/5.0"}
    errors = []
    for host in ("https://query1.finance.yahoo.com", "https://query2.finance.yahoo.com"):
        try:
            response = await client.get(
                f"{host}/v8/finance/chart/{upstream}", params=params, headers=headers
            )
            response.raise_for_status()
            payload = response.json()
            result = (payload.get("chart", {}).get("result") or [None])[0]
            if not result:
                raise ValueError("empty result")
            stamps = result.get("timestamp") or []
            quote = (result.get("indicators", {}).get("quote") or [{}])[0]
            opens = quote.get("open") or []
            highs = quote.get("high") or []
            lows = quote.get("low") or []
            closes = quote.get("close") or []
            vols = quote.get("volume") or []
            step = INTERVALS[y_interval]
            raw: list[Candle] = []
            for t, o, h, l, c, v in zip(stamps, opens, highs, lows, closes, vols):
                if None in (t, o, h, l, c):
                    continue
                fo, fh, fl, fc = float(o), float(h), float(l), float(c)
                if min(fo, fh, fl, fc) <= 0:
                    continue
                fh = max(fh, fo, fc)
                fl = min(fl, fo, fc)
                fv = float(v) if v is not None and float(v) >= 0 else None
                ts = int(t)
                raw.append(
                    Candle(
                        time=ts,
                        open=fo,
                        high=fh,
                        low=fl,
                        close=fc,
                        volume=fv,
                        closed=ts + step <= now,
                    )
                )
            if resample_4h:
                groups: dict[int, list[Candle]] = {}
                for bar in raw:
                    groups.setdefault(bar.time // 14400 * 14400, []).append(bar)
                out: list[Candle] = []
                for start_t, gbars in sorted(groups.items()):
                    vol_vals = [b.volume for b in gbars if b.volume is not None]
                    out.append(
                        Candle(
                            time=start_t,
                            open=gbars[0].open,
                            high=max(b.high for b in gbars),
                            low=min(b.low for b in gbars),
                            close=gbars[-1].close,
                            volume=sum(vol_vals) if vol_vals else None,
                            closed=start_t + 14400 <= now,
                        )
                    )
                return out[-min(limit, 1000):]
            return raw[-min(limit, 1000):]
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as e:
            errors.append(type(e).__name__)
    raise RuntimeError("Yahoo Finance unavailable: " + ", ".join(errors))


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


GOLD_VOLUME_URL = "https://fapi.binance.com/fapi/v1/klines"


async def gold_volume(
    client: httpx.AsyncClient, timeframe: str, end: int | None = None
) -> dict[int, float]:
    """Khối lượng khớp của hợp đồng XAUUSDT trên Binance Futures, theo giờ mở nến."""
    url = os.getenv("GOLD_VOLUME_URL", GOLD_VOLUME_URL)
    if not url:
        return {}
    params = {"symbol": "XAUUSDT", "interval": timeframe, "limit": 1000}
    if end:
        params["endTime"] = end * 1000 - 1
    response = await client.get(url, params=params)
    response.raise_for_status()
    return {int(r[0]) // 1000: float(r[5]) for r in response.json()}
