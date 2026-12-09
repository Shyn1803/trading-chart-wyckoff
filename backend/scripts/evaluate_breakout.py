"""Evaluate every frozen candidate; frequency/account tests cannot be hidden."""
import json
from collections import Counter
from datetime import datetime,timezone
from scripts.evaluate_v2 import ROOT
from scripts.run_gold_account import load,START,summarize
from scripts.run_gold_timeframes import daily,cohort
from app.analysis.study import aggregate_complete,context_window
from app.analysis.breakout import build_breakouts,VERSION
from app.analysis.backtest import run_backtest
from app.analysis.account import simulate_account


def continuous_cohorts(trades,plans,windows):
    by_id={p["id"]:p for p in plans};result={}
    for label,start,end in windows:
        rows=[t for t in trades if start<=by_id[t["id"]]["confirmed_at"]<end]
        closed=[t for t in rows if t["outcome"] in ("tp","sl","ambiguous","structure_exit")]
        result[label]=dict(trades=len(closed),net_r=round(sum(t["r"] for t in closed),4),
                           outcomes=dict(Counter(t["outcome"] for t in rows)),
                           open_positions=sum(t["outcome"]=="open" for t in rows),
                           note="Continuous-run confirmation cohort; exits may occur after cohort boundary; not calendar P&L")
    return result


def main():
    raw,coverage=load();results={};ledger=[];timeframe_coverage={}
    for tf,sec in (("15m",900),("30m",1800),("1h",3600),("4h",14400),("1d",86400)):
        if tf=="1d":context,meta=daily(coverage["captured_end_exclusive"])
        else:
            context,n=context_window(aggregate_complete(raw,sec),START)
            meta=dict(kind="complete_15m_aggregation",available_warmup=n,warmup_exception=False)
        bars=[b for b in context if b.time>=START];results[tf]={}
        timeframe_coverage[tf]=meta|dict(evaluated_bars=len(bars),from_time=bars[0].time,to_exclusive=bars[-1].time+sec)
        for lookback in (20,48):
            for risk_atr in (1.5,2.0):
                name=f"range{lookback}-risk{risk_atr}"
                plans=cohort(build_breakouts(context,"XAUUSD",tf,"deriv",lookback,risk_atr),bars,sec)
                base=run_backtest(plans,bars,5,2,60)
                stress=run_backtest(plans,bars,10,5,60)
                gross=run_backtest(plans,bars,0,0,60)
                low_cost=run_backtest(plans,bars,1,1,60)
                closed=[t for t in base["trades"] if t["outcome"] in ("tp","sl","ambiguous","structure_exit")]
                monthly=Counter(datetime.fromtimestamp(t["exit_time"],timezone.utc).strftime("%Y-%m") for t in closed)
                windows=continuous_cohorts(base["trades"],plans,(("May-Jun",START,1782864000),("Jul-Aug",1782864000,1788220800),("Sep-Dec",1788220800,coverage["captured_end_exclusive"])))
                a1=summarize(simulate_account(plans,bars,1000,.01))
                a2=summarize(simulate_account(plans,bars,1000,.02))
                low_a1=summarize(simulate_account(plans,bars,1000,.01,fee_bps=1,slippage_bps=1))
                low_a2=summarize(simulate_account(plans,bars,1000,.02,fee_bps=1,slippage_bps=1))
                stress_a2=summarize(simulate_account(plans,bars,1000,.02,fee_bps=10,slippage_bps=5))
                r=dict(base=base["metrics"],stress=stress["metrics"],gross=gross["metrics"],
                       stress_account2pct=stress_a2,
                       lower_cost_sensitivity=dict(cost_bps_per_side=2,verified_broker_cost=False,metrics=low_cost["metrics"],account1pct=low_a1,account2pct=low_a2),
                       candidates=len(plans),eligible=sum(p["eligible"] for p in plans),monthly_closed=dict(sorted(monthly.items())),
                       account1pct=a1,account2pct=a2,windows=windows,
                       outcomes=dict(Counter(t["outcome"] for t in base["trades"])))
                r["acceptance"]={"frequency":base["metrics"]["trades"]>=60 if tf in ("15m","30m") else None,
                                 "net_positive":base["metrics"]["net_r"]>0,"stress_positive":stress["metrics"]["net_r"]>0,
                                 "account_positive":a1["liquidation_equity"]>1000 and a1["closed_trades"]>0,
                                 "windows_positive":all(w["net_r"]>0 and w["open_positions"]==0 for w in windows.values())}
                r["promote"]=False # Historical exploratory panel cannot establish a prospective edge.
                results[tf][name]=r
                ledger.extend({"timeframe":tf,"candidate":name,**t} for t in base["trades"])
                print(tf,name,"closed",r["base"]["trades"],"net",r["base"]["net_r"],"stress",r["stress"]["net_r"],
                      "account1",a1["liquidation_equity"],a1["closed_trades"],"account2",a2["liquidation_equity"],a2["closed_trades"],flush=True)
    receipt=dict(version=VERSION,generated_at=datetime.now(timezone.utc).isoformat(),coverage=coverage,
                 timeframe_coverage=timeframe_coverage,
                 protocol="docs/superpowers/specs/2026-12-09-frequency-research.md",scope="Exploratory previously observed data; no fresh holdout",
                 base_cost_bps_per_side=7,stress_cost_bps_per_side=15,results=results,promoted=False)
    folder=ROOT/"docs/verification"
    (folder/"breakout-research.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    (folder/"breakout-trades.json").write_text(json.dumps(ledger,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":main()
