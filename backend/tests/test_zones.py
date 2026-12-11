from app.analysis import zones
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


def test_only_gold():
    assert zones.detect(random_bars(days=20), "BTCUSDT", "15m") == []
