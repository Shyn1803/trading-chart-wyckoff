from app.analysis.backtest import simulate_plan
from app.analysis.engine import analyze
from app.analysis.gold_entry import context_trend, first_obstacle
from app.models import Candle


def candle(t, o, h, l, c):
    return Candle(time=t, open=o, high=h, low=l, close=c)


def test_context_uses_only_complete_buckets():
    bars = [candle(600 + i * 60, 100+i, 102+i, 99+i, 101+i) for i in range(9)]
    assert context_trend(bars, 60, 300)[0] == [900]
    assert context_trend(bars[:2] + bars[3:], 60, 300)[0] == []


def test_sell_obstacle_requires_two_closed_confirmation_bars():
    lows = [100, 99, 97, 99, 100, 96, 99, 100]
    bars = [candle(600 + i * 60, low + 3, low + 4, low, low + 3) for i, low in enumerate(lows)]
    assert first_obstacle(bars, 3, 101, -1) is None
    assert first_obstacle(bars, 4, 101, -1) == 97
    assert first_obstacle(bars, 7, 101, -1) == 97


def test_gap_cannot_consume_room_on_next_open():
    plan = dict(direction="SHORT", entry=100, stop=102, targets=[90], min_net_rr=2,
                round_trip_cost_usd_per_oz=.26, entry_mode="next_open", entry_room_target=98,
                min_entry_room_rr=.65, confirmed_at=660, expires_at=840)
    result = simulate_plan(plan, [candle(660, 99, 100, 98.5, 99.5)])
    assert result["outcome"] == "cancelled"
    assert result["cancel_reason"] == "Reference fill fails first obstacle room"


def test_limit_does_not_count_target_print_before_intrabar_fill():
    plan = dict(direction="BUY", entry=100, stop=98, targets=[106], round_trip_cost_usd_per_oz=.26,
                entry_mode="retest_limit", confirmed_at=660, expires_at=840)
    fill = candle(660, 102, 107, 99, 101)
    assert simulate_plan(plan, [fill])["outcome"] == "open"
    assert simulate_plan(plan, [fill, candle(720, 101, 106, 100, 105)])["outcome"] == "tp"
    assert simulate_plan(plan, [candle(660, 102, 107, 97, 105)])["outcome"] == "sl"


def test_preview_does_not_emit_plans_for_other_markets_or_timeframes():
    assert analyze([], "BTCUSDT", "1m", "fixture", strategy="gold-entry")["plans"] == []
    assert analyze([], "XAUUSD", "30m", "fixture", strategy="gold-entry")["plans"] == []
    assert analyze([], "XAUUSD", "4h", "fixture", strategy="gold-entry")["summary"]["strategy"] == "gold-entry"
