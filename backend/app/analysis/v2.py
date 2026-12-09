"""Causal confirmed-retest preview; separate identities from legacy study plans."""
from app.models import INTERVALS
from app.analysis.exits import build_exit_signals
from app.analysis.backtest import simulate_plan

VERSION="wyckoff-retest/2.0.0-preview"
COST_BPS=7
GATE_LABELS={"trend":"chưa cùng xu hướng EMA20/50", "geometry":"Entry/SL/TP sai phía",
             "net_rr":"R:R sau phí <1.5", "cost_risk":"chi phí >25% rủi ro",
             "stop_atr":"SL rộng >5ATR", "score":"điểm <60"}


def ema(values,period):
    result=[];value=values[0];alpha=2/(period+1)
    for close in values:
        value+=alpha*(close-value);result.append(value)
    return result


def net_geometry(entry,stop,target,cost_bps=COST_BPS):
    risk=abs(entry-stop)
    costs=(entry+stop)*cost_bps/10000
    reward=abs(target-entry)-(entry+target)*cost_bps/10000
    return (reward/(risk+costs) if risk+costs>0 else 0,costs/risk if risk>0 else float("inf"))


def build_retest_plans(bars,events,symbol,timeframe,source):
    from app.analysis.engine import atr_at
    bars=[b for b in bars if b.closed]
    if not bars:return []
    lookup={b.time:i for i,b in enumerate(bars)}
    by_id={e["id"]:e for e in events}
    closes=[b.close for b in bars]
    fast,slow=ema(closes,20),ema(closes,50)
    plans=[];seconds=INTERVALS[timeframe]
    for event in events:
        if event["kind"] not in ("Test","LPS","LPSY"):continue
        parent=by_id.get(event.get("parent_id"))
        if parent is None or parent["confirmed_at"]>event["time"] or parent["direction"]!=event["direction"]:continue
        if parent["kind"] not in {"Test":("Spring","UT","UTAD"),"LPS":("SOS",),"LPSY":("SOW",)}[event["kind"]]:continue
        i=lookup.get(event["time"])
        if i is None or i<55:continue
        b=bars[i];buy=event["direction"]=="bullish";sign=1 if buy else -1
        atr=max(atr_at(bars,i-1),b.close*.00001)
        entry=b.close
        stop=min(b.low,parent["extreme"])-.2*atr if buy else max(b.high,parent["extreme"])+.2*atr
        width=parent["range_high"]-parent["range_low"]
        boundary=parent["range_high"] if buy else parent["range_low"]
        target=boundary if event["kind"]=="Test" else boundary+sign*width
        risk=abs(entry-stop)
        reward=(target-entry)*sign
        rr,cost_r=net_geometry(entry,stop,target)
        trend=(entry>=fast[i]>=slow[i] and slow[i]>slow[i-5]) if buy else (entry<=fast[i]<=slow[i] and slow[i]<slow[i-5])
        failures=[]
        if not trend:failures.append("trend")
        if (entry-stop)*sign<=0 or reward<=0 or width<=0:failures.append("geometry")
        if rr<1.5:failures.append("net_rr")
        if cost_r>.25:failures.append("cost_risk")
        if risk>5*atr:failures.append("stop_atr")
        if event["score"]<60:failures.append("score")
        evidence=list(event.get("evidence",[]))+[
            f"Retest {parent['kind']} → {event['kind']}, parent={parent['id']}",
            f"EMA20={fast[i]:.4f}, EMA50={slow[i]:.4f}; slope5={slow[i]-slow[i-5]:.4f}",
            f"R:R dự kiến sau phí={rr:.3f}; chi phí / rủi ro={cost_r:.3f} (7bps/chiều)",
            "Vào tại open nến tiếp theo; hủy nếu gap làm hình học / netR:R không đạt",
            "SL theo cực trị retest/parent +0.2ATR; TP theo biên range hoặc measured move",
        ]
        eligible=not failures
        plans.append(dict(id=f"v2:{event['id']}",event_id=event["id"],symbol=symbol,timeframe=timeframe,source=source,
                          setup=event["kind"],direction="BUY" if buy else "SHORT",entry=entry,entry_low=entry,entry_high=entry,
                          stop=stop,targets=[target,target+sign*width*.25,target+sign*width*.5],
                          rr=round(reward/risk,3) if risk else 0,net_rr=round(rr,3),cost_risk=round(cost_r,3),
                          time=b.time,confirmed_at=event["confirmed_at"],expires_at=event["confirmed_at"]+3*seconds,
                          score=event["score"],eligible=eligible,status="confirmed" if eligible else "watching",
                          reason="Retest cùng xu hướng; chờ open nến kế tiếp và kiểm tra gap" if eligible else "V2 chờ: "+"; ".join(GATE_LABELS[g] for g in failures),
                          gate_failures=failures,evidence=evidence,version=VERSION,strategy="retest-v2",entry_mode="next_open",
                          entry_cost_bps=COST_BPS,min_net_rr=1.5,max_cost_risk=.25,exit_policy="structure-v1.1"))
    return plans


def analyze_retest(bars,symbol,timeframe,source,full_history=False,structure_exit=True):
    from app.analysis.engine import analyze
    legacy=analyze(bars,symbol,timeframe,source,True,strategy="legacy")
    closed=[b for b in bars if b.closed]
    plans=build_retest_plans(closed,legacy["events"],symbol,timeframe,source)
    for p in plans:
        p["exit_policy"]="structure-v1.1" if structure_exit else "fixed-tp-sl"
        if not p["eligible"]:continue
        p["exit_signals"]=build_exit_signals(p,legacy["events"],INTERVALS[timeframe]) if structure_exit else []
        outcome=simulate_plan(p,closed,0,0)
        p["status"]={"unfilled":"expired" if closed and closed[-1].time>=p["expires_at"] else "confirmed",
                     "open":"tracking","tp":"target_hit","sl":"invalidated","cancelled":"cancelled",
                     "ambiguous":"ambiguous","ambiguous_entry":"ambiguous_entry","structure_exit":"structure_exit"}[outcome["outcome"]]
        p["reference_outcome"]=outcome
        if outcome["outcome"]=="cancelled":
            p["reason"]="Hủy tại open: gap làm phía SL/TP, R:R sau phí hoặc chi phí/rủi ro không đạt"
        p["planned_entry"]=p["entry"]
        p["planned_net_rr"]=p["net_rr"]
        if outcome.get("entry_price") is not None:
            p["reason"]="Đã ghi Entry tại open tham chiếu nến kế tiếp; theo dõi kết quả TP1/SL/thoát cấu trúc"
            p["entry"]=outcome["entry_price"];p["entry_low"]=p["entry_high"]=p["entry"]
            sign=1 if p["direction"]=="BUY" else -1
            p["rr"]=round((p["targets"][0]-p["entry"])*sign/abs(p["entry"]-p["stop"]),3)
            net,cost=net_geometry(p["entry"],p["stop"],p["targets"][0])
            p["net_rr"],p["cost_risk"]=round(net,3),round(cost,3)
    return {**legacy,"version":VERSION,"plans":plans if full_history else plans[-80:],
            "events":legacy["events"] if full_history else legacy["events"][-120:],
            "summary":legacy["summary"]|{"strategy":"retest-v2","trade_gate":"experimental"}}
