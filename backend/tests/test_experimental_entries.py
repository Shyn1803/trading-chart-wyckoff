import math
from app.models import Candle
from app.analysis.experimental.entries import build_entries, higher_context, known_higher_bias


def range_bars(n=80):
    bars=[]
    for i in range(n):
        c=105+4*math.sin(i/7)
        bars.append(Candle(time=1700000000+i*900,open=c-.1,high=c+.5,low=c-.5,close=c))
    return bars


def test_range_episode_freezes_and_separate_test_emits_without_trend_alignment():
    bars=range_bars()
    before=build_entries(bars,"XAUUSD","15m","deriv","range_test")
    assert before["episodes"]
    frozen=before["episodes"][-1]
    low=frozen["low"]
    t=bars[-1].time+900
    bars += [Candle(time=t,open=low+.3,high=low+.5,low=low-.5,close=low+.3),
             Candle(time=t+900,open=low+.3,high=low+1,low=low+.1,close=low+.8)]
    result=build_entries(bars,"XAUUSD","15m","deriv","range_test")
    p=result["plans"][-1]
    assert p["setup"]=="Spring-Test" and p["time"]==t+900
    assert p["range_id"]==frozen["id"]
    assert p["range_low"]==low and p["targets"][0]==frozen["high"]
    assert p["stop"]<low-.5
    assert p["higher_closed_at"] is None
    assert p["eligible"]
    extra=bars+[Candle(time=t+1800,open=low+1,high=low+2,low=low+.8,close=low+1.8)]
    full=build_entries(extra,"XAUUSD","15m","deriv","range_test")
    assert result["plans"]==[p for p in full["plans"] if p["confirmed_at"]<=t+1800]


def test_higher_context_does_not_read_partial_or_future_candles():
    higher=[Candle(time=1000000000+i*3600,open=100+i,high=101+i,low=99+i,close=100+i) for i in range(60)]
    known=higher[54].time+3600
    a=known_higher_bias(higher_context(higher,3600),known)
    higher[55]=Candle(time=higher[55].time,open=1,high=2,low=.5,close=1)
    b=known_higher_bias(higher_context(higher,3600),known)
    assert a==b==(1,known)
    assert known_higher_bias(higher_context(higher,3600),known-1)==(0,None)


def test_trend_pullback_has_closed_higher_confirmation_and_prefix_invariance():
    start=1700000000
    bars=[Candle(time=start+i*900,open=100+i*.15,high=100+i*.15+.4,low=100+i*.15-.4,close=100+i*.15) for i in range(110)]
    bars[100]=Candle(time=bars[100].time,open=115,high=115.4,low=112,close=115)
    bars[101]=Candle(time=bars[101].time,open=115,high=116.5,low=114.8,close=116)
    higher=[Candle(time=start-100*3600+i*3600,open=90+i*.2,high=91+i*.2,low=89+i*.2,close=90+i*.2) for i in range(200)]
    prefix=build_entries(bars[:102],"XAUUSD","15m","deriv","trend_pullback",higher)
    assert prefix["plans"]
    p=prefix["plans"][-1]
    assert p["branch"]=="trend" and p["higher_closed_at"]<=p["confirmed_at"]
    assert p["stop"]<112 and p["rr"]==3
    full=build_entries(bars,"XAUUSD","15m","deriv","trend_pullback",higher)
    assert prefix["plans"]==[p for p in full["plans"] if p["confirmed_at"]<=bars[101].time+900]
    assert not build_entries(bars,"XAUUSD","15m","deriv","trend_pullback")["plans"]


def test_unclosed_sweep_is_not_observed():
    bars=range_bars()
    expected=build_entries(bars,"XAUUSD","15m","deriv","range_test")["plans"]
    bars.append(Candle(time=bars[-1].time+900,open=104,high=105,low=1,close=104,closed=False))
    assert build_entries(bars,"XAUUSD","15m","deriv","range_test")["plans"]==expected


def test_range_short_mirror_keeps_frozen_boundary_geometry():
    bars=range_bars()
    frozen=build_entries(bars,"XAUUSD","15m","deriv","range_test")["episodes"][-1]
    low=frozen["low"];t=bars[-1].time+900
    bars += [Candle(time=t,open=low+.3,high=low+.5,low=low-.5,close=low+.3),
             Candle(time=t+900,open=low+.3,high=low+1,low=low+.1,close=low+.8)]
    mirrored=[Candle(time=b.time,open=210-b.open,high=210-b.low,low=210-b.high,close=210-b.close) for b in bars]
    p=build_entries(mirrored,"XAUUSD","15m","deriv","range_test")["plans"][-1]
    assert p["setup"]=="UT-Test" and p["direction"]=="SHORT"
    assert p["stop"]>p["entry"]>p["targets"][0] and p["eligible"]
