"""Public read-only upstream streams. REST/history remains the reconnect authority."""

import asyncio
import json
import os
import time
from collections.abc import AsyncIterator
import websockets
from app.models import Candle, INTERVALS, SYMBOL_META


def parse_binance(data: dict) -> tuple[Candle, int] | None:
    k = data.get("k")
    if not k:
        return None
    return Candle(
        time=int(k["t"]) // 1000,
        open=float(k["o"]),
        high=float(k["h"]),
        low=float(k["l"]),
        close=float(k["c"]),
        volume=float(k["v"]),
        closed=bool(k["x"]),
    ), int(data.get("E", time.time() * 1000))


def parse_deriv(data: dict, seconds: int) -> tuple[Candle, int] | None:
    ohlc = data.get("ohlc")
    if not ohlc:
        return None
    stamp = int(ohlc["open_time"])
    epoch = int(ohlc["epoch"])
    return Candle(
        time=stamp,
        open=float(ohlc["open"]),
        high=float(ohlc["high"]),
        low=float(ohlc["low"]),
        close=float(ohlc["close"]),
        volume=None,
        closed=stamp + seconds <= epoch,
    ), epoch * 1000


async def stream_candles(
    symbol: str, timeframe: str, source: str
) -> AsyncIterator[tuple[Candle, int]]:
    if source == "binance":
        url = f"wss://data-stream.binance.vision/ws/{symbol.lower()}@kline_{timeframe}"
    elif source == "deriv":
        url = os.getenv(
            "DERIV_WS_URL", "wss://api.derivws.com/trading/v1/options/ws/public"
        )
    else:
        return
    async with websockets.connect(
        url,
        open_timeout=12,
        close_timeout=2,
        proxy=None,
        max_size=4_000_000,
        ping_interval=20,
    ) as ws:
        if source == "deriv":
            upstream = SYMBOL_META.get(symbol, {}).get("upstream", "frxXAUUSD")
            await ws.send(
                json.dumps(
                    {
                        "ticks_history": upstream,
                        "end": "latest",
                        "count": 2,
                        "style": "candles",
                        "granularity": INTERVALS[timeframe],
                        "subscribe": 1,
                    }
                )
            )
        while True:
            packet = json.loads(await asyncio.wait_for(ws.recv(), timeout=35))
            if "error" in packet:
                raise RuntimeError("Upstream subscription rejected")
            result = (
                parse_binance(packet)
                if source == "binance"
                else parse_deriv(packet, INTERVALS[timeframe])
            )
            if result:
                yield result
