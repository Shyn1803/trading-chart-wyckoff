"""Refresh Deriv Gold history and compare isolated V2 changes on a frozen capture."""

import argparse
import asyncio
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.analysis.account import simulate_account
from app.analysis.backtest import run_backtest
from app.analysis.engine import analyze, atr_at
from app.analysis.exits import build_exit_signals
from app.analysis.study import aggregate_complete, context_window
from app.analysis.v2 import COST_BPS, build_retest_plans, net_geometry
from app.market.providers import deriv_bars
from app.models import INTERVALS, Candle


LOCAL = timezone(timedelta(hours=7))
START = int(datetime(2026, 5, 1, tzinfo=LOCAL).timestamp())
FRAMES = ("15m", "30m", "1h", "4h", "1d")
CANDIDATES = ("v2", "fixed_exit", "range_test_no_ema", "retest_stop", "shorter_breakout_target")
CLOSED = {"sl", "tp", "structure_exit", "ambiguous"}


async def capture(start, until):
    warmup = start - 45 * 86400
    cursor = until
    bars, pages = {}, []
    excluded = 0
    for _ in range(40):
        for attempt in range(3):
            try:
                response = await deriv_bars("15m", 1000, cursor)
                break
            except (OSError, TimeoutError, RuntimeError):
                if attempt == 2:
                    raise
                await asyncio.sleep(attempt + 1)
        accepted = [b for b in response if b.closed and b.time % 900 == 0 and b.time + 900 <= cursor]
        if not accepted:
            raise ValueError(f"Deriv pagination stopped at {cursor}")
        excluded += len(response) - len(accepted)
        for bar in accepted:
            if bar.time in bars and bars[bar.time] != bar:
                raise ValueError(f"Conflicting prices for {bar.time}")
            bars[bar.time] = bar
        cursor = min(b.time for b in accepted)
        pages.append(dict(oldest=cursor, newest=max(b.time for b in accepted), accepted=len(accepted)))
        print(f"Deriv 15m page {len(pages)}: {len(bars)} candles", flush=True)
        if cursor <= warmup:
            prior = [bars[t] for t in sorted(bars) if t < start]
            if len(aggregate_complete(prior, 14400)) >= 200:
                break
    else:
        raise ValueError("Deriv pagination did not supply 200 complete 4h warmup candles")
    daily = await deriv_bars("1d", 1000, until)
    return dict(source="deriv", symbol="frxXAUUSD", until=until, start=start, warmup=warmup,
                pages=pages, excluded=excluded, bars=[bars[t].model_dump() for t in sorted(bars)],
                daily=[b.model_dump() for b in daily if b.closed and b.time % 86400 == 0
                       and b.time + 86400 <= until])


def revise_plan(plan, candidate, bar, atr, parent):
    failures = list(plan["gate_failures"])
    if candidate == "range_test_no_ema" and plan["setup"] == "Test":
        failures = [failure for failure in failures if failure != "trend"]
    elif candidate == "retest_stop" or (candidate == "shorter_breakout_target" and plan["setup"] in ("LPS", "LPSY")):
        entry, stop, target = plan["entry"], plan["stop"], plan["targets"][0]
        sign = 1 if plan["direction"] == "BUY" else -1
        width = parent["range_high"] - parent["range_low"]
        if candidate == "retest_stop":
            stop = bar.low - .2 * atr if sign == 1 else bar.high + .2 * atr
        else:
            target -= sign * .25 * width
        rr, cost = net_geometry(entry, stop, target)
        failures = [f for f in failures if f in ("trend", "score")]
        if (entry - stop) * sign <= 0 or (target - entry) * sign <= 0 or width <= 0:
            failures.append("geometry")
        if rr < plan["min_net_rr"]:
            failures.append("net_rr")
        if cost > plan["max_cost_risk"]:
            failures.append("cost_risk")
        if abs(entry - stop) > 5 * atr:
            failures.append("stop_atr")
        plan = plan | {"stop": stop, "targets": [target], "net_rr": round(rr, 3), "cost_risk": round(cost, 3)}
    return plan | {"eligible": not failures, "gate_failures": failures}


def reference(plans, bars, fee, slippage):
    return summarize_reference(run_backtest(plans, bars, fee, slippage, 60), fee, slippage)


def summarize_reference(result, fee, slippage):
    closed = [t for t in result["trades"] if t["outcome"] in CLOSED]
    costs, gross = 0., 0.
    for trade in closed:
        entry, stop, exit_price = trade["entry_price"], trade["stop"], trade["exit_price"]
        risk = abs(entry - stop)
        sign = 1 if trade["direction"] == "BUY" else -1
        gross += sign * (exit_price - entry) / risk
        costs += (entry + exit_price) * (fee + slippage) / 10000 / risk
    return result["metrics"] | dict(gross_r=round(gross, 2), cost_r=round(costs, 2),
                                   outcomes=dict(Counter(t["outcome"] for t in result["trades"])))


def compare_shorter_target(base, shorter):
    cohorts = dict(shared=base.keys() & shorter.keys(), baseline_only=base.keys() - shorter.keys(),
                   shorter_only=shorter.keys() - base.keys())
    return {name: dict(trades=len(ids), baseline_net_r=round(sum(base.get(k, 0) for k in sorted(ids)), 4),
                       shorter_net_r=round(sum(shorter.get(k, 0) for k in sorted(ids)), 4))
            for name, ids in cohorts.items()}


