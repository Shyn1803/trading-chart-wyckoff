"""Compare Gold entry gates on frozen Deriv candles, before the two reviewed trades."""

import argparse
import hashlib
import json
from bisect import bisect_left
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

from app.analysis.backtest import run_backtest, simulate_plan
from app.analysis.confirmed_retest import GOLD_MIN_RR, prepare_plans
from app.analysis.engine import analyze
from app.analysis.exits import build_exit_signals
from app.analysis.gold_entry import LABELS, PROFILES
from app.models import Candle, INTERVALS

TZ = timezone(timedelta(hours=7))
ROOT = Path(__file__).resolve().parents[2]
FREEZE = int(datetime(2026, 12, 9, tzinfo=TZ).timestamp())
INPUT = {
    "1m": "gold-entry-deriv-1m.json", "5m": "gold-entry-deriv-5m.json",
    "15m": "XAUUSD-deriv-2026-ytd-1796823900.json", "1h": "gold-entry-deriv-1h.json",
}
VARIANTS = {
    "baseline": None,
    "structure": {"entry_continuity", "entry_acceptance", "entry_contact"},
    "structure_reaction": {"entry_continuity", "entry_acceptance", "entry_contact", "entry_reaction"},
    "structure_reaction_context": set(LABELS) - {"entry_room"},
    "all": set(LABELS),
}


def iso(timestamp):
    return datetime.fromtimestamp(timestamp, TZ).isoformat()


def load_capture(path, timeframe):
    raw = path.read_bytes()
    capture = json.loads(raw)
    if capture["source"] != "deriv" or capture["symbol"] not in ("XAUUSD", "frxXAUUSD") or capture.get("timeframe", "15m") != timeframe:
        raise ValueError(f"Wrong dataset: {path}")
    step = INTERVALS[timeframe]
    rows = [Candle.model_validate(r) for r in capture["bars"] if r["closed"] and r["time"] % step == 0]
    if any(b.time <= a.time for a, b in zip(rows, rows[1:])) or not rows:
        raise ValueError(f"Empty, duplicate or unsorted dataset: {path}")
    return rows, {"file": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
                  "dropped": len(capture["bars"]) - len(rows), "first": iso(rows[0].time), "last": iso(rows[-1].time)}


def generate(rows, events, timeframe, filters, cost, source="deriv"):
    return list(prepare_plans(rows, events, "XAUUSD", timeframe, source, minimum_rr=GOLD_MIN_RR,
                              cost=cost, acceptance=False, trigger=False, entry_filters=filters))


def excursions(trades, bars, step):
    times = [b.time for b in bars]
    favorable, adverse = [], []
    for trade in trades:
        if trade.get("entry_price") is None:
            continue
        start = bisect_left(times, trade["entry_time"])
        window = bars[start:start+5]
        if len(window) != 5 or window[-1].time - window[0].time != 4 * step:
            continue
        entry = trade["entry_price"]
        risk = abs(entry - trade["stop"])
        up = max(0, max(b.high for b in window) - entry) / risk
        down = max(0, entry - min(b.low for b in window)) / risk
        favorable.append(up if trade["direction"] == "BUY" else down)
        adverse.append(down if trade["direction"] == "BUY" else up)
    return {"n": len(favorable), "median_mfe_r": round(median(favorable), 3) if favorable else None,
            "median_mae_r": round(median(adverse), 3) if adverse else None}


def evaluate(plans, rows, events, timeframe, start, end):
    step = INTERVALS[timeframe]
    cutoff = bisect_left([b.time for b in rows], end - step + 1)
    partition = rows[:cutoff]
    selected = [p for p in plans if start <= p["confirmed_at"] < end and p["eligible"]]
    for p in selected:
        p["exit_signals"] = build_exit_signals(p, events, step)
    report = run_backtest(selected, partition, 0, 0, 60)
    return report["metrics"] | {"eligible": len(selected), "first_5_bars": excursions(report["trades"], partition, step)}


def review(rows, timeframe):
    begin = int(datetime(2026, 12, 8, tzinfo=TZ).timestamp())
    rows = [b for b in rows if b.time >= begin]
    events = analyze(rows, "XAUUSD", timeframe, "deriv", True, include_legacy_plans=False)["events"]
    baseline = generate(rows, events, timeframe, None, .26)
    candidate = {p["time"]: p for p in generate(rows, events, timeframe, set(LABELS), .26) if p["direction"] == "SHORT"}
    requested = [datetime(2026, 12, 9, 22, 42, tzinfo=TZ), datetime(2026, 12, 10, 0, 13, tzinfo=TZ)]
    result = []
    for point in requested:
        signal = int(point.timestamp()) - 60
        base = next(p for p in baseline if p["time"] == signal and p["direction"] == "SHORT")
        revised = candidate[signal]
        trade = simulate_plan(base, rows)
        result.append({"requested_entry": point.isoformat(), "old_fill": trade, "old_tp": base["targets"][0],
                       "old_sl": base["stop"], "new_gate_failures": revised["gate_failures"], "evidence": revised["evidence"]})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/study")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = {"symbol": "XAUUSD", "source": "deriv", "freeze_exclusive": iso(FREEZE),
              "split": "last 30% of available calendar time per timeframe; first 7 days warm-up",
              "frames": {}}
    for timeframe, filename in INPUT.items():
        rows, receipt = load_capture(args.data / filename, timeframe)
        step = INTERVALS[timeframe]
        historical = [b for b in rows if b.time + step <= FREEZE]
        start = max(historical[0].time + 7 * 86400, int(datetime(2026, 1, 1, tzinfo=TZ).timestamp()))
        split = start + int((FREEZE - start) * .7) // 86400 * 86400
        events = analyze(historical, "XAUUSD", timeframe, "deriv", True, include_legacy_plans=False)["events"]
        frame = report["frames"][timeframe] = {"capture": receipt, "profile": vars(PROFILES[timeframe]),
                "candles": len(historical), "from": iso(start), "split": iso(split), "candidates": {}}
        for name, filters in VARIANTS.items():
            plans = generate(historical, events, timeframe, filters, .26)
            frame["candidates"][name] = {
                "earlier": evaluate(plans, historical, events, timeframe, start, split),
                "holdout": evaluate(plans, historical, events, timeframe, split, FREEZE),
            }
            if name in ("all", "baseline"):
                stress = generate(historical, events, timeframe, filters, .50)
                frame["candidates"][name]["holdout_spread_050"] = evaluate(stress, historical, events, timeframe, split, FREEZE)
        if timeframe == "1m":
            frame["reviewed_after_freeze"] = review(rows, timeframe)
        print(timeframe, len(historical), "done", flush=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
