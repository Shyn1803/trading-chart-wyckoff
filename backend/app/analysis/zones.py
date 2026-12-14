"""Vùng hỗ trợ/kháng cự, dùng chung cho chart và điều kiện của mô hình nến.

Đỉnh/đáy swing lấy từ khung H1 và H4, cộng đỉnh/đáy ngày trước và phiên Á.
Mỗi mức kéo từ đầu râu tới mép thân nến; các mức có đầu râu cách nhau không quá
0,5 ATR gom thành một vùng. Tại nến i chỉ dùng những gì đã biết khi nến đó đóng.
"""

from bisect import bisect_left, bisect_right

from app.analysis.gold_breakout import DAY, atr_series, daily_rows, london_offset
from app.models import Candle, INTERVALS, is_price_action_symbol

PIVOT = 3
PER_SIDE = 1
LOOKBACK_DAYS = 14  # khung lớn thì dài hơn: ít nhất 250 nến của khung đang xem
FRAMES = ("1h", "4h")


def swings(bars: list[Candle], k: int = PIVOT):
    highs, lows = [], []
    for j in range(k, len(bars) - k):
        window = bars[j - k:j + k + 1]
        if bars[j].high >= max(b.high for b in window):
            highs.append(j)
        if bars[j].low <= min(b.low for b in window):
            lows.append(j)
    return highs, lows


def resample(bars: list[Candle], seconds: int) -> list[Candle]:
    groups: dict[int, list[Candle]] = {}
    for bar in bars:
        groups.setdefault(bar.time // seconds * seconds, []).append(bar)
    return [Candle.model_construct(time=start, open=g[0].open, high=max(b.high for b in g),
                                   low=min(b.low for b in g), close=g[-1].close, volume=None, closed=True)
            for start, g in groups.items()]


def builder(bars: list[Candle], timeframe: str, daily=None):
    """-> hàm at(i, atr) trả mọi vùng đã biết tại nến i (thấp đến cao)."""
    step = INTERVALS[timeframe]
    lookback = max(LOOKBACK_DAYS * DAY, 250 * step)
    if step <= 60:
        frames = ["5m", "15m", "1h"]
    elif step <= 300:
        frames = ["15m", "1h", "4h"]
    else:
        frames = [name for name in FRAMES if INTERVALS[name] >= step] or [timeframe]
    pivots = []  # (thời điểm hình thành, thời điểm xác nhận, đầu râu, mép thân, tên nguồn)
    for name in frames:
        seconds = INTERVALS[name]
        frame = resample(bars, seconds)
        highs, lows = swings(frame)
        for kind, points in (("đỉnh", highs), ("đáy", lows)):
            for j in points:
                bar = frame[j]
                wick = bar.high if kind == "đỉnh" else bar.low
                body = max(bar.open, bar.close) if kind == "đỉnh" else min(bar.open, bar.close)
                pivots.append((bar.time, frame[j + PIVOT].time + seconds, wick, body, f"swing {name.upper()}"))
    pivots.sort()
    formed = [p[0] for p in pivots]
    rows = daily_rows(daily or bars)
    day_keys = [row[0] for row in rows]
    days: dict[int, list[Candle]] = {}
    for bar in bars:
        days.setdefault(bar.time // DAY, []).append(bar)

    def at(i: int, atr: float) -> list[dict]:
        now, price = bars[i].time + step, bars[i].close
        levels = {}
        # H4 và H1 cùng một đỉnh/đáy chỉ tính là một lần chạm.
        for start, confirmed, wick, body, name in pivots[bisect_left(formed, now - lookback):bisect_right(formed, now)]:
            if confirmed <= now:
                levels.setdefault((round(wick, 5), start // INTERVALS["4h"]), (wick, body, name, start))
        found = list(levels.values())
        day = bars[i].time // DAY
        previous = bisect_right(day_keys, day - 1)
        if previous:
            row = rows[previous - 1]
            found += [(row[2], row[2], "đỉnh ngày trước", row[0] * DAY), (row[3], row[3], "đáy ngày trước", row[0] * DAY)]
        asia_end = day * DAY + (7 - london_offset(day)) * 3600
        asia = [b for b in days[day] if b.time < asia_end]
        if bars[i].time >= asia_end and len(asia) >= 4:
            found += [(v, v, label, asia[0].time) for v, label in
                      ((max(b.high for b in asia), "đỉnh phiên Á"), (min(b.low for b in asia), "đáy phiên Á"))]

        groups: list[list] = []
        for level in sorted(found):
            if groups and level[0] - groups[-1][0][0] <= .5 * atr:
                groups[-1].append(level)
            else:
                groups.append([level])
        result = []
        for group in groups:
            named = any(not name.startswith("swing") for _, _, name, _ in group)
            if len(group) < 2 and not named:
                continue
            edges = []
            for wick, body, _, _ in group:
                # Thân nến cách râu quá xa thì chỉ lấy 0,5 ATR tính từ đầu râu.
                edges += [wick, wick + max(-.5 * atr, min(.5 * atr, body - wick))]
            low, high = min(edges), max(edges)
            pad = max(0, .25 * atr - (high - low)) / 2
            low, high = low - pad, high + pad
            kind = "support" if high < price else "resistance" if low > price else "testing"
            result.append(dict(low=low, high=high, kind=kind, start=min(level[3] for level in group),
                               touches=len(group), sources=sorted({level[2] for level in group})))
        return result

    return at


def nearest(zones: list[dict]) -> list[dict]:
    """Để chart dễ đọc: nhiều nhất một vùng mỗi loại, gần giá nhất và không đè lên nhau."""
    testing = sorted((z for z in zones if z["kind"] == "testing"), key=lambda z: -z["touches"])
    below = [z for z in reversed(zones) if z["kind"] == "support"]
    above = [z for z in zones if z["kind"] == "resistance"]
    chosen: list[dict] = []
    for side in (testing, below, above):
        free = next((z for z in side if all(z["high"] < c["low"] or z["low"] > c["high"] for c in chosen)), None)
        if free:
            chosen.append(free)
    return sorted(chosen, key=lambda z: z["low"])


def detect(bars: list[Candle], symbol: str, timeframe: str, daily=None) -> list[dict]:
    bars = [b for b in bars if b.closed]
    if not is_price_action_symbol(symbol) or len(bars) < 20:
        return []
    atr = atr_series(bars, max(1, 56 * 900 // INTERVALS[timeframe]))[-1]
    return nearest(builder(bars, timeframe, daily)(len(bars) - 1, atr))
