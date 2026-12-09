from app.analysis.engine import analyze
from app.analysis.backtest import simulate_plan
from app.models import Candle
import pytest


def bar(i, o=100, h=102, l=98, c=100, volume=100):
    return Candle(
        time=1700000000 + i * 900,
        open=o,
        high=h,
        low=l,
        close=c,
        volume=volume,
        closed=True,
    )


def spring_series(volume=100):
    bars = [bar(i, c=100 + (i % 3) * 0.2, volume=volume) for i in range(60)]
    bars.append(bar(60, o=99, h=101, l=96, c=100.5, volume=volume))
    return bars


def test_spring_is_only_known_after_closed_confirmation():
    bars = spring_series()
    assert not any(
        e["kind"] == "Spring"
        for e in analyze(bars[:-1], "BTCUSDT", "15m", "binance")["events"]
    )
    events = analyze(bars, "BTCUSDT", "15m", "binance")["events"]
    event = next(e for e in events if e["kind"] == "Spring")
    assert event["confirmed_at"] == bars[-1].time + 900
    assert event["time"] == bars[-1].time
    bars[-1].closed = False
    assert not any(
        e["kind"] == "Spring"
        for e in analyze(bars, "BTCUSDT", "15m", "binance")["events"]
    )


def test_future_bars_do_not_change_confirmed_event_evidence():
    bars = spring_series()
    first = analyze(bars, "BTCUSDT", "15m", "binance")["events"]
    extended = analyze(
        bars + [bar(61), bar(62, h=120, c=115)], "BTCUSDT", "15m", "binance"
    )["events"]
    spring = next(e for e in first if e["kind"] == "Spring")
    assert spring == next(e for e in extended if e["id"] == spring["id"])


def test_missing_volume_is_not_treated_as_actual_traded_volume():
    analysis = analyze(spring_series(None), "XAUUSD", "15m", "deriv")
    assert analysis["summary"]["volume_available"] is False
    assert all(
        not any("Volume xác nhận" in x for x in e["evidence"])
        for e in analysis["events"]
    )
    assert not any(e["kind"] in ("SC", "BC") for e in analysis["events"])


def test_small_or_open_only_history_has_no_trade_plan():
    assert analyze([bar(0)], "BTCUSDT", "15m", "binance")["plans"] == []


def plan():
    return {
        "id": "p",
        "direction": "BUY",
        "entry": 100,
        "entry_low": 99.9,
        "entry_high": 100.1,
        "stop": 98,
        "targets": [104, 106, 108],
        "confirmed_at": 1700000900,
        "expires_at": 1700010800,
    }


def test_backtest_never_fills_on_signal_bar():
    result = simulate_plan(plan(), [bar(0, h=105, l=97)], fee_bps=0, slippage_bps=0)
    assert result["outcome"] == "unfilled"


@pytest.mark.parametrize("outcome, high, low", [("tp", 105, 99), ("sl", 101, 97)])
def test_observed_exit_ends_plan_before_entry_expiry(outcome, high, low):
    p = plan()
    result = simulate_plan(p, [bar(1, h=101, l=99), bar(2, h=high, l=low)],
                           fee_bps=0, slippage_bps=0)
    assert result["outcome"] == outcome
    assert result["entry_time"] == bar(1).time
    assert result["exit_time"] == bar(2).time < p["expires_at"]


def test_same_bar_stop_and_target_is_explicitly_ambiguous_and_conservative():
    result = simulate_plan(plan(), [bar(1, h=105, l=97)], fee_bps=0, slippage_bps=0)
    assert result["outcome"] == "ambiguous"
    assert result["r"] == -1


def test_short_target_and_fees():
    p = plan() | {"direction": "SHORT", "stop": 102, "targets": [96, 94, 92]}
    result = simulate_plan(p, [bar(1, h=101, l=95)], fee_bps=5, slippage_bps=2)
    assert result["outcome"] == "tp"
    assert result["r"] < 2


def test_invalid_candles_are_rejected():
    import pytest

    with pytest.raises(ValueError):
        bar(1, h=90, l=110)


def test_entry_reference_price_must_actually_trade_not_only_touch_zone():
    result = simulate_plan(
        plan(), [bar(1, o=99.85, h=99.95, l=99.8, c=99.9)], fee_bps=0, slippage_bps=0
    )
    assert result["outcome"] == "unfilled"


def test_gap_through_stop_after_entry_uses_worse_open():
    result = simulate_plan(
        plan(),
        [bar(1, h=101, l=99), bar(2, o=95, h=97, l=94, c=96)],
        fee_bps=0,
        slippage_bps=0,
    )
    assert result["outcome"] == "sl"
    assert result["r"] == -2.5


def test_pending_plan_is_cancelled_when_structure_breaks_before_entry():
    result = simulate_plan(
        plan(), [bar(1, o=97, h=97.5, l=96, c=97)], fee_bps=0, slippage_bps=0
    )
    assert result["outcome"] == "cancelled"
    assert result["entry_time"] is None


def test_trade_targets_are_strictly_ordered():
    plans = analyze(spring_series(), "BTCUSDT", "15m", "binance")["plans"]
    for p in plans:
        sign = 1 if p["direction"] == "BUY" else -1
        assert all((b - a) * sign > 0 for a, b in zip(p["targets"], p["targets"][1:]))
