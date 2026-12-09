import pytest
from app.analysis.exits import build_exit_signals
from app.analysis.backtest import simulate_plan, run_backtest
from app.models import Candle


def bar(i, o=100, h=102, l=98):
    return Candle(time=1000+i*60, open=o, high=h, low=l, close=o, volume=100, closed=True)


def event(kind, i, direction="bearish", parent=None, score=80):
    return dict(id=f"{kind}:{i}", kind=kind, time=1000+i*60, confirmed_at=1060+i*60,
                direction=direction, score=score, parent_id=parent)


def plan(events, direction="BUY"):
    p = dict(id="p", direction=direction, entry=100, stop=90 if direction == "BUY" else 110,
             targets=[120 if direction == "BUY" else 80], confirmed_at=1000,
             expires_at=10000, timeframe="1m", eligible=True, score=80, setup="Test")
    p["exit_signals"] = build_exit_signals(p, events, 60)
    return p


def test_single_opposite_event_warns_without_closing():
    p = plan([event("UTAD", 1)])
    r = simulate_plan(p, [bar(i) for i in range(4)], 0, 0)
    assert r["outcome"] == "open"
    assert r["warning_signal"]["event_id"] == "UTAD:1"
    assert r["warning_signal"]["action"] == "warn"


@pytest.mark.parametrize("direction, first, second, bias, opening", [
    ("BUY", "UTAD", "SOW", "bearish", 99),
    ("SHORT", "Spring", "SOS", "bullish", 101),
])
def test_confirmed_pair_exits_only_at_next_available_open(direction, first, second, bias, opening):
    p = plan([event(first, 1, bias), event(second, 2, bias)], direction)
    prefix = [bar(i) for i in range(3)]
    before = simulate_plan(p, prefix, 0, 0)
    assert before["outcome"] == "open"
    assert before["warning_signal"]["action"] == "exit"
    r = simulate_plan(p, prefix + [bar(3, o=opening)], 0, 0)
    assert r["outcome"] == "structure_exit"
    assert r["exit_time"] == 1180
    assert r["exit_price"] == opening
    assert len(r["exit_signal"]["confirming_ids"]) == 2


def test_pre_entry_structure_and_future_candidates_cannot_close_a_new_entry():
    p = plan([event("UTAD", 0), event("SOW", 1), event("UTAD", 20), event("SOW", 21)])
    r = simulate_plan(p, [bar(0, o=105, h=106, l=104), bar(1, o=105, h=106, l=104),
                          bar(2), bar(3)], 0, 0)
    assert r["entry_time"] == 1120
    assert r["outcome"] == "open"
    assert r.get("warning_signal") is None


def test_opening_gap_stop_precedes_structure_exit_but_later_intrabar_stop_does_not():
    p = plan([event("UTAD", 1), event("SOW", 2)])
    prefix = [bar(i) for i in range(3)]
    gap = simulate_plan(p, prefix + [bar(3, o=85, h=87, l=80)], 0, 0)
    assert gap["outcome"] == "sl" and gap["exit_price"] == 85
    normal = simulate_plan(p, prefix + [bar(3, o=99, h=101, l=80)], 0, 0)
    assert normal["outcome"] == "structure_exit" and normal["exit_price"] == 99


def test_parent_retest_can_confirm_exit_and_weak_or_unpaired_break_cannot():
    p = plan([event("SOW", 1), event("LPSY", 2, parent="SOW:1")])
    assert simulate_plan(p, [bar(i) for i in range(4)], 0, 0)["outcome"] == "structure_exit"
    for events in ([event("SOW", 2)], [event("UTAD", 1, score=50), event("SOW", 2)]):
        assert simulate_plan(plan(events), [bar(i) for i in range(4)], 0, 0)["outcome"] == "open"


def test_structure_exits_count_in_portfolio_metrics_and_ignore_forming_bar():
    p = plan([event("UTAD", 1), event("SOW", 2)])
    bars = [bar(i) for i in range(4)]
    bars[-1] = bar(3, o=101)
    report = run_backtest([p], bars, 0, 0, 60)
    assert report["metrics"]["trades"] == 1
    assert report["metrics"]["net_r"] == .1
    bars[-1].closed = False
    assert simulate_plan(p, bars, 0, 0)["outcome"] == "open"


def test_pair_straddling_entry_downgrades_post_entry_event_to_warning():
    p = plan([event("UTAD", 0), event("SOW", 2)])
    result = simulate_plan(p, [bar(0, o=105, h=106, l=104), bar(1), bar(2), bar(3)], 0, 0)
    assert result["outcome"] == "open"
    assert result["warning_signal"]["action"] == "warn"
    assert result["warning_signal"]["confirming_ids"] == ["SOW:2"]


def test_actionable_exit_evidence_takes_priority_over_same_close_warning():
    p = plan([event("SOW", 1), event("LPSY", 2, parent="SOW:1"), event("SOW", 2)])
    r = simulate_plan(p, [bar(i) for i in range(3)], 0, 0)
    assert r["outcome"] == "open"
    assert r["warning_signal"]["action"] == "exit"
    assert r["warning_signal"]["event_id"] == "LPSY:2"
