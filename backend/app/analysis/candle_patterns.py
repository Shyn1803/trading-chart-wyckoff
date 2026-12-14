"""Nhận diện mô hình nến Nhật để hiển thị; không phải tín hiệu vào lệnh.

Mỗi mô hình được chấm 10 điều kiện (CHECKS). Tiêu chí xu hướng, vị trí và xác
nhận khác nhau giữa mô hình đảo chiều, theo đà và 3 nến. Đạt đủ điều kiện
không có nghĩa là có lợi thế; xem thống kê trong candle_stats.json.
"""

import json
from bisect import bisect_right
from collections import namedtuple
from pathlib import Path

from app.analysis.gold_breakout import DAY, atr_series, daily_rows, london_offset
from app.analysis.zones import builder, nearest
from app.models import Candle, INTERVALS, is_crypto, is_price_action_symbol

STRATEGY = "candle-pattern"
VERSION = "candle-patterns/2.0.0"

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
CONTINUATION = {"soldiers", "bignen", "marubozu"}  # theo đà
CHECKS = {
    "closed": "Nến đã đóng", "trend": "Xu hướng trước", "location": "Vị trí",
    "shape": "Hình dạng và bóng nến", "size": "Kích thước", "volume": "Khối lượng", "confirm": "Nến xác nhận",
    "higher": "Khung lớn hơn", "session": "Phiên giao dịch", "reward": "SL và R:R",
}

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


def describe(zone: dict) -> str:
    return f'vùng {zone["low"]:.2f}–{zone["high"]:.2f} ({", ".join(zone["sources"])}; {zone["touches"]} lần)'


