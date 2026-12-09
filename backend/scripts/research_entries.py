"""Bounded three-candidate entry/regime study; reserved March-April is not evaluated."""
import json
import gzip
from collections import Counter
from datetime import datetime, timezone
from scripts.run_gold_account import load, START, summarize
from scripts.run_gold_timeframes import daily, cohort
from scripts.evaluate_breakout import continuous_cohorts
from app.analysis.study import aggregate_complete, context_window
from app.analysis.experimental.entries import build_entries, CANDIDATES, HIGHER_SECONDS, VERSION
from app.analysis.backtest import run_backtest, SIMULATOR_VERSION
from app.analysis.account import simulate_account

from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def main():
    raw, coverage = load()
    native_daily, daily_meta = daily(coverage["captured_end_exclusive"])
    higher = {sec: aggregate_complete(raw, sec) for sec in (3600, 14400)}
    higher[86400] = native_daily
    results, coverage_tf, ledger = {}, {}, []
    for tf, seconds in (("15m", 900), ("30m", 1800), ("1h", 3600), ("4h", 14400), ("1d", 86400)):
        if tf == "1d":
            context, meta = native_daily, daily_meta
        else:
            context, warmup = context_window(aggregate_complete(raw, seconds), START)
            meta = dict(available_warmup=warmup, warmup_exception=False, kind="complete_15m_aggregation")
        observed = [b for b in context if b.time >= START]
        coverage_tf[tf] = meta | dict(bars=len(observed), from_time=observed[0].time,
                                      to_exclusive=observed[-1].time+seconds,
                                      higher_seconds=HIGHER_SECONDS.get(tf))
        results[tf] = {}
        for candidate in CANDIDATES:
            if tf == "1d" and candidate == "trend_pullback":
                results[tf][candidate] = dict(supported=False, reason="No captured higher daily source; no invented partial weekly candle")
                continue
            built = build_entries(context, "XAUUSD", tf, "deriv", candidate,
                                  higher.get(HIGHER_SECONDS.get(tf)))
            plans = cohort(built["plans"], observed, seconds)
            result = dict(supported=True, scope="range branch only" if tf=="1d" and candidate=="regime_hybrid" else "full candidate",
                          candidates=len(plans), eligible=sum(p["eligible"] for p in plans),
                          candidate_branches=dict(Counter(p["branch"] for p in plans)),
                          diagnostics_full_context=built["diagnostics"], episodes_full_context=len(built["episodes"]),
                          promoted=False)
            for label, fee, slip in (("gross", 0, 0), ("base", 5, 2), ("stress", 10, 5), ("lower_cost_unverified", 1, 1)):
                reference = run_backtest(plans, observed, fee, slip, 60)
                result[label] = dict(metrics=reference["metrics"], outcomes=dict(Counter(t["outcome"] for t in reference["trades"])))
                if label == "gross":
                    continue
                for risk in (.01, .02):
                    account = simulate_account(plans, observed, 1000, risk, fee_bps=fee, slippage_bps=slip)
                    result[label][f"account{risk:g}"] = summarize(account)
                    ledger.extend(dict(timeframe=tf, candidate=candidate, cost_scenario=label, ledger_kind="account", **t)
                                  for t in account["ledger"])
                if label == "base":
                    ledger.extend(dict(timeframe=tf, candidate=candidate, cost_scenario=label, ledger_kind="reference", **t) for t in reference["trades"])
                    result["windows"] = continuous_cohorts(reference["trades"], plans,
                        (("May-Jun", START, 1782864000), ("Jul-Aug", 1782864000, 1788220800),
                         ("Sep-Dec", 1788220800, coverage["captured_end_exclusive"])))
                    closed = [t for t in reference["trades"] if t["outcome"] in ("tp", "sl", "ambiguous", "structure_exit")]
                    result["monthly_exit_counts"] = dict(sorted(Counter(datetime.fromtimestamp(t["exit_time"], timezone.utc).strftime("%Y-%m") for t in closed).items()))
                    by_id = {p["id"]: p for p in plans}
                    result["closed_branch_counts"] = dict(Counter(by_id[t["id"]]["branch"] for t in closed))
            results[tf][candidate] = result
            print(tf, candidate, "eligible", result["eligible"], "base", result["base"]["metrics"],
                  "account1", result["base"]["account0.01"]["liquidation_equity"],
                  "account2", result["base"]["account0.02"]["liquidation_equity"], flush=True)
    report = dict(version=VERSION, simulator_version=SIMULATOR_VERSION, generated_at=datetime.now(timezone.utc).isoformat(),
                  protocol="docs/verification/agent-entries-protocol.md", coverage=coverage,
                  timeframe_coverage=coverage_tf, results=results, promoted=False,
                  scope="Previously observed May-Dec exploratory. March15-Apr30 reserved and not evaluated. No pristine holdout claim.",
                  costs="Gross0; base7bps/side; stress15bps/side; lower2bps/side explicitly unverified. Same original7bps entry gates.",
                  account="Original default1oz minimum/1oz step/100ozcontract,100leverage/30%margincap;1000USD;1%/2%risk;no swaps. Not a measured broker profile.")
    folder = ROOT / "docs/verification"
    (folder / "agent-entries-research.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    (folder / "agent-entries-trades.json").write_text(json.dumps(ledger, indent=2)+"\n", encoding="utf-8")
    path=folder/"agent-entries-trades.json"
    path.with_suffix(".json.gz").write_bytes(gzip.compress(path.read_bytes(),mtime=0))
    write_report(report, folder)


def write_report(d, folder):
    lines = ["# Three causal entry/regime hypotheses", "",
             "All rules were declared in agent-entries-protocol.md before measuring outcomes. This is a three-candidate exploratory experiment, not an optimizer. Existing chart/API strategies are unchanged. March15–Apr30 remains reserved for coordinator verification; this agent did not measure that period's outcomes.", "",
             "The design separates balance/range rejection from trend continuation instead of requiring trend alignment for every Spring/Test reversal.48bar episode boundaries are frozen, and breakout invalidation/expiry ends the episode. Trend continuation requires the higher candle to have closed by signal confirmation. Gold volume remains absent; score75is not probability.", "",
             "## Every primary result", "",
             "|Frame|Candidate|Eligible|Closed|Gross R|Net7bps R|Stress15bps R|Expectancy|Max DD R|1% account / closed|2% account / closed|", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for tf, variants in d["results"].items():
        for name, r in variants.items():
            if not r["supported"]:
                lines.append(f"|{tf}|{name}|unsupported: no closed higher source|||||||||")
                continue
            b=r["base"]["metrics"]; a=r["base"]["account0.01"]; a2=r["base"]["account0.02"]
            lines.append(f"|{tf}|{name}|{r['eligible']}|{b['trades']}|{r['gross']['metrics']['net_r']:+.2f}|{b['net_r']:+.2f}|{r['stress']['metrics']['net_r']:+.2f}|{b['expectancy']:+.3f}|{b['max_drawdown_r']:.2f}|${a['liquidation_equity']:.2f}/{a['closed_trades']}|${a2['liquidation_equity']:.2f}/{a2['closed_trades']}|")
    lines += ["", "## Coverage and execution", "",
              "Capture-verified Deriv reference OHLC only.15m/30m/1h/4h each use200prior complete bars; native daily only99prior bars, an explicit exception. The full capture starts March2, but all reported outcomes start May1UTC+7. Earlier rows are only causal warmup. Higher15m→1h,30m/1h→4h,4h→native1d; all higher confirmations use close_time<=signal confirmation and at least55closed higher candles. Daily trend is unsupported; daily hybrid has only the range branch and is not an independently different daily signal family.", "",
              "One-slot shared next-open simulator and actual-open account sizing are unchanged.7bpsbase/15stress are research costs, not a calibrated user's Gold broker spread.1ozminimum/1ozstep blocks many small accounts; account results use that old default for comparison, not a claim about every broker.2% is sensitivity, not a recommendation. No swaps here; missing actual bid/ask/financing prevents a real-fill profitability claim.", "",
              "Cohorts May–Jun, Jul–Aug, Sep–Dec partition the continuous-run admissions by confirmation. Exits after a cohort boundary remain with that cohort. These are not calendar mark-to-market P&L and are not fresh holdouts. Monthly frequency uses UTC exit month. Open/unfilled/cancelled and size rejections remain in JSON; positive reference R cannot be converted into dollars when account sizing rejects trades.", "",
              "## Cohorts and frequency", "", "|Frame|Candidate|May-Jun closed / R / open|Jul-Aug closed / R / open|Sep-Dec closed / R / open|Monthly exits UTC|", "|---|---|---|---|---|---|"]
    for tf, variants in d["results"].items():
        for name,r in variants.items():
            if not r["supported"]: continue
            cells=[f"{w['trades']}/{w['net_r']:+.2f}/{w['open_positions']}" for w in r["windows"].values()]
            monthly=", ".join(f"{m}:{n}" for m,n in r["monthly_exit_counts"].items())
            lines.append(f"|{tf}|{name}|"+"|".join(cells)+f"|{monthly}|")
    lines += ["", "## Economic sensitivity, not verified lower broker costs", "", "|Frame|Candidate|Net2bps R|1% equity / closed|2% equity / closed|", "|---|---|---:|---:|---:|"]
    for tf,variants in d["results"].items():
        for name,r in variants.items():
            if not r["supported"]: continue
            x=r["lower_cost_unverified"]; a=x["account0.01"]; a2=x["account0.02"]
            lines.append(f"|{tf}|{name}|{x['metrics']['net_r']:+.2f}|${a['liquidation_equity']:.2f}/{a['closed_trades']}|${a2['liquidation_equity']:.2f}/{a2['closed_trades']}|")
    lines += ["", "No candidate is promoted from this already-observed panel. All candidates, not only favorable frames, are published. A source-specific minimum-lot/cost profile and independent historical/forward checks remain coordinator tasks. A positive sparse case alone is not a completed improvement.", "",
              "Reproduce from the captured ignored data/study cache: `$env:PYTHONPATH='backend'; .venv/Scripts/python -m scripts.research_entries`. Loader checks frozen SHA manifests. Tests: `.venv/Scripts/python -m pytest backend/tests/test_experimental_entries.py -q`. Full metrics/account funnels/coverage/diagnostics: agent-entries-research.json; individual primary reference and all account-scenario records: agent-entries-trades.json.gz (uncompressed JSON also generated locally).", ""]
    (folder / "agent-entries-research.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
