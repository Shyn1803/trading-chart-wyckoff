from app.analysis import candle_patterns as cp
from app.models import Candle
from tests.test_gold_breakout import random_bars


def candle(i, open_, high, low, close, closed=True):
    return Candle(time=1_767_571_200 + i * 900, open=open_, high=high, low=low, close=close, closed=closed)


def downtrend_then_engulfing():
    bars = [candle(i, 130 - i, 130.5 - i, 128.5 - i, 129 - i) for i in range(20)]
    bars.append(candle(20, 109.5, 113, 108, 112.5))  # nhấn chìm nến giảm trước đó
    return bars


def test_bullish_engulfing_is_listed_with_reference_levels():
    found = [p for p in cp.detect(downtrend_then_engulfing(), "XAUUSD", "15m", "test")
             if p["time"] == downtrend_then_engulfing()[-1].time and p["direction"] == "BUY"]
    assert len(found) == 1
    plan = found[0]
    assert "Nhấn chìm tăng (Bullish Engulfing)" in plan["evidence"][0]
    engulf = next(item for item in plan["candle_patterns"] if item["code"] == "engulf")
    assert engulf["name"] == "Nhấn chìm tăng" and engulf["english"] == "Bullish Engulfing"
    stats = engulf["stats"]
    assert stats["timeframe"] == "15m" and stats["all"]["n"] > 100
    assert stats["all"]["right"] + stats["all"]["wrong"] <= 101 and 0 < stats["base"] < 100
    assert plan["stop"] < 108 < plan["entry"] == 113 < plan["targets"][0]
    assert plan["eligible"] is False and plan["status"] == "watching"


def test_opposing_pin_bar_cancels_the_pattern():
    bars = [candle(i, 130 - i, 130.5 - i, 128.5 - i, 129 - i) for i in range(19)]
    bars.append(candle(19, 111, 111.5, 104, 105))
    bars.append(candle(20, 106, 120, 105.8, 107))  # thân nằm trong, bóng trên rất dài
    last = [p for p in cp.detect(bars, "XAUUSD", "15m", "test") if p["time"] == bars[-1].time]
    codes = {c["code"] for p in last if p["direction"] == "BUY" for c in p["candle_patterns"]}
    assert "harami" not in codes
    bars[-1] = candle(20, 106, 108.5, 105.8, 108)
    last = [p for p in cp.detect(bars, "XAUUSD", "15m", "test") if p["time"] == bars[-1].time]
    assert "harami" in {c["code"] for p in last for c in p["candle_patterns"]}


def test_every_pattern_gets_the_same_checks():
    found = cp.detect(random_bars(days=20), "XAUUSD", "15m", "test")
    assert {c["key"] for p in found for c in p["checks"]} == set(cp.CHECKS)
    assert all([c["key"] for c in p["checks"]] == list(cp.CHECKS) for p in found)
    for plan in found:
        statuses = [c["status"] for c in plan["checks"] if c["status"] != "na"]
        assert (plan["context"] == "Đủ điều kiện") == all(s == "pass" for s in statuses)


def test_momentum_pattern_is_not_judged_as_a_reversal():
    bars = [candle(i, 100 + i, 101.5 + i, 99.5 + i, 101 + i) for i in range(20)]
    bars.append(candle(20, 120, 126, 120, 126))  # marubozu tăng trong đà tăng
    last = next(p for p in cp.detect(bars, "XAUUSD", "15m", "test")
                if p["time"] == bars[-1].time and p["direction"] == "BUY")
    assert last["candle_patterns"][0]["continuation"]
    assert next(c for c in last["checks"] if c["key"] == "trend")["status"] == "pass"


def test_volume_check_uses_the_supplied_volumes_only():
    bars = downtrend_then_engulfing()
    last = bars[-1].time

    def volume_check(volumes):
        plan = next(p for p in cp.detect(bars, "XAUUSD", "15m", "test", volumes=volumes)
                    if p["time"] == last and p["direction"] == "BUY")
        return next(c for c in plan["checks"] if c["key"] == "volume")["status"]

    assert volume_check(None) == "na"
    assert volume_check({b.time: 100.0 for b in bars} | {last: 250.0}) == "pass"
    assert volume_check({b.time: 100.0 for b in bars} | {last: 40.0}) == "fail"


def test_only_closed_candles_and_no_lookahead():
    assert cp.detect(downtrend_then_engulfing(), "UNKNOWN", "15m", "test") == []
    assert cp.detect(downtrend_then_engulfing(), "BTCUSDT", "15m", "test")
    bars = random_bars(days=20)
    full = cp.detect(bars, "XAUUSD", "30m", "test")
    assert len(full) > 100
    forming = bars[-1].model_copy(update={"closed": False})
    assert all(p["time"] < forming.time for p in cp.detect(bars[:-1] + [forming], "XAUUSD", "30m", "test"))
    cut = len(bars) - 200
    prefix = {p["id"]: p for p in cp.detect(bars[:cut], "XAUUSD", "30m", "test")}
    for plan in full:
        # Chỉ nến cuối của tiền tố còn chờ xác nhận.
        if plan["time"] < bars[cut - 1].time:
            assert prefix[plan["id"]] == plan
