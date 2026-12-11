"""Vùng hỗ trợ/kháng cự để hiển thị: gom các mức giá đã biết nằm gần nhau."""

from app.analysis.candle_patterns import swings
from app.analysis.gold_breakout import DAY, atr_series, daily_rows, london_offset
from app.models import Candle, INTERVALS

LOOKBACK = 300  # số nến dùng để tìm swing
PER_SIDE = 3


def detect(bars: list[Candle], symbol: str, timeframe: str, daily=None) -> list[dict]:
    bars = [b for b in bars if b.closed]
    if symbol != "XAUUSD" or len(bars) < 20:
        return []
    atr = atr_series(bars, max(1, 56 * 900 // INTERVALS[timeframe]))[-1]
    recent = bars[-LOOKBACK:]
    highs, lows = swings(recent)
    levels = [(recent[i].high, recent[i].time, "đỉnh swing") for i in highs]
    levels += [(recent[i].low, recent[i].time, "đáy swing") for i in lows]
    day = bars[-1].time // DAY
    previous = [row for row in daily_rows(daily or bars) if row[0] < day]
    if previous:
        start = previous[-1][0] * DAY
        levels += [(previous[-1][2], start, "đỉnh ngày trước"), (previous[-1][3], start, "đáy ngày trước")]
    asia_end = day * DAY + (7 - london_offset(day)) * 3600
    asia = [b for b in bars if day * DAY <= b.time < asia_end]
    if bars[-1].time >= asia_end and len(asia) >= 4:
        levels += [(max(b.high for b in asia), asia[0].time, "đỉnh phiên Á"),
                   (min(b.low for b in asia), asia[0].time, "đáy phiên Á")]

    groups: list[list] = []
    for level in sorted(levels):
        # So với mức thấp nhất của nhóm để vùng không nối dài quá 0,5 ATR.
        if groups and level[0] - groups[-1][0][0] <= .5 * atr:
            groups[-1].append(level)
        else:
            groups.append([level])

    price = bars[-1].close
    zones = []
    for group in groups:
        named = sorted({name for _, _, name in group if "swing" not in name})
        if len(group) < 2 and not named:
            continue
        low, high = group[0][0], group[-1][0]
        pad = max(0, .25 * atr - (high - low)) / 2
        low, high = low - pad, high + pad
        kind = "support" if high < price else "resistance" if low > price else "testing"
        zones.append(dict(
            low=low, high=high, kind=kind, start=min(t for _, t, _ in group),
            touches=len(group), sources=named,
        ))
    below = [z for z in zones if z["kind"] == "support"][-PER_SIDE:]
    above = [z for z in zones if z["kind"] == "resistance"][:PER_SIDE]
    return below + [z for z in zones if z["kind"] == "testing"] + above
