"""Time-ordered Gold entry evaluation with holdout and frequency constraints."""

import argparse
import csv
import hashlib
import json
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from zoneinfo import ZoneInfo

from app.analysis.backtest import run_backtest
from app.analysis.engine import analyze, atr_at
from app.analysis.exits import build_exit_signals
from app.analysis.gold_entry import GoldEntryChecks, LABELS, PROFILES, first_obstacle, room_rr
from app.analysis.v2 import ema
from app.models import Candle, INTERVALS
from study_gold_entry import generate, iso, load_capture, INPUT
from gold_price_action import price_action_plans

DAY = 86400
START = int(datetime.fromisoformat("2024-12-09T00:00:00+07:00").timestamp())
VALIDATION = int(datetime.fromisoformat("2025-12-09T00:00:00+07:00").timestamp())
HOLDOUT = int(datetime.fromisoformat("2026-06-09T00:00:00+07:00").timestamp())
END = int(datetime.fromisoformat("2026-12-09T00:00:00+07:00").timestamp())


def rollup(bars, timeframe):
    seconds = INTERVALS[timeframe]
    groups = defaultdict(list)
    for bar in bars:
        groups[bar.time // seconds * seconds].append(bar)
    return [Candle(time=t, open=rows[0].open, close=rows[-1].close,
                   high=max(b.high for b in rows), low=min(b.low for b in rows))
            for t, rows in groups.items() if len(rows) == seconds // 60]


def load_bid_csv(path):
    bars = []
    ny = ZoneInfo("America/New_York")
    last = 0
    outside_session = 0
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            stamp = row["timestamp"]
            try:
                t = int(stamp)
                if t > 10**12:
                    t //= 1000
            except ValueError:
                t = int(datetime.fromisoformat(stamp.replace("Z", "+00:00")).replace(tzinfo=timezone.utc).timestamp())
            if t <= last or t % 60:
                raise ValueError("Bid capture duplicated, unordered or off the one-minute grid")
            last = t
            local = datetime.fromtimestamp(t, ny)
            day, hour = local.weekday(), local.hour
            if day == 5 or (day == 6 and hour < 18) or (day == 4 and hour >= 17) or hour == 17:
                outside_session += 1
                continue
            bars.append(Candle(time=t, **{k: float(row[k]) for k in ("open", "high", "low", "close")}))
    if not bars:
        raise ValueError("Bid capture has no in-session candles")
    return bars, outside_session


def continuation_plans(rows, events, timeframe, source):
    """Alternate timing: arm a pullback after the initiating event, before LPS/LPSY."""
    times = {b.time: i for i, b in enumerate(rows)}
    step = INTERVALS[timeframe]
    fast, slow = ema([b.close for b in rows], 20), ema([b.close for b in rows], 50)
    for event in events:
        if event["kind"] not in ("SOS", "SOW", "Spring", "UTAD", "UT"):
            continue
        i = times[event["time"]]
        if i < 55:
            continue
        bar = rows[i]
        side = 1 if event["direction"] == "bullish" else -1
        atr = max(atr_at(rows, i - 1), bar.close * .00001)
        cont = event["kind"] in ("SOS", "SOW")
        high, low = event["range_high"], event["range_low"]
        edge = high if (side == 1) == cont else low
        if cont:
            width = high - low
            target = edge + side * width
            # A buy above resistance uses the breakout candle's low / sell mirrors it.
            anchor = min(bar.low, edge) if side == 1 else max(bar.high, edge)
        else:
            target = high if side == 1 else low
            anchor = bar.low if side == 1 else bar.high
        stop = anchor - side * .2 * atr
        trend = (bar.close - fast[i]) * side >= 0 and (fast[i] - slow[i]) * side >= 0 and (slow[i] - slow[i - 5]) * side > 0
        yield dict(id=f"early:{event['id']}", setup="Breakout pullback" if cont else "Sweep pullback",
                   timeframe=timeframe, source=source, direction="BUY" if side == 1 else "SHORT", score=60,
                   confirmed_at=event["confirmed_at"], time=bar.time, expires_at=event["confirmed_at"] + 3 * step,
                   targets=[target], stop=stop, entry=bar.close, retest_edge=edge,
                   gate_failures=[] if trend else ["trend"], eligible=True)


def entry_features(plans, rows, timeframe):
    checks = GoldEntryChecks(rows, timeframe)
    indexes = {b.time: i for i, b in enumerate(rows)} if plans else {}
    for plan in plans:
        i = indexes[plan["time"]]
        bar, prev = rows[i], rows[i - 1]
        side = 1 if plan["direction"] == "BUY" else -1
        atr = max(atr_at(rows, i - 1), bar.close * .00001)
        h = bisect_right(checks.context_times, plan["confirmed_at"]) - 1
        trend = checks.trends[h] * side if h >= 49 else None
        width = bar.high - bar.low
        body = (bar.close - bar.open) * side
        tail = min(bar.open, bar.close) - bar.low if side == 1 else bar.high - max(bar.open, bar.close)
        position = (bar.close - bar.low if side == 1 else bar.high - bar.close) / width if width else 0
        follow = (bar.close - (prev.high if side == 1 else prev.low)) * side > 0
        yield plan | {"side": side, "atr": atr, "context": trend,
                      "price_reaction": body >= .10 * atr and position >= .60 and (tail >= .5 * body or follow),
                      "obstacle": first_obstacle(rows, i, bar.close, side)}


def candidate(entry, filters, plans, cost):
    for p in plans:
        failures = set(p["gate_failures"])
        if filters == "baseline":
            if p["eligible"]:
                yield p
            continue
        sign = p["side"]
        if "score" in failures or ("trend" in failures and filters != "broad"):
            continue
        if filters in ("context", "reaction_context") and p["context"] != 1:
            continue
        if filters in ("reaction", "reaction_context") and not p["price_reaction"]:
            continue
        if filters == "structure" and failures & {"entry_acceptance", "entry_contact", "entry_continuity"}:
            continue
        price, stop = p["entry"], p["stop"]
        if entry == "edge":
            price = p["retest_edge"]
        elif entry != "open":
            price += (stop - price) * float(entry)
        risk, reward = (price - stop) * sign, (p["targets"][0] - price) * sign
        if risk <= 0 or risk > 5 * p["atr"] or cost > .25 * risk or (reward - cost) / (risk + cost) < 2:
            continue
        obstacle = p["obstacle"]
        if filters == "room" and obstacle is not None and room_rr(price, stop, obstacle, sign, cost) < PROFILES[p["timeframe"]].room_rr:
            continue
        yield p | {"entry": price, "entry_mode": "next_open" if entry == "open" else "retest_limit",
                   "round_trip_cost_usd_per_oz": cost, "min_net_rr": 2, "max_cost_risk": .25,
                   "eligible": True} | ({"entry_room_target": obstacle, "min_entry_room_rr": PROFILES[p["timeframe"]].room_rr}
                                        if filters == "room" and obstacle is not None else {})


def frequency(report, start, end):
    fills = [t["entry_time"] for t in report["trades"] if t["outcome"] in ("tp", "sl", "ambiguous", "structure_exit")]
    gaps = [(b - a) / DAY for a, b in zip([start] + fills, fills + [end])]
    return {"days_per_trade": round((end - start) / DAY / len(fills), 2) if fills else None,
            "max_gap_days": round(max(gaps), 2), "empty_months": len({iso(t)[:7] for t in range(start, end, DAY)} -
                       {iso(t)[:7] for t in fills})}


def evaluate_candidates(plans, bars, times, signals, start, end, step):
    cutoff = bisect_left(times, end - step + 1)
    selected = [p | {"shared_exit_signals": signals[p["direction"]]} for p in plans if start <= p["confirmed_at"] < end]
    result = run_backtest(selected, bars[:cutoff], 0, 0, 60)
    return result["metrics"] | frequency(result, start, end)


def passes(metrics):
    return (metrics["win_rate"] >= 45 and metrics["days_per_trade"] is not None and metrics["days_per_trade"] <= 2
            and metrics["max_gap_days"] <= 21 and metrics["net_r"] > 0)


def rank(stats):
    train, val = stats["development"], stats["validation"]
    def suitability(m):
        pace = m["days_per_trade"] or 1000
        return min(1, m["win_rate"] / 45, 2 / pace, 21 / max(m["max_gap_days"], 1))
    return (passes(train) and passes(val), min(suitability(train), suitability(val)),
            min(train["expectancy"], val["expectancy"]))


def research(rows, timeframe, source, start, validation, holdout, end, price_action=False):
    step = INTERVALS[timeframe]
    rows = [r for r in rows if r.time + step <= end]
    times = [b.time for b in rows]
    events = analyze(rows, "XAUUSD", timeframe, source, True, include_legacy_plans=False)["events"]
    signals = {d: build_exit_signals({"direction": d, "confirmed_at": 0}, events, step) for d in ("BUY", "SHORT")}
    base = generate(rows, events, timeframe, None, .26, source)
    retest = generate(rows, events, timeframe, set(LABELS), .26, source)
    by_id = {event["id"]: event for event in events}
    for p in retest:
        p.pop("entry_room_target", None)
        p.pop("min_entry_room_rr", None)
        parent = by_id[by_id[p["event_id"]]["parent_id"]]
        use_high = (p["direction"] == "BUY") == (p["setup"] != "Test")
        p["retest_edge"] = parent["range_high" if use_high else "range_low"]
    by_family = {"retest": list(entry_features(retest, rows, timeframe)),
                 "early": list(entry_features(list(continuation_plans(rows, events, timeframe, source)), rows, timeframe))}
    by_family["combined"] = by_family["retest"] + by_family["early"]
    variants = [("baseline", "open", "baseline")]
    variants.extend(product(by_family, ("open", "0.25", "0.45", "0.60"), ("trend", "broad", "context", "reaction", "reaction_context", "room")))
    variants.extend(product(("retest",), ("open", "0.25", "0.45"), ("structure",)))
    variants.extend(product(("early",), ("edge",), ("trend", "broad", "context", "reaction", "room")))
    if price_action:
        extra = list(entry_features(list(price_action_plans(rows, timeframe)), rows, timeframe))
        by_family["sweep"] = [p for p in extra if p["setup"] == "Sweep range 48"]
        by_family["pullback"] = [p for p in extra if p["setup"] == "Pullback xu hướng"]
        by_family["expanded"] = by_family["combined"] + extra
        variants.extend(product(("sweep", "pullback", "expanded"), ("open", "edge", "0.25", "0.45"), ("trend", "context", "reaction", "room")))
    results = {}
    for family, entry, filters in variants:
        name = "/".join((family, entry, filters))
        pool = by_family.get(family, base)
        prepared = list(candidate(entry, filters, pool, .26))
        results[name] = {part: evaluate_candidates(prepared, rows, times, signals, a, b, step)
                         for part, a, b in (("development", start, validation), ("validation", validation, holdout))}
    winner = max(results, key=lambda n: rank(results[n]))
    baseline = "baseline/open/baseline"
    final = {}
    for name in dict.fromkeys((baseline, winner)):
        family, entry, filters = name.split("/")
        pool = by_family.get(family, base)
        stress = (generate(rows, events, timeframe, None, .50, source) if family == "baseline" else pool)
        final[name] = {"holdout": evaluate_candidates(list(candidate(entry, filters, pool, .26)), rows, times, signals, holdout, end, step),
                       "stress": evaluate_candidates(list(candidate(entry, filters, stress, .50)), rows, times, signals, holdout, end, step)}
    return {"candles": len(rows), "first": iso(times[0]), "last": iso(times[-1]), "selected": winner, "development_and_validation": results,
            "final": final, "passed": passes(final[winner]["holdout"]) and passes(results[winner]["validation"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bid-csv", type=Path)
    parser.add_argument("--data", type=Path, default=Path("data/study"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", nargs="+", choices=tuple(PROFILES))
    parser.add_argument("--price-action", action="store_true")
    args = parser.parse_args()
    frames = args.frames or list(PROFILES if args.bid_csv else INPUT)
    if not args.bid_csv and any(frame not in INPUT for frame in frames):
        parser.error("4h requires the two-year --bid-csv dataset")
    bid, removed = load_bid_csv(args.bid_csv) if args.bid_csv else (None, 0)
    source = "dukascopy-bid" if bid else "deriv"
    report = {"source": source, "frames": {}, "gate": "45% wins, <=2 calendar days/trade, <=21 calendar days without a fill, positive net R"}
    if bid:
        report["input"] = {"file": args.bid_csv.name, "sha256": hashlib.sha256(args.bid_csv.read_bytes()).hexdigest(),
                           "in_session_rows": len(bid), "outside_regular_session_rows": removed}
    for frame in frames:
        if bid:
            rows = bid if frame == "1m" else rollup(bid, frame)
            bounds = START, VALIDATION, HOLDOUT, END
        else:
            rows, _ = load_capture(args.data / INPUT[frame], frame)
            start = rows[0].time + 7 * DAY
            bounds = start, start + int((END - start) * .5), start + int((END - start) * .75), END
        report["frames"][frame] = {"bounds": [iso(t) for t in bounds]} | research(rows, frame, source, *bounds, price_action=args.price_action)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(frame, report["frames"][frame]["selected"], report["frames"][frame]["final"], flush=True)


if __name__ == "__main__":
    main()
