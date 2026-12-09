"""Frozen three-policy exit comparison; fixed-entry paired and portfolio views separate."""
import json
import gzip
from collections import Counter
from datetime import datetime,timezone
from scripts.run_gold_account import ROOT,load,START
from scripts.run_gold_timeframes import daily,cohort
from app.analysis.study import aggregate_complete,context_window
from app.analysis.breakout import build_breakouts
from app.analysis.experimental.exits import POLICIES,EXIT_MODEL_VERSION,simulate_exit,trade_metrics,run_exit_portfolio,run_exit_account
from app.analysis.backtest import run_backtest
from app.analysis.account import simulate_account


def repriced(rows,plans,cost):
    by_id={p["id"]:p for p in plans};out=[]
    for r in rows:
        if r.get("entry_price") is None or r.get("exit_price") is None:
            out.append(r);continue
        p=by_id[r["id"]];entry=r["entry_price"];exit=r["exit_price"]
        risk=abs(entry-p["stop"]);sign=1 if p["direction"]=="BUY" else -1
        out.append(r|{"r":round(((exit-entry)*sign-(entry+exit)*cost/10000)/risk,4)})
    return out


def main():
    raw,coverage=load();results={};ledgers=[];metadata={}
    for tf,sec in (("15m",900),("30m",1800),("1h",3600),("4h",14400),("1d",86400)):
        if tf=="1d":context,meta=daily(coverage["captured_end_exclusive"])
        else:
            context,n=context_window(aggregate_complete(raw,sec),START)
            meta=dict(kind="complete15maggregation",available_warmup=n,warmup_exception=False)
        bars=[b for b in context if b.time>=START]
        plans=cohort(build_breakouts(context,"XAUUSD",tf,"deriv",20,1.5),bars,sec)
        baseline=run_exit_portfolio(plans,bars,"fixed3r",7)
        shared=run_backtest(plans,bars,5,2,60)
        assert baseline["metrics"]["trades"]==shared["metrics"]["trades"]
        assert baseline["metrics"]["net_r"]==shared["metrics"]["net_r"]
        admitted={r["id"] for r in baseline["trades"]}
        paired_plans=[p for p in plans if p["id"] in admitted]
        metadata[tf]=meta|dict(bars=len(bars),from_time=bars[0].time,to_exclusive=bars[-1].time+sec,
                              candidates=len(plans),eligible=sum(p["eligible"] for p in plans),baseline_admissions=len(admitted))
        results[tf]={}
        for policy in POLICIES:
            paired=[dict(id=p["id"],direction=p["direction"],**simulate_exit(p,context,policy,7)) for p in paired_plans]
            baseline_by_id={r["id"]:r for r in baseline["trades"]}
            matched=[r for r in paired if r.get("entry_time") is not None and r.get("exit_time") is not None
                     and baseline_by_id[r["id"]].get("entry_time") is not None and baseline_by_id[r["id"]].get("exit_time") is not None]
            matched_base=[baseline_by_id[r["id"]] for r in matched]
            matched_summary=dict(count=len(matched),baseline_net_r=round(sum(r["r"] for r in matched_base),4),
                                 alternative_net_r=round(sum(r["r"] for r in matched),4),
                                 delta_net_r=round(sum(r["r"]-baseline_by_id[r["id"]]["r"] for r in matched),4),
                                 note="Both exits observed within horizon; horizon-censored entry pairs excluded from this delta only")
            portfolio=run_exit_portfolio(plans,context,policy,7)
            # Keep the original full-run admissions; no calendar slot resets.
            windows={}
            by_id={p["id"]:p for p in plans}
            for name,left,right in (("May-Jun",START,1782864000),("Jul-Aug",1782864000,1788220800),("Sep-Dec",1788220800,coverage["captured_end_exclusive"])):
                rows=[r for r in portfolio["trades"] if left<=by_id[r["id"]]["confirmed_at"]<right]
                windows[name]=trade_metrics(rows)
            accounts={}
            for cost in (7,15):
                for risk in (.01,.02):
                    a=run_exit_account(plans,bars,policy,cost,risk,context_bars=context)
                    if policy=="fixed3r":
                        shared=simulate_account(plans,bars,1000,risk,fee_bps=cost,slippage_bps=0)
                        assert a["liquidation_equity"]==shared["liquidation_equity"]
                        assert a["realized_balance"]==shared["realized_balance"]
                        assert a["closed_trades"]==shared["closed_trades"]
                    key=f"cost{cost}-risk{risk}"
                    accounts[key]={k:v for k,v in a.items() if k!="ledger"}
                    ledgers.extend({"timeframe":tf,"policy":policy,"view":"account","scenario":key,**r} for r in a["ledger"])
            base_rows=portfolio["trades"]
            monthly=Counter(datetime.fromtimestamp(r["exit_time"],timezone.utc).strftime("%Y-%m") for r in base_rows if r.get("entry_time") is not None and r.get("exit_time") is not None)
            r=dict(paired_baseline_entries=dict(base=trade_metrics(paired),gross=trade_metrics(repriced(paired,plans,0)),stress=trade_metrics(repriced(paired,plans,15)),matched_closed_pairs=matched_summary),
                   continuous_portfolio=dict(base=portfolio["metrics"],gross=trade_metrics(repriced(base_rows,plans,0)),stress=trade_metrics(repriced(base_rows,plans,15)),
                                             windows=windows,monthly_closed=dict(sorted(monthly.items()))),accounts=accounts)
            results[tf][policy]=r
            ledgers.extend({"timeframe":tf,"policy":policy,"view":"paired-fixed-entries",**row} for row in paired)
            ledgers.extend({"timeframe":tf,"policy":policy,"view":"continuous-portfolio",**row} for row in base_rows)
            print(tf,policy,"paired",r["paired_baseline_entries"]["base"]["net_r"],"portfolio",r["continuous_portfolio"]["base"],
                  "stress",r["continuous_portfolio"]["stress"]["net_r"],"account2",accounts["cost7-risk0.02"]["liquidation_equity"],flush=True)
    report=dict(exit_model=EXIT_MODEL_VERSION,generated_at=datetime.now(timezone.utc).isoformat(),scope="Exploratory already-observed May-Dec; March15-Apr30 reserve untouched",
                protocol="docs/verification/agent-exits-protocol.md",baseline="range20risk1.5breakout",coverage=coverage,timeframes=metadata,
                declared_costs=dict(base_bps_per_side=7,stress_bps_per_side=15,verified_broker_cost=False),
                notes=["Paired baseline entries may overlap after alternate exits; not a one-slot portfolio.",
                       "Continuous portfolios rerun slots, so policies can change admitted signals.",
                       "Account equity/sizing use evaluation bars; dynamic ATR simulation receives the exact closed prior context, clipped at evaluation end.",
                       "No swaps modeled; minimum1ozstep,100leverage,30%margincap,actual-next-open sizing."],
                results=results,promoted=False)
    folder=ROOT/"docs/verification"
    (folder/"agent-exits-results.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    (folder/"agent-exits-ledgers.json").write_text(json.dumps(ledgers,indent=2)+"\n",encoding="utf-8")
    path=folder/"agent-exits-ledgers.json"
    path.with_suffix(".json.gz").write_bytes(gzip.compress(path.read_bytes(),mtime=0))
    write_report(report,folder)


def write_report(report,folder):
    lines=["# Exit-management research", "", "No promotion claim. All figures are exploratory on previously observed May–Dec. March15–Apr30 was reserved and not evaluated. Entry family is the fixed range20/risk1.5 breakout candidate; no entry threshold tuning.", "",
           "Three frozen policies: closed-prefix Chandelier3ATR after1.5R favorable excursion, cost-aware7bps breakeven after1.5R close, and failed-breakout next-open exit after8closes back inside the known range while less than+.5R. Original3R fixed exit is the baseline. Initial stop/entry gates remain unchanged. No partial fills or invented fractional minimum lots.", "",
           "Stop changes are decided after candle close and become active next candle; gaps through active stops use actual open. Both SL/TP intrabar is ambiguous/SL-first. Chandelier removes the TP cap only after entry; it still uses the baseline entry geometry gate. Breakeven's modeled7bps level remains fixed when repricing to stress15bps, so stress can lose at the same stop. Gold volume is not fabricated.", "",
           "Paired fixed entries evaluate alternate exits for exactly baseline-admitted plans; these alternate positions can overlap and are not an executable one-slot portfolio. Horizon censoring can change closed counts; matched_closed_pairs in JSON separately compares only pairs where both exits were observed. Continuous one-slot portfolios are rerun separately and may admit different signals when exit timing changes. Gross/base/stress reference metrics share the same entry/exit paths; stress15bps does not change frozen7bps entry gates. Account paths can differ because cost-dependent sizing changes admissions.", "",
           "|Frame|Policy|Paired closed / Net R|Portfolio closed|Portfolio net7bps R|Portfolio stress15bps R|Portfolio gross R|Max DD R|$1000at1%|$1000at2%|", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for tf,policies in report["results"].items():
        for policy,r in policies.items():
            pair=r["paired_baseline_entries"]["base"];base=r["continuous_portfolio"]["base"]
            lines.append(f"|{tf}|{policy}|{pair['trades']} / {pair['net_r']:+.2f}|{base['trades']}|{base['net_r']:+.2f}|{r['continuous_portfolio']['stress']['net_r']:+.2f}|{r['continuous_portfolio']['gross']['net_r']:+.2f}|{base['max_drawdown_r']:.2f}|${r['accounts']['cost7-risk0.01']['liquidation_equity']:.2f}|${r['accounts']['cost7-risk0.02']['liquidation_equity']:.2f}|")
    lines += ["", "## Decision", "",
              "No general improvement is established. All three exits worsen15m on the baseline-admitted entry cohort and in continuous portfolios.30m net-breakeven improves the paired-entry view but worsens the executable continuous one-slot reference: freeing slots admits more weak entries.1h Chandelier/breakeven become only slightly positive before stress and remain negative at15bps.4h net-breakeven gives+4.56R/stress+2.56R on19closed portfolio trades, but its paired-entry result is below fixed3R and the declared $1000account admits no positions. Do not select that isolated portfolio result as a validated winner.", "",
              "Open positions and full outcome counts are preserved in JSON, not silently booked as zero-loss closed trades. Intraday200prior bars; native1d99prior exception. Raw source manifests/SHA/gaps and timeframe boundaries are included. No historical bid/ask/financing profile, so7/15bps are declared scenarios, not measured client broker pricing.", "",
              "Account adapter is isolated research. It keeps actual-open entry, minimum1oz/step1oz,1%or2% risk,100leverage,30%margincap, both-side costs and shared mark-to-market equity. No carry. Dynamic ATR receives the full closed prior context, clipped to evaluation end; equity/sizing remain in evaluation bars. Fixed-exit metrics/account are asserted equal to the shared simulator on every frame/cost/risk scenario, plus deterministic regressions. Optional minimum/step/contract parameters support separately labeled coordinator sensitivities; defaults and this report remain minimum1oz. Root owns shared-engine integration.", "",
              "Validation:8targeted tests pass, including next-bar stop activation, adverse gaps, same-bar ambiguity, cost-aware breakeven stress, prior-ATR/future-context clipping, actual-open sizing and explicit fractional-contract sensitivity. Script hard assertions verify fixed-baseline reference/account equality against shared simulators across all5frames and7/15bps x1%/2% accounts.", "",
              "All policy/window/monthly/account metrics: agent-exits-results.json. Paired/portfolio reference ledgers include stop decision timestamps; compact account ledger rows keep actual fills, original risk, quantity and dollar P&L without repeating stop updates. All ledgers: agent-exits-ledgers.json.gz (uncompressed JSON also generated locally). Reproduce with `PYTHONPATH=backend python -m scripts.research_exits`. Tests: backend/tests/test_experimental_exits.py. Do not deploy a policy solely from its best frame in this observed panel.", ""]
    (folder/"agent-exits-report.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__":main()
