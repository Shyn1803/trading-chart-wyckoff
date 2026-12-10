"""Gold session breakout: phá vỡ mốc phiên Á / ngày trước, vào ở open nến kế tiếp.

Bốn nguồn độc lập (mỗi nguồn tối đa một lệnh mở). Thông số được tối ưu trên
XAUUSD 30m giai đoạn 2025-2026; các khung khác dùng cùng thông số.
Xem docs/verification/gold-breakout.md.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.models import Candle, INTERVALS

STRATEGY = "gold-breakout"
VERSION = "gold-breakout/1.0.0"
ROUND_TRIP_SPREAD = .26
DAY = 86400
TRENDS = (10, 20, 50)
WINDOW_HOURS = 5


@dataclass(frozen=True)
class Sleeve:
    key: str
    label: str
    session: int  # giờ London bắt đầu chờ tín hiệu
    level: str  # "asia" | "day"
    rr: float
    stop_atr: float
    trend: bool
    exit_hour: int  # giờ UTC đóng muộn nhất


# Vàng nghỉ từ 21:00 UTC (mùa hè) nên không nguồn nào giữ lệnh quá 21:00.
SLEEVES = (
    Sleeve("ldn-asia", "London · biên Á", 7, "asia", 2.0, 3, True, 21),
    Sleeve("ny-asia", "New York · biên Á", 13, "asia", 3.0, 2, True, 21),
    Sleeve("ldn-day", "London · ngày trước", 7, "day", 1.5, 1, False, 20),
    Sleeve("ny-day", "New York · ngày trước", 13, "day", 3.0, 2, True, 21),
)

TIMEFRAMES = ("1m", "5m", "15m", "30m", "1h", "4h")
# Kết quả kiểm định theo khung, hiển thị cho người dùng.
TIMEFRAME_NOTES = {
    "1m": "Khung 1m chưa được kiểm định.",
    "5m": "Khung 5m lỗ ở giai đoạn 2016-2022.",
    "4h": "Khung 4h gần như không có lợi thế khi kiểm định.",
    "1d": "Chiến lược vào lệnh theo phiên, không áp dụng cho khung 1d.",
}


def london_offset(day: int) -> int:
    noon = datetime.fromtimestamp(day * DAY + 43200, timezone.utc)

    def last_sunday(month):
        last = datetime(noon.year, month + 1, 1, tzinfo=timezone.utc) - timedelta(days=1)
        return last - timedelta(days=(last.weekday() + 1) % 7)

    return 1 if last_sunday(3) <= noon < last_sunday(10) else 0


def weekday(day: int) -> bool:
    return (day + 3) % 7 < 5  # 1970-01-01 là thứ Năm


def daily_rows(bars: list[Candle]) -> list[tuple[int, float, float, float]]:
    """(day, close, high, low) cho các ngày làm việc, sắp theo thời gian."""
    rows: dict[int, list[float]] = {}
    for bar in bars:
        day = bar.time // DAY
        if not weekday(day):
            continue
        row = rows.get(day)
        if row is None:
            rows[day] = [bar.close, bar.high, bar.low]
        else:
            row[0], row[1], row[2] = bar.close, max(row[1], bar.high), min(row[2], bar.low)
    return [(day, *rows[day]) for day in sorted(rows)]


def atr_series(bars: list[Candle], length: int) -> list[float]:
    out, ranges, total = [], [], 0.0
    for i, bar in enumerate(bars):
        value = bar.high - bar.low
        if i:
            previous = bars[i - 1].close
            value = max(value, abs(bar.high - previous), abs(bar.low - previous))
        ranges.append(value)
        total += value - (ranges[i - length] if i >= length else 0)
        out.append(max(total / min(i + 1, length), .05))
    return out


def find_signals(bars: list[Candle], step: int, daily=None) -> list[dict]:
    """Tín hiệu chỉ dùng nến đã đóng tới nến tín hiệu và các ngày trước đó."""
    if not bars:
        return []
    daily = daily_rows(bars) if daily is None else daily
    atr = atr_series(bars, max(1, 56 * 900 // step))
    days: dict[int, list[int]] = {}
    for i, bar in enumerate(bars):
        days.setdefault(bar.time // DAY, []).append(i)
    signals, past = [], 0
    for day in sorted(days):
        while past < len(daily) and daily[past][0] < day:
            past += 1
        if past < max(TRENDS):
            continue
        closes = [row[1] for row in daily[past - max(TRENDS):past]]
        vote = sum(1 if closes[-1] > sum(closes[-n:]) / n else -1 for n in TRENDS)
        offset = london_offset(day)
        for sleeve in SLEEVES:
            start = day * DAY + (sleeve.session - offset) * 3600
            end = day * DAY + sleeve.exit_hour * 3600
            if sleeve.level == "day":
                high, low = daily[past - 1][2], daily[past - 1][3]
            else:
                # Cần đủ phiên Á: cửa sổ nến phải bao trùm từ đầu ngày.
                if bars[0].time > day * DAY:
                    continue
                asia = [bars[i] for i in days[day] if bars[i].time < day * DAY + (7 - offset) * 3600]
                if len(asia) < 4:
                    continue
                high, low = max(b.high for b in asia), min(b.low for b in asia)
            directions = ((1 if vote > 0 else -1),) if sleeve.trend else (1, -1)
            for sign in directions:
                edge = high if sign == 1 else low
                for i in days[day]:
                    bar = bars[i]
                    if bar.time < start:
                        continue
                    if bar.time >= min(start + WINDOW_HOURS * 3600, end):
                        break
                    # Chỉ nến vừa cắt qua mốc, không đuổi giá đã phá từ trước.
                    if i == 0 or (bar.close - edge) * sign <= 0 or (bars[i - 1].close - edge) * sign > 0:
                        continue
                    stop = bar.close - sign * sleeve.stop_atr * atr[i]
                    risk = (bar.close - stop) * sign
                    signals.append(dict(index=i, sign=sign, sleeve=sleeve, level=edge, stop=stop,
                                        target=bar.close + sign * sleeve.rr * risk, end=end))
                    break
    return sorted(signals, key=lambda s: s["index"])


def simulate(bars: list[Candle], step: int, signal: dict) -> tuple[dict, int | None]:
    """-> (reference_outcome, chỉ số nến thoát). r đã trừ spread khứ hồi."""
    sign, stop, target, end = signal["sign"], signal["stop"], signal["target"], signal["end"]
    first = signal["index"] + 1
    empty = dict(r=0, entry_time=None, exit_time=None)
    if first >= len(bars):
        return empty | {"outcome": "unfilled"}, None
    entry = bars[first].open
    risk = (entry - stop) * sign
    if risk <= 0 or (target - entry) * sign <= 0 or bars[first].time >= end:
        return empty | {"outcome": "cancelled", "exit_time": bars[first].time}, first

    def done(outcome, price, j):
        return dict(outcome=outcome, r=round(((price - entry) * sign - ROUND_TRIP_SPREAD) / risk, 4),
                    entry_time=bars[first].time, exit_time=bars[j].time,
                    entry_price=entry, exit_price=price), j

    for j in range(first, len(bars)):
        bar = bars[j]
        # Thiếu dữ liệu tới giờ đóng: thoát tại close nến cuối cùng trước đó.
        if bar.time >= end:
            return done("time_exit", bars[j - 1].close, j - 1)
        if j > first and (bar.open - stop) * sign <= 0:
            return done("sl", bar.open, j)
        if j > first and (bar.open - target) * sign >= 0:
            return done("tp", target, j)
        if (bar.low if sign == 1 else bar.high) * sign <= stop * sign:
            return done("sl", stop, j)
        if (bar.high if sign == 1 else bar.low) * sign >= target * sign:
            return done("tp", target, j)
        if bar.time + step >= end:
            return done("time_exit", bar.close, j)
    return dict(outcome="open", r=0, entry_time=bars[first].time, exit_time=None, entry_price=entry), None


STATUS = {"open": "tracking", "tp": "target_hit", "sl": "invalidated", "cancelled": "cancelled",
          "time_exit": "time_exit", "unfilled": "confirmed"}


def build_plans(bars, symbol, timeframe, source, daily=None) -> list[dict]:
    step = INTERVALS[timeframe]
    plans, busy, taken = [], {}, set()
    for signal in find_signals(bars, step, daily):
        i, sign, sleeve = signal["index"], signal["sign"], signal["sleeve"]
        # Một lệnh mở mỗi nguồn; hai nguồn cùng nến cùng hướng chỉ tính một.
        if i < busy.get(sleeve.key, 0) or (i, sign) in taken:
            continue
        outcome, exit_index = simulate(bars, step, signal)
        busy[sleeve.key] = len(bars) + 1 if exit_index is None else exit_index
        if outcome["outcome"] != "cancelled":
            taken.add((i, sign))
        bar = bars[i]
        confirmed = bar.time + step
        planned = bar.close
        entry = outcome.get("entry_price") or planned
        risk, reward = abs(entry - signal["stop"]), abs(signal["target"] - entry)
        name = ("đỉnh" if sign == 1 else "đáy") + (" phiên Á" if sleeve.level == "asia" else " ngày trước")
        identity = f"{STRATEGY}:{source}:{symbol}:{timeframe}:{bar.time}:{sleeve.key}:{sign}"
        plans.append(dict(
            id=identity, event_id=identity, strategy=STRATEGY, version=VERSION,
            symbol=symbol, source=source, timeframe=timeframe, setup=sleeve.label,
            direction="BUY" if sign == 1 else "SHORT",
            time=bar.time, confirmed_at=confirmed, expires_at=confirmed + step,
            entry=entry, entry_low=entry, entry_high=entry, planned_entry=planned, entry_mode="next_open",
            stop=signal["stop"], targets=[signal["target"]],
            rr=round(reward / risk, 3) if risk else 0,
            net_rr=round((reward - ROUND_TRIP_SPREAD) / (risk + ROUND_TRIP_SPREAD), 3),
            round_trip_cost_usd_per_oz=ROUND_TRIP_SPREAD,
            score=75, eligible=True, gate_failures=[], status=STATUS[outcome["outcome"]],
            exit_policy="session-time",
            reason=f"Nến đóng phá {name} {signal['level']:.2f}.",
            evidence=[
                f"Nến vừa đóng {'trên' if sign == 1 else 'dưới'} {name} {signal['level']:.2f}.",
                "Cùng chiều xu hướng ngày (đa số MA 10/20/50)." if sleeve.trend else "Nguồn này không lọc xu hướng ngày.",
                f"SL {sleeve.stop_atr:g} ATR, TP {sleeve.rr:g}R, đóng muộn nhất {sleeve.exit_hour}:00 UTC.",
            ],
            reference_outcome=outcome,
        ))
    return plans


CLOSED = ("tp", "sl", "time_exit")


def metrics(trades: list[dict]) -> dict:
    wins = [t["r"] for t in trades if t["r"] > 0]
    loss = -sum(t["r"] for t in trades if t["r"] <= 0)
    total = peak = drawdown = 0.0
    for trade in sorted(trades, key=lambda t: t["exit_time"]):
        total += trade["r"]
        peak = max(peak, total)
        drawdown = max(drawdown, peak - total)
    return {
        "trades": len(trades), "wins": len(wins),
        "win_rate": round(len(wins) / len(trades) * 100, 1) if trades else 0,
        "net_r": round(total, 2),
        "expectancy": round(total / len(trades), 3) if trades else 0,
        "max_drawdown_r": round(drawdown, 2),
        "profit_factor": round(sum(wins) / loss, 2) if loss else None,
        "ambiguous": 0,
    }


def report(plans: list[dict]) -> dict:
    """Báo cáo cho Strategy Lab; các nguồn chạy song song nên không dùng bộ mô phỏng một vị thế."""
    trades = [
        {"id": p["id"], "setup": p["setup"], "direction": p["direction"], "entry": p["entry"],
         "stop": p["stop"], "target": p["targets"][0], "score": p["score"], **p["reference_outcome"]}
        for p in plans
    ]
    closed = sorted((t for t in trades if t["outcome"] in CLOSED), key=lambda t: t["exit_time"])
    equity, total = [{"index": 0, "r": 0}], 0.0
    for trade in closed:
        total += trade["r"]
        equity.append({"index": len(equity), "r": round(total, 4)})
    return {
        "execution_model": "session-fill/1.0.0", "trades": trades, "equity": equity,
        "metrics": metrics(closed),
        "assumptions": [
            "Vào tại open nến kế tiếp; SL và TP cùng nến thì tính SL trước",
            "Đóng muộn nhất 20:00 hoặc 21:00 UTC; không giữ qua đêm",
            "Bốn nguồn độc lập, có thể mở tối đa 4 lệnh cùng lúc",
            f"Đã trừ spread khứ hồi ${ROUND_TRIP_SPREAD:.2f}/oz",
        ],
        "fee_bps": 0, "slippage_bps": 0, "holdout": None, "walk_forward": [], "sensitivity": [],
    }


def analyze_gold_breakout(bars, symbol, timeframe, source, full_history, *, daily=None) -> dict:
    from app.analysis.engine import analyze

    legacy = analyze(bars, symbol, timeframe, source, True)
    closed = [b for b in bars if b.closed]
    supported = symbol == "XAUUSD" and timeframe in TIMEFRAMES
    rows = daily_rows(daily) if daily else None
    plans = build_plans(closed, symbol, timeframe, source, rows) if supported else []
    summary = legacy["summary"] | {"strategy": STRATEGY, "trade_gate": "experimental"}
    note = TIMEFRAME_NOTES.get(timeframe)
    if note:
        summary["alternative"] = note
    events = legacy["events"]
    return legacy | dict(version=VERSION, execution_model="session-fill/1.0.0", summary=summary,
                         plans=plans if full_history else plans[-80:],
                         events=events if full_history else events[-120:])
