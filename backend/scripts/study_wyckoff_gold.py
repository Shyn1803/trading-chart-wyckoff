"""Replay Gold V2 and Wyckoff 2.0 price-only hypotheses on frozen 2026 candles."""

import argparse
import hashlib
import json
from bisect import bisect_left
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.analysis.backtest import run_backtest
from app.analysis.engine import analyze, atr_at
from app.analysis.exits import after_entry, build_exit_signals
from app.analysis.experimental.exits import trade_metrics
from app.analysis.study import aggregate_complete, context_window
from app.analysis.v2 import build_retest_plans
from app.models import Candle, INTERVALS


LOCAL = timezone(timedelta(hours=7))
RR_LEVELS = (1, 1.25, 1.5, 2, 2.5, 3)
POLICIES = ("current", "fixed", "range_failure", "profit_reversal", "cost_breakeven")
AMBIGUOUS = {"ambiguous_entry", "cancelled", "unfilled", "open"}


def geometry(entry, plan, cost):
    sign = 1 if plan["direction"] == "BUY" else -1
    risk = (entry - plan["stop"]) * sign
    reward = (plan["targets"][0] - entry) * sign
    return risk > 0 and reward > 0 and (reward - cost) / (risk + cost) >= plan["min_net_rr"] and cost / risk <= .25


def pivot_targets(bars, i, sign):
    key = "high" if sign == 1 else "low"
    for j in range(max(2, i - 48), i - 1):
        values = [getattr(b, key) * sign for b in bars[j-2:j+3]]
        if values[2] == max(values) and values.count(values[2]) == 1:
            yield values[2] * sign


def plan_variant(plan, variant, bars, i, parent, threshold, cost):
    sign = 1 if plan["direction"] == "BUY" else -1
    bar = bars[i]
    atr = max(atr_at(bars, i - 1), bar.close * .00001)
    stop, target, entry = plan["stop"], plan["targets"][0], plan["entry"]
    trigger_order = variant in ("trigger_stop", "combined")
    valid = not any(f in ("trend", "score") for f in plan["gate_failures"])
    if trigger_order:
        extent = bar.high - bar.low
        tail = bar.high - bar.close if sign == 1 else bar.close - bar.low
        valid = valid and extent >= atr and tail <= extent / 3 and (bar.close - bar.open) * sign > 0
        entry = bar.high + .01 if sign == 1 else bar.low - .01
    if variant in ("structural_levels", "combined"):
        if plan["setup"] != "Test":
            stop = bar.low - .2 * atr if sign == 1 else bar.high + .2 * atr
        targets = list(pivot_targets(bars, i, sign))
        if plan["setup"] == "Test":
            targets.append(target)
        ahead = [(price - entry) * sign for price in targets if (price - entry) * sign > 0]
        if ahead:
            target = entry + sign * min(ahead)
        else:
            valid = False
    amended = plan | dict(entry=entry, stop=stop, targets=[target], min_net_rr=threshold,
                          trigger_order=trigger_order,
                          range_boundary=parent["range_high"] if sign == 1 else parent["range_low"],
                          signal_atr=atr)
    return amended | {"eligible": valid and abs(entry - stop) <= 5 * atr and geometry(entry, amended, cost)}


