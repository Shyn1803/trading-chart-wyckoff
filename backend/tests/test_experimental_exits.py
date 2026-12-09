import pytest
from app.models import Candle
from app.analysis.experimental.exits import simulate_exit, run_exit_portfolio, run_exit_account
from app.analysis.backtest import run_backtest
from app.analysis.account import simulate_account


def bar(i,o=100,h=104,l=97,c=101):
    return Candle(time=1700000100+i*60,open=o,high=h,low=l,close=c)


def plan(i=0):
    return dict(id="p",direction="BUY",entry=100,stop=95,targets=[115],confirmed_at=bar(i).time,
                expires_at=bar(i).time+180,timeframe="1m",entry_mode="next_open",entry_cost_bps=7,
                min_net_rr=1.2,max_cost_risk=.75,eligible=True,score=75,setup="SOS-break",range_high=99.5,range_low=90)


def test_breakeven_uses_closed_candle_then_next_bar_and_accounts_for_both_costs():
    p=plan()
    first=bar(0,h=110,l=99,c=109)
    before=simulate_exit(p,[first],"net_breakeven",7)
    assert before["outcome"]=="open" # first low99must not retrospectively hit newly raised stop
    assert before["final_stop"]>100
    assert before["stop_updates"][0]["effective_not_before"]==bar(1).time
    after=simulate_exit(p,[first,bar(1,o=105,h=106,l=100,c=104)],"net_breakeven",7)
    assert after["outcome"]=="managed_stop" and after["exit_time"]==bar(1).time
    assert after["r"]==pytest.approx(0,abs=.0001)
    stressed=simulate_exit(p,[first,bar(1,o=105,h=106,l=100,c=104)],"net_breakeven",15)
    assert stressed["exit_price"]==after["exit_price"] and stressed["r"]<0


def test_chandelier_uses_closed_prefix_atr_and_never_ratchets_retroactively():
    prior=[bar(i,h=100.5,l=99.5,c=100) for i in range(50)]
    first=bar(50,h=110,l=99,c=109);p=plan(50)
    before=simulate_exit(p,prior+[first],"chandelier3atr",7)
    assert before["outcome"]=="open" and before["final_stop"]>104
    after=simulate_exit(p,prior+[first,bar(51,o=108,h=112,l=104,c=110)],"chandelier3atr",7)
    assert after["outcome"]=="managed_stop"
    assert after["exit_price"]==before["final_stop"]
    assert after["stop_updates"]==before["stop_updates"]


def test_failure_exit_waits_eight_closes_and_uses_next_open_with_gap_sl_priority():
    p=plan();observed=[bar(i,h=102,l=97,c=99) for i in range(8)]
    before=simulate_exit(p,observed,"failed_breakout",7)
    assert before["outcome"]=="open" and before["pending_failure_exit"]
    after=simulate_exit(p,observed+[bar(8,o=98,h=100,l=96,c=99)],"failed_breakout",7)
    assert after["outcome"]=="failed_breakout_exit" and after["exit_price"]==98
    gap=simulate_exit(p,observed+[bar(8,o=94,h=96,l=93,c=95)],"failed_breakout",7)
    assert gap["outcome"]=="sl" and gap["exit_price"]==94


def test_both_stop_target_conservative_and_gap_to_raised_stop_uses_actual_open():
    p=plan()
    result=simulate_exit(p,[bar(0,h=116,l=94,c=110)],"net_breakeven",7)
    assert result["outcome"]=="ambiguous" and result["exit_price"]==95
    result=simulate_exit(p,[bar(0,h=110,l=99,c=109),bar(1,o=98,h=102,l=97,c=101)],"net_breakeven",7)
    assert result["outcome"]=="managed_stop" and result["exit_price"]==98


def test_fixed_adapter_matches_existing_one_slot_reference_and_dollar_account():
    p=plan();bars=[bar(0,h=104,l=97,c=103),bar(1,o=102,h=116,l=99,c=114)]
    same=p|{"id":"blocked","confirmed_at":bar(1).time,"expires_at":bar(1).time+180}
    expected=run_backtest([p,same],bars,5,2,60)
    actual=run_exit_portfolio([p,same],bars,"fixed3r",7)
    assert [t["id"] for t in actual["trades"]]==[t["id"] for t in expected["trades"]]
    assert actual["metrics"]["net_r"]==expected["metrics"]["net_r"]
    shared=simulate_account([p,same],bars,1000,.01)
    isolated=run_exit_account([p,same],bars,"fixed3r",7,.01)
    assert isolated["realized_balance"]==shared["realized_balance"]
    assert isolated["liquidation_equity"]==shared["liquidation_equity"]
    assert isolated["closed_trades"]==shared["closed_trades"]
    assert isolated["ledger"][0]["quantity_oz"]==shared["ledger"][0]["quantity_oz"]


def test_dynamic_account_sizes_actual_open_and_books_net_pnl():
    p=plan();bars=[bar(0,o=102,h=114,l=101,c=113),bar(1,o=110,h=112,l=101,c=104)]
    account=run_exit_account([p],bars,"net_breakeven",7,.01)
    row=account["ledger"][0]
    assert row["entry"]==102 and row["quantity_oz"]==1
    assert row["entry_cost_usd"]==pytest.approx(.0714)
    assert row["pnl_usd"]==pytest.approx(row["gross_pnl_usd"]-row["entry_cost_usd"]-row["exit_cost_usd"])


def test_dynamic_account_uses_prior_atr_context_and_clips_future_context():
    prior=[bar(i,h=100.5,l=99.5,c=100) for i in range(50)]
    evaluated=[bar(50,h=110,l=99,c=109),bar(51,o=108,h=112,l=104,c=110)]
    context=prior+evaluated+[bar(52,o=90,h=91,l=89,c=90)]
    result=run_exit_account([plan(50)],evaluated,"chandelier3atr",7,.01,context_bars=context)
    reference=simulate_exit(plan(50),prior+evaluated,"chandelier3atr",7)
    assert result["closed_trades"]==1 and result["available_prior_context"]==50
    assert result["ledger"][0]["exit_price"]==reference["exit_price"]
    assert result["ledger"][0]["initial_price_risk_per_oz"]==5


def test_explicit_fractional_contract_is_separate_from_default_and_never_rounded_up():
    p=plan();bars=[bar(0,h=104,l=97,c=103),bar(1,o=102,h=116,l=99,c=114)]
    default=run_exit_account([p],bars,"fixed3r",7,.01)
    micro=run_exit_account([p],bars,"fixed3r",7,.01,min_quantity_oz=.1,quantity_step_oz=.1,contract_oz=1)
    row=micro["ledger"][0]
    assert default["ledger"][0]["quantity_oz"]==1
    assert row["quantity_oz"]==1.9 and row["lots"]==1.9
    assert row["planned_risk_usd"]<=row["risk_budget_usd"]
