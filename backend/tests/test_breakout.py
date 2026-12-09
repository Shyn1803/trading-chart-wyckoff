from app.models import Candle
from app.analysis.breakout import build_breakouts


def prices():
    bars=[Candle(time=1700000100+i*900,open=100+i*.1,high=100+i*.1+.7,
                 low=100+i*.1-.7,close=100+i*.1) for i in range(100)]
    bars[80]=Candle(time=bars[80].time,open=108,high=112.2,low=107.7,close=112)
    return bars


def test_breakout_is_closed_prefix_invariant_and_uses_prior_range():
    bars=prices()
    prefix=build_breakouts(bars[:81],"XAUUSD","15m","deriv",20,1.5)
    full=build_breakouts(bars,"XAUUSD","15m","deriv",20,1.5)
    assert prefix
    assert prefix==[p for p in full if p["confirmed_at"]<=bars[80].time+900]
    p=prefix[-1]
    assert p["direction"]=="BUY" and p["eligible"]
    assert p["range_high"]==max(b.high for b in bars[60:80])
    assert p["entry"]>p["range_high"]
    assert p["stop"]<bars[80].low
    assert abs((p["targets"][0]-p["entry"])/(p["entry"]-p["stop"])-3)<1e-9
    assert p["entry_mode"]=="next_open" and p["exit_signals"]==[]


def test_unclosed_breakout_never_creates_signal_and_mirror_is_short():
    bars=prices()
    before=build_breakouts(bars[:80],"XAUUSD","15m","deriv",20,1.5)
    bars[80]=bars[80].model_copy(update={"closed":False})
    assert build_breakouts(bars[:81],"XAUUSD","15m","deriv",20,1.5)==before
    bars=prices()
    mirrored=[Candle(time=b.time,open=200-b.open,high=200-b.low,low=200-b.high,close=200-b.close) for b in bars]
    p=build_breakouts(mirrored[:81],"XAUUSD","15m","deriv",20,1.5)[-1]
    assert p["direction"]=="SHORT" and p["stop"]>p["entry"]>p["targets"][0]
    assert p["eligible"]


def test_account_cost_gate_incompatibility_is_exposed():
    from app.analysis.account import size_order
    entry=3800
    # V2's .25 cost/risk gate imposes >$21 price risk per minimum1oz.
    risk=2*entry*.0007/.25
    assert size_order(1000,.02,entry,entry-risk)["quantity_oz"]==0


def test_continuous_cohorts_preserve_cross_boundary_trade_and_unclosed_exposure():
    from scripts.evaluate_breakout import continuous_cohorts
    plans=[dict(id="a",confirmed_at=50),dict(id="b",confirmed_at=150)]
    trades=[dict(id="a",entry_time=60,exit_time=180,outcome="sl",r=-1.2),
            dict(id="b",entry_time=160,exit_time=None,outcome="open",r=0)]
    r=continuous_cohorts(trades,plans,(("first",0,100),("second",100,200)))
    assert r["first"]["trades"]==1 and r["first"]["net_r"]==-1.2
    assert r["second"]["open_positions"]==1 and r["second"]["trades"]==0
    assert sum(x["trades"] for x in r.values())==1
    assert sum(sum(x["outcomes"].values()) for x in r.values())==len(trades)
