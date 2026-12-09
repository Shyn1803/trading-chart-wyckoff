"""Fixed-cohort diagnostics; no fitted thresholds or profitability promotion."""
import math
import random

CLOSED_OUTCOMES={"tp","sl","ambiguous","structure_exit","managed_stop","failed_breakout_exit"}


def execution_diagnostics(trades,cost_bps=7,*,seed=20261209,resamples=1000,block_length=5):
    rows=[t for t in trades if t["outcome"] in CLOSED_OUTCOMES and t.get("exit_price") is not None]
    gross=[];coefficients=[]
    for t in rows:
        risk=t.get("initial_risk",abs(t["entry"]-t["stop"]))
        if risk<=0:raise ValueError("Closed trade requires positive original price risk")
        sign=1 if t["direction"]=="BUY" else -1
        gross.append((t["exit_price"]-t["entry"])*sign/risk)
        coefficients.append((t["entry"]+t["exit_price"])/10000/risk)
    values=[g-cost_bps*c for g,c in zip(gross,coefficients)]
    n=len(values);total_gross=sum(gross);coefficient=sum(coefficients)
    interval=None
    if n:
        rng=random.Random(seed);block=min(block_length,n);means=[]
        for _ in range(resamples):
            sampled=[]
            while len(sampled)<n:
                start=rng.randrange(n)
                sampled.extend(values[(start+j)%n] for j in range(block))
            means.append(sum(sampled[:n])/n)
        means.sort()
        interval=[round(means[math.floor((resamples-1)*.025)],6),round(means[math.ceil((resamples-1)*.975)],6)]
    return dict(closed_trades=n,unresolved=sum(t["outcome"]=="open" for t in trades),
                gross_r=round(total_gross,6),net_r=round(sum(values),6),
                mean_net_r=round(sum(values)/n,6) if n else None,
                mean_net_r_interval95=interval,sample_sufficient_for_interval=n>=20,
                cost_r_per_bps=round(coefficient,8),
                break_even_bps_per_side=round(total_gross/coefficient,6) if total_gross>0 and coefficient else None,
                cost_bps_per_side=cost_bps,
                interval_method=f"Circular moving-block bootstrap, block{min(block_length,n) if n else 0}trades, {resamples}resamples, seed{seed}",
                scope="Conditional on the fixed admitted/closed cohort; costs do not reselect trades here. Reused research data and multiple hypotheses prevent a prospective profitability inference.")
