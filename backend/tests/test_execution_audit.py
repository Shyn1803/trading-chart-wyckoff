"""Execution audit regressions. Intentionally exposes pre-entry gap invalidation."""
import pytest
from app.models import Candle
from app.analysis.backtest import simulate_plan


@pytest.mark.parametrize("direction,opening,high,low,stop,target",[
    ("BUY",90,102,89,95,115),
    ("SHORT",110,111,98,105,85),
])
def test_known_open_beyond_stop_cancels_pending_touch_entry_before_any_retouch(
    direction,opening,high,low,stop,target,
):
    plan=dict(id="pending",direction=direction,entry=100,stop=stop,targets=[target],
              confirmed_at=1000,expires_at=5000,timeframe="1m")
    bar=Candle(time=1000,open=opening,high=high,low=low,close=100)
    result=simulate_plan(plan,[bar],0,0)
    # The opening quote already breaks the stop before the later Entry retouch.
    # This path is known from OHLC and must not be classified as unknown ordering.
    assert result["outcome"]=="cancelled"
    assert result["entry_time"] is None
    assert result["execution_model"]=="reference-fill/1.1.0"


def test_real_entry_before_later_stop_remains_uncertain_when_open_does_not_invalidate():
    plan=dict(id="pending",direction="BUY",entry=100,stop=95,targets=[115],
              confirmed_at=1000,expires_at=5000,timeframe="1m")
    result=simulate_plan(plan,[Candle(time=1000,open=102,high=103,low=94,close=100)],0,0)
    assert result["outcome"]=="ambiguous_entry" and result["entry_time"]==1000
