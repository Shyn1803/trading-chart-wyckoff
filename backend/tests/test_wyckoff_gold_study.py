from app.models import Candle
from scripts.study_wyckoff_gold import simulate


def candle(time, open_, high, low, close):
    return Candle(time=time, open=open_, high=high, low=low, close=close)


def plan(**changes):
    return dict(id="buy", direction="BUY", confirmed_at=900, expires_at=3600, entry=100,
                stop=95, targets=[115], min_net_rr=1.5, trigger_order=False,
                setup="LPS", range_boundary=99, signal_atr=2) | changes


def test_range_failure_exits_after_confirmation_and_uses_next_open():
    bars = [candle(900, 100, 101, 97, 98), candle(1800, 97, 100, 96, 99)]
    result = simulate(plan(), bars, [b.time for b in bars], "range_failure", .3, .3)
    assert (result["outcome"], result["exit_time"], result["exit_price"]) == ("range_failure", 1800, 97)


def test_breakeven_only_activates_after_reaching_close_and_gap_is_realized():
    bars = [candle(900, 100, 106, 98, 105), candle(1800, 99, 100, 96, 98)]
    result = simulate(plan(), bars, [b.time for b in bars], "cost_breakeven", .3, .3)
    assert (result["outcome"], result["exit_time"], result["exit_price"]) == ("managed_stop", 1800, 99)
    assert result["r"] == -.26


def test_intrabar_stop_entry_and_stop_loss_are_unresolved_with_ohlc():
    bar = candle(900, 99, 103, 94, 99)
    result = simulate(plan(entry=101, trigger_order=True), [bar], [900], "fixed", .3, .3)
    assert result["outcome"] == "ambiguous_entry"
    assert result["entry_time"] is None


def test_profit_reversal_keeps_observed_profit_using_only_closed_bars():
    bars = [candle(900, 100, 108, 99, 107), candle(1800, 107, 109, 105, 106),
            candle(2700, 106, 107, 103, 104), candle(3600, 103, 104, 94, 95)]
    result = simulate(plan(), bars, [b.time for b in bars], "profit_reversal", .3, .3)
    assert (result["outcome"], result["exit_time"], result["exit_price"]) == ("profit_reversal", 3600, 103)
    assert result["r"] == .54
