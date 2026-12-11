"""Nhận diện mô hình nến Nhật để hiển thị; không phải tín hiệu vào lệnh.

Mỗi mô hình kèm ba điều kiện bối cảnh: xu hướng ngược trước đó, nằm tại
hỗ trợ/kháng cự, nến kế tiếp xác nhận. Kiểm định cho thấy chưa có lợi thế
(docs/verification/gold-breakout.md).
"""

import json
from collections import namedtuple
from pathlib import Path

from app.analysis.gold_breakout import DAY, atr_series, daily_rows, london_offset
from app.models import Candle, INTERVALS

STRATEGY = "candle-pattern"
VERSION = "candle-patterns/1.0.0"

# mã: ((tiếng Việt, tiếng Anh) khi báo tăng, ... khi báo giảm)
NAMES = {
    "soldiers": (("Ba chàng lính", "Three White Soldiers"), ("Ba con quạ", "Three Black Crows")),
    "star": (("Sao mai", "Morning Star"), ("Sao hôm", "Evening Star")),
    "outside_up": (("Ba nến vượt ngoài tăng", "Three Outside Up"), ("Ba nến vượt ngoài giảm", "Three Outside Down")),
    "inside_up": (("Ba nến trong thân tăng", "Three Inside Up"), ("Ba nến trong thân giảm", "Three Inside Down")),
    "engulf": (("Nhấn chìm tăng", "Bullish Engulfing"), ("Nhấn chìm giảm", "Bearish Engulfing")),
    "piercing": (("Xuyên", "Piercing Line"), ("Mây đen che phủ", "Dark Cloud Cover")),
    "harami": (("Mẹ bồng con tăng", "Bullish Harami"), ("Mẹ bồng con giảm", "Bearish Harami")),
    "hammer": (("Búa", "Hammer"), ("Sao băng", "Shooting Star")),
    "invhammer": (("Búa ngược", "Inverted Hammer"), ("Người treo cổ", "Hanging Man")),
    "dragonfly": (("Doji chuồn chuồn", "Dragonfly Doji"), ("Doji bia mộ", "Gravestone Doji")),
    "tweezer": (("Đáy nhíp", "Tweezer Bottom"), ("Đỉnh nhíp", "Tweezer Top")),
    "bignen": (("Nến thân dài tăng", "Long White Candle"), ("Nến thân dài giảm", "Long Black Candle")),
    "marubozu": (("Marubozu tăng", "Bullish Marubozu"), ("Marubozu giảm", "Bearish Marubozu")),
    "doji": (("Doji sau đà giảm", "Doji after decline"), ("Doji sau đà tăng", "Doji after advance")),
}
ORDER = list(NAMES)  # mô hình nhiều nến đứng trước để làm tên chính
WIDE = {"soldiers", "star", "outside_up", "inside_up"}
CONTINUATION = {"soldiers", "bignen", "marubozu"}

C = namedtuple("C", "o h l c")


def load_stats() -> dict:
    """Thống kê đo sẵn bằng scripts/build_candle_stats.py."""
    path = Path(__file__).with_name("candle_stats.json")
    return json.loads(path.read_text()) if path.exists() else {"horizon": 0, "timeframes": {}}


STATS = load_stats()


def history(timeframe: str, code: str, sign: int) -> dict | None:
    table = STATS["timeframes"].get(timeframe)
    row = table and table["patterns"].get(f"{code}:{'up' if sign == 1 else 'down'}")
    return row and {**row, "period": table["period"], "horizon": STATS["horizon"], "timeframe": timeframe}


def mirrored(bar: Candle, sign: int) -> C:
    """sign=-1 lật giá để một định nghĩa dùng cho cả mô hình tăng và giảm."""
    if sign == 1:
        return C(bar.open, bar.high, bar.low, bar.close)
    return C(-bar.open, -bar.low, -bar.high, -bar.close)


