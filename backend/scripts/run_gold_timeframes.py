"""Corrected scope: all-hours15m/30m/1h/4h/1d dollar accounts and count funnels."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from scripts.run_gold_account import load, START, summarize
from app.analysis.engine import analyze, VERSION
from app.analysis.study import aggregate_complete, context_window
from app.analysis.account import simulate_account
from app.analysis.backtest import run_backtest

ROOT=Path(__file__).resolve().parents[2]


def cohort(items,bars,seconds):
    return [item for item in items if bars[0].time<=item["confirmed_at"]<bars[-1].time+seconds]


def daily(end):
    manifest=json.loads((ROOT/"docs/verification/gold-native-daily-manifest.json").read_text())
    raw=(ROOT/manifest["file"]).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest["sha256"]:raise ValueError("Daily SHA mismatch")
    from app.models import Candle
    bars=[Candle(**b) for b in json.loads(raw)["bars"] if b["time"]%86400==0 and b["time"]+86400<=end]
    # Provider returned latest data despite earlier-end backfill request. Never use
    # that response as prior history or claim200warmup; explicitly report99available.
    before=sum(b.time<START for b in bars)
    if before<64:raise ValueError("Insufficient native daily prior context")
    used=min(before,200)
    bars=bars[max(0,before-used):]
    return bars,{"kind":"native_provider_1d","available_warmup":used,"standard_warmup":200,
                 "warmup_exception":used<200,"note":f"{used}prior daily candles used; earlier-end request did not return earlier history. Report separately; no synthetic days.",
                 "capture_sha256":manifest["sha256"]}


def main():
    raw,coverage=load()
    results={};ledgers=[];curves={};context_meta={}
    for tf,seconds in (("15m",900),("30m",1800),("1h",3600),("4h",14400),("1d",86400)):
        if tf=="1d":context,meta=daily(coverage["captured_end_exclusive"])
        else:
            context,n=context_window(aggregate_complete(raw,seconds),START)
            meta={"kind":"complete_15m_aggregation","available_warmup":n,"warmup_exception":False}
        analysis=analyze(context,"XAUUSD",tf,"deriv",True)
        evaluate=[b for b in context if b.time>=START]
        plans=cohort(analysis["plans"],evaluate,seconds)
        context_meta[tf]=meta|{"bars":len(evaluate),"from_time":evaluate[0].time,"to_exclusive":evaluate[-1].time+seconds,
                             "wyckoff_events":len(cohort(analysis["events"],evaluate,seconds))}
        scenarios={}
        for risk in (.005,.01,.02):
            r=simulate_account(plans,evaluate,1000,risk,None)
            scenarios[f"risk{risk:g}"]=summarize(r)
            curves[f"{tf}_risk{risk:g}"]=r["equity"]
            for row in r["ledger"]:ledgers.append({"timeframe":tf,"risk_fraction":risk,**row})
        reference=run_backtest(plans,evaluate,5,2,60)
        scenarios["reference_without_lot_gate"]={"metrics":reference["metrics"],"admitted_pending":len(reference["trades"]),
                                                "note":"Risk-normalized reference simulator ignores minimum lot/capital; not an executable account."}
        r=simulate_account(plans,evaluate,1000,.01,None,ambiguous_mode="assume_sl")
        scenarios["uncertain_entry_assumed_sl"]=summarize(r)
        r=simulate_account(plans,evaluate,1000,.01,None,carry_rate=.10)
        scenarios["carry10percent_notional"]=summarize(r)
        if tf=="1d":
            # Context sensitivity with a shorter but still >=48-range+18-parent history.
            i=next(i for i,b in enumerate(context) if b.time>=START)
            shorter=analyze(context[i-64:],"XAUUSD",tf,"deriv",True)
            by_id={p["id"]:p for p in plans}
            smaller={p["id"]:p for p in cohort(shorter["plans"],evaluate,seconds)}
            scenarios["daily_context_sensitivity"]={"full_prior":meta["available_warmup"],"short_prior":64,
                "same_plan_ids":set(by_id)==set(smaller),
                "same_entry_levels":set(by_id)==set(smaller) and all((p["entry"],p["stop"],p["targets"],p["eligible"])==(smaller[k]["entry"],smaller[k]["stop"],smaller[k]["targets"],smaller[k]["eligible"]) for k,p in by_id.items())}
        results[tf]=scenarios
        print(tf,scenarios["risk0.01"]["liquidation_equity"],scenarios["risk0.01"]["funnel"],flush=True)
    target=ROOT/"docs/verification"
    report={"generated_at":datetime.now(timezone.utc).isoformat(),"engine":VERSION,"scope":"timeframes not time-of-day bins; all hours",
            "initial_per_independent_frame":1000,"coverage":coverage,"timeframes":context_meta,"results":results,
            "assumptions":"Same lot1oz, risk0.5/1/2%, fee5+slip2bps per side, margin1:100cap30%, no swaps baseline, one slot; exact prior report constraints unchanged."}
    (target/"gold-timeframe-account.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    with (target/"gold-timeframe-trades.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(ledgers[0]),lineterminator="\n");writer.writeheader();writer.writerows(ledgers)
    daily_curves={}
    for name,rows in curves.items():
        points={datetime.fromtimestamp(p["time"],timezone.utc).date().isoformat():p for p in rows}
        daily_curves[name]=list(points.values())
    (target/"gold-timeframe-equity.json").write_bytes((json.dumps(daily_curves,indent=2)+"\n").encode())


if __name__=="__main__":main()
