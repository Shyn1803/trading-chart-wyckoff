import json
from pathlib import Path
from app.analysis.engine import analyze
from app.models import Candle


def gold():
    data = json.loads((Path(__file__).parent / "fixtures/gold-15m-2026-12-09.json").read_text())
    return [Candle(**b) for b in data["bars"]]


def test_real_gold_short_has_structure_exit_and_buy_has_only_warning():
    result = analyze(gold(), "XAUUSD", "15m", "deriv")
    short = next(p for p in result["plans"] if p["confirmed_at"] == 1796761800)
    assert short["status"] == "structure_exit"
    assert short["reference_outcome"]["exit_time"] == 1796789700
    assert short["reference_outcome"]["exit_price"] == 3782.79
    assert short["reference_outcome"]["exit_signal"]["volume_confirmed"] is False
    buy = next(p for p in result["plans"] if p["confirmed_at"] == 1796791500)
    assert buy["status"] == "tracking"
    assert buy["reference_outcome"]["warning_signal"]["kind"] == "UT"
    assert buy["reference_outcome"]["warning_signal"]["action"] == "warn"
    assert buy["reference_outcome"]["warning_signal"]["volume_confirmed"] is False


def test_real_gold_structure_exit_does_not_appear_before_confirmation():
    bars = gold()
    result = analyze(bars, "XAUUSD", "15m", "deriv")
    short = next(p for p in result["plans"] if p["confirmed_at"] == 1796761800)
    decision = short["reference_outcome"]["exit_signal"]["confirmed_at"]
    prefix = analyze([b for b in bars if b.time < decision], "XAUUSD", "15m", "deriv")
    old = next(p for p in prefix["plans"] if p["confirmed_at"] == 1796761800)
    assert old["status"] == "tracking"
    assert old["reference_outcome"]["warning_signal"]["action"] == "exit"
    earlier = analyze([b for b in bars if b.time < decision - 900], "XAUUSD", "15m", "deriv")
    prior = next(p for p in earlier["plans"] if p["confirmed_at"] == 1796761800)
    assert not any(s["event_id"] == short["reference_outcome"]["exit_signal"]["event_id"] for s in prior["exit_signals"])


def test_available_volume_does_not_claim_pattern_corroboration():
    from app.analysis.exits import build_exit_signals
    p = {"direction": "BUY", "confirmed_at": 1000}
    events = [dict(id="ut", kind="UT", time=1100, confirmed_at=1160,
                   direction="bearish", score=68, structure_score=68,
                   volume_available=True, volume_confirmed=False)]
    assert build_exit_signals(p, events, 60)[0]["volume_confirmed"] is False
    legacy = events[0].copy()
    legacy.pop("volume_confirmed")
    legacy.pop("structure_score")
    signal = build_exit_signals(p, [legacy], 60)[0]
    assert signal["volume_confirmed"] is False
    assert signal["score_basis"] == "legacy_score"