def match(bars: list[Candle], i: int, sign: int, atr: float) -> list[str]:
    x, y, z = (mirrored(bars[j], sign) for j in (i - 2, i - 1, i))

    def size(c):
        return max(c.h - c.l, 1e-9)

    def body(c):
        return abs(c.c - c.o)

    upper, lower = z.h - max(z.o, z.c), min(z.o, z.c) - z.l
    green, found = z.c > z.o, set()
    solid = body(z) > .1 * size(z)
    if solid and lower >= 2 * body(z) and upper <= body(z):
        found.add("hammer")
    if solid and upper >= 2 * body(z) and lower <= body(z) and y.c < y.o:
        found.add("invhammer")
    if body(z) <= .1 * size(z) and lower >= .6 * size(z):
        found.add("dragonfly")
    if green and body(z) >= .9 * size(z) and size(z) >= atr:
        found.add("marubozu")
    if green and body(z) >= .7 * size(z) and size(z) >= 1.5 * atr:
        found.add("bignen")
    if y.c < y.o and green and z.c >= y.o and z.o <= y.c:
        found.add("engulf")
    if y.c < y.o and body(y) >= .8 * atr and green and z.o >= y.c and z.c <= y.o and body(z) <= .5 * body(y):
        found.add("harami")
    if y.c < y.o and body(y) >= .8 * atr and green and z.o <= y.c and (y.o + y.c) / 2 < z.c < y.o:
        found.add("piercing")
    if y.c < y.o and green and abs(y.l - z.l) <= .1 * atr:
        found.add("tweezer")
    if x.c < x.o and body(x) >= .8 * atr and body(y) <= .4 * body(x) and green and z.c > (x.o + x.c) / 2:
        found.add("star")
    if all(c.c > c.o and body(c) >= .5 * size(c) for c in (x, y, z)) and x.c < y.c < z.c:
        found.add("soldiers")
    if x.c < x.o and body(x) >= .8 * atr and y.c > y.o and y.o >= x.c and y.c <= x.o and z.c > x.o:
        found.add("inside_up")
    if x.c < x.o and y.c > y.o and y.c >= x.o and y.o <= x.c and z.c > y.c:
        found.add("outside_up")
    if body(z) <= .1 * size(z) and size(z) >= .5 * atr and y.c < y.o and x.c < x.o:
        found.add("doji")
    # Nến bị từ chối mạnh ngược chiều thì phủ nhận mô hình, dù thân vẫn đúng hình
    # (ví dụ harami có nến thứ hai là pin bar giảm). Búa ngược vốn có dạng này.
    def rejected(c):
        wick = c.h - max(c.o, c.c)
        return wick >= 2 * body(c) and wick >= .5 * size(c)

    if rejected(z):
        found &= {"invhammer"}
    if rejected(y):
        found.discard("inside_up")
    return sorted(found, key=ORDER.index)


def swings(bars: list[Candle], k: int = 3):
    highs, lows = [], []
    for j in range(k, len(bars) - k):
        window = bars[j - k:j + k + 1]
        if bars[j].high >= max(b.high for b in window):
            highs.append(j)
        if bars[j].low <= min(b.low for b in window):
            lows.append(j)
    return highs, lows


