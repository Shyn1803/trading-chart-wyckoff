"""Research next-open entry filters and profit protection on archived gold bars.

Run from backend/: PYTHONPATH=. .venv/bin/python scripts/study_volman_entry_trail.py --timeframe 15m
Only closed simulated trades are reported. These comparisons are retrospective;
the selected rule has no independent forward validation.
"""

from __future__ import annotations

import argparse
import bisect
import json
from collections import defaultdict
from datetime import UTC, datetime

from app.analysis import gold_breakout as g
from app.models import INTERVALS, spread_for
from scripts.validate_volman_archive import (
    ROOT,
    START,
    aggregate_bars,
    daily_bars_from,
    load_csv,
)

POLICIES = ("base", "be_1", "be_1_5", "be_2")
FILTERS = ("all", "confirmed", "not_chased", "room_for_target", "confirmed_not_chased")


def filter_pass(name: str, features: dict) -> bool:
    confirmed = features["entry_barrier_atr"] >= .02
    not_chased = features["entry_barrier_atr"] <= .80
    room_for_target = features["room_to_target"] >= 1.0
    return {
        "all": True,
        "confirmed": confirmed,
        "not_chased": not_chased,
        "room_for_target": room_for_target,
        "confirmed_not_chased": confirmed and not_chased,
    }[name]


def outcomes(window, ctx, signal, step, spread):
    first = signal["index"] + 1
    entry = window[first].open
    sign = signal["sign"]
    risk = (entry - signal["stop"]) * sign
    result = {"base": g.simulate(window, step, signal, stop_ctx=ctx, spread=spread)}
    if risk <= 0:
        return result
    for name, threshold in (("be_1", 1.0), ("be_1_5", 1.5), ("be_2", 2.0)):
        result[name] = g.simulate(
            window, step, signal, stop_ctx=ctx, spread=spread,
            breakeven_after_close_r=threshold,
        )
    return result


def main(timeframe: str) -> None:
    end = int(datetime(2027, 1, 1, tzinfo=UTC).timestamp())
    source_tf = "5m" if timeframe == "5m" else "15m"
    bars = aggregate_bars(load_csv(ROOT / ".team" / "data" / f"xauusd_{source_tf}.csv", end), timeframe)
    times = [b.time for b in bars]
    daily_bars = daily_bars_from(bars)
    daily = g.daily_rows(daily_bars)
    begin, finish = bisect.bisect_left(times, START), bisect.bisect_left(times, end)
    step = INTERVALS[timeframe]
    stride = 5000 if timeframe == "5m" else 2400
    warmup = max(700, 14 * g.DAY // step)
    tail = max(700, 3 * g.DAY // step)
    spread = spread_for("XAUUSD")
    records = defaultdict(list)
    features_by_year = defaultdict(list)
    for central_start in range(begin, finish, stride):
        central_end = min(central_start + stride, finish)
        left = max(0, central_start - warmup)
        window = bars[left:min(len(bars), central_end + tail)]
        ctx = g.build_stop_context(window, timeframe, daily_bars=daily_bars)
        signals = g.find_signals(window, step, daily, timeframe=timeframe,
                                 daily_bars=daily_bars, ctx=ctx, symbol="XAUUSD")
        candidates = []
        for signal in signals:
            if signal["sleeve"].key != g.VOLMAN_SLEEVE.key:
                continue
            i, sign = signal["index"], signal["sign"]
            if not central_start <= left + i < central_end:
                continue
            a = ctx["atr"][i]
            entry = window[i + 1].open
            barrier = signal["level"]
            risk = (entry - signal["stop"]) * sign
            room = signal["meta"]["ahead_atr"]
            features = {
                "entry_barrier_atr": (entry - barrier) * sign / a,
                "open_gap_atr": (entry - window[i].close) * sign / a,
                "risk_atr": risk / a,
                "room_to_target": room * a / ((signal["target"] - entry) * sign) if
                    (signal["target"] - entry) * sign > 0 else -1,
                "pattern": signal["meta"]["volman_kind"],
                "year": datetime.fromtimestamp(window[i].time, UTC).year,
            }
            candidates.append((signal, features, outcomes(window, ctx, signal, step, spread)))
        for policy in POLICIES:
            for entry_filter in FILTERS:
                last_bar = {1: -3, -1: -3}
                busy = 0
                for signal, features, sims in candidates:
                    i, sign = signal["index"], signal["sign"]
                    if not filter_pass(entry_filter, features):
                        continue
                    if i < busy and i - last_bar[sign] < g.SAME_SETUP_COOLDOWN_BARS:
                        continue
                    result, exit_index = sims.get(policy, sims["base"])
                    if result["outcome"] not in g.CLOSED:
                        continue
                    last_bar[sign] = i
                    busy = max(busy, exit_index or 0)
                    key = (policy, entry_filter, features["year"])
                    records[key].append(result["r"])
                    if policy == "base" and entry_filter == "all":
                        features_by_year[features["year"]].append(features | {
                            "r": result["r"], "outcome": result["outcome"],
                            "stop_moves": len(result.get("stop_moves", [])),
                        })
        print(f"{timeframe} {central_start - begin}/{finish - begin}", flush=True)
    summary = {}
    for policy in POLICIES:
        summary[policy] = {}
        for entry_filter in FILTERS:
            summary[policy][entry_filter] = {
                str(year): {"count": len(xs), "wins": sum(x > 0 for x in xs),
                            "net_r": round(sum(xs), 4)}
                for year in (2024, 2025, 2026)
                for xs in (records[(policy, entry_filter, year)],)
            }
    print(json.dumps({"timeframe": timeframe, "summary": summary,
                      "features": features_by_year}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeframe", choices=("5m", "15m", "30m"), required=True)
    main(parser.parse_args().timeframe)