def simulate(plan, bars, times, policy, gate_cost, pnl_cost):
    sign = 1 if plan["direction"] == "BUY" else -1
    stop, target = plan["stop"], plan["targets"][0]
    original_stop = stop
    start = bisect_left(times, plan["confirmed_at"])
    entry = entry_time = pending = None
    favorable = 0.
    triggered_intrabar = False

    def done(outcome, bar_time=None, exit_price=None):
        risk = abs(entry - original_stop) if entry is not None else 0
        net = ((exit_price - entry) * sign - pnl_cost) / risk if exit_price is not None else 0
        return dict(id=plan["id"], outcome=outcome, r=round(net, 4), entry_time=entry_time,
                    exit_time=bar_time, entry_price=entry, exit_price=exit_price,
                    mfe_r=round(favorable/risk, 4) if risk else 0)

    for k in range(start, len(bars)):
        bar = bars[k]
        reached_sl = (bar.low - stop) * sign <= 0 if sign == 1 else (bar.high - stop) * sign <= 0
        reached_tp = (bar.high - target) * sign >= 0 if sign == 1 else (bar.low - target) * sign >= 0
        if entry is None:
            if bar.time >= plan["expires_at"]:
                break
            if (bar.open - stop) * sign <= 0 or (bar.open - target) * sign >= 0:
                return done("cancelled", bar.time)
            if plan["trigger_order"]:
                level = plan["entry"]
                reached_entry = bar.high >= level if sign == 1 else bar.low <= level
                if not reached_entry:
                    if reached_sl:
                        return done("cancelled", bar.time)
                    continue
                fill = max(level, bar.open) if sign == 1 else min(level, bar.open)
                triggered_intrabar = fill != bar.open
                if triggered_intrabar and reached_sl:
                    return done("ambiguous_entry", bar.time)
            else:
                fill = bar.open
            if not geometry(fill, plan, gate_cost):
                return done("cancelled", bar.time)
            entry, entry_time = fill, bar.time
        else:
            if (bar.open - stop) * sign <= 0:
                return done("sl" if stop == original_stop else "managed_stop", bar.time, bar.open)
            if (bar.open - target) * sign >= 0:
                return done("tp", bar.time, target)
            if pending:
                return done(pending, bar.time, bar.open)
            if policy != "fixed" and any(s["action"] == "exit" and s["confirmed_at"] <= bar.time
                                        and after_entry(s, entry_time) for s in plan.get("exit_signals", ())):
                return done("structure_exit", bar.time, bar.open)
        if reached_sl:
            kind = "ambiguous" if reached_tp else "sl" if stop == original_stop else "managed_stop"
            return done(kind, bar.time, stop)
        if reached_tp:
            return done("tp", bar.time, target)
        risk = abs(entry - original_stop)
        # An entry bar with an intrabar fill contributes only its known close to the decision.
        excursion = (bar.close - entry) * sign
        if not triggered_intrabar or bar.time != entry_time:
            excursion = ((bar.high if sign == 1 else bar.low) - entry) * sign
        favorable = max(favorable, excursion)
        progress = (bar.close - entry) * sign
        if policy == "range_failure" and plan["setup"] in ("LPS", "LPSY"):
            if (bar.close - plan["range_boundary"]) * sign <= -.2 * plan["signal_atr"]:
                pending = "range_failure"
        elif policy == "profit_reversal" and k > start and favorable >= risk and progress > gate_cost:
            previous = bars[k-1]
            reversed_close = bar.close < previous.low if sign == 1 else bar.close > previous.high
            if reversed_close:
                pending = "profit_reversal"
        elif policy == "cost_breakeven" and progress >= risk and risk > gate_cost:
            stop = entry + sign * gate_cost
    return done("open" if entry is not None else "unfilled")


def portfolio(plans, bars, policy, gate_cost, pnl_cost):
    times = [b.time for b in bars]
    taken, busy = [], 0
    for plan in plans:
        if not plan["eligible"] or plan["confirmed_at"] < busy:
            continue
        result = simulate(plan, bars, times, policy, gate_cost, pnl_cost)
        taken.append(result)
        busy = (result["exit_time"] + 1 if result["exit_time"] is not None else
                2**62 if result["entry_time"] is not None else plan["expires_at"])
    return taken


def paired_exits(plans, bars, baseline, gate_cost):
    lookup = {p["id"]: p for p in plans}
    times = [b.time for b in bars]
    comparison = {}
    for policy in POLICIES:
        pairs = [(original, simulate(lookup[original["id"]], bars, times, policy, gate_cost, gate_cost))
                 for original in baseline if original["outcome"] not in AMBIGUOUS]
        resolved = [(old, new) for old, new in pairs if new["outcome"] not in AMBIGUOUS]
        comparison[policy] = dict(
            paired_closed=len(resolved), baseline_net_r=round(sum(a["r"] for a, _ in resolved), 2),
            variant_net_r=round(sum(b["r"] for _, b in resolved), 2),
            loss_to_profit=sum(a["r"] < 0 < b["r"] for a, b in resolved),
            losses_reduced=sum(a["r"] < 0 and b["r"] > a["r"] for a, b in resolved),
            winners_cut=sum(a["r"] > 0 and b["r"] < a["r"] for a, b in resolved),
            outcomes=dict(Counter(b["outcome"] for _, b in resolved)),
        )
    return comparison


