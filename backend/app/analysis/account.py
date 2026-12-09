"""Dollar-account research layer; no broker integration or order placement."""
import math
from bisect import bisect_left
from datetime import datetime, timezone, timedelta
from app.analysis.backtest import simulate_plan, SIMULATOR_VERSION
from app.models import INTERVALS

LOCAL=timezone(timedelta(hours=7))
SESSIONS={"24h":None,"00-06":(0,6),"06-12":(6,12),"12-18":(12,18),"18-24":(18,24)}


def size_order(balance,risk_fraction,entry,stop,cost_bps=7,leverage=100,margin_fraction=.3,
               *,min_quantity_oz=1,quantity_step_oz=1,contract_oz=100):
    if not all(math.isfinite(v) and v>0 for v in (min_quantity_oz,quantity_step_oz,contract_oz)):
        raise ValueError("Contract minimum, step and size must be finite positive values")
    if balance<=0 or not 0<risk_fraction<=.02 or entry<=0 or stop<=0 or entry==stop:
        return dict(quantity_oz=0,lots=0,planned_risk_usd=0,margin_usd=0,notional_usd=0,risk_budget_usd=0)
    risk_budget=balance*risk_fraction
    risk_per_oz=abs(entry-stop)+(entry+stop)*cost_bps/10000
    raw=min(risk_budget/risk_per_oz,balance*margin_fraction*leverage/entry)
    quantity=round(max(0,math.floor(raw/quantity_step_oz+1e-12))*quantity_step_oz,12)
    if quantity<min_quantity_oz:quantity=0
    return dict(quantity_oz=quantity,lots=quantity/contract_oz,
                planned_risk_usd=quantity*risk_per_oz,margin_usd=quantity*entry/leverage,
                notional_usd=quantity*entry,risk_budget_usd=risk_budget)


def session_deadline(time,session):
    if session is None:return None
    day=(time+7*3600)//86400*86400-7*3600
    hour=(time-day)/3600
    start,end=session
    return day+end*3600 if start<=hour<end else None


def carry_cost(quantity,entry,start,end,annual_rate):
    return quantity*entry*annual_rate*max(0,end-start)/(365*86400)


def equity_curve(ledger,bars,initial,seconds,cost_bps,carry_rate):
    if not bars:return []
    events=[]
    for trade in ledger:
        events.append((trade["entry_time"],-trade["entry_cost_usd"]))
        if trade["exit_time"] is not None:
            events.append((trade["exit_time"],trade["gross_pnl_usd"]-trade["exit_cost_usd"]-trade["carry_usd"]))
    events.sort(key=lambda e:e[0])
    cash=initial;index=0;curve=[];current=0
    for b in bars:
        while index<len(events) and events[index][0]<=b.time:
            cash+=events[index][1];index+=1
        while current<len(ledger) and ledger[current]["exit_time"] is not None and ledger[current]["exit_time"]<=b.time:
            current+=1
        eq=cash
        if current<len(ledger):
            p=ledger[current]
            if p["entry_time"]<=b.time and (p["exit_time"] is None or b.time<p["exit_time"]):
                sign=1 if p["direction"]=="BUY" else -1
                eq+=p["quantity_oz"]*(b.close-p["entry"])*sign-p["quantity_oz"]*b.close*cost_bps/10000
                eq-=carry_cost(p["quantity_oz"],p["entry"],p["entry_time"],b.time+seconds,carry_rate)
        curve.append(dict(time=b.time+seconds,balance=round(cash,2),equity=round(eq,2)))
    return curve


