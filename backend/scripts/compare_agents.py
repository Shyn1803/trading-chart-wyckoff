"""Coordinator comparison of all frozen hypotheses; no strategy combination grid."""
import json
import gzip
from datetime import datetime,timezone
from collections import Counter
from scripts.run_gold_account import load,START,summarize
from scripts.run_gold_timeframes import daily,cohort
from scripts.evaluate_v2 import ROOT
from app.analysis.study import aggregate_complete,context_window
from app.analysis.experimental.entries import build_entries,CANDIDATES,HIGHER_SECONDS
from app.analysis.experimental.exits import POLICIES,run_exit_portfolio,run_exit_account
from app.analysis.breakout import build_breakouts
from app.analysis.backtest import run_backtest,SIMULATOR_VERSION
from app.analysis.account import simulate_account
from app.analysis.research_stats import execution_diagnostics

MICRO=dict(min_quantity_oz=.1,quantity_step_oz=.1,contract_oz=1)


def evaluation_periods(captured_end):
    return (("May-Dec",START,captured_end),
            ("March-April",int(datetime(2026,3,15,tzinfo=timezone.utc).timestamp()),START))


def normalize(rows,plans):
    by_id={p["id"]:p for p in plans}
    return [r|dict(entry=r.get("entry_price",by_id[r["id"]]["entry"]),
                   stop=by_id[r["id"]]["stop"]) for r in rows]


def main():
    raw,coverage=load();native,daily_meta=daily(coverage["captured_end_exclusive"])
    periods=evaluation_periods(coverage["captured_end_exclusive"])
    results={};ledgers=[];coverage_tf={}
    for period,start,end in periods:
        source=[b for b in raw if b.time+900<=end]
        higher={s:aggregate_complete(source,s) for s in (3600,14400)}
        higher[86400]=[b for b in native if b.time+86400<=end]
        results[period]={};coverage_tf[period]={}
        for tf,sec in (("15m",900),("30m",1800),("1h",3600),("4h",14400),("1d",86400)):
            if period=="March-April" and tf in ("4h","1d"):
                coverage_tf[period][tf]=dict(excluded=True,reason="Insufficient200prior bars / native daily coverage")
                continue
            if tf=="1d":context,meta=higher[86400],daily_meta
            else:
                context,n=context_window(aggregate_complete(source,sec),start)
                meta=dict(available_warmup=n,warmup_exception=False)
            observed=[b for b in context if start<=b.time and b.time+sec<=end]
            coverage_tf[period][tf]=meta|dict(bars=len(observed),from_time=observed[0].time,to_exclusive=observed[-1].time+sec)
            results[period][tf]={}
            builders={}
            for candidate in CANDIDATES:
                if tf=="1d" and candidate=="trend_pullback":continue
                built=build_entries(context,"XAUUSD",tf,"deriv",candidate,higher.get(HIGHER_SECONDS.get(tf)))
                builders[f"entry:{candidate}"]=(cohort(built["plans"],observed,sec),None,built["diagnostics"])
            baseline=cohort(build_breakouts(context,"XAUUSD",tf,"deriv",20,1.5),observed,sec)
            for policy in POLICIES:
                builders[f"exit:{policy}"]=(baseline,policy,{})
            for name,(plans,policy,diagnostics) in builders.items():
                if policy:
                    base=run_exit_portfolio(plans,context,policy,7)
                    stress=run_exit_portfolio(plans,context,policy,15)
                    rows=normalize(base["trades"],plans)
                    account=lambda cost,risk,profile:run_exit_account(plans,observed,policy,cost,risk,context_bars=context,**profile)
                else:
                    base=run_backtest(plans,observed,5,2,60)
                    stress=run_backtest(plans,observed,10,5,60)
                    rows=base["trades"]
                    account=lambda cost,risk,profile:simulate_account(plans,observed,1000,risk,fee_bps=cost,slippage_bps=0,**profile)
                accounts={}
                for profile_name,profile in (("standard1oz",{}),("micro_assumed_step",MICRO)):
                    for risk in (.01,.02):
                        for cost in (7,15):
                            a=account(cost,risk,profile)
                            key=f"{profile_name}:risk{risk}:cost{cost}"
                            accounts[key]=summarize(a)
                            # Store all admitted account trades for review; equity arrays remain local.
                            ledgers.extend(dict(period=period,timeframe=tf,candidate=name,view="account",scenario=key,**t) for t in a["ledger"])
                stats=execution_diagnostics(rows,7)
                r=dict(base=base["metrics"],stress=stress["metrics"],diagnostics=diagnostics,
                       outcomes=dict(Counter(t["outcome"] for t in rows)),
                       cost_and_uncertainty=stats,accounts=accounts,candidates=len(plans),eligible=sum(p["eligible"] for p in plans),
                       monthly_closed=dict(Counter(datetime.fromtimestamp(t["exit_time"],timezone.utc).strftime("%Y-%m") for t in rows
                                                   if t.get("entry_time") is not None and t.get("exit_time") is not None)),
                       promoted=False)
                results[period][tf][name]=r
                ledgers.extend(dict(period=period,timeframe=tf,candidate=name,view="reference",**t) for t in rows)
                print(period,tf,name,"trades",r["base"]["trades"],"net",r["base"]["net_r"],"stress",r["stress"]["net_r"],
                      "micro1",accounts["micro_assumed_step:risk0.01:cost7"]["liquidation_equity"],flush=True)
    report=dict(generated_at=datetime.now(timezone.utc).isoformat(),execution_model=SIMULATOR_VERSION,
                coverage=coverage,timeframes=coverage_tf,results=results,promoted=False,
                protocols=["docs/verification/agent-entries-protocol.md","docs/verification/agent-exits-protocol.md","docs/superpowers/specs/2026-12-09-agent-research.md"],
                micro=dict(**MICRO,step_verified=False,account_eligibility_verified=False,source="https://deriv.com/ar/markets/commodities",evidence="Search-indexed primary snapshot, not live terminal specification"),
                costs=dict(base_bps_per_side=7,stress_bps_per_side=15,verified_broker_cost=False),
                scope="Every frozen hypothesis, no combined entry/exit grid. May-Dec reused exploratory; March-April newly evaluated historical cross-period panel, not prospective holdout.")
    folder=ROOT/"docs/verification"
    (folder/"multi-agent-comparison.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    (folder/"multi-agent-ledgers.json").write_text(json.dumps(ledgers,indent=2)+"\n",encoding="utf-8")
    path=folder/"multi-agent-ledgers.json"
    path.with_suffix(".json.gz").write_bytes(gzip.compress(path.read_bytes(),mtime=0))


if __name__=="__main__":main()
