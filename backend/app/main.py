import asyncio
import time
import json
from pathlib import Path
from urllib.parse import urlsplit
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from app.analysis.engine import analyze, VERSION
from app.analysis import candle_patterns, gold_breakout, smc_forecast, trendlines, zones
from app.analysis.backtest import SIMULATOR_VERSION
from app.analysis.research import evaluate
from app.analysis.policy import policy_manifest
from app.market.service import MarketService
from app.models import SYMBOLS, SYMBOL_META, INTERVALS, AlertRequest, BacktestRequest, ReplayRequest, Strategy, is_crypto, is_price_action_symbol
from app.storage import Storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.storage = Storage()
    app.state.market = MarketService(app.state.storage)

    async def monitor():
        # Keeps persisted price alerts active when no browser is open.
        while True:
            symbols = {
                a["symbol"]
                for a in app.state.storage.alerts()
                if a["triggered"] is None
            }
            for symbol in symbols:
                try:
                    await app.state.market.snapshot(symbol, "1m")
                except Exception:
                    pass
            await asyncio.sleep(10)

    task = asyncio.create_task(monitor())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await app.state.market.close()
    app.state.storage.close()


app = FastAPI(title="Wyckoff Terminal", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


def validate(symbol: str, timeframe: str):
    try:
        MarketService.validate(symbol, timeframe)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": "1.0.0",
        "engine": VERSION,
        "execution_model": SIMULATOR_VERSION,
        "execution_enabled": False,
        "time": int(time.time()),
    }


@app.get("/api/markets")
def markets():
    return {
        "symbols": [
            {
                "symbol": s,
                "name": n,
                "category": SYMBOL_META[s]["category"],
                "source": SYMBOL_META[s]["source"],
                "decimals": SYMBOL_META[s]["decimals"],
                "product": "spot" if is_crypto(s) else "price-action-reference",
            }
            for s, n in SYMBOLS.items()
        ],
        "timeframes": list(INTERVALS),
        "execution_enabled": False,
    }


async def daily_context(symbol: str, strategy: str, end: int | None = None):
    """Nến ngày cho xu hướng/mốc ngày trước; cửa sổ chart ngắn không đủ 50 ngày."""
    if strategy != gold_breakout.STRATEGY or not is_price_action_symbol(symbol):
        return None
    return (await app.state.market.snapshot(symbol, "1d", end))["bars"] or None


def with_volume(bars, strategy: str, volumes: dict):
    """Chỉ luật dời SL của gold-breakout cần volume tham khảo; chiến lược khác giữ nến gốc."""
    if strategy != gold_breakout.STRATEGY or not volumes:
        return bars
    return [b.model_copy(update={"volume": volumes.get(b.time, b.volume)}) for b in bars]


async def patterns_for(bars, symbol: str, timeframe: str, source: str, daily=None, volumes=None):
    return await asyncio.to_thread(candle_patterns.detect, bars, symbol, timeframe, source, daily, volumes)


async def chart_payload(
    symbol: str, timeframe: str, end: int | None = None, replay_index: int | None = None,
    strategy: str = "legacy",
):
    validate(symbol, timeframe)
    snap = await app.state.market.snapshot(symbol, timeframe, end)
    bars = snap["bars"]
    if replay_index is not None:
        bars = [b for b in bars if b.closed][:replay_index]
    daily = bars if timeframe == "1d" else await daily_context(symbol, strategy, end)
    volumes = await app.state.market.gold_volume(timeframe, end) if symbol == "XAUUSD" else {}
    analysis = await asyncio.to_thread(
        analyze, with_volume(bars, strategy, volumes), symbol, timeframe, snap["source"], False, strategy,
        daily=daily,
    )
    analysis["patterns"] = await patterns_for(bars, symbol, timeframe, snap["source"], daily, volumes)
    analysis["zones"] = zones.detect(bars, symbol, timeframe, daily)
    analysis["trendlines"] = trendlines.detect(bars, symbol, timeframe)
    analysis["shape"] = trendlines.shape(bars, symbol, timeframe)
    if "forecasts" not in analysis:
        analysis["forecasts"] = await asyncio.to_thread(smc_forecast.build_smc_forecasts, bars, symbol, timeframe, daily=daily)
    if snap["status"] in ("stale", "unavailable", "delayed"):
        analysis["summary"]["trade_gate"] = "blocked"
        for p in analysis["plans"]:
            if p["status"] == "confirmed":
                p["status"] = "data_paused"
    else:
        analysis["summary"]["trade_gate"] = "experimental" if strategy != "legacy" else "ready"
    if replay_index is None and end is None and snap["status"] == "live":
        app.state.storage.record_signals(analysis["plans"])
    # Ngoài luật dời SL ở trên, luật Wyckoff và tín hiệu không dùng volume của sàn khác.
    shown = [b.model_dump() for b in bars]
    if volumes and any(b["time"] in volumes for b in shown):
        for b in shown:
            b["volume"] = volumes.get(b["time"], b["volume"])
        snap = snap | {"volume_type": "proxy", "message": "Giá tham chiếu · volume tham khảo từ Binance XAUUSDT"}
    return {
        **snap,
        "strategy": strategy,
        "bars": shown,
        "analysis": analysis,
        "replay": replay_index is not None,
    }


@app.get("/api/chart")
async def chart(
    symbol: str = "BTCUSDT",
    timeframe: str = "15m",
    end: int | None = Query(None, gt=0),
    replay_index: int | None = Query(None, ge=1, le=1000),
    strategy: Strategy = "legacy",
):
    return await chart_payload(symbol, timeframe, end, replay_index, strategy)


