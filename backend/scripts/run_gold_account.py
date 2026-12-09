"""Frozen Gold suggestions into exploratory $1,000 account/session simulations."""
import csv
import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from app.models import Candle
from app.analysis.engine import analyze, VERSION
from app.analysis.policy import policy_manifest
from app.analysis.study import aggregate_complete, context_window
from app.analysis.account import simulate_account, SESSIONS

ROOT=Path(__file__).resolve().parents[2]
START=int(datetime(2026,5,1,tzinfo=timezone(timedelta(hours=7))).timestamp())


def load():
    prior=json.loads((ROOT/"docs/verification/study-manifest.json").read_text())
    recent=json.loads((ROOT/"docs/verification/gold-account-manifest.json").read_text())
    datasets=[d for d in prior["datasets"]+prior["warmup"] if d["symbol"]=="XAUUSD"]+recent["datasets"]
    # Respect frozen boundaries: discard overlap from the new recent pull before old core ends.
    old_end=prior["end_exclusive"]
    merged={};duplicates=0;partials=0;overlap_same=0;overlap_revised=[]
    for d in datasets:
        encoded=(ROOT/d["file"]).read_bytes()
        if hashlib.sha256(encoded).hexdigest()!=d["sha256"]:raise ValueError("Capture SHA mismatch")
        for row in json.loads(encoded)["bars"]:
            if "account-recent" in d["file"] and row["time"]<old_end:
                if row["closed"] and row["time"]%900==0 and row["time"] in merged:
                    if merged[row["time"]]==row:overlap_same+=1
                    else:overlap_revised.append({"time":row["time"],"frozen":merged[row["time"]],"recollected":row})
                continue
            if not row["closed"] or row["time"]%900:
                partials+=1;continue
            if row["time"] in merged:
                if merged[row["time"]]!=row:raise ValueError("Conflicting overlapping account quotes")
                duplicates+=1
            merged[row["time"]]=row
    bars=[Candle(**r) for _,r in sorted(merged.items())]
    return bars,dict(source="deriv",symbol="XAUUSD",requested_from=START,
                     captured_end_exclusive=recent["end_exclusive"],aligned_bars=len(bars),removed_partial_rows=partials,
                     duplicate_identical=duplicates,gaps=sum(b.time-a.time>900 for a,b in zip(bars,bars[1:])),
                     overlap_frozen_identical=overlap_same,overlap_frozen_revised=overlap_revised,
                     captures=[{k:d[k] for k in ("file","sha256","bars")} for d in datasets])


def summarize(r):return {k:v for k,v in r.items() if k not in ("ledger","equity")}


def main():
    bars,coverage=load()
    runs={};primary={};all_ledgers=[];curves={}
    folder=ROOT/"docs/verification"
    for tf,seconds in (("15m",900),("1h",3600),("4h",14400)):
        complete=aggregate_complete(bars,seconds)
        context,warmup=context_window(complete,START)
        analysis=analyze(context,"XAUUSD",tf,"deriv",True)
        evaluate=[b for b in context if b.time>=START]
        if evaluate[0].time>START+3*86400:raise ValueError("May start missing")
        for risk in (.005,.01,.02):
            for name,session in SESSIONS.items():
                key=f"{tf}_{risk:g}_{name}"
                r=simulate_account(analysis["plans"],evaluate,1000,risk,session)
                runs[key]=summarize(r)
                if name=="24h":curves[f"{tf}_risk{risk:g}"]=r["equity"]
                if risk==.01:
                    primary[f"{tf}_{name}"]=summarize(r)
                    curves[f"{tf}_{name}"]=r["equity"]
                    for row in r["ledger"]:all_ledgers.append({"scenario":key,**row})
                print(f"{key} balance={r['realized_balance']} equity={r['liquidation_equity']} closed={r['closed_trades']} skips={r['skipped_size']}",flush=True)
        pockets={}
        for name,session in SESSIONS.items():
            if session is not None:
                r=simulate_account(analysis["plans"],evaluate,250,.01,session)
                pockets[name]=summarize(r)
        runs[f"{tf}_250pockets"]={"pockets":pockets,"total_initial":1000,
                                     "total_equity":round(sum(r["liquidation_equity"] for r in pockets.values()),2)}
        # Hypothetical carrying-cost stress, not actual broker swaps or a second strategy fit.
        for name,session in SESSIONS.items():
            r=simulate_account(analysis["plans"],evaluate,1000,.01,session,carry_rate=.10)
            runs[f"{tf}_carry10pct_{name}"]=summarize(r)
            r=simulate_account(analysis["plans"],evaluate,1000,.01,session,ambiguous_mode="assume_sl")
            runs[f"{tf}_uncertainSL_{name}"]=summarize(r)
    report=dict(engine=VERSION,policy=policy_manifest(),generated_at=datetime.now(timezone.utc).isoformat(),
                coverage=coverage,initial=1000,timezone="UTC+7",primary_risk_fraction=.01,
                assumptions={"oz_per_lot":100,"minimum_lots":.01,"lot_step":.01,"leverage":100,
                             "max_entry_margin_fraction":.3,"fee_bps_each_side":5,"slippage_bps_each_side":2,
                             "baseline_swap":0,"carry_stress_annual_notional_rate":.10,
                             "drawdown_basis":"closed candle close liquidation equity, not intrabar margin stopout",
                             "sessions":"fixed local six-hour ENTRY windows, exits always active; bins not DST-adjusted exchange sessions",
                             "independence":"each row is a fresh $1000 account; four $250 pockets are a separate $1000 total case",
                             "selection":"retrospective exploratory, no hour/risk optimization or production changes",
                             "ambiguous":"ambiguous entry paths excluded; simultaneous post-entry SL/TP uses SL",
                             "overnight":"positions may remain open across sessions/weekends; baseline excludes unknown swap",
                             "sizing":"floor oz after including estimated SL roundtrip fee/slippage and margin cap; no rounding up"},
                primary=primary,scenarios=runs)
    target=folder/"gold-account-study.json"
    target.write_bytes((json.dumps(report,indent=2)+"\n").encode())
    keys=list(all_ledgers[0]) if all_ledgers else ["scenario"]
    with (folder/"gold-account-trades.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=keys,lineterminator="\n");writer.writeheader();writer.writerows(all_ledgers)
    # Raw bar-resolution curves remain local; portable daily series committed for plotting/review.
    daily={}
    for name,curve in curves.items():
        rows={datetime.fromtimestamp(p["time"],timezone(timedelta(hours=7))).date().isoformat():p for p in curve}
        daily[name]=list(rows.values())
    (folder/"gold-account-equity.json").write_bytes((json.dumps(daily,indent=2)+"\n").encode())
    print(json.dumps({k:{field:v[field] for field in ("realized_balance","liquidation_equity","closed_trades","skipped_size")} for k,v in primary.items()},indent=2))


if __name__=="__main__":main()
