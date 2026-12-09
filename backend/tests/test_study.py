import pytest
from app.models import Candle
from app.analysis.study import aggregate_complete, calendar_splits, candidate_plans, select_training, promotion, evaluate_partition


def bars(n=16, start=1700006400):
    return [Candle(time=start+i*900,open=100,high=102,low=98,close=101,volume=None) for i in range(n)]


def test_complete_aggregation_retains_no_gold_volume_and_excludes_partial_buckets():
    b=bars()
    assert len(aggregate_complete(b,3600))==4
    assert aggregate_complete(b,3600)[0].volume is None
    assert len(aggregate_complete(b[1:],3600))==3
    b[5].closed=False
    assert len(aggregate_complete(b,3600))==3


def test_conflicting_duplicates_are_rejected():
    b=bars()
    with pytest.raises(ValueError,match="duplicate"):
        aggregate_complete(b+[b[0].model_copy(update={"close":100})],900)


def test_common_calendar_split_has_no_cross_market_overlap_or_partial_day():
    a=bars(96*100)
    b=a[96*10:]
    split=calendar_splits([a,b])
    assert split["training"][1]==split["validation"][0]
    assert split["validation"][1]==split["final"][0]
    assert all(t%86400==0 for x in split.values() for t in x)
    assert split["training"][0]>=b[0].time


def test_fixed_candidate_is_copy_and_boundary_filter_excludes_prior_entries():
    p={"confirmed_at":1000,"exit_signals":[{"event_id":"x"}]}
    candidate={"exit_mode":"fixed"}
    assert candidate_plans([p],candidate,1001,2000)==[]
    assert candidate_plans([p],candidate,1000,2000)[0]["exit_signals"]==[]
    assert p["exit_signals"]


def report(n=10, net=1):
    return {"metrics":{"trades":n,"net_r":net,"expectancy":net/n if n else 0,"wins":5,"max_drawdown_r":1}}


def test_selection_has_no_validation_inputs_and_promotion_rejects_small_loss_samples():
    training={"structure60":[report()]*6,"fixed60":[report(net=2)]*6}
    selection=select_training(training)
    assert selection["selected"]=="fixed60"
    no=promotion(selection,[report(n=2,net=-1)]*6,[report()]*6,[report(net=-1)]*6,[report()]*6,{"gold":[report(net=-1)]})
    assert no["promote"] is False
    assert "validation_small_sample" in no["reasons"]
    assert "market_nonpositive" in no["reasons"]


def test_evaluation_does_not_fill_from_future_or_previous_partition():
    b=bars()
    p=dict(id="p",confirmed_at=b[3].time,expires_at=b[-1].time+900,direction="BUY",entry=100,stop=90,targets=[120],eligible=True,score=80,setup="Test")
    candidate={"exit_mode":"structure","min_score":60}
    r=evaluate_partition([p],b,candidate,[b[4].time,b[-1].time+900])
    assert not r["trades"]


def test_promotion_also_requires_positive_validation_under_stressed_costs():
    selection={"selected":"fixed60","sufficient_training":True}
    positive=[report(net=3)]*6
    result=promotion(selection,positive,positive,positive,[report()]*6,{"btc":positive,"gold":positive},
                     stress_validation=[report(net=-1)]*6)
    assert result["promote"] is False
    assert "validation_stress_nonpositive" in result["reasons"]


def test_declared_warmup_is_required_at_training_boundary():
    from app.analysis.study import context_window
    with pytest.raises(ValueError,match="200"):
        context_window(bars(250),bars(250)[20].time)
    window,warm=context_window(bars(300),bars(300)[220].time)
    assert warm==200
    assert len(window)==280


def test_collector_refuses_capture_over_existing_manifest_and_detects_tampering(tmp_path, monkeypatch):
    import asyncio,hashlib,json
    from scripts import collect_study
    path=tmp_path/"data.json"
    path.write_text("original")
    manifest=tmp_path/"docs/verification/study-manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"datasets":[{"file":"data.json","sha256":hashlib.sha256(path.read_bytes()).hexdigest()}]}))
    monkeypatch.setattr(collect_study,"ROOT",tmp_path)
    monkeypatch.setattr("sys.argv",["collect_study.py","--capture"])
    with pytest.raises(ValueError,match="refuses overwrite"):
        asyncio.run(collect_study.main())
    path.write_text("modified")
    monkeypatch.setattr("sys.argv",["collect_study.py"])
    with pytest.raises(ValueError,match="hash mismatch"):
        asyncio.run(collect_study.main())


def test_bundled_study_receipt_matches_portable_report_hash():
    import hashlib,json
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    report=(root/"docs/verification/multi-data-study.json").read_bytes()
    receipt=json.loads((root/"backend/app/analysis/study_receipt.json").read_text())
    assert b"\r\n" not in report
    assert receipt["report_sha256"]==hashlib.sha256(report).hexdigest()
