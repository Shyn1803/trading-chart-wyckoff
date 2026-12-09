from app.analysis.backtest import simulate_plan
from app.analysis.confirmed_retest import confirmation
from app.models import Candle


def bar(t, opening, high, low, close):
    return Candle(time=t, open=opening, high=high, low=low, close=close)


def plan(**overrides):
    return dict(direction="BUY", entry_mode="stop_trigger", entry=101, stop=96, targets=[114],
                confirmed_at=900, expires_at=3600, timeframe="15m", min_net_rr=1.5,
                round_trip_cost_usd_per_oz=.26, pending_invalidation_price=98) | overrides


def test_acceptance_uses_only_closes_between_breakout_and_retest():
    bars = [bar(t, close, close + 1, close - 1, close) for t, close in
            ((900, 101), (1800, 102), (2700, 103), (3600, 101), (4500, 97))]
    assert confirmation(bars, 0, 3, 100, 1, 2)
    assert not confirmation(bars, 0, 2, 100, 1, 2)
    assert confirmation(bars[:4], 0, 3, 100, 1, 2)
    assert not confirmation(bars, 0, 3, 100, -1, 2)


def test_stop_entry_waits_for_trigger_and_applies_fixed_spread():
    bars = [bar(900, 99, 100, 98.5, 99.5), bar(1800, 100, 114, 99, 112)]
    result = simulate_plan(plan(), bars)
    assert (result["outcome"], result["entry_time"], result["entry_price"]) == ("tp", 1800, 101)
    assert result["r"] == (13 - .26) / 5


def test_stop_entry_gap_checks_risk_and_cancels_on_failed_acceptance():
    assert simulate_plan(plan(), [bar(900, 109, 113, 108, 111)])["outcome"] == "cancelled"
    assert simulate_plan(plan(), [bar(900, 100, 100.5, 97, 97.9)])["outcome"] == "cancelled"


def test_stop_entry_with_intrabar_stop_is_excluded_but_gap_fill_is_known():
    result = simulate_plan(plan(), [bar(900, 99, 104, 94, 100)])
    assert result["outcome"] == "ambiguous_entry" and result["entry_time"] is None
    result = simulate_plan(plan(), [bar(900, 102, 104, 94, 100)])
    assert result["outcome"] == "sl" and result["entry_price"] == 102


def test_short_stop_entry_with_intrabar_target():
    result = simulate_plan(plan(direction="SHORT", entry=99, stop=105, targets=[85], pending_invalidation_price=102),
                           [bar(900, 100, 101, 84, 90)])
    assert result["outcome"] == "tp" and result["entry_price"] == 99


def test_replay_exposes_confirmed_retest_as_a_separate_strategy(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app.main import app

    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "api.db"))
    with TestClient(app) as client:
        result = client.post("/api/replay", json={"strategy": "confirmed-retest", "symbol": "XAUUSD",
                             "timeframe": "15m", "source": "fixture", "index": 1,
                             "bars": [bar(900, 100, 105, 95, 100).model_dump()]})
        assert result.status_code == 200
        assert result.json()["version"].startswith("wyckoff-confirmed-retest/")


def test_gold_focus_reuses_open_rules_on_the_selected_timeframe(monkeypatch):
    from app.analysis.confirmed_retest import GOLD_STRATEGY, analyze_confirmed_retest
    from app.models import INTERVALS
    from test_v2 import events, rising

    def retest_events(candles, symbol, timeframe, source, full_history):
        tagged = events(candles)
        tagged[0]["range_high"] = 109
        return {"events": tagged, "summary": {}}

    monkeypatch.setattr("app.analysis.confirmed_retest.analyze", retest_events)
    for timeframe in ("15m", "30m", "1h"):
        seconds = INTERVALS[timeframe]
        candles = [b.model_copy(update={"time": 1700000000 + i * seconds}) for i, b in enumerate(rising())]
        gold = analyze_confirmed_retest(candles, "XAUUSD", timeframe, "fixture", True, focused=True)
        assert [p["strategy"] for p in gold["plans"]] == [GOLD_STRATEGY]
        plan = gold["plans"][0]
        assert plan["id"].startswith("gold-retest:")
        assert plan["timeframe"] == timeframe
        assert plan["expires_at"] - plan["confirmed_at"] == 3 * seconds
        assert plan["entry_mode"] == "next_open" and plan["min_net_rr"] == 2
        assert plan["round_trip_cost_usd_per_oz"] == .26
        assert "trigger_candle" not in plan["gate_failures"]
