from app.analysis.research_stats import execution_diagnostics


def trade(entry=100,stop=90,exit_price=120,direction="BUY"):
    return dict(entry=entry,stop=stop,exit_price=exit_price,direction=direction,outcome="tp",r=0)


def test_cost_break_even_uses_actual_entry_exit_and_price_risk():
    d=execution_diagnostics([trade()],7)
    assert abs(d["gross_r"]-2)<1e-10
    assert abs(d["net_r"]-(2-220*.0007/10))<1e-10
    assert abs(d["break_even_bps_per_side"]-2/(220/10000/10))<1e-6
    assert d["sample_sufficient_for_interval"] is False


def test_losing_gross_has_no_profitable_nonnegative_cost_and_ignores_unresolved():
    t=trade(exit_price=90)|{"outcome":"sl"}
    d=execution_diagnostics([t,trade()|{"outcome":"open","exit_price":None}],7)
    assert d["closed_trades"]==1 and d["unresolved"]==1
    assert d["break_even_bps_per_side"] is None
    assert d["gross_r"]==-1


def test_block_interval_is_deterministic_and_short_direction_is_correct():
    rows=[trade(direction="SHORT",stop=110,exit_price=80) for _ in range(25)]
    a=execution_diagnostics(rows,7);b=execution_diagnostics(rows,7)
    assert a==b and a["gross_r"]==50
    assert a["mean_net_r_interval95"][0]>0


def test_reserved_period_never_overlaps_the_utc7_may_start():
    from datetime import datetime,timezone,timedelta
    from scripts.compare_agents import evaluation_periods
    may,reserve=evaluation_periods(1800000000)
    expected=int(datetime(2026,5,1,tzinfo=timezone(timedelta(hours=7))).timestamp())
    assert reserve[2]==may[1]==expected
    assert reserve[1]<reserve[2]<may[2]
