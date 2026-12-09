import hashlib,json
from app.models import Candle
from app.analysis.study import aggregate_complete


def test_thirty_minute_aggregation_has_two_original_candles_and_no_fake_volume():
    t=1777593600
    rows=[Candle(time=t+i*900,open=100,high=102,low=98,close=101,volume=None) for i in range(4)]
    result=aggregate_complete(rows,1800)
    assert len(result)==2
    assert result[0].volume is None
    assert result[1].time==t+1800


def test_native_daily_filters_future_forming_and_partial_bars_and_discloses_short_context(tmp_path,monkeypatch):
    from scripts import run_gold_timeframes as run
    start=(run.START//86400-100)*86400
    end=(run.START//86400+2)*86400
    bars=[dict(time=start+i*86400,open=100,high=102,low=98,close=101,volume=None,closed=True) for i in range(104)]
    bars.append(bars[0]|{"time":start+15})
    encoded=json.dumps({"bars":bars}).encode()
    (tmp_path/"daily.json").write_bytes(encoded)
    target=tmp_path/"docs/verification/gold-native-daily-manifest.json"
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps({"file":"daily.json","sha256":hashlib.sha256(encoded).hexdigest()}))
    monkeypatch.setattr(run,"ROOT",tmp_path)
    result,meta=run.daily(end)
    assert all(b.time%86400==0 and b.time+86400<=end for b in result)
    assert meta["warmup_exception"] is True
    assert meta["available_warmup"]<200


def test_account_funnel_summary_stays_exact_for_all_generated_timeframes():
    # committed research output must reconcile even on empty execution series
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    report=json.loads((root/"docs/verification/gold-timeframe-account.json").read_text())
    assert set(report["results"])=={"15m","30m","1h","4h","1d"}
    for series in report["results"].values():
        for key in ("risk0.005","risk0.01","risk0.02"):
            f=series[key]["funnel"]
            assert f["setups"]==f["entry_rule_rejected"]+f["eligible"]
            assert f["eligible"]==f["blocked_slot"]+f["outside_session"]+f["sizing_checked"]
            assert f["sizing_checked"]==f["skipped_size"]+f["admitted_pending"]
            assert f["admitted_pending"]==f["filled_recorded"]+f["excluded_ambiguous"]+f["unfilled"]+f["cancelled"]


def test_all_comparisons_use_identical_half_open_confirmation_cohort():
    from scripts.run_gold_timeframes import cohort
    bars=[Candle(time=1777593600,open=100,high=102,low=98,close=101)]
    start=bars[0].time
    rows=[{"confirmed_at":t} for t in (start-1,start,start+899,start+900)]
    assert cohort(rows,bars,900)==rows[1:3]


def test_daily_real_report_discloses_provider_limit_and_nonempty_same_context_sensitivity():
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    report=json.loads((root/"docs/verification/gold-timeframe-account.json").read_text())
    meta=report["timeframes"]["1d"]
    assert meta["available_warmup"]==99 and meta["bars"]==158
    assert meta["warmup_exception"] is True
    sensitivity=report["results"]["1d"]["daily_context_sensitivity"]
    assert sensitivity["same_plan_ids"] and sensitivity["same_entry_levels"]
    manifest=json.loads((root/"docs/verification/gold-native-daily-manifest.json").read_text())
    assert manifest["backfill"]["closed_asof"]==0
    assert report["results"]["1d"]["risk0.01"]["funnel"]["setups"]>0
