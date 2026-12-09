from app.analysis.v2 import build_retest_plans
from app.analysis.backtest import simulate_plan
from app.models import Candle


def rising(n=100):
    return [Candle(time=1700000000+i*900,open=100+i*.1,high=100+i*.1+.7,
                   low=100+i*.1-.7,close=100+i*.1,volume=None) for i in range(n)]


def events(bars):
    return [dict(id="sos",kind="SOS",direction="bullish",time=bars[74].time,
                 confirmed_at=bars[75].time,price=bars[74].high,extreme=bars[74].low,
                 range_low=99,range_high=107,score=55,structure_score=65,parent_id=None,evidence=[]),
            dict(id="lps",kind="LPS",direction="bullish",time=bars[79].time,
                 confirmed_at=bars[80].time,price=bars[79].low,extreme=bars[79].low,
                 range_low=100,range_high=109,score=66,structure_score=76,parent_id="sos",evidence=[])]


def test_v2_only_admits_linked_retest_in_closed_trend_and_is_prefix_invariant():
    bars=rising();ev=events(bars)
    full=build_retest_plans(bars,ev,"XAUUSD","15m","deriv")
    prefix=build_retest_plans(bars[:80],ev,"XAUUSD","15m","deriv")
    assert full==prefix
    assert len(full)==1 and full[0]["entry_mode"]=="next_open"
    assert full[0]["stop"]>99 # not remote opposite range boundary
    assert full[0]["targets"][0]==115
    assert full[0]["eligible"] is True


def test_v2_unlinked_retest_or_opposite_trend_remains_untradable():
    bars=rising();ev=events(bars)
    ev[1]["parent_id"]="missing"
    assert not build_retest_plans(bars,ev,"XAUUSD","15m","deriv")
    ev=events(bars);ev[0]["direction"]="bearish";ev[0]["kind"]="SOW";ev[1]["kind"]="LPSY";ev[1]["direction"]="bearish"
    result=build_retest_plans(bars,ev,"XAUUSD","15m","deriv")
    assert result and not result[0]["eligible"]
    assert "trend" in result[0]["gate_failures"]


def market_plan():
    return dict(id="p",direction="BUY",entry=100,stop=95,targets=[115],confirmed_at=1000,expires_at=5000,
                timeframe="1m",entry_mode="next_open",entry_cost_bps=7,min_net_rr=1.5)


def test_next_open_fill_does_not_wait_for_signal_close_retouch_and_rechecks_gap():
    p=market_plan()
    b=[Candle(time=1000,open=102,high=104,low=101,close=103,volume=None)]
    result=simulate_plan(p,b,0,0)
    assert result["outcome"]=="open" and result["entry_price"]==102
    b[0]=Candle(time=1000,open=114,high=116,low=113,close=115,volume=None)
    result=simulate_plan(p,b,0,0)
    assert result["outcome"]=="cancelled" and result["entry_time"] is None


def test_next_open_actual_entry_drives_r_and_same_bar_stop_tp_remains_ambiguous():
    p=market_plan()
    b=[Candle(time=1000,open=102,high=116,low=94,close=103,volume=None)]
    r=simulate_plan(p,b,0,0)
    assert r["outcome"]=="ambiguous"
    assert r["entry_price"]==102 and r["r"]==-1


def test_market_account_sizes_at_actual_open_and_keeps_fees_and_margin_consistent():
    from app.analysis.account import simulate_account
    p=market_plan()|{"eligible":True,"score":80,"setup":"Test","timeframe":"1m"}
    b=[Candle(time=1000,open=102,high=104,low=101,close=103,volume=None)]
    r=simulate_account([p],b,1000,.01,None,0,0)
    assert r["ledger"][0]["entry"]==102
    assert r["ledger"][0]["quantity_oz"]==1 # risk7, not planned risk5 -> 2oz
    assert r["ledger"][0]["margin_usd"]==1.02


def test_strategy_history_filters_before_limit(tmp_path):
    from app.storage import Storage
    store=Storage(str(tmp_path/"strategies.db"))
    old=dict(id="old",symbol="XAUUSD",timeframe="15m",source="deriv",status="confirmed")
    store.record_signals([old])
    store.record_signals([old|{"id":f"v2:{i}","strategy":"retest-v2"} for i in range(210)])
    assert [p["id"] for p in store.signals("XAUUSD","legacy")]==["old"]
    assert len(store.signals("XAUUSD","retest-v2"))==200
    store.close()


def test_v2_replay_strategy_validation_and_version(monkeypatch,tmp_path):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setenv("DATABASE_PATH",str(tmp_path/"api.db"))
    with TestClient(app) as client:
        payload=dict(symbol="XAUUSD",timeframe="15m",source="deriv",bars=[b.model_dump() for b in rising()],index=80,strategy="retest-v2")
        result=client.post("/api/replay",json=payload)
        assert result.status_code==200 and result.json()["version"].startswith("wyckoff-retest/2.")
        assert client.post("/api/replay",json=payload|{"strategy":"invalid"}).status_code==422
        assert client.get("/api/chart?strategy=invalid").status_code==422
