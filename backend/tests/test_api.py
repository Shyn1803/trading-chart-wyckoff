import time
from fastapi.testclient import TestClient
from app.main import app
from app.models import Candle
from app.storage import Storage


def test_storage_signal_revisions_and_alerts(tmp_path):
    store = Storage(str(tmp_path / "test.db"))
    p = {
        "id": "one",
        "symbol": "BTCUSDT",
        "timeframe": "15m",
        "source": "binance",
        "status": "confirmed",
    }
    store.record_signals([p])
    store.record_signals([p])
    store.record_signals([p | {"status": "target_hit"}])
    assert len(store.signals()) == 1
    assert store.db.execute("SELECT count(*) FROM revisions").fetchone()[0] == 2
    alert = store.add_alert(
        {"symbol": "BTCUSDT", "price": 100, "condition": "above", "note": "test"}
    )
    store.observe("BTCUSDT", 99)
    assert store.alerts()[0]["triggered"] is None
    store.observe("BTCUSDT", 101)
    assert store.alerts()[0]["triggered"]
    store.delete_alert(alert["id"])
    assert store.alerts() == []
    store.close()


def test_api_validation_alerts_and_replay(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "api.db"))
    with TestClient(app) as client:
        algorithm=client.get("/api/algorithm").json()
        assert algorithm["policy"]["entry_min_score"]==60
        assert algorithm["policy"]["execution"] is False
        assert algorithm["validation"]["promotion"]["promote"] is False
        assert algorithm["validation"]["baseline_final"]["net_r"] < 0
        assert client.get("/api/health").json()["execution_enabled"] is False
        assert client.get("/api/chart?symbol=INVALID").status_code == 422
        assert (
            client.post(
                "/api/alerts",
                json={"symbol": "XAUUSD", "price": 3000, "condition": "invalid"},
            ).status_code
            == 422
        )
        alert = client.post(
            "/api/alerts",
            json={"symbol": "XAUUSD", "price": 3000, "condition": "above"},
        ).json()
        assert client.get("/api/alerts").json()[0]["id"] == alert["id"]
        assert client.delete("/api/alerts/" + alert["id"]).status_code == 204
        now = int(time.time()) // 900 * 900
        bars = [
            Candle(
                time=now - (100 - i) * 900,
                open=100,
                high=102,
                low=98,
                close=100,
                volume=100,
            )
            for i in range(100)
        ]

        async def snapshot(*args, **kwargs):
            return {
                "symbol": "BTCUSDT",
                "timeframe": "15m",
                "source": "binance",
                "status": "live",
                "bars": bars,
            }

        monkeypatch.setattr(app.state.market, "snapshot", snapshot)
        full = client.get("/api/chart").json()
        replay = client.get("/api/chart?replay_index=30").json()
        assert len(full["bars"]) == 100
        assert len(replay["bars"]) == 30
        assert replay["replay"] is True
        assert all(
            e["confirmed_at"] <= replay["bars"][-1]["time"] + 900
            for e in replay["analysis"]["events"]
        )
        report = client.post("/api/backtest", json={}).json()
        assert report["metrics"]["trades"] == 0


def test_provider_failure_returns_explicit_unavailable(monkeypatch, tmp_path):
    import asyncio
    from app.market.service import MarketService
    import app.market.service as module

    async def failure(*a, **kw):
        raise RuntimeError("upstream unavailable")

    monkeypatch.setattr(module, "binance_bars", failure)

    async def check():
        store = Storage(str(tmp_path / "feed.db"))
        market = MarketService(store)
        result = await market.snapshot("BTCUSDT", "15m")
        assert result["status"] == "unavailable"
        assert result["bars"] == []
        await market.close()
        store.close()

    asyncio.run(check())


def test_foreign_websocket_origin_is_rejected(monkeypatch, tmp_path):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "origin.db"))
    with TestClient(app) as client:
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(
                "/api/stream", headers={"origin": "https://unrelated.example"}
            ):
                pass
