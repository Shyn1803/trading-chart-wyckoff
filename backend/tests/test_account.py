import pytest
from app.analysis.account import size_order, session_deadline, simulate_account
from app.models import Candle


def test_size_rounds_down_including_costs_and_margin_never_forces_minimum():
    s=size_order(1000,.01,3000,2992,7,100,.3)
    assert s["quantity_oz"]==0 # one ounce costs $8 risk + $4.19 costs > $10 budget
    s=size_order(1000,.02,3000,2992,7,100,.3)
    assert s["quantity_oz"]==1 and s["lots"]==.01
    assert s["planned_risk_usd"]<=20
    assert s["margin_usd"]<=300
    assert size_order(250,.01,3000,2992,7,100,.3)["quantity_oz"]==0


def test_session_confirmation_and_deadline_use_fixed_utc7():
    # UTC00 = local07 falls in06-12, not00-06
    t=1777593600
    assert session_deadline(t,(0,6)) is None
    assert session_deadline(t,(6,12))==t+5*3600
    assert session_deadline(t,None) is None # caller treats None as all-hours


def bar(t,o=100,h=101,l=99,c=100):
    return Candle(time=t,open=o,high=h,low=l,close=c,volume=None)


def plan(t,id="p",entry=100,stop=98,target=104):
    return dict(id=id,confirmed_at=t,expires_at=t+12*900,direction="BUY",entry=entry,stop=stop,
                targets=[target],eligible=True,score=80,setup="Test",timeframe="15m")


def test_account_costs_and_reinvestment_are_dollar_values_not_sum_r():
    t=1777593600
    p=plan(t)
    bars=[bar(t),bar(t+900,h=105,c=104),bar(t+1800),bar(t+2700,h=101,l=97,c=98)]
    result=simulate_account([p,plan(t+1800,"p2")],bars,1000,.01,None,0,0)
    assert result["closed_trades"]==2
    assert result["ledger"][0]["quantity_oz"]==5
    assert result["ledger"][0]["balance_after"]==1020
    assert result["realized_balance"]==1010
    assert result["liquidation_equity"]==1010


def test_pending_order_cannot_enter_after_session_end_and_block_future_plans():
    t=1777593600+4*3600 # local11
    p=plan(t)
    bars=[bar(t,o=103,h=104,l=102,c=103),bar(t+3600)] # entry at local12 is outside06-12
    result=simulate_account([p],bars,1000,.01,(6,12),0,0)
    assert result["closed_trades"]==0 and result["open_positions"]==0
    assert result["realized_balance"]==1000


def test_open_position_marks_to_market_and_charges_entry_fee_once():
    t=1777593600
    result=simulate_account([plan(t)], [bar(t),bar(t+900,c=101,h=102)],1000,.01,None,5,2)
    trade=result["ledger"][0]
    q=trade["quantity_oz"]
    assert result["realized_balance"]==pytest.approx(1000-q*100*.0007)
    assert result["liquidation_equity"]==pytest.approx(1000+q-q*(100+101)*.0007,abs=.01)
    assert result["open_positions"]==1


def test_minimum_skips_are_not_losses_or_fabricated_orders():
    t=1777593600
    result=simulate_account([plan(t,stop=50)], [bar(t),bar(t+900)],1000,.005,None,5,2)
    assert result["skipped_size"]==1
    assert not result["ledger"]
    assert result["liquidation_equity"]==1000


def test_uncertain_entry_loss_is_explicit_separate_sensitivity():
    t=1777593600
    b=[bar(t,o=101,h=105,l=97,c=100)]
    baseline=simulate_account([plan(t)],b,1000,.01,None,0,0)
    stressed=simulate_account([plan(t)],b,1000,.01,None,0,0,ambiguous_mode="assume_sl")
    assert baseline["excluded_ambiguous"]==1 and baseline["realized_balance"]==1000
    assert stressed["assumed_ambiguous_losses"]==1 and stressed["realized_balance"]==990


def test_four_hour_entry_candle_crossing_session_end_is_not_admitted():
    # Local03:00 four-hour candle spans to07:00, crossing the00-06 window.
    t=1777593600-4*3600
    p=plan(t)|{"timeframe":"4h"}
    result=simulate_account([p],[bar(t)],1000,.01,(0,6),0,0)
    assert result["open_positions"]==0
    assert not result["ledger"]


def test_count_funnel_reconciles_detected_setups_to_executions():
    t=1777593600
    plans=[plan(t,"bad")|{"eligible":False},plan(t,"awide",stop=50),plan(t,"live"),plan(t+900,"blocked")]
    r=simulate_account(plans,[bar(t),bar(t+900)],1000,.01,None,0,0)
    f=r["funnel"]
    assert f["setups"]==f["entry_rule_rejected"]+f["eligible"]
    assert f["eligible"]==f["blocked_slot"]+f["outside_session"]+f["sizing_checked"]
    assert f["sizing_checked"]==f["skipped_size"]+f["admitted_pending"]
    assert f["admitted_pending"]==f["filled_recorded"]+f["excluded_ambiguous"]+f["unfilled"]+f["cancelled"]
    assert f["skipped_size"]==1 and f["blocked_slot"]==1
