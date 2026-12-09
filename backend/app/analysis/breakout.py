"""Frozen breakout research family. Not registered as a deployed chart strategy."""
from app.models import INTERVALS
from app.analysis.engine import atr_at
from app.analysis.v2 import ema, net_geometry

VERSION="wyckoff-breakout/3.0.0-research"


def build_breakouts(bars,symbol,timeframe,source,lookback,risk_atr):
    if lookback not in (20,48) or risk_atr not in (1.5,2.0):
        raise ValueError("Only the four predeclared candidates are supported")
    bars=[b for b in bars if b.closed]
    if not bars:return []
    fast,slow=ema([b.close for b in bars],20),ema([b.close for b in bars],50)
    seconds=INTERVALS[timeframe];plans=[]
    for i in range(max(55,lookback),len(bars)):
        b=bars[i];prior=bars[i-lookback:i]
        high,low=max(x.high for x in prior),min(x.low for x in prior)
        atr=max(atr_at(bars,i-1),b.close*.00001)
        position=(b.close-b.low)/max(b.high-b.low,1e-12)
        buy=(b.close>high and b.close>b.open and position>=.7
             and b.close>=fast[i]>=slow[i] and slow[i]>slow[i-5])
        short=(b.close<low and b.close<b.open and position<=.3
               and b.close<=fast[i]<=slow[i] and slow[i]<slow[i-5])
        if not (buy or short) or abs(b.close-b.open)<.3*atr:continue
        sign=1 if buy else -1
        stop=min(b.low-.2*atr,b.close-risk_atr*atr) if buy else max(b.high+.2*atr,b.close+risk_atr*atr)
        risk=abs(b.close-stop);target=b.close+sign*3*risk
        net,cost=net_geometry(b.close,stop,target,7)
        eligible=net>=1.2 and cost<=.75 and target>0
        identifier=f"breakout:{lookback}:{risk_atr}:{source}:{symbol}:{timeframe}:{b.time}:{sign}"
        plans.append(dict(id=identifier,event_id=identifier,symbol=symbol,timeframe=timeframe,source=source,
                          setup="SOS-break" if buy else "SOW-break",direction="BUY" if buy else "SHORT",
                          entry=b.close,entry_low=b.close,entry_high=b.close,stop=stop,targets=[target],rr=3,
                          net_rr=round(net,4),cost_risk=round(cost,4),range_high=high,range_low=low,
                          confirmed_at=b.time+seconds,time=b.time,expires_at=b.time+4*seconds,
                          score=75,eligible=eligible,status="confirmed" if eligible else "watching",
                          entry_mode="next_open",entry_cost_bps=7,min_net_rr=1.2,max_cost_risk=.75,
                          exit_signals=[],exit_policy="fixed-tp-sl",version=VERSION,strategy="breakout-research",
                          reason="Research only: confirmed range breakout with trend; fixed3Rtarget",
                          evidence=[f"Prior{lookback}bar true range; EMA20/50 alignment+slope5",
                                    f"Risk floor{risk_atr}ATR14; stop beyond breakout candle; target3priceR",
                                    "No volume confirmation available for this Gold capture; rule score is not probability"]))
    return plans
