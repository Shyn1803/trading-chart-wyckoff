"""Causal price-action entry filters for the Gold Retest preview."""

from bisect import bisect_right
from dataclasses import dataclass

from app.analysis.engine import atr_at
from app.analysis.v2 import ema
from app.models import INTERVALS, Candle

STRATEGY = "gold-entry"
VERSION = "gold-entry/1.0.0-preview"


@dataclass(frozen=True)
class Profile:
    context: str
    contact_atr: float
    room_rr: float


PROFILES = {
    "1m": Profile("5m", .20, .85),
    "5m": Profile("15m", .25, .75),
    "15m": Profile("1h", .25, .65),
    "1h": Profile("4h", .30, .65),
    "4h": Profile("1d", .30, .60),
}

LABELS = {
    "entry_context": "xu hướng khung lớn",
    "entry_continuity": "chuỗi nến liên tục",
    "entry_acceptance": "giữ vùng sau phá biên",
    "entry_contact": "chạm vùng retest",
    "entry_reaction": "phản ứng nến tại vùng",
    "entry_room": "khoảng trống tới vùng cản",
}


def context_trend(bars: list[Candle], step: int, period: int):
    """Use only complete UTC buckets; the last partial bucket has no vote."""
    times, closes = [], []
    count = period // step
    if period == INTERVALS["1d"]:
        # The Gold daily break prevents six contiguous four-hour bars.
        # Use the last observed quote of each UTC day with at least 16h of bars.
        day_closes = {}
        for bar in bars:
            end = (bar.time // period + 1) * period
            n, _ = day_closes.get(end, (0, 0))
            day_closes[end] = n + 1, bar.close
        last_closed = bars[-1].time + step if bars else 0
        for end, (n, close) in day_closes.items():
            if n >= 4 and end <= last_closed:
                times.append(end)
                closes.append(close)
    else:
        for i, bar in enumerate(bars):
            close_at = bar.time + step
            if close_at % period or i + 1 < count:
                continue
            if all(bars[i - offset].time == bar.time - offset * step for offset in range(1, count)):
                times.append(close_at)
                closes.append(bar.close)
    if not closes:
        return [], []
    fast, slow = ema(closes, 20), ema(closes, 50)
    trend = [0] * len(closes)
    for i in range(49, len(closes)):
        if closes[i] >= fast[i] > slow[i] > slow[i - 5]:
            trend[i] = 1
        elif closes[i] <= fast[i] < slow[i] < slow[i - 5]:
            trend[i] = -1
    return times, trend


def first_obstacle(bars, index, entry, direction):
    """Nearest unbroken 2+2 pivot in the last 48 candles, including this close."""
    extreme = (lambda b: b.high) if direction == 1 else (lambda b: -b.low)
    history = bars[max(0, index - 47):index + 1]
    extremes = [extreme(bar) for bar in history]
    nearest = None
    max_close = entry * direction
    for i in range(len(history) - 3, 1, -1):
        if i + 3 < len(history):
            max_close = max(max_close, history[i + 3].close * direction)
        level = extremes[i]
        if level > max(max_close, extremes[i - 2], extremes[i - 1], extremes[i + 1], extremes[i + 2]):
            nearest = level if nearest is None else min(nearest, level)
    return nearest * direction if nearest is not None else None


def room_rr(entry, stop, obstacle, direction, cost):
    return ((obstacle - entry) * direction - cost) / (abs(entry - stop) + cost)


class GoldEntryChecks:
    def __init__(self, bars, timeframe):
        self.bars = bars
        self.profile = PROFILES[timeframe]
        self.step = INTERVALS[timeframe]
        self.context_times, self.trends = context_trend(bars, self.step, INTERVALS[self.profile.context])

    def apply(self, plan, parent, parent_i, i):
        bars, profile = self.bars, self.profile
        bar, prev = bars[i], bars[i - 1]
        sign = 1 if plan["direction"] == "BUY" else -1
        atr = max(atr_at(bars, i - 1), bar.close * .00001)
        continuation = plan["setup"] in ("LPS", "LPSY")
        use_high = (sign == 1) == continuation
        edge = parent["range_high"] if use_high else parent["range_low"]
        probe = bar.low if sign == 1 else bar.high
        contact = abs(probe - edge) <= profile.contact_atr * atr if continuation else (
            (probe - edge) * sign <= profile.contact_atr * atr
        )
        distance = (bar.close - edge) * sign
        intermediate = [(b.close - edge) * sign for b in bars[parent_i + 1:i]]
        breakout_atr = max(atr_at(bars, parent_i - 1), bars[parent_i].close * .00001)
        acceptance = sum(value > 0 for value in intermediate) >= 2 and all(
            value >= -.10 * breakout_atr for value in intermediate
        )
        width = bar.high - bar.low
        body = (bar.close - bar.open) * sign
        rejection_wick = min(bar.open, bar.close) - bar.low if sign == 1 else bar.high - max(bar.open, bar.close)
        close_position = ((bar.close - bar.low) if sign == 1 else (bar.high - bar.close)) / width if width else 0
        prior_extreme = prev.high if sign == 1 else prev.low
        rejection = rejection_wick >= .75 * body
        follow_through = (bar.close - prior_extreme) * sign > 0
        reaction = (width >= .25 * atr and body >= .10 * atr and close_position >= .65
                    and distance >= .05 * atr and (rejection or follow_through))
        context_i = bisect_right(self.context_times, plan["confirmed_at"]) - 1
        context = self.trends[context_i] if context_i >= 49 else None
        obstacle = first_obstacle(bars, i, bar.close, sign)
        cost = plan["round_trip_cost_usd_per_oz"]
        room = room_rr(bar.close, plan["stop"], obstacle, sign, cost) if obstacle is not None else None
        checks = {
            "entry_context": context is not None and context != -sign,
            "entry_continuity": bar.time - bars[parent_i].time == (i - parent_i) * self.step,
            "entry_acceptance": not continuation or acceptance,
            "entry_contact": contact,
            "entry_reaction": reaction,
            "entry_room": room is None or room >= profile.room_rr,
        }
        failures = [key for key, passed in checks.items() if not passed]
        evidence = [
            f"Khung {profile.context}: " + {None: "thiếu nến đóng", 0: "trung tính", 1: "tăng", -1: "giảm"}[context],
            ("Kháng cự cũ, kiểm tra vai trò hỗ trợ" if continuation and use_high else
             "Hỗ trợ cũ, kiểm tra vai trò kháng cự" if continuation else "Kháng cự" if use_high else "Hỗ trợ")
            + f" {edge:.2f}; cực trị retest {probe:.2f}.",
            f"Nến phản ứng: đóng ở {close_position:.0%} biên độ theo hướng lệnh; "
            f"{'có' if rejection else 'thiếu'} râu từ chối, {'có' if follow_through else 'thiếu'} phá cực trị nến trước.",
            f"Cản gần nhất {obstacle:.2f}: còn {room:.2f}R sau chi phí (cần {profile.room_rr:g}R)."
            if room is not None else "Không có swing cản đã xác nhận trong 48 nến gần nhất.",
        ]
        if continuation:
            evidence.append(f"Sau phá biên: {sum(value > 0 for value in intermediate)} nến trung gian đóng ngoài vùng (cần ít nhất 2).")
        return failures, evidence, obstacle
