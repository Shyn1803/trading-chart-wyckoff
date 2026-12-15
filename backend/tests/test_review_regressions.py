import asyncio
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models import Candle
from app.storage import Storage
from app.analysis.engine import analyze
from app.analysis.backtest import simulate_plan, run_backtest

BASE = 1700000000


def bar(i, o=100, h=102, l=98, c=100, volume=100, closed=True):
    return Candle(
        time=BASE + i * 900,
        open=o,
        high=h,
        low=l,
        close=c,
        volume=volume,
        closed=closed,
    )


def plan(**updates):
    return (
        dict(
            id="a",
            setup="Test",
            direction="BUY",
            entry=100,
            entry_low=99,
            entry_high=101,
            stop=95,
            targets=[110, 115, 120],
            confirmed_at=BASE + 900,
            expires_at=BASE + 9000,
            eligible=True,
            score=80,
        )
        | updates
    )


def test_entry_bar_cannot_credit_tp_that_may_precede_entry():
    result = simulate_plan(plan(), [bar(1, o=111, h=112, l=99, c=101)], 0, 0)
    assert result["outcome"] == "ambiguous_entry"
    assert result["r"] == 0


def test_known_pre_entry_open_invalidation_cancels_without_fabricating_gap_exit():
    result = simulate_plan(plan(), [bar(1, o=94, h=101, l=93, c=100)], 0, 0)
    assert result["outcome"] == "cancelled"
    assert result["entry_time"] is None
    assert result["r"] == 0


def test_pending_invalidation_on_stop_touch_prevents_later_entry():
    result = simulate_plan(
        plan(),
        [bar(1, o=94, h=97, l=93, c=96), bar(2, o=100, h=101, l=99, c=100)],
        0,
        0,
    )
    assert result["outcome"] == "cancelled"
    assert result["entry_time"] is None


def test_one_pending_plan_policy_is_invariant_to_future_fill():
    a = plan(entry=80, entry_low=79, entry_high=81, stop=70, targets=[90, 100, 110])
    b = plan(id="b", confirmed_at=BASE + 1800, targets=[102, 104, 106])
    prefix = [bar(1, o=105, h=106, l=103, c=104), bar(2, o=100, h=103, l=99, c=102)]
    first = run_backtest([a, b], prefix, 0, 0, 0)
    later = run_backtest([a, b], prefix + [bar(3, o=80, h=81, l=79, c=80)], 0, 0, 0)
    assert [t["id"] for t in first["trades"]] == ["a"]
    assert [t["id"] for t in later["trades"]] == ["a"]


def test_retest_cannot_claim_an_interveningly_broken_parent():
    bars = [bar(i) for i in range(60)] + [
        bar(60, o=99, h=101, l=96, c=100.5),
        bar(61, o=97, h=101, l=95, c=97),
        bar(62, o=98.4, h=101, l=98, c=100, volume=80),
    ]
    result = analyze(bars, "BTCUSDT", "15m", "binance")
    spring = next(e for e in result["events"] if e["kind"] == "Spring")
    assert not any(
        e["kind"] == "Test" and e["parent_id"] == spring["id"] for e in result["events"]
    )


def test_replay_never_promotes_original_forming_candle(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "replay.db"))
    bars = [bar(i) for i in range(60)] + [
        bar(60, o=99, h=101, l=96, c=100.5, closed=False)
    ]
    with TestClient(app) as client:

        async def snapshot(*a, **kw):
            return {
                "symbol": "BTCUSDT",
                "timeframe": "15m",
                "source": "binance",
                "status": "live",
                "bars": bars,
            }

        monkeypatch.setattr(app.state.market, "snapshot", snapshot)
        get = client.get("/api/chart?replay_index=61").json()
        post = client.post(
            "/api/replay",
            json={
                "symbol": "BTCUSDT",
                "timeframe": "15m",
                "source": "binance",
                "bars": [b.model_dump() for b in bars],
                "index": 61,
            },
        ).json()
        assert get["analysis"]["summary"]["closed_bars"] == 60
        assert len(get["bars"]) == 60
        assert post["summary"]["closed_bars"] == 60
        assert not any(e["kind"] == "Spring" for e in post["events"])


