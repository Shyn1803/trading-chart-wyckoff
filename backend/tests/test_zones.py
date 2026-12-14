from app.analysis import zones
from app.models import Candle
from tests.test_gold_breakout import random_bars


def test_zones_sit_on_the_correct_side_of_price():
    bars = random_bars(days=20)
    found = zones.detect(bars, "XAUUSD", "15m")
    price = bars[-1].close
    assert found
    for zone in found:
        assert zone["low"] < zone["high"] and zone["touches"] >= 1
        if zone["kind"] == "support":
            assert zone["high"] < price
        elif zone["kind"] == "resistance":
            assert zone["low"] > price
        else:
            assert zone["low"] <= price <= zone["high"]
    assert sum(z["kind"] == "support" for z in found) <= zones.PER_SIDE
    assert sum(z["kind"] == "resistance" for z in found) <= zones.PER_SIDE
    assert all(lower["high"] < upper["low"] for lower, upper in zip(found, found[1:]))


def test_supported_symbols_and_unknown():
    bars = random_bars(days=20)
    assert zones.detect(bars, "BTCUSDT", "15m")
    assert zones.detect(bars, "UNKNOWN", "15m") == []


def test_zones_never_use_later_bars():
    bars = random_bars(days=30)
    i = len(bars) // 2
    full = zones.builder(bars, "15m")(i, 5.0)
    assert full and full == zones.builder(bars[:i + 1], "15m")(i, 5.0)


def test_old_swing_lows_still_count_as_support():
    start = 1_767_571_200  # thứ Hai 00:00 UTC
    prices = [3700.0] * 96 * 4
    # Hai lần chạm 3630 cách nhau vài giờ ở ngày đầu, sau đó giá đi xa nhiều ngày.
    for centre in (20, 60):
        for k in range(-8, 9):
            prices[centre + k] = 3630 + abs(k) * 8
    bars = [Candle(time=start + n * 900, open=p, high=p + 1, low=p - 1, close=p, closed=True)
            for n, p in enumerate(prices)]
    found = zones.builder(bars, "15m")(len(bars) - 1, 8.0)
    assert any(z["low"] <= 3630 <= z["high"] and z["touches"] >= 2 and z["kind"] == "support" for z in found)