@app.get("/api/algorithm")
async def algorithm():
    receipt=Path(__file__).parent/"analysis/study_receipt.json"
    return {"engine":VERSION,"execution_model":SIMULATOR_VERSION,"policy":policy_manifest(),
            "validation":json.loads(receipt.read_text(encoding="utf-8")) if receipt.exists() else None}


@app.get("/api/context")
async def context(symbol: str = "BTCUSDT", strategy: Strategy = "legacy"):
    validate(symbol, "1h")

    async def one(tf):
        snap = await app.state.market.snapshot(symbol, tf)
        daily = await daily_context(symbol, strategy)
        analysis = await asyncio.to_thread(
            analyze, snap["bars"], symbol, tf, snap["source"], False, strategy, daily=daily
        )
        return {
            "timeframe": tf,
            "source": snap["source"],
            "status": snap["status"],
            **analysis["summary"],
        }

    return await asyncio.gather(*(one(tf) for tf in ("15m", "1h", "4h")))


@app.post("/api/backtest")
async def backtest(req: BacktestRequest):
    validate(req.symbol, req.timeframe)
    snap = await app.state.market.snapshot(req.symbol, req.timeframe)
    if len(snap["bars"]) < 50:
        raise HTTPException(409, "Không đủ dữ liệu để backtest")
    daily = await daily_context(req.symbol, req.strategy)
    volumes = await app.state.market.gold_volume(req.timeframe) if req.symbol == "XAUUSD" else {}
    analysis = await asyncio.to_thread(
        analyze, with_volume(snap["bars"], req.strategy, volumes), req.symbol, req.timeframe, snap["source"], True,
        req.strategy, daily=daily,
    )
    if req.strategy == gold_breakout.STRATEGY:
        result = gold_breakout.report(analysis["plans"])
    else:
        gold_reference = req.strategy in ("gold-retest", "gold-entry")
        fixed_spread = gold_reference or req.strategy == "confirmed-retest"
        result = await asyncio.to_thread(
            evaluate,
            analysis["plans"],
            snap["bars"],
            0 if fixed_spread else req.fee_bps,
            0 if fixed_spread else req.slippage_bps,
            60 if gold_reference else req.min_score,
            tune_score=not gold_reference,
        )
    return {
        **result,
        "source": snap["source"],
        "symbol": req.symbol,
        "timeframe": req.timeframe,
        "bars": len(snap["bars"]),
        "from": snap["bars"][0].time,
        "to": snap["bars"][-1].time,
        "engine": analysis["version"],
        "strategy": req.strategy,
        "scope": "Toàn bộ kế hoạch trong cửa sổ tối đa 1.000 nến đã tải; chưa phải toàn bộ lịch sử thị trường",
    }


@app.post("/api/replay")
async def replay(req: ReplayRequest):
    validate(req.symbol, req.timeframe)
    bars = [b for b in req.bars if b.closed][: req.index]
    if any(a.time >= b.time for a, b in zip(bars, bars[1:])):
        raise HTTPException(422, "Replay bars must be strictly chronological")
    volumes = {}
    if req.symbol == "XAUUSD":
        # Nến replay mang volume tham khảo; tách ra để phân tích giống hệt lúc live.
        volumes = {b.time: b.volume for b in bars if b.volume is not None}
        bars = [b.model_copy(update={"volume": None}) for b in bars]
    daily = await daily_context(req.symbol, req.strategy)
    analysis = await asyncio.to_thread(
        analyze, with_volume(bars, req.strategy, volumes), req.symbol, req.timeframe, req.source, False,
        req.strategy, daily=daily,
    )
    analysis["patterns"] = await patterns_for(bars, req.symbol, req.timeframe, req.source, daily, volumes)
    analysis["zones"] = zones.detect(bars, req.symbol, req.timeframe, daily)
    analysis["trendlines"] = trendlines.detect(bars, req.symbol, req.timeframe)
    analysis["shape"] = trendlines.shape(bars, req.symbol, req.timeframe)
    return analysis


@app.get("/api/signals")
def signals(symbol: str | None = None, strategy: Strategy = "legacy"):
    if symbol and symbol not in SYMBOLS:
        raise HTTPException(422, "Unsupported symbol")
    return app.state.storage.signals(symbol, strategy)


@app.get("/api/alerts")
def alerts():
    return app.state.storage.alerts()


@app.post("/api/alerts", status_code=201)
def create_alert(req: AlertRequest):
    if req.symbol not in SYMBOLS or req.condition not in ("above", "below"):
        raise HTTPException(422, "Invalid symbol or condition")
    source = req.source or MarketService.source_for(req.symbol)
    if source != MarketService.source_for(req.symbol):
        raise HTTPException(409, "Nguồn cảnh báo không khớp nhà cung cấp hiện tại")
    return app.state.storage.add_alert(req.model_dump() | {"source": source})


@app.delete("/api/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: str):
    app.state.storage.delete_alert(alert_id)


@app.websocket("/api/stream")
async def stream(ws: WebSocket, symbol: str = "BTCUSDT", timeframe: str = "15m",
                 strategy: Strategy = "legacy"):
    origin = ws.headers.get("origin")
    if origin and urlsplit(origin).netloc != ws.headers.get("host"):
        await ws.close(code=1008)
        return
    await ws.accept()
    try:
        validate(symbol, timeframe)
        while True:
            payload = await chart_payload(symbol, timeframe, strategy=strategy)
            await ws.send_json(payload)
            # Consume disconnects promptly, otherwise re-publish the refreshed snapshot.
            try:
                message = await asyncio.wait_for(ws.receive_text(), timeout=1)
                if message == "close":
                    break
            except asyncio.TimeoutError:
                continue
    except (WebSocketDisconnect, RuntimeError):
        pass
    except HTTPException:
        await ws.close(code=1008)