def detect(bars: list[Candle], symbol: str, timeframe: str, source: str, daily=None) -> list[dict]:
    bars = [b for b in bars if b.closed]
    if symbol != "XAUUSD" or len(bars) < 20:
        return []
    step = INTERVALS[timeframe]
    atr = atr_series(bars, max(1, 56 * 900 // step))
    rows = daily_rows(daily or bars)
    highs, lows = swings(bars)
    days: dict[int, list[int]] = {}
    for i, bar in enumerate(bars):
        days.setdefault(bar.time // DAY, []).append(i)

    def levels(i):
        """Mức đã biết tại nến i: đỉnh/đáy ngày trước, biên phiên Á, swing đã xác nhận."""
        day = bars[i].time // DAY
        out = []
        previous = [row for row in rows if row[0] < day]
        if previous:
            out += [("đỉnh ngày trước", previous[-1][2]), ("đáy ngày trước", previous[-1][3])]
        asia_end = day * DAY + (7 - london_offset(day)) * 3600
        asia = [bars[j] for j in days[day] if bars[j].time < asia_end]
        if bars[i].time >= asia_end and len(asia) >= 4:
            out += [("đỉnh phiên Á", max(b.high for b in asia)), ("đáy phiên Á", min(b.low for b in asia))]
        out += [("đỉnh swing", bars[j].high) for j in [h for h in highs if h <= i - 6][-6:]]
        out += [("đáy swing", bars[j].low) for j in [low for low in lows if low <= i - 6][-6:]]
        return out

    result = []
    for i in range(2, len(bars)):
        for sign in (1, -1):
            found = match(bars, i, sign, atr[i])
            if not found:
                continue
            bar, a = bars[i], atr[i]
            span = bars[i - 2:i + 1] if WIDE.intersection(found) else bars[i - 1:i + 1]
            low, high = min(b.low for b in span), max(b.high for b in span)
            extreme = low if sign == 1 else high
            first = i - 2 if WIDE.intersection(found) else i - 1
            reversal = any(name not in CONTINUATION for name in found)
            trend = first >= 11 and (bars[first - 1].close - bars[first - 11].close) * sign <= -a
            near = next((f"{label} {value:.2f}" for label, value in levels(i)
                         if abs(extreme - value) <= .25 * a and (bar.close - value) * sign > 0), None)
            trigger = bar.high if sign == 1 else bar.low
            confirmed = None if i + 1 >= len(bars) else (bars[i + 1].close - trigger) * sign > 0
            if reversal and trend and near and confirmed:
                context = "Đủ bối cảnh"
            elif reversal and trend and near and confirmed is None:
                context = "Chờ nến xác nhận"
            else:
                context = "Thiếu bối cảnh"
            stop = (low if sign == 1 else high) - sign * .1 * a
            risk = (trigger - stop) * sign
            patterns = [dict(zip(("code", "name", "english"), (code, *NAMES[code][0 if sign == 1 else 1])),
                             continuation=code in CONTINUATION, stats=history(timeframe, code, sign))
                        for code in found]
            names = [f'{item["name"]} ({item["english"]})' for item in patterns]
            word = "tăng" if sign == 1 else "giảm"
            identity = f"{STRATEGY}:{source}:{symbol}:{timeframe}:{bar.time}:{sign}"
            yes = {True: "có", False: "không", None: "chưa đóng"}
            result.append(dict(
                id=identity, event_id=identity, strategy=STRATEGY, version=VERSION,
                symbol=symbol, source=source, timeframe=timeframe,
                setup=patterns[0]["name"] + (f" +{len(patterns) - 1}" if len(patterns) > 1 else ""),
                candle_patterns=patterns,
                direction="BUY" if sign == 1 else "SHORT",
                time=bar.time, confirmed_at=bar.time + step, expires_at=bar.time + 11 * step,
                entry=trigger, entry_low=trigger, entry_high=trigger, stop=stop,
                targets=[trigger + sign * 2 * risk], rr=2.0, score=75, eligible=False,
                status="watching", context=context,
                reason=f"{context} · mô hình báo {word}. Mức Entry/SL/TP chỉ để tham khảo, chưa được kiểm định là có lợi thế.",
                evidence=[
                    "Mô hình: " + ", ".join(names) + ".",
                    f"Xu hướng ngược trước đó: {yes[bool(trend)]}.",
                    f"Tại hỗ trợ/kháng cự: {near or 'không'}.",
                    f"Nến kế xác nhận: {yes[confirmed]}.",
                    f"Entry khi vượt cực trị nến tín hiệu {trigger:.2f}; SL ngoài mô hình; TP 2R.",
                ],
            ))
    return result
