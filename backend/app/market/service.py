import asyncio
import os
import time
import httpx
from app.market.providers import binance_bars, deriv_bars, gold_volume, twelve_bars, yahoo_bars
from app.models import Candle, INTERVALS, SYMBOL_META, SYMBOLS, is_crypto
from app.storage import Storage
from app.market.streams import stream_candles


class MarketService:
    @staticmethod
    def source_for(symbol: str) -> str:
        meta = SYMBOL_META.get(symbol)
        if meta:
            if symbol == "XAUUSD" and os.getenv("TWELVE_DATA_API_KEY"):
                return "twelve-data"
            return meta["source"]
        return "binance" if is_crypto(symbol) else "deriv"

    @staticmethod
    def stream_status(
        candle: Candle, event_ms: int, seconds: int, now: int
    ) -> tuple[str, int]:
        event_sec = event_ms // 1000
        ref_now = max(now, event_sec) if event_sec <= now + 300 else now
        age = max(0, ref_now - (candle.time + seconds))
        event_age = max(0, now - event_sec)
        return (
            "delayed"
            if age > 180 or event_age > 90 or event_sec > now + 300
            else "live",
            max(age, event_age),
        )

    def __init__(self, storage: Storage):
        self.storage = storage
        self.client = httpx.AsyncClient(
            timeout=15, headers={"User-Agent": "WyckoffTerminal/1.0"}
        )
        self.cache: dict[tuple, dict] = {}
        self.locks: dict[tuple, asyncio.Lock] = {}
        self.streams: dict[tuple, asyncio.Task] = {}
        self.accessed: dict[tuple, float] = {}
        self.volumes: dict[tuple, tuple[float, dict[int, float]]] = {}

    @staticmethod
    def validate(symbol: str, timeframe: str):
        if symbol not in SYMBOLS or timeframe not in INTERVALS:
            raise ValueError("Unsupported symbol or timeframe")

    async def snapshot(
        self, symbol: str, timeframe: str, end: int | None = None, force: bool = False
    ) -> dict:
        self.validate(symbol, timeframe)
        key = (symbol, timeframe, end)
        if end is None:
            self.accessed[key] = time.monotonic()
        lock = self.locks.setdefault(key, asyncio.Lock())
        async with lock:
            now = int(time.time())
            cached = self.cache.get(key)
            ttl = (
                300
                if end
                else (
                    60 if symbol == "XAUUSD" and os.getenv("TWELVE_DATA_API_KEY") else 5
                )
            )
            if cached and not force and now - cached["received_at"] < ttl:
                return cached
            started = time.monotonic()
            source = self.source_for(symbol)
            try:
                if source == "binance":
                    bars = await binance_bars(self.client, timeframe, end=end, symbol=symbol)
                elif source == "twelve-data":
                    bars = await twelve_bars(self.client, timeframe, end=end)
                elif source == "yahoo":
                    bars = await yahoo_bars(self.client, timeframe, end=end, symbol=symbol)
                else:
                    bars = await deriv_bars(timeframe, end=end, symbol=symbol)
                bars = sorted({b.time: b for b in bars}.values(), key=lambda b: b.time)
                if not bars:
                    raise RuntimeError("Provider returned no candles")
                self.storage.save_bars(source, symbol, timeframe, bars)
                age = max(0, now - (bars[-1].time + INTERVALS[timeframe]))
                # Gold has exchange/broker session gaps; distinguish a current feed from its last bar.
                status = "historical" if end else "delayed" if age > 180 else "live"
                if not end and status == "live" and timeframe == "1m":
                    self.storage.observe(symbol, bars[-1].close, source)
                step = INTERVALS[timeframe]
                gaps = sum(b.time - a.time > step for a, b in zip(bars, bars[1:]))
                result = {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "source": source,
                    "status": status,
                    "received_at": now,
                    "server_time": max(now, bars[-1].time) if end is None and bars[-1].time - now <= 300 else now,
                    "latency_ms": round((time.monotonic() - started) * 1000),
                    "last_bar_age": age,
                    "volume_type": "exchange" if source in ("binance", "yahoo") else "unavailable",
                    "message": (
                        f"{symbol} Spot · volume tại Binance"
                        if source == "binance"
                        else f"Hợp đồng tham chiếu Yahoo Finance ({SYMBOLS.get(symbol, symbol)})"
                        if source == "yahoo"
                        else f"Giá tham chiếu Deriv ({SYMBOLS.get(symbol, symbol)})"
                    ),
                    "gap_count": gaps,
                    "bars": bars,
                    "error": None,
                    "transport": "REST polling / 5s"
                    if source == "binance"
                    else "WebSocket history / 5s"
                    if source == "deriv"
                    else "Yahoo REST / 15s"
                    if source == "yahoo"
                    else "REST / 60s",
                }
            except Exception as e:
                stored_source, bars = self.storage.load_bars(
                    symbol, timeframe, source=source, end=end
                )
                result = {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "source": stored_source or source,
                    "status": "stale" if bars else "unavailable",
                    "received_at": now,
                    "latency_ms": None,
                    "last_bar_age": max(0, now - bars[-1].time - INTERVALS[timeframe])
                    if bars
                    else None,
                    "volume_type": "exchange"
                    if stored_source == "binance"
                    else "unavailable",
                    "bars": bars,
                    "message": "Nguồn giá chưa kết nối; dữ liệu lưu cục bộ không phải realtime",
                    "gap_count": None,
                    "error": str(e)
                    if isinstance(e, RuntimeError)
                    else type(e).__name__,
                    "transport": "offline cache" if bars else "disconnected",
                }
            self.cache[key] = result
            if (
                end is None
                and source in ("binance", "deriv")
                and result["status"] == "live"
            ):
                task = self.streams.get(key)
                if task is None or task.done():
                    self.streams[key] = asyncio.create_task(self.follow(key, source))
            # Historical navigation cannot grow process memory without bound.
            if len(self.cache) > 100:
                oldest = min(self.cache, key=lambda k: self.cache[k]["received_at"])
                self.cache.pop(oldest, None)
                self.locks.pop(oldest, None)
            return result

    async def gold_volume(self, timeframe: str, end: int | None = None) -> dict[int, float]:
        """Volume tham khảo cho vàng; lỗi nguồn volume không làm hỏng giá."""
        key = (timeframe, end)
        cached = self.volumes.get(key)
        if cached and time.monotonic() - cached[0] < (300 if end else 20):
            return cached[1]
        try:
            volumes = await gold_volume(self.client, timeframe, end)
        except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError):
            volumes = cached[1] if cached else {}
        if len(self.volumes) > 50:
            self.volumes.clear()
        self.volumes[key] = (time.monotonic(), volumes)
        return volumes

    async def follow(self, key: tuple, source: str):
        delay = 1
        while time.monotonic() - self.accessed.get(key, 0) < 90:
            try:
                async for candle, event_ms in stream_candles(key[0], key[1], source):
                    if time.monotonic() - self.accessed.get(key, 0) >= 90:
                        return
                    current = self.cache.get(key)
                    if not current or current["source"] != source:
                        continue
                    bars = current["bars"]
                    if not bars or candle.time < bars[-1].time:
                        continue
                    if candle.time > bars[-1].time + INTERVALS[key[1]]:
                        # Drop the incomplete stream tail and make the next request backfill authority.
                        self.cache.pop(key, None)
                        break
                    if candle.time == bars[-1].time:
                        updated = bars[:-1] + [candle]
                    else:
                        updated = bars[:-1] + [
                            bars[-1].model_copy(update={"closed": True}),
                            candle,
                        ]
                    now = int(time.time())
                    status, age = self.stream_status(
                        candle, event_ms, INTERVALS[key[1]], now
                    )
                    self.cache[key] = {
                        **current,
                        "bars": updated[-1000:],
                        "received_at": now,
                        "server_time": event_ms // 1000,
                        "status": status,
                        "error": None,
                        "latency_ms": max(0, int(time.time() * 1000) - event_ms),
                        "last_bar_age": age,
                        "transport": "WebSocket · Binance kline"
                        if source == "binance"
                        else "WebSocket · Deriv OHLC",
                    }
                    self.storage.save_bars(source, key[0], key[1], updated[-2:])
                    if status == "live":
                        self.storage.observe(key[0], candle.close, source)
                    delay = 1
            except asyncio.CancelledError:
                raise
            except Exception:
                # REST fallback remains visible in transport; never fabricate ticks.
                current = self.cache.get(key)
                if current:
                    self.cache[key] = {
                        **current,
                        "received_at": 0,
                        "transport": "REST fallback · reconnecting",
                    }
            await asyncio.sleep(delay)
            delay = min(delay * 2, 20)

    async def close(self):
        for task in self.streams.values():
            task.cancel()
        await asyncio.gather(*self.streams.values(), return_exceptions=True)
        await self.client.aclose()
