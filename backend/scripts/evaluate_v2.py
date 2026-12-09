"""Compare two predeclared v2 variants to frozen legacy on identical candles."""
import json
import hashlib
from pathlib import Path
from datetime import datetime,timezone
from scripts.run_gold_account import load, START, summarize
from scripts.run_gold_timeframes import daily, cohort
from app.analysis.engine import analyze
from app.analysis.v2 import analyze_retest
from app.analysis.study import aggregate_complete, context_window
from app.analysis.backtest import run_backtest
from app.analysis.account import simulate_account

ROOT=Path(__file__).resolve().parents[2]


def metrics(plans,bars):
    r=run_backtest(plans,bars,5,2,60)
    s=run_backtest(plans,bars,10,5,60)
    return {"base":r["metrics"],"stress":s["metrics"],"candidate_plans":len(plans),
            "eligible":sum(p["eligible"] for p in plans),
            "outcomes":{kind:sum(t["outcome"]==kind for t in r["trades"]) for kind in sorted({t["outcome"] for t in r["trades"]})}},r["trades"]


def main():
    raw,coverage=load()
    results={};ledger=[];diagnosis={}
    for tf,sec in (("15m",900),("30m",1800),("1h",3600),("4h",14400),("1d",86400)):
        if tf=="1d":context,meta=daily(coverage["captured_end_exclusive"])
        else:context,n=context_window(aggregate_complete(raw,sec),START)
        bars=[b for b in context if b.time>=START]
        variants={"legacy":analyze(context,"XAUUSD",tf,"deriv",True),
                  "v2_structure":analyze_retest(context,"XAUUSD",tf,"deriv",True),
                  "v2_fixed":analyze_retest(context,"XAUUSD",tf,"deriv",True,structure_exit=False)}
        results[tf]={}
        for name,a in variants.items():
            plans=cohort(a["plans"],bars,sec)
            result,trades=metrics(plans,bars)
            result["account1pct"]=summarize(simulate_account(plans,bars,1000,.01))
            result["account2pct"]=summarize(simulate_account(plans,bars,1000,.02))
            result["gates"]={g:sum(g in p.get("gate_failures",[]) for p in plans) for g in ("trend","geometry","net_rr","cost_risk","stop_atr","score")}
            results[tf][name]=result
            ledger.extend({"timeframe":tf,"strategy":name,**t} for t in trades)
            if name=="legacy":
                gross={t["id"]:t for t in run_backtest(plans,bars,0,0,60)["trades"]}
                grouped={}
                for t in trades:
                    if t["outcome"] not in ("tp","sl","ambiguous","structure_exit"):continue
                    x=grouped.setdefault(f"{t['setup']}_{t['direction']}",dict(n=0,wins=0,gross_r=0,net_r=0))
                    x["n"]+=1;x["wins"]+=t["r"]>0;x["gross_r"]+=gross[t["id"]]["r"];x["net_r"]+=t["r"]
                diagnosis[tf]=grouped
            print(tf,name,result["base"],flush=True)
    report={"generated_at":datetime.now(timezone.utc).isoformat(),"scope":"May-Dec exploratory comparison, previously observed data; not new holdout",
            "coverage":coverage,
            "variants":["legacy","v2_structure","v2_fixed"],"results":results,
            "promotion":"not promoted: multi-timeframe losses and earlier final losses/insufficient samples; no parameter retuning"}
    (ROOT/"docs/verification/v2-comparison.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    (ROOT/"docs/verification/v2-reference-trades.json").write_bytes((json.dumps(ledger,indent=2)+"\n").encode())
    (ROOT/"docs/verification/v2-diagnosis.json").write_bytes((json.dumps(diagnosis,indent=2)+"\n").encode())


if __name__=="__main__":main()
