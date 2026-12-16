"""Check Bob Volman variants on archived 2024–2026 bars.

Reads archived 5m or 15m CSVs in .team/data, which are outside the recent
candle DB used to select Crown-3. Uses overlapping windows for context building;
each signal is counted only once in its center window. This is a historical
cross-check, not a broker execution backtest. The 30m/1h/4h views use complete
groups of 15m candles; 1d uses daily groups. Only XAUUSD has 5m data.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from app.analysis import gold_breakout as g
from app.models import INTERVALS, Candle, spread_for

ROOT = Path(__file__).resolve().parents[2]
START = 1704067200  # 2024-01-01 UTC
STRIDE = 2400
WARMUP = 700
TAIL = 700


def load_csv(path: Path, end: int) -> list[Candle]:
    with path.open() as f:
        return [Candle.model_construct(
            time=int(r["time"]), open=float(r["open"]),
            high=float(r["high"]), low=float(r["low"]),
            close=float(r["close"]), volume=None, closed=True,
        ) for r in csv.DictReader(f) if int(r["time"]) >= START - 100 * g.DAY and int(r["time"]) < end + 30 * g.DAY]


def daily_bars_from(bars: list[Candle]) -> list[Candle]:
    groups: dict[int, list[Candle]] = defaultdict(list)
    for b in bars:
        groups[b.time // g.DAY].append(b)
    return [Candle.model_construct(
        time=day * g.DAY, open=xs[0].open, high=max(b.high for b in xs),
        low=min(b.low for b in xs), close=xs[-1].close, volume=None, closed=True,
    ) for day, xs in sorted(groups.items())]


def aggregate_bars(bars: list[Candle], timeframe: str) -> list[Candle]:
    if timeframe in ("5m", "15m"):
        return bars
    if timeframe == "1d":
        return daily_bars_from(bars)
    step = INTERVALS[timeframe]
    parts = step // INTERVALS["15m"]
    groups: dict[int, list[Candle]] = defaultdict(list)
    for bar in bars:
        groups[bar.time // step * step].append(bar)
    return [Candle.model_construct(
        time=start, open=xs[0].open, high=max(b.high for b in xs),
        low=min(b.low for b in xs), close=xs[-1].close, volume=None, closed=True,
    ) for start, xs in sorted(groups.items())
        if len(xs) == parts and all(b.time == start + j * INTERVALS["15m"] for j, b in enumerate(xs))]


def main(*, end_year: int = 2025, symbols: tuple[str, ...] = ("XAUUSD", "EURUSD"), variant: str = "all", timeframe: str = "15m", pb: bool = False, ps_windows: tuple[int, ...] = (3,), entry_mode: str = "next-open") -> None:
    all_variants = {
        "current": (2, 3, 4, 5, 6),
        "baseline": (2,),
        "sb_2_3": (2, 3),
        "sb_2_3_4": (2, 3, 4),
    }
    variants = all_variants if variant == "all" else {variant: all_variants[variant]}
    end = int(datetime(end_year + 1, 1, 1, tzinfo=UTC).timestamp())
    g.VOLMAN_MIN_ROOM_ATR = 1.8
    g.VOLMAN_BB_WINDOWS = (12,)
    g.VOLMAN_PS_WINDOWS = ps_windows
    g.VOLMAN_PB_ENABLED = pb
    report = {name: defaultdict(list) for name in variants}
    for symbol in symbols:
        source_tf = "5m" if timeframe == "5m" else "15m"
        path = ROOT / ".team" / "data" / f"{symbol.lower()}_{source_tf}.csv"
        bars = aggregate_bars(load_csv(path, end), timeframe)
        times = [b.time for b in bars]
        daily_bars = daily_bars_from(bars)
        daily = g.daily_rows(daily_bars)
        begin = bisect.bisect_left(times, START)
        finish = bisect.bisect_left(times, end)
        stride = 5000 if timeframe == "5m" else STRIDE
        warmup = max(WARMUP, 14 * g.DAY // INTERVALS[timeframe])
        tail = max(TAIL, 3 * g.DAY // INTERVALS[timeframe])
        for central_start in range(begin, finish, stride):
            central_end = min(central_start + stride, finish)
            left = max(0, central_start - warmup)
            right = min(len(bars), central_end + tail)
            window = bars[left:right]
            ctx = g.build_stop_context(window, timeframe, daily_bars=daily_bars)
            for name, leg_windows in variants.items():
                g.VOLMAN_SB_LEG2_WINDOWS = leg_windows
                signals = g.find_signals(
                    window, INTERVALS[timeframe], daily, timeframe=timeframe,
                    daily_bars=daily_bars, ctx=ctx, symbol=symbol,
                )
                last_bar = {1: -3, -1: -3}
                busy = 0
                for s in signals:
                    if s["sleeve"].key != g.VOLMAN_SLEEVE.key:
                        continue
                    i, sign = s["index"], s["sign"]
                    absolute_i = left + i
                    if not (central_start <= absolute_i < central_end):
                        continue
                    if i < busy and i - last_bar[sign] < g.SAME_SETUP_COOLDOWN_BARS:
                        continue
                    execution_bars = window
                    if entry_mode == "next-bar-extreme":
                        a = ctx["atr"][i]
                        trigger = (window[i].high + 0.05 * a if sign == 1
                                   else window[i].low - 0.05 * a)
                        next_bar = window[i + 1]
                        reached = next_bar.high >= trigger if sign == 1 else next_bar.low <= trigger
                        if not reached:
                            continue
                        fill = max(next_bar.open, trigger) if sign == 1 else min(next_bar.open, trigger)
                        if (s["target"] - fill) * sign <= 0:
                            continue
                        # OHLC cannot order entry and stop within one bar. The
                        # shared simulator resolves any same-bar ambiguity at SL.
                        execution_bars = window.copy()
                        execution_bars[i + 1] = next_bar.model_copy(update={"open": fill})
                    out, exit_index = g.simulate(
                        execution_bars, INTERVALS[timeframe], s, stop_ctx=ctx,
                        spread=spread_for(symbol),
                    )
                    if out["outcome"] not in g.CLOSED:
                        continue
                    last_bar[sign] = i
                    busy = max(busy, exit_index or 0)
                    report[name][symbol].append({
                        "time": window[i].time,
                        "year": datetime.fromtimestamp(window[i].time, UTC).year,
                        "pattern": s["meta"]["volman_kind"],
                        "r": out["r"],
                    })
            print(f"{symbol} {central_start - begin}/{finish - begin}", flush=True)
    summary = {}
    for name, by_symbol in report.items():
        summary[name] = {}
        for symbol, trades in by_symbol.items():
            summary[name][symbol] = {
                "count": len(trades),
                "wins": sum(t["r"] > 0 for t in trades),
                "net_r": round(sum(t["r"] for t in trades), 4),
                "by_year": {
                    str(year): {
                        "count": sum(t["year"] == year for t in trades),
                        "net_r": round(sum(t["r"] for t in trades if t["year"] == year), 4),
                    } for year in range(2024, end_year + 1)
                },
                "trades": trades,
            }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--end-year", type=int, choices=(2025, 2026), default=2025)
    parser.add_argument("--symbol", choices=("XAUUSD", "EURUSD", "both"), default="both")
    parser.add_argument("--variant", choices=("all", "current", "baseline", "sb_2_3", "sb_2_3_4"), default="current")
    parser.add_argument("--timeframe", choices=("5m", "15m", "30m", "1h", "4h", "1d"), default="15m")
    parser.add_argument("--pb", action="store_true", help="Enable Pattern Break Pullback as in live XAUUSD")
    parser.add_argument("--ps-windows", choices=("3", "3,2", "3,2,1"), default="3", help="Research one- and two-bar pullbacks")
    parser.add_argument("--entry-mode", choices=("next-open", "next-bar-extreme"), default="next-open", help="Research a next-bar stop order above/below the signal candle")
    args = parser.parse_args()
    if args.timeframe == "5m" and args.symbol != "XAUUSD":
        parser.error("5m archive is available only for XAUUSD; pass --symbol XAUUSD")
    symbols = ("XAUUSD", "EURUSD") if args.symbol == "both" else (args.symbol,)
    main(end_year=args.end_year, symbols=symbols, variant=args.variant, timeframe=args.timeframe,
         pb=args.pb, ps_windows=tuple(int(x) for x in args.ps_windows.split(",")),
         entry_mode=args.entry_mode)