def account(plans, bars, risk, minimum):
    result = simulate_account(plans, bars, risk_fraction=risk, min_quantity_oz=minimum,
                              quantity_step_oz=minimum, contract_oz=100 if minimum == 1 else 1)
    return {key: result[key] for key in ("liquidation_equity", "closed_trades", "open_positions",
                                         "skipped_size", "max_drawdown_usd", "funnel")}


def inspect_capture(payload, digest):
    start, end = payload["start"], payload["until"]
    raw = [Candle(**b) for b in payload["bars"]]
    if not raw or raw[0].time > start or raw[-1].time + 900 > end:
        raise ValueError("Capture does not cover the requested start or includes unclosed candles")
    if any(not b.closed or b.time % 900 or not (0 < b.low <= min(b.open, b.close) <= max(b.open, b.close) <= b.high)
           for b in raw) or any(b.time <= a.time for a, b in zip(raw, raw[1:])):
        raise ValueError("Capture must contain ordered, unique, aligned, valid closed 15m candles")
    start_local = datetime.fromtimestamp(start, LOCAL)
    cuts = (start, int(start_local.replace(month=9, day=1).timestamp()),
            int(start_local.replace(month=11, day=1).timestamp()), end)
    if sorted(set(cuts)) != list(cuts):
        raise ValueError("The capture must reach beyond the November evaluation boundary")
    results = {}
    for frame in FRAMES:
        seconds = INTERVALS[frame]
        if frame == "1d":
            daily = [Candle(**b) for b in payload["daily"]]
            prior = sum(b.time < start for b in daily)
            warmup = min(prior, 200)
            context = daily[prior-warmup:]
        else:
            context, warmup = context_window(aggregate_complete(raw, seconds), start)
        bars = [b for b in context if start <= b.time and b.time + seconds <= end]
        events = analyze(context, "XAUUSD", frame, "deriv", True)["events"]
        event_by_id = {event["id"]: event for event in events}
        index = {b.time: i for i, b in enumerate(context)}
        baseline = [p for p in build_retest_plans(context, events, "XAUUSD", frame, "deriv")
                    if bars[0].time <= p["confirmed_at"] < bars[-1].time + seconds]
        variants, closed_by_variant = {}, {}
        for candidate in CANDIDATES:
            plans = []
            for original in baseline:
                parent = event_by_id[event_by_id[original["event_id"]]["parent_id"]]
                i = index[original["time"]]
                atr = max(atr_at(context, i - 1), context[i].close * .00001)
                plan = revise_plan(original, candidate, context[i], atr, parent)
                if plan["eligible"] and candidate != "fixed_exit":
                    plan["exit_signals"] = build_exit_signals(plan, events, seconds)
                plans.append(plan)
            windows = []
            for lower, upper in zip(cuts, cuts[1:]):
                filtered = [p for p in plans if lower <= p["confirmed_at"] < upper]
                observed = [b for b in bars if lower <= b.time and b.time + seconds <= upper]
                windows.append(reference(filtered, observed, 5, 2))
            base = run_backtest(plans, bars, 5, 2, 60)
            closed_by_variant[candidate] = {t["id"]: t["r"] for t in base["trades"] if t["outcome"] in CLOSED}
            variants[candidate] = dict(
                candidates=len(plans), eligible=sum(p["eligible"] for p in plans),
                gates=dict(Counter(gate for p in plans for gate in p["gate_failures"])),
                base=summarize_reference(base, 5, 2), stress=reference(plans, bars, 10, 5),
                low_cost=reference(plans, bars, 1, 1), windows=windows,
                standard_1pct=account(plans, bars, .01, 1), standard_2pct=account(plans, bars, .02, 1),
                fractional_1pct=account(plans, bars, .01, .1),
            )
            base = variants[candidate]["base"]
            print(f"{frame} {candidate}: {base['trades']} closed, {base['net_r']:+.2f}R", flush=True)
        results[frame] = dict(warmup=warmup, bars=len(bars), first=bars[0].time,
                              last_close=bars[-1].time + seconds, variants=variants,
                              shorter_target_cohorts=compare_shorter_target(closed_by_variant["v2"],
                                                                             closed_by_variant["shorter_breakout_target"]))
    return dict(sha256=digest, source=payload["source"], symbol=payload["symbol"], start=start, end=end,
                last_15m_close=raw[-1].time + 900, capture_rows=len(raw), pages=payload["pages"],
                excluded=payload["excluded"], gaps=sum(b.time - a.time > 900 for a, b in zip(raw, raw[1:])),
                assumptions=dict(cost_bps_each_side={"base": 7, "stress": 15, "low_cost": 2},
                                 entry_gate_bps_each_side=COST_BPS, starting_usd=1000,
                                 standard_minimum_and_step_oz=1, fractional_minimum_and_step_oz=.1,
                                 account_swap=0, account_fractional_profile="sensitivity only",
                                 windows="UTC+7, each starts flat; overlapping prior studies, exploratory"),
                windows=cuts, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true", help="Download once into the named capture")
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    if args.capture:
        if args.data.exists():
            parser.error("A capture already exists at --data")
        payload = asyncio.run(capture(START, int(time.time()) // 900 * 900))
        args.data.parent.mkdir(parents=True, exist_ok=True)
        with args.data.open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, separators=(",", ":"))
    encoded = args.data.read_bytes()
    report = inspect_capture(json.loads(encoded), hashlib.sha256(encoded).hexdigest())
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
