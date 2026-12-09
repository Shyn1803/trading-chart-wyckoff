"""Isolated causal exit research; never imported by deployed chart strategies."""
from bisect import bisect_left
from collections import Counter
from app.analysis.engine import atr_at
from app.analysis.backtest import simulate_plan
from app.analysis.account import size_order, equity_curve
from app.models import INTERVALS

POLICIES=("fixed3r","chandelier3atr","net_breakeven","failed_breakout")
EXIT_MODEL_VERSION="causal-exit-research/1.0.0"


def simulate_exit(plan,bars,policy="fixed3r",cost_bps=7):
    if policy not in POLICIES:raise ValueError("Unknown frozen exit policy")
    if plan.get("entry_mode")!="next_open":raise ValueError("Research supports next-open entries only")
    if policy=="fixed3r":return simulate_plan(plan,bars,cost_bps,0)|{"exit_model":EXIT_MODEL_VERSION}
    closed=[b for b in bars if b.closed]
    index=bisect_left([b.time for b in closed],plan["confirmed_at"])
    if index>=len(closed):return dict(outcome="unfilled",r=0,entry_time=None,exit_time=None)
    opening=simulate_plan(plan,[closed[index]],0,0)
    if opening.get("entry_price") is None:return opening
    entry=opening["entry_price"];entry_time=closed[index].time
    initial_stop=stop=plan["stop"];risk=abs(entry-stop)
    buy=plan["direction"]=="BUY";sign=1 if buy else -1
    target=None if policy=="chandelier3atr" else plan["targets"][0]
    highwater=lowwater=entry;pending_exit=False;updates=[]
    seconds=INTERVALS[plan["timeframe"]]

    def finish(kind,price,time):
        gross=(price-entry)*sign/risk
        costs=(entry+price)*cost_bps/10000/risk
        return dict(outcome=kind,r=round(gross-costs,4),gross_r=round(gross,4),entry_time=entry_time,
                    exit_time=time,entry_price=entry,exit_price=price,initial_stop=initial_stop,
                    final_stop=stop,stop_updates=updates,exit_model=EXIT_MODEL_VERSION,
                    execution_model=opening.get("execution_model"))

    for k in range(index,len(closed)):
        b=closed[k]
        open_sl=b.open<=stop if buy else b.open>=stop
        open_tp=target is not None and (b.open>=target if buy else b.open<=target)
        if open_sl:
            return finish("sl" if stop==initial_stop else "managed_stop",b.open,b.time)
        if open_tp:return finish("tp",target,b.time)
        if pending_exit:return finish("failed_breakout_exit",b.open,b.time)
        sl=b.low<=stop if buy else b.high>=stop
        tp=target is not None and (b.high>=target if buy else b.low<=target)
        if sl or tp:
            kind="ambiguous" if sl and tp else ("sl" if stop==initial_stop else "managed_stop") if sl else "tp"
            return finish(kind,stop if sl else target,b.time)
        highwater=max(highwater,b.high);lowwater=min(lowwater,b.low)
        proposed=stop
        if policy=="chandelier3atr":
            excursion=(highwater-entry) if buy else (entry-lowwater)
            if excursion>=1.5*risk:
                atr=atr_at(closed,k)
                candidate=highwater-3*atr if buy else lowwater+3*atr
                proposed=max(stop,candidate) if buy else min(stop,candidate)
        elif policy=="net_breakeven" and (b.close-entry)*sign>=1.5*risk:
            # Fixed modeled7bps keeps the exit path identical in gross/base/stress.
            c=plan.get("entry_cost_bps",7)/10000
            candidate=entry*(1+c)/(1-c) if buy else entry*(1-c)/(1+c)
            proposed=max(stop,candidate) if buy else min(stop,candidate)
        elif policy=="failed_breakout" and k-index+1>=8:
            boundary=plan["range_high"] if buy else plan["range_low"]
            back_inside=b.close<=boundary if buy else b.close>=boundary
            pending_exit=back_inside and (b.close-entry)*sign<.5*risk
        if proposed!=stop:
            updates.append(dict(decided_at=b.time+seconds,effective_not_before=b.time+seconds,
                                based_on_bar=b.time,old_stop=stop,new_stop=proposed))
            stop=proposed
    return dict(outcome="open",r=0,entry_time=entry_time,exit_time=None,entry_price=entry,
                initial_stop=initial_stop,final_stop=stop,stop_updates=updates,
                pending_failure_exit=pending_exit,exit_model=EXIT_MODEL_VERSION,
                execution_model=opening.get("execution_model"))


def trade_metrics(rows):
    closed=[t for t in rows if t.get("entry_time") is not None and t.get("exit_time") is not None]
    total=peak=dd=0
    for t in sorted(closed,key=lambda t:(t["exit_time"],t["id"])):
        total+=t["r"];peak=max(peak,total);dd=max(dd,peak-total)
    wins=[t["r"] for t in closed if t["r"]>0]
    losses=-sum(t["r"] for t in closed if t["r"]<0)
    return dict(trades=len(closed),net_r=round(total,2),expectancy=round(total/len(closed),4) if closed else None,
                win_rate=round(100*len(wins)/len(closed),2) if closed else None,max_drawdown_r=round(dd,2),
                profit_factor=round(sum(wins)/losses,3) if losses else None,
                outcomes=dict(Counter(t["outcome"] for t in rows)),
                open_positions=sum(t["outcome"]=="open" for t in rows))