def inspect(payload, cost, stress, spreads):
    start, end = payload["start"], payload["until"]
    raw = [Candle(**b) for b in payload["bars"]]
    if (not raw or raw[0].time >= start or raw[-1].time + 900 > end
        or any(b.time % 900 or not b.closed or not 0 < b.low <= min(b.open, b.close) <= max(b.open, b.close) <= b.high for b in raw)
        or any(b.time <= a.time for a, b in zip(raw, raw[1:]))):
        raise ValueError("Gold capture has invalid coverage or candles")
    periods = [start] + [int(datetime(2026, m, 1, tzinfo=LOCAL).timestamp()) for m in (5, 9)] + [end]
    report = dict(capture={k: payload[k] for k in ("source", "symbol", "start", "until", "pages")},
                  round_trip_cost_usd_per_oz={"base": cost, "stress": stress}, spread_sample=spreads,
                  windows=periods, results={})
    for frame in ("15m", "30m"):
        seconds = INTERVALS[frame]
        context, warmup = context_window(aggregate_complete(raw, seconds), start)
        bars = [b for b in context if start <= b.time and b.time + seconds <= end]
        index = {b.time: i for i, b in enumerate(context)}
        events = analyze(context, "XAUUSD", frame, "deriv", True)["events"]
        by_id = {e["id"]: e for e in events}
        originals = sorted((p for p in build_retest_plans(context, events, "XAUUSD", frame, "deriv")
                            if bars[0].time <= p["confirmed_at"] < bars[-1].time + seconds),
                           key=lambda p: (p["confirmed_at"], p["id"]))
        for p in originals:
            p["exit_signals"] = build_exit_signals(p, events, seconds)
        previous = run_backtest(originals, bars, 5, 2, 60)["metrics"]

        def variant_plans(variant, rr):
            return [plan_variant(p, variant, context, index[p["time"]], by_id[by_id[p["event_id"]]["parent_id"]], rr, cost)
                    for p in originals]

        def results(plans, policy):
            base = portfolio(plans, bars, policy, cost, cost)
            return base, dict(eligible=sum(p["eligible"] for p in plans), base=trade_metrics(base),
                              spread_stress=trade_metrics(portfolio(plans, bars, policy, cost, stress)),
                              windows=[trade_metrics(portfolio([p for p in plans if lo <= p["confirmed_at"] < hi],
                                                               [b for b in bars if lo <= b.time and b.time + seconds <= hi],
                                                               policy, cost, cost)) for lo, hi in zip(periods, periods[1:])])

        plans = variant_plans("next_open", 1.5)
        baseline = portfolio(plans, bars, "current", cost, cost)
        exits = {policy: results(plans, policy)[1] for policy in POLICIES}
        rr_grid = {str(rr): results(variant_plans("next_open", rr), "current")[1] for rr in RR_LEVELS}
        entries = {variant: results(variant_plans(variant, 1.5), "current")[1]
                   for variant in ("trigger_stop", "structural_levels", "combined")}
        report["results"][frame] = dict(warmup=warmup, candles=len(bars), first_open=bars[0].time,
                                        last_close=bars[-1].time + seconds, previous_cost_baseline=previous,
                                        candle_gaps=sum(b.time - a.time > seconds for a,b in zip(bars,bars[1:])),
                                        rr_grid=rr_grid, entries=entries, exit_portfolio=exits,
                                        paired_exit=paired_exits(plans, bars, baseline, cost),
                                        sl_giveback_1r=sum(t["outcome"] == "sl" and t["mfe_r"] >= 1 for t in baseline))
        print(frame, 'reference', previous, 'cost-calibrated', exits['current']['base'], flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--spread-sample", type=Path, required=True)
    args = parser.parse_args()
    raw = args.capture.read_bytes()
    spread = json.loads(args.spread_sample.read_bytes())
    report = inspect(json.loads(raw), spread["median"], spread["p90"], spread)
    report["capture"]["sha256"] = hashlib.sha256(raw).hexdigest()
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