def higher_trends(bars: list[Candle], step: int, rows):
    """-> hàm (i) trả [(khung, hướng)] chỉ từ nến khung lớn đã đóng khi nến i đóng."""
    frames = []
    for name in ("1h", "4h"):
        seconds = INTERVALS[name]
        if seconds <= step:
            continue
        closes: dict[int, float] = {}
        for bar in bars:
            closes[bar.time // seconds * seconds + seconds] = bar.close
        frames.append((name, list(closes), list(closes.values())))
    if not frames and step < DAY:
        frames.append(("1d", [(row[0] + 1) * DAY for row in rows], [row[1] for row in rows]))

    def at(i):
        out = []
        for name, ends, values in frames:
            known = bisect_right(ends, bars[i].time + step)
            if known < 20:
                continue
            last = values[known - 20:known]
            out.append((name, 1 if last[-1] > sum(last) / 20 else -1))
        return out

    return at


def detect(
    bars: list[Candle], symbol: str, timeframe: str, source: str, daily=None, volumes=None
) -> list[dict]:
    bars = [b for b in bars if b.closed]
    if not is_price_action_symbol(symbol) or len(bars) < 20:
        return []
    step = INTERVALS[timeframe]
    atr = atr_series(bars, max(14, 56 * 900 // step))
    rows = daily_rows(daily or bars, include_weekends=is_crypto(symbol))
    higher = higher_trends(bars, step, rows)
    zones_at = builder(bars, timeframe, daily)
    traded = [(volumes or {}).get(bar.time, bar.volume) for bar in bars]

    def evaluate(i, sign, found):
        """-> (danh sách điều kiện, mức trigger, SL, số nến phải chờ thêm, vùng giá lúc đó, vùng khớp)."""
        main, bar, a = found[0], bars[i], atr[i]
        momentum, three = main in CONTINUATION, main in WIDE - {"soldiers"}
        size = 3 if main in WIDE else 1 if main in ("hammer", "invhammer", "dragonfly", "bignen", "marubozu", "doji") else 2
        first = i - size + 1
        span = bars[first:i + 1]
        low, high = min(b.low for b in span), max(b.high for b in span)
        word = "tăng" if sign == 1 else "giảm"
        trigger = bar.high if sign == 1 else bar.low
        stop = (low if sign == 1 else high) - sign * .1 * a
        known = zones_at(i, a)
        hit = None
        checks = []

        def add(key, status, detail):
            checks.append(dict(key=key, label=CHECKS[key], status=status, detail=detail))

        def mark(ok):
            return "pass" if ok else "fail"

        add("closed", "pass", "Chỉ xét nến đã đóng.")

        if first < 11:
            add("trend", "na", "Chưa đủ nến phía trước.")
        else:
            move = (bars[first - 1].close - bars[first - 11].close) * sign
            before = bars[first - 10:first]
            flat = max(b.high for b in before) - min(b.low for b in before) <= 3 * a
            if main == "soldiers":
                add("trend", mark(abs(move) >= a or flat), "Cần một đà rõ hoặc vùng đi ngang trước đó.")
            elif momentum:
                add("trend", mark(move >= a or flat), f"Theo đà: cần đà {word} sẵn có hoặc vừa thoát vùng đi ngang.")
            else:
                add("trend", mark(move <= -a), f"Đảo chiều: cần đà {'giảm' if sign == 1 else 'tăng'} trước đó (≥1 ATR).")

        # "near" là mép vùng giá chạm trước, "far" là mép xa theo hướng báo.
        near_edge = lambda z: z["low"] if sign == 1 else z["high"]
        far_edge = lambda z: z["high"] if sign == 1 else z["low"]
        if momentum:
            hit = next((z for z in known if (span[0].open - far_edge(z)) * sign <= 0 < (bar.close - far_edge(z)) * sign), None)
            blocked = next((z for z in known if (far_edge(z) - bar.close) * sign > 0
                            and (near_edge(z) - bar.close) * sign <= a), None)
            add("location", mark(hit or not blocked),
                f"Vừa phá {describe(hit)}." if hit else f"Cản ngay phía trước: {describe(blocked)}." if blocked
                else "Không có cản trong 1 ATR phía trước.")
        else:
            extreme = low if sign == 1 else high
            touching = [z for z in known if z["low"] - .25 * a <= extreme <= z["high"] + .25 * a
                        and (bar.close - (z["low"] + z["high"]) / 2) * sign > 0]
            hit = min(touching, key=lambda z: abs((z["low"] + z["high"]) / 2 - extreme), default=None)
            side = "hỗ trợ" if sign == 1 else "kháng cự"
            add("location", mark(hit), f"Tại {side}: {describe(hit)}." if hit else f"Không nằm tại {side}.")

        body = abs(bar.close - bar.open)
        wick = bar.high - max(bar.open, bar.close) if sign == 1 else min(bar.open, bar.close) - bar.low
        if main in ("invhammer", "doji"):
            add("shape", "na", "Dạng này vốn có bóng hoặc thân đặc biệt; bắt buộc chờ xác nhận.")
        else:
            # Thân rất nhỏ (doji chuồn chuồn) vẫn được phép có bóng ngược ngắn.
            add("shape", mark(wick <= max(body, .2 * (bar.high - bar.low))),
                "Bóng ngược hướng phải ngắn hơn thân.")

        add("size", mark(high - low >= a), f"Biên độ mô hình {(high - low) / a:.1f} ATR (cần ≥1).")

        past = [v for v in traded[max(0, i - 20):i] if v]
        if traded[i] is None or len(past) < 10:
            add("volume", "na", "Không có dữ liệu khối lượng.")
        else:
            ratio = traded[i] * len(past) / sum(past)
            add("volume", mark(ratio >= 1), f"Bằng {ratio:.1f} lần trung bình 20 nến (cần ≥1).")

        wait = 0 if three else 1
        if three:
            add("confirm", "pass", "Nến thứ ba của mô hình đã là xác nhận.")
        elif i + 1 >= len(bars):
            add("confirm", "pending", "Chờ nến kế tiếp đóng.")
        elif momentum:
            middle = (bar.open + bar.close) / 2
            add("confirm", mark((bars[i + 1].close - middle) * sign > 0), "Nến kế giữ được quá nửa thân nến tín hiệu.")
        else:
            add("confirm", mark((bars[i + 1].close - trigger) * sign > 0),
                f"Nến kế phải đóng {'trên' if sign == 1 else 'dưới'} {trigger:.2f}.")

        trends = higher(i)
        against = [name for name, direction in trends if direction != sign]
        if not trends:
            add("higher", "na", "Chưa đủ dữ liệu khung lớn.")
        else:
            add("higher", mark(not against),
                f"Ngược hướng: {', '.join(against)}." if against
                else f"Cùng hướng {word}: {', '.join(name for name, _ in trends)}.")

        day = bar.time // DAY
        start = day * DAY + (7 - london_offset(day)) * 3600
        if step >= INTERVALS["4h"]:
            add("session", "na", "Không áp dụng cho khung lớn.")
        else:
            add("session", mark(start <= bar.time < day * DAY + 18 * 3600),
                "Trong phiên London/New York. App không có lịch tin, bạn tự kiểm tra.")

        risk = (trigger - stop) * sign
        ahead = [z for z in known if z is not hit and (far_edge(z) - trigger) * sign > 0]
        if not ahead:
            add("reward", "pass", "SL ngoài mô hình; không có cản phía trước.")
        else:
            zone = min(ahead, key=lambda z: (near_edge(z) - trigger) * sign)
            room = max(0, (near_edge(zone) - trigger) * sign) / risk
            where = "nằm ngay tại giá vào" if room == 0 else f"cách {room:.1f}R"
            add("reward", mark(room >= 2), f"SL ngoài mô hình; cản gần nhất ({describe(zone)}) {where}, cần ≥2R.")
        return checks, trigger, stop, wait, known, hit

    result = []
    for i in range(2, len(bars)):
        for sign in (1, -1):
            found = match(bars, i, sign, atr[i])
            if not found:
                continue
            checks, trigger, stop, wait, known, hit = evaluate(i, sign, found)
            shown = nearest(known)
            if hit is not None and hit not in shown:
                shown.append(hit)
            applicable = [c for c in checks if c["status"] != "na"]
            passed = sum(c["status"] == "pass" for c in applicable)
            if passed == len(applicable):
                context = "Đủ điều kiện"
            elif all(c["status"] == "pass" or c["status"] == "pending" for c in applicable):
                context = "Chờ nến xác nhận"
            else:
                context = f"Đạt {passed}/{len(applicable)}"
            risk = (trigger - stop) * sign
            patterns = [dict(zip(("code", "name", "english"), (code, *NAMES[code][0 if sign == 1 else 1])),
                             continuation=code in CONTINUATION, stats=history(timeframe, code, sign))
                        for code in found]
            names = [f'{item["name"]} ({item["english"]})' for item in patterns]
            word = "tăng" if sign == 1 else "giảm"
            bar = bars[i]
            identity = f"{STRATEGY}:{source}:{symbol}:{timeframe}:{bar.time}:{sign}"
            symbols = {"pass": "✓", "fail": "✗", "pending": "…", "na": "–"}
            result.append(dict(
                id=identity, event_id=identity, strategy=STRATEGY, version=VERSION,
                symbol=symbol, source=source, timeframe=timeframe,
                setup=patterns[0]["name"] + (f" +{len(patterns) - 1}" if len(patterns) > 1 else ""),
                candle_patterns=patterns, checks=checks, confirm_bars=wait,
                zones=[z | {"hit": z is hit} for z in shown],
                direction="BUY" if sign == 1 else "SHORT",
                time=bar.time, confirmed_at=bar.time + step, expires_at=bar.time + 11 * step,
                entry=trigger, entry_low=trigger, entry_high=trigger, stop=stop,
                targets=[trigger + sign * 2 * risk], rr=2.0, score=75, eligible=False,
                status="watching", context=context,
                reason=f"{context} · mô hình báo {word}. Mức Entry/SL/TP chỉ để tham khảo, chưa được kiểm định là có lợi thế.",
                evidence=["Mô hình: " + ", ".join(names) + "."]
                + [f"{symbols[c['status']]} {c['label']}: {c['detail']}" for c in checks],
            ))
    return result
