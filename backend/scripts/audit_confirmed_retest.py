"""Compare deployed preview gates using the same frozen Gold candles and spread."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.analysis.backtest import run_backtest
from app.analysis.confirmed_retest import MIN_RR, ROUND_TRIP_SPREAD, prepare_plans
from app.analysis.engine import analyze
from app.analysis.exits import build_exit_signals
from app.analysis.study import aggregate_complete, context_window
from app.models import Candle, INTERVALS


CLOSED = {"tp", "sl", "ambiguous", "structure_exit"}
LOCAL = timezone(timedelta(hours=7))
STRESS_SPREAD = .50


def summarize(plans, bars):
    execution = run_backtest(plans, bars, 0, 0, 60)
    trades = [t for t in execution["trades"] if t["outcome"] in CLOSED]
    cohorts = defaultdict(list)
    equity = [[bars[0].time, 0]]
    net = 0.
    for trade in trades:
        net += trade["r"]
        equity.append([trade["exit_time"], round(net, 4)])
        month = datetime.fromtimestamp(trade["exit_time"], LOCAL).strftime("%Y-%m")
        cohorts[month].append(trade["r"])
    stress = sum(t["r"] - (STRESS_SPREAD - ROUND_TRIP_SPREAD) / abs(t["entry_price"] - t["stop"])
                 for t in trades)
    return dict(execution["metrics"], stress_net_r=round(stress, 2), eligible=sum(p["eligible"] for p in plans),
                gates=dict(Counter(g for p in plans for g in p["gate_failures"])),
                outcomes=dict(Counter(t["outcome"] for t in execution["trades"])), equity=equity,
                monthly={m: dict(trades=len(rows), net_r=round(sum(rows), 4)) for m, rows in cohorts.items()})


def audit(path):
    encoded = path.read_bytes()
    capture = json.loads(encoded)
    start, end = capture["start"], capture["until"]
    raw = [Candle(**b) for b in capture["bars"]]
    if (not raw or raw[0].time >= start or raw[-1].time + 900 > end or
        any(b.time % 900 or not b.closed for b in raw) or any(a.time >= b.time for a, b in zip(raw, raw[1:]))):
        raise ValueError("Expected ordered, unique and aligned closed Gold candles with warmup")
    report = dict(source=capture["source"], instrument=capture["symbol"], start=start, end=end,
                  sha256=hashlib.sha256(encoded).hexdigest(), base_spread=ROUND_TRIP_SPREAD,
                  stress_spread=STRESS_SPREAD, studies={})
    for timeframe, min_rr in MIN_RR.items():
        seconds = INTERVALS[timeframe]
        context, warmup = context_window(aggregate_complete(raw, seconds), start)
        bars = [bar for bar in context if start <= bar.time and bar.time + seconds <= end]
        events = analyze(context, "XAUUSD", timeframe, "deriv", True)["events"]
        definitions = {"v2_reference": (False, False, 1.5), "same_rr_reference": (False, False, min_rr),
                       "acceptance_only": (True, False, min_rr), "stop_only": (False, True, min_rr),
                       "preview": (True, True, min_rr)}
        results = {}
        for name, (acceptance, trigger, rr) in definitions.items():
            plans = [p for p in prepare_plans(context, events, "XAUUSD", timeframe, "deriv",
                                               minimum_rr=rr, acceptance=acceptance, trigger=trigger)
                     if bars[0].time <= p["confirmed_at"] < bars[-1].time + seconds]
            for plan in plans:
                if plan["eligible"]:
                    plan["exit_signals"] = build_exit_signals(plan, events, seconds)
            results[name] = summarize(plans, bars)
            print(timeframe, name, results[name]["trades"], results[name]["net_r"], flush=True)
        report["studies"][timeframe] = dict(warmup=warmup, bars=len(bars), first=bars[0].time,
                                             last_close=bars[-1].time + seconds, minimum_rr=min_rr, variants=results)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    args.report.write_text(json.dumps(audit(args.capture), indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