def simulate_account(plans,bars,initial=1000,risk_fraction=.01,session=None,fee_bps=5,slippage_bps=2,carry_rate=0,ambiguous_mode="exclude",
                     *,min_quantity_oz=1,quantity_step_oz=1,contract_oz=100):
    contract=dict(min_quantity_oz=min_quantity_oz,quantity_step_oz=quantity_step_oz,contract_oz=contract_oz)
    if not all(math.isfinite(v) and v>0 for v in contract.values()):
        raise ValueError("Contract minimum, step and size must be finite positive values")
    bars=[b for b in bars if b.closed]
    if not bars:raise ValueError("Account simulation needs closed bars")
    if initial<=0:raise ValueError("Initial balance must be positive")
    cost_bps=fee_bps+slippage_bps
    if ambiguous_mode not in ("exclude","assume_sl"):raise ValueError("Unknown ambiguous mode")
    balance=initial;busy_until=0;ledger=[];skipped_size=0;excluded_ambiguous=0;pending=0;cancelled=0;assumed_ambiguous=0
    times=[b.time for b in bars];seconds=INTERVALS[plans[0].get("timeframe","15m")] if plans else 900
    start,end=times[0],times[-1]+seconds
    funnel={"setups":0,"entry_rule_rejected":0,"eligible":0,"blocked_slot":0,"outside_session":0,"sizing_checked":0,"admitted_pending":0}
    for original in sorted(plans,key=lambda p:(p["confirmed_at"],p["id"])):
        if not start<=original["confirmed_at"]<end:
            continue
        funnel["setups"]+=1
        if not original["eligible"] or original["score"]<60:
            funnel["entry_rule_rejected"]+=1;continue
        funnel["eligible"]+=1
        if original["confirmed_at"]<busy_until:
            funnel["blocked_slot"]+=1;continue
        deadline=session_deadline(original["confirmed_at"],session)
        if session is not None and deadline is None:
            funnel["outside_session"]+=1;continue
        funnel["sizing_checked"]+=1
        p=original if session is None else original|{"expires_at":min(original["expires_at"],deadline)}
        observed=bars[bisect_left(times,p["confirmed_at"]):]
        if p.get("entry_mode")=="next_open" and observed and observed[0].time<p["expires_at"]:
            # Only the next available open is consulted, never its high/low/exit.
            # No signals can be confirmed in a missing-data gap before that bar.
            p=p|{"entry":observed[0].open}
        size=size_order(balance,risk_fraction,p["entry"],p["stop"],cost_bps,**contract)
        if size["quantity_oz"]<min_quantity_oz:
            skipped_size+=1;continue
        funnel["admitted_pending"]+=1
        # OHLC gives no intrabar touch time. Admit a fill bar only when its
        # entire duration fits inside the allowed session; exits stay unrestricted.
        simulation=p if session is None else p|{"expires_at":min(p["expires_at"],deadline-seconds+1)}
        outcome=simulate_plan(simulation,observed,fee_bps=0,slippage_bps=0)
        if outcome["exit_time"] is not None:busy_until=outcome["exit_time"]+seconds
        elif outcome["entry_time"] is not None:busy_until=2**62
        else:busy_until=p["expires_at"]
        if outcome["outcome"]=="ambiguous_entry":
            if ambiguous_mode=="exclude":
                excluded_ambiguous+=1;continue
            assumed_ambiguous+=1
            outcome=outcome|{"outcome":"uncertain_entry_assumed_sl","exit_price":p["stop"]}
        if outcome["entry_time"] is None:
            if outcome["outcome"]=="cancelled":cancelled+=1
            else:pending+=1
            continue
        q=size["quantity_oz"]
        entry_cost=q*p["entry"]*cost_bps/10000
        trade=dict(id=p["id"],setup=p["setup"],direction=p["direction"],entry=p["entry"],stop=p["stop"],tp1=p["targets"][0],
                   confirmed_at=p["confirmed_at"],entry_time=outcome["entry_time"],exit_time=outcome["exit_time"],outcome=outcome["outcome"],
                   balance_before=round(balance,2),risk_fraction=risk_fraction,entry_cost_usd=entry_cost,
                   session_hour=datetime.fromtimestamp(outcome["entry_time"],LOCAL).hour,**size)
        exit_price=outcome.get("exit_price")
        if exit_price is None:
            balance-=entry_cost
            trade.update(exit_price=None,gross_pnl_usd=0,exit_cost_usd=0,carry_usd=0,pnl_usd=None,balance_after=round(balance,2))
        else:
            sign=1 if p["direction"]=="BUY" else -1
            gross=q*(exit_price-p["entry"])*sign
            exit_cost=q*exit_price*cost_bps/10000
            carry=carry_cost(q,p["entry"],outcome["entry_time"],outcome["exit_time"],carry_rate)
            pnl=gross-entry_cost-exit_cost-carry
            balance+=pnl
            trade.update(exit_price=exit_price,gross_pnl_usd=gross,exit_cost_usd=exit_cost,carry_usd=carry,pnl_usd=pnl,balance_after=round(balance,2))
        ledger.append(trade)
        if balance<=0:break
    curve=equity_curve(ledger,bars,initial,seconds,cost_bps,carry_rate)
    peak=initial;drawdown=0;ddpct=0
    for point in curve:
        peak=max(peak,point["equity"])
        drawdown=max(drawdown,peak-point["equity"])
        ddpct=max(ddpct,(peak-point["equity"])/peak*100 if peak else 0)
    closed=[t for t in ledger if t["exit_time"] is not None]
    monthly={}
    for point in curve:
        month=datetime.fromtimestamp(point["time"],LOCAL).strftime("%Y-%m")
        monthly[month]=point
    final=curve[-1]
    return dict(initial=initial,risk_fraction=risk_fraction,session=session,carry_annual_rate=carry_rate,ambiguous_mode=ambiguous_mode,
                contract=contract,
                drawdown_basis="closed_candle_mark_to_market",
                execution_model=SIMULATOR_VERSION,
                realized_balance=round(balance,2),liquidation_equity=final["equity"],
                return_percent=round((final["equity"]/initial-1)*100,2),closed_trades=len(closed),
                open_positions=len(ledger)-len(closed),wins=sum(t["pnl_usd"]>0 for t in closed),
                win_rate=round(sum(t["pnl_usd"]>0 for t in closed)/len(closed)*100,2) if closed else None,
                max_drawdown_usd=round(drawdown,2),max_drawdown_percent=round(ddpct,2),
                skipped_size=skipped_size,excluded_ambiguous=excluded_ambiguous,unfilled=pending,cancelled=cancelled,
                assumed_ambiguous_losses=assumed_ambiguous,
                funnel=funnel|{"skipped_size":skipped_size,"excluded_ambiguous":excluded_ambiguous,
                               "unfilled":pending,"cancelled":cancelled,"filled_recorded":len(ledger)},
                entry_exit_costs=round(sum(t["entry_cost_usd"]+t["exit_cost_usd"] for t in ledger),2),
                monthly=monthly,ledger=ledger,equity=curve,from_time=start,to_exclusive=end)
