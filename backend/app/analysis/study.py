"""Predeclared multi-market comparison, shared calendar splits and train-only selection."""
from statistics import mean
from app.models import Candle
from app.analysis.backtest import run_backtest

CANDIDATES = (
    {"id": "structure60", "exit_mode": "structure", "min_score": 60},
    {"id": "structure70", "exit_mode": "structure", "min_score": 70},
    {"id": "fixed60", "exit_mode": "fixed", "min_score": 60},
    {"id": "fixed70", "exit_mode": "fixed", "min_score": 70},
)
BASELINE = "structure60"


def context_window(bars, start):
    index=next((i for i,b in enumerate(bars) if b.time>=start),len(bars))
    if index<200:
        raise ValueError("Need 200 prior complete timeframe bars before training")
    return bars[index-200:],200


def aggregate_complete(bars: list[Candle], seconds: int) -> list[Candle]:
    if seconds < 900 or seconds % 900:
        raise ValueError("Study aggregation requires multiples of 15m")
    groups = {}
    for b in bars:
        if b.closed:
            bucket=groups.setdefault(b.time // seconds * seconds, {})
            if b.time in bucket and bucket[b.time] != b:
                raise ValueError("Conflicting duplicate candle")
            bucket[b.time]=b
    result = []
    for start, rows in sorted(groups.items()):
        expected = list(range(start, start + seconds, 900))
        if sorted(rows) != expected:
            continue
        bucket = [rows[t] for t in expected]
        result.append(Candle(time=start, open=bucket[0].open, high=max(b.high for b in bucket),
                             low=min(b.low for b in bucket), close=bucket[-1].close,
                             volume=sum(b.volume for b in bucket) if all(b.volume is not None for b in bucket) else None))
    return result


def calendar_splits(datasets: list[list[Candle]]) -> dict:
    if not datasets or any(len(bars) < 10 for bars in datasets):
        raise ValueError("Insufficient common history")
    start = max(b[0].time for b in datasets)
    end = min(b[-1].time + 900 for b in datasets)
    if end <= start:
        raise ValueError("No common interval")
    day = 86400
    start = (start + day - 1) // day * day
    end = end // day * day
    days = (end-start)//day
    if days < 20:
        raise ValueError("Need at least 20 common complete UTC days")
    train_end = start + int(days*.6)*day
    validation_end = start + int(days*.8)*day
    return {"training": [start, train_end], "validation": [train_end, validation_end],
            "final": [validation_end, end]}


def candidate_plans(plans, candidate, start, end):
    selected = []
    for p in plans:
        if start <= p["confirmed_at"] < end:
            selected.append(p if candidate["exit_mode"] == "structure" else p | {"exit_signals": []})
    return selected


def evaluate_partition(plans, bars, candidate, bounds, fee=5, slippage=2):
    start, end = bounds
    evaluation = [b for b in bars if start <= b.time < end]
    report = run_backtest(candidate_plans(plans,candidate,start,end),evaluation,fee,slippage,candidate["min_score"])
    seconds = min((b.time-a.time for a,b in zip(bars,bars[1:])),default=900)
    trades = report["trades"]
    closed = [t for t in trades if t["outcome"] in ("tp","sl","ambiguous","structure_exit")]
    counts = {}
    for t in trades:
        counts[t["outcome"]] = counts.get(t["outcome"],0)+1
    report["diagnostics"] = {"outcomes": counts, "bars": len(evaluation),
        "holding_intervals_mean": round(mean((t["exit_time"]-t["entry_time"])/seconds for t in closed),2) if closed else None,
        "directions": {d:sum(t["direction"]==d for t in closed) for d in ("BUY","SHORT")},
        "bar_bias": {"up":sum(b.close>b.open for b in evaluation),"down":sum(b.close<b.open for b in evaluation)},
        "monthly_closed": {month: {"trades":len(rows),"net_r":round(sum(t["r"] for t in rows),4)}
            for month,rows in monthly(closed).items()},
        "from":start,"to_exclusive":end}
    return report


def monthly(trades):
    from datetime import datetime, timezone
    buckets={}
    for t in trades:
        month=datetime.fromtimestamp(t["exit_time"],timezone.utc).strftime("%Y-%m")
        buckets.setdefault(month,[]).append(t)
    return buckets


def pooled(reports):
    metrics = [r["metrics"] for r in reports]
    trades = sum(m["trades"] for m in metrics)
    net = sum(m["net_r"] for m in metrics)
    return {"trades":trades,"net_r":round(net,4),"expectancy":round(net/trades,5) if trades else 0,
            "wins":sum(m["wins"] for m in metrics),
            "worst_dataset_drawdown_r":max((m["max_drawdown_r"] for m in metrics),default=0),
            "datasets":len(metrics),"positive_datasets":sum(m["net_r"]>0 for m in metrics)}


def select_training(training):
    choices = []
    for candidate, reports in training.items():
        summary = pooled(reports)
        if summary["trades"] < 30 or any(r["metrics"]["trades"]<3 for r in reports):
            continue
        objective = mean(r["metrics"]["expectancy"]-.5*r["metrics"]["max_drawdown_r"]/r["metrics"]["trades"] for r in reports)
        choices.append((objective,candidate))
    if not choices:
        return {"selected":BASELINE,"sufficient_training":False,"reason":"Insufficient training trades; preserve baseline"}
    winner=max(choices,key=lambda x:(x[0],x[1]==BASELINE,x[1]))
    return {"selected":winner[1],"sufficient_training":True,"training_objective":winner[0],
            "ranking":[{"candidate":c,"objective":s} for s,c in sorted(choices,reverse=True)]}


def promotion(selection, validation, final, stress, baseline_final, market_final, stress_validation=None):
    reasons=[]
    if not selection["sufficient_training"]:reasons.append("insufficient_training")
    for name,reports in (("validation",validation),("final",final),("stress",stress),("validation_stress",stress_validation or [])):
        m=pooled(reports)
        if m["trades"]<30:reasons.append(name+"_small_sample")
        if m["net_r"]<=0 or m["expectancy"]<=0:reasons.append(name+"_nonpositive")
    if any(pooled(rs)["net_r"]<=0 for rs in market_final.values()):reasons.append("market_nonpositive")
    if pooled(final)["expectancy"]<=pooled(baseline_final)["expectancy"]:reasons.append("no_improvement_over_baseline")
    return {"promote":not reasons,"reasons":reasons,"production":selection["selected"] if not reasons else BASELINE}