def test_selected_gold_provider_failure_never_falls_back_to_other_source(
    monkeypatch, tmp_path
):
    from app.market.service import MarketService
    import app.market.service as module

    monkeypatch.setenv("TWELVE_DATA_API_KEY", "test-key")

    async def failure(*a, **kw):
        raise RuntimeError("Twelve Data request denied")

    monkeypatch.setattr(module, "twelve_bars", failure)

    async def run():
        store = Storage(str(tmp_path / "cache.db"))
        store.save_bars("deriv", "XAUUSD", "15m", [bar(0)])
        service = MarketService(store)
        result = await service.snapshot("XAUUSD", "15m")
        assert result["source"] == "twelve-data"
        assert result["status"] == "unavailable"
        assert result["bars"] == []
        await service.close()
        store.close()

    asyncio.run(run())


def test_offline_history_cache_filters_end_before_limit(tmp_path):
    store = Storage(str(tmp_path / "history.db"))
    store.save_bars("binance", "BTCUSDT", "15m", [bar(i) for i in range(6)])
    source, bars = store.load_bars(
        "BTCUSDT", "15m", limit=2, source="binance", end=BASE + 2700
    )
    assert source == "binance"
    assert [b.time for b in bars] == [BASE + 900, BASE + 1800]
    store.close()


def test_deriv_cache_excludes_partial_history_rows_before_limit(tmp_path):
    store = Storage(str(tmp_path / "deriv-history.db"))
    aligned = 1_800_000_000
    bars = [
        Candle(time=t, open=100, high=101, low=99, close=100)
        for t in (aligned, aligned + 76, aligned + 900)
    ]
    store.save_bars("deriv", "XAUUSD", "15m", bars)
    _, loaded = store.load_bars("XAUUSD", "15m", limit=2, source="deriv")
    assert [bar.time for bar in loaded] == [aligned, aligned + 900]
    store.close()


def test_delayed_stream_never_reopens_live_gate():
    from app.market.service import MarketService

    candle = bar(0)
    assert (
        MarketService.stream_status(candle, (BASE + 100) * 1000, 900, BASE + 1000)[0]
        == "delayed"
    )
    assert (
        MarketService.stream_status(candle, (BASE + 100) * 1000, 900, BASE + 100)[0]
        == "live"
    )
    # Lệch đồng hồ hệ thống so với server trong ngưỡng 5 phút vẫn tính live
    future_bar = Candle(time=BASE + 90, open=100, high=101, low=99, close=100, closed=False)
    assert (
        MarketService.stream_status(future_bar, (BASE + 95) * 1000, 60, BASE)[0]
        == "live"
    )
    assert (
        MarketService.stream_status(future_bar, (BASE + 400) * 1000, 60, BASE)[0]
        == "delayed"
    )


def test_alert_source_identity_is_preserved(tmp_path):
    store = Storage(str(tmp_path / "alerts.db"))
    store.add_alert(
        {
            "symbol": "XAUUSD",
            "source": "deriv",
            "price": 100,
            "condition": "above",
            "note": "",
        }
    )
    store.observe("XAUUSD", 101, "twelve-data")
    assert store.alerts()[0]["triggered"] is None
    store.observe("XAUUSD", 101, "deriv")
    assert store.alerts()[0]["triggered"] is not None
    store.close()


def test_events_and_plans_have_unique_ids_over_seeded_price_paths():
    import random

    for seed in range(8):
        rng = random.Random(seed)
        bars = []
        close = 100
        for i in range(240):
            o = close
            close = max(10, o + rng.uniform(-2, 2))
            bars.append(
                bar(
                    i,
                    o=o,
                    h=max(o, close) + rng.uniform(0.1, 2),
                    l=min(o, close) - rng.uniform(0.1, 2),
                    c=close,
                    volume=rng.uniform(50, 250),
                )
            )
        result = analyze(bars, "BTCUSDT", "15m", "binance", True)
        for key in ("events", "plans"):
            ids = [r["id"] for r in result[key]]
            assert len(ids) == len(set(ids))


def test_delayed_history_never_triggers_new_alert(monkeypatch, tmp_path):
    from app.market.service import MarketService
    import app.market.service as module

    async def old(*a, **kw):
        return [bar(0)]

    monkeypatch.setattr(module, "binance_bars", old)

    async def run():
        store = Storage(str(tmp_path / "old.db"))
        store.add_alert(
            {
                "symbol": "BTCUSDT",
                "source": "binance",
                "price": 50,
                "condition": "above",
                "note": "",
            }
        )
        service = MarketService(store)
        result = await service.snapshot("BTCUSDT", "1m")
        assert result["status"] == "delayed"
        assert store.alerts()[0]["triggered"] is None
        await service.close()
        store.close()

    asyncio.run(run())
