"""Walk-forward probability ranking as an entry gate, with existing exit rules."""

import argparse
import json
import math
from bisect import bisect_left
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from app.analysis.backtest import simulate_plan
from app.analysis.engine import analyze
from app.analysis.exits import build_exit_signals
from app.analysis.gold_entry import PROFILES
from app.models import INTERVALS
from gold_price_action import price_action_plans
from search_gold_entries import (
    START, VALIDATION, HOLDOUT, END, candidate, continuation_plans, entry_features, evaluate_candidates,
    load_bid_csv, passes, rollup,
)
from study_gold_entry import generate, iso

KINDS = ("LPS", "LPSY", "Test", "Breakout pullback", "Sweep pullback", "Sweep range 48", "Pullback xu hướng")
SETTLED = ("tp", "sl", "ambiguous", "structure_exit")


def features(plan, bars, i, entry_kind):
    bar = bars[i]
    sign, atr = plan["side"], plan["atr"]
    entry, stop = plan["entry"], plan["stop"]
    clock = (plan["confirmed_at"] % 86400) / 86400 * 2 * math.pi
    target = plan["targets"][0]
    level = plan.get("retest_edge", entry)
    return [KINDS.index(plan["setup"]), int(entry_kind != "open"), sign,
            plan["context"] if plan["context"] is not None else math.nan,
            int(plan["price_reaction"]), int("trend" not in plan["gate_failures"]),
            math.sin(clock), math.cos(clock), math.log(atr / entry), abs(entry-stop)/atr, (target-entry)*sign/atr,
            (level-entry)*sign/atr, (plan["obstacle"]-entry)*sign/atr if plan["obstacle"] is not None else math.nan,
            (bar.high-bar.low)/atr, (bar.close-bar.open)*sign/atr,
            *( (bar.close-bars[i-j].close)*sign/atr for j in (1, 3, 8, 21, 48) )]


def sequence(plans, bars, times):
    for entry in ("open", "0.25"):
        prepared = list(candidate(entry, "broad", plans, .26))
        for plan in prepared:
            if entry != "open":
                plan["id"] += ":limit25"
            yield plan, features(plan, bars, bisect_left(times, plan["time"]), entry)


def run(bars, timeframe):
    step = INTERVALS[timeframe]
    bars = [b for b in bars if b.time + step <= END]
    times = [b.time for b in bars]
    events = analyze(bars, "XAUUSD", timeframe, "dukascopy-bid", True, include_legacy_plans=False)["events"]
    signals = {d: build_exit_signals({"direction": d, "confirmed_at": 0}, events, step) for d in ("BUY", "SHORT")}
    retests = generate(bars, events, timeframe, None, .26, "dukascopy-bid")
    plain = retests + list(continuation_plans(bars, events, timeframe, "dukascopy-bid")) + list(price_action_plans(bars, timeframe))
    seq = list(sequence(list(entry_features(plain, bars, timeframe)), bars, times))
    labels, training = [], []
    before = bisect_left(times, VALIDATION - step + 1)
    training_bars, training_times = bars[:before], times[:before]
    for plan, vector in seq:
        if not START <= plan["confirmed_at"] < VALIDATION:
            continue
        outcome = simulate_plan(plan | {"shared_exit_signals": signals[plan["direction"]]}, training_bars, 0, 0,
                                closed_times=training_times)
        if outcome["outcome"] in SETTLED or outcome["outcome"] in ("unfilled", "cancelled"):
            training.append(vector)
            labels.append(outcome["r"] > 0)
    model = HistGradientBoostingClassifier(max_iter=70, max_leaf_nodes=7, learning_rate=.07,
                                           min_samples_leaf=30, l2_regularization=10, random_state=0)
    model.fit(np.array(training), np.array(labels))
    ranked = [(p, prob) for (p, _), prob in zip(seq, model.predict_proba(np.array([v for _, v in seq]))[:, 1])]

    def gated(threshold):
        return [p for p, prob in ranked if prob >= threshold]

    report = {str(t): evaluate_candidates(gated(t), bars, times, signals, VALIDATION, HOLDOUT, step)
              for t in (0, .15, .20, .25, .30, .35, .40, .45, .50)}

    def quality(data):
        return (passes(data), min(data["win_rate"]/45, 2/(data["days_per_trade"] or 1000),
                                  21 / max(1, data["max_gap_days"])), data["expectancy"])

    threshold = max(report, key=lambda t: quality(report[t]))
    plans = gated(float(threshold))
    stress = [p | {"round_trip_cost_usd_per_oz": .50} for p in plans
              if .50 <= .25 * abs(p["entry"] - p["stop"])
              and (abs(p["targets"][0] - p["entry"]) - .50) / (abs(p["entry"] - p["stop"]) + .50) >= 2]
    return {"training_labels": len(labels), "training_win_or_fill_and_win": round(sum(labels)/len(labels)*100, 2),
            "threshold": float(threshold), "validation": report,
            "holdout": evaluate_candidates(plans, bars, times, signals, HOLDOUT, END, step),
            "stress": evaluate_candidates(stress, bars, times, signals, HOLDOUT, END, step)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bid-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", nargs="+", choices=tuple(PROFILES), default=list(PROFILES))
    args = parser.parse_args()
    bars, removed = load_bid_csv(args.bid_csv)
    report = {"bounds": [iso(t) for t in (START, VALIDATION, HOLDOUT, END)], "frames": {}}
    report["outside_regular_session_rows"] = removed
    for timeframe in args.frames:
        frame = run(bars if timeframe == "1m" else rollup(bars, timeframe), timeframe)
        report["frames"][timeframe] = frame
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(timeframe, frame["threshold"], frame["holdout"], flush=True)


if __name__ == "__main__":
    main()
