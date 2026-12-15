from app.analysis import trendlines as t
from app.analysis.engine import analyze
from tests.test_gold_breakout import random_bars


def test_segments_cover_history_and_never_look_ahead():
    bars = random_bars(days=30)
    atr = [5.0] * len(bars)
    for sign in (1, -1):
        full = t.segments(bars, atr, sign)
        assert len(full) > 5
        for line in full:
            assert line["slope"] * sign > 0 and line["first"] < line["formed"]
        # Mỗi lúc chỉ một đường mỗi phía.
        for earlier, later in zip(full, full[1:]):
            stop = earlier["broke"] if earlier["broke"] is not None else earlier["retired"]
            assert stop is not None and stop <= later["formed"]
        cut = len(bars) // 2
        prefix = t.segments(bars[:cut], atr[:cut], sign)
        for a, b in zip(prefix, full):
            assert (a["first"], a["formed"]) == (b["first"], b["formed"])
            ended_before_cut = (
                (b["broke"] is not None and b["broke"] < cut)
                or (b["retired"] is not None and b["retired"] < cut)
            )
            if ended_before_cut:
                assert a["slope"] == b["slope"]
            else:
                assert (b["slope"] - a["slope"]) * sign <= 1e-12
            assert a["broke"] == (b["broke"] if b["broke"] is not None and b["broke"] < cut else None)


def test_chart_lines_stop_at_the_break_and_signals_are_annotated():
    bars = random_bars(days=150)
    found = t.detect(bars, "XAUUSD", "15m")
    assert any(x["broken"] and x["end"] < bars[-1].time for x in found)
    assert all(x["start"] < x["formed"] <= x["end"] for x in found)
    assert all(x["end"] == bars[-1].time for x in found if x["active"])
    plans = analyze(bars, "XAUUSD", "15m", "test", True, "gold-breakout")["plans"]
    assert any("trendline" in line for line in plans[-1]["evidence"])
    assert t.detect(bars, "BTCUSDT", "15m")
    assert t.detect(bars, "UNKNOWN", "15m") == []


def test_current_shape_has_an_upper_edge_above_the_lower_one():
    bars = random_bars(days=30)
    seen = [t.shape(bars[:end], "XAUUSD", "15m") for end in range(100, len(bars), 5)]
    shapes = [s for s in seen if s]
    assert shapes and all(s["upper"]["end_price"] > s["lower"]["end_price"] and s["name"] for s in shapes)
    assert t.shape(bars, "UNKNOWN", "15m") is None
