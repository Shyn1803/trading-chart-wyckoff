from app.analysis.research import evaluate
from app.models import Candle


def test_holdout_never_uses_training_entry_in_test_and_folds_are_chronological():
    bars = [
        Candle(
            time=1700000000 + i * 900, open=100, high=101, low=99, close=100, volume=100
        )
        for i in range(200)
    ]
    result = evaluate([], bars, 5, 2, 60)
    assert result["holdout"]["training_bars"] == 140
    assert result["holdout"]["test_bars"] == 60
    assert result["holdout"]["testing"]["trades"] == 0
    assert len(result["walk_forward"]) == 3
    assert all(
        f["from"] <= f["to"] and f["sufficient_training"] is False
        for f in result["walk_forward"]
    )
    assert [f["from"] for f in result["walk_forward"]] == sorted(
        f["from"] for f in result["walk_forward"]
    )
    assert [s["min_score"] for s in result["sensitivity"]] == [50, 60, 70, 80]
    fixed = evaluate([], bars, 5, 2, 60, tune_score=False)
    assert fixed["sensitivity"] == []
    assert len(fixed["walk_forward"]) == 3
    assert all(fold["selected_score"] == 60 for fold in fixed["walk_forward"])
