from app.analysis.engine import analyze
from app.analysis.backtest import simulate_plan
from app.models import Candle


def bar(i, o=100, h=102, l=98, c=100, volume=100):
    return Candle(time=1700000000 + i * 900, open=o, high=h, low=l, close=c, volume=volume, closed=True)


def spring_series(volume=100):
    bars = [bar(i, c=100 + (i % 3) * .2, volume=volume) for i in range(60)]
    bars.append(bar(60, o=99, h=101, l=96, c=100.5, volume=volume))
    return bars


def test_spring_is_only_known_after_closed_confirmation():
    bars = spring_series()
    assert not any(e['kind'] == 'Spring' for e in analyze(bars[:-1], 'BTCUSDT', '15m', 'binance')['events'])
    events = analyze(bars, 'BTCUSDT', '15m', 'binance')['events']
    event = next(e for e in events if e['kind'] == 'Spring')
    assert event['confirmed_at'] == bars[-1].time + 900
    assert event['time'] == bars[-1].time
    bars[-1].closed = False
    assert not any(e['kind'] == 'Spring' for e in analyze(bars, 'BTCUSDT', '15m', 'binance')['events'])


def test_future_bars_do_not_change_confirmed_event_evidence():
    bars = spring_series()
    first = analyze(bars, 'BTCUSDT', '15m', 'binance')['events']
    extended = analyze(bars + [bar(61), bar(62, h=120, c=115)], 'BTCUSDT', '15m', 'binance')['events']
    spring = next(e for e in first if e['kind'] == 'Spring')
    assert spring == next(e for e in extended if e['id'] == spring['id'])


def test_missing_volume_is_not_treated_as_actual_traded_volume():
    analysis = analyze(spring_series(None), 'XAUUSD', '15m', 'deriv')
    assert analysis['summary']['volume_available'] is False
    assert all(not any('Volume xác nhận' in x for x in e['evidence']) for e in analysis['events'])
    assert not any(e['kind'] in ('SC', 'BC') for e in analysis['events'])


def test_small_or_open_only_history_has_no_trade_plan():
    assert analyze([bar(0)], 'BTCUSDT', '15m', 'binance')['plans'] == []


def plan():
    return {'id': 'p', 'direction': 'BUY', 'entry': 100, 'entry_low': 99.9, 'entry_high': 100.1,
            'stop': 98, 'targets': [104, 106, 108], 'confirmed_at': 1700000900, 'expires_at': 1700010800}


def test_backtest_never_fills_on_signal_bar():
    result = simulate_plan(plan(), [bar(0, h=105, l=97)], fee_bps=0, slippage_bps=0)
    assert result['outcome'] == 'unfilled'


def test_same_bar_stop_and_target_is_explicitly_ambiguous_and_conservative():
    result = simulate_plan(plan(), [bar(1, h=105, l=97)], fee_bps=0, slippage_bps=0)
    assert result['outcome'] == 'ambiguous'
    assert result['r'] == -1


def test_short_target_and_fees():
    p = plan() | {'direction': 'SHORT', 'stop': 102, 'targets': [96, 94, 92]}
    result = simulate_plan(p, [bar(1, h=101, l=95)], fee_bps=5, slippage_bps=2)
    assert result['outcome'] == 'tp'
    assert result['r'] < 2


def test_invalid_candles_are_rejected():
    import pytest
    with pytest.raises(ValueError):
        bar(1, h=90, l=110)