def run_exit_portfolio(plans,bars,policy="fixed3r",cost_bps=7):
    rows=[];busy=0;seconds=INTERVALS[plans[0]["timeframe"]] if plans else 900
    for p in sorted(plans,key=lambda p:(p["confirmed_at"],p["id"])):
        if not p["eligible"] or p["score"]<60 or p["confirmed_at"]<busy:continue
        result=simulate_exit(p,bars,policy,cost_bps)
        rows.append(dict(id=p["id"],direction=p["direction"],**result))
        busy=(result["exit_time"]+seconds if result.get("exit_time") is not None else
              2**62 if result.get("entry_time") is not None else p["expires_at"])
    return dict(metrics=trade_metrics(rows),trades=rows)


def run_exit_account(plans,bars,policy="fixed3r",cost_bps=7,risk_fraction=.01,
                     *,context_bars=None,min_quantity_oz=1,quantity_step_oz=1,contract_oz=100):
    """Same minimum1oz sizing/equity as shared account, with dynamic exit callback."""
    bars=[b for b in bars if b.closed];times=[b.time for b in bars]
    if not bars:raise ValueError("No account bars")
    context=[b for b in (context_bars if context_bars is not None else bars) if b.closed and b.time<=times[-1]]
    known={b.time:b for b in context}
    if any(known.get(b.time)!=b for b in bars):raise ValueError("Account context must contain the exact evaluation candles")
    contract=dict(min_quantity_oz=min_quantity_oz,quantity_step_oz=quantity_step_oz,contract_oz=contract_oz)
    seconds=INTERVALS[plans[0]["timeframe"]] if plans else 900
    balance=initial=1000;busy=0;ledger=[];skipped=cancelled=unfilled=0
    for p in sorted(plans,key=lambda p:(p["confirmed_at"],p["id"])):
        if not times[0]<=p["confirmed_at"]<times[-1]+seconds:continue
        if not p["eligible"] or p["score"]<60 or p["confirmed_at"]<busy:continue
        i=bisect_left(times,p["confirmed_at"])
        if i==len(bars) or bars[i].time>=p["expires_at"]:unfilled+=1;busy=p["expires_at"];continue
        entry=bars[i].open
        size=size_order(balance,risk_fraction,entry,p["stop"],cost_bps,**contract)
        if size["quantity_oz"]<min_quantity_oz:skipped+=1;continue
        result=simulate_exit(p,context,policy,0)
        busy=(result["exit_time"]+seconds if result.get("exit_time") is not None else
              2**62 if result.get("entry_time") is not None else p["expires_at"])
        if result.get("entry_time") is None:
            if result["outcome"]=="cancelled":cancelled+=1
            else:unfilled+=1
            continue
        q=size["quantity_oz"];entry_cost=q*entry*cost_bps/10000
        exit_price=result.get("exit_price")
        gross=q*(exit_price-entry)*(1 if p["direction"]=="BUY" else -1) if exit_price is not None else 0
        exit_cost=q*exit_price*cost_bps/10000 if exit_price is not None else 0
        pnl=gross-entry_cost-exit_cost if exit_price is not None else None
        balance+=pnl if pnl is not None else -entry_cost
        ledger.append(dict(id=p["id"],direction=p["direction"],entry=entry,entry_time=result["entry_time"],
                           initial_stop=p["stop"],initial_price_risk_per_oz=abs(entry-p["stop"]),
                           signal_entry=p["entry"],risk_fraction=risk_fraction,exit_policy=policy,
                           exit_time=result["exit_time"],exit_price=exit_price,outcome=result["outcome"],
                           entry_cost_usd=entry_cost,exit_cost_usd=exit_cost,gross_pnl_usd=gross,
                           carry_usd=0,pnl_usd=pnl,balance_after=round(balance,2),**size))
        if balance<=0:break
    curve=equity_curve(ledger,bars,initial,seconds,cost_bps,0)
    peak=initial;dd=0
    for point in curve:
        peak=max(peak,point["equity"]);dd=max(dd,peak-point["equity"])
    return dict(initial=initial,risk_fraction=risk_fraction,cost_bps_per_side=cost_bps,
                contract=contract,available_prior_context=sum(b.time<times[0] for b in context),
                realized_balance=round(balance,2),liquidation_equity=curve[-1]["equity"],
                closed_trades=sum(t["exit_time"] is not None for t in ledger),
                open_positions=sum(t["exit_time"] is None for t in ledger),
                max_drawdown_usd=round(dd,2),skipped_size=skipped,cancelled=cancelled,unfilled=unfilled,
                ledger=ledger)
