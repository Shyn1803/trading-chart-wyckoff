import pytest
from app.analysis.account import size_order,simulate_account
from app.models import Candle


def test_explicit_micro_contract_rounds_down_without_changing_default_contract():
    assert size_order(1000,.01,3000,2992)["quantity_oz"]==0
    micro=size_order(1000,.01,3000,2992,min_quantity_oz=.1,quantity_step_oz=.1,contract_oz=1)
    assert micro["quantity_oz"]==.8 and micro["lots"]==.8
    assert micro["planned_risk_usd"]<=10 and micro["margin_usd"]<=300
    assert size_order(1,.01,3000,2992,min_quantity_oz=.1,quantity_step_oz=.1,contract_oz=1)["quantity_oz"]==0


def test_micro_account_uses_actual_open_and_fractional_ounce_pnl_consistently():
    p=dict(id="micro",eligible=True,score=75,setup="Test",direction="BUY",entry=100,stop=95,targets=[115],
           confirmed_at=1000,expires_at=4000,timeframe="15m",entry_mode="next_open",entry_cost_bps=7,min_net_rr=1.2)
    bars=[Candle(time=1000,open=102,high=104,low=101,close=103),Candle(time=1900,open=103,high=116,low=102,close=115)]
    r=simulate_account([p],bars,1000,.01,fee_bps=0,slippage_bps=0,
                       min_quantity_oz=.1,quantity_step_oz=.1,contract_oz=1)
    assert r["ledger"][0]["entry"]==102
    assert r["ledger"][0]["quantity_oz"]==1.4
    assert r["ledger"][0]["lots"]==1.4
    assert r["realized_balance"]==pytest.approx(1018.2)
    assert r["liquidation_equity"]==pytest.approx(1018.2)


@pytest.mark.parametrize("kwargs",[{"quantity_step_oz":0},{"contract_oz":float("nan")},{"min_quantity_oz":-1}])
def test_invalid_contract_never_produces_an_order(kwargs):
    with pytest.raises(ValueError):size_order(1000,.01,100,95,**kwargs)
