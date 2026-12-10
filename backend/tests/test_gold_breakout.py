import random

from app.analysis import gold_breakout as g
from app.analysis.engine import analyze
from app.models import Candle

STEP = 1800
MONDAY = 20_457  # 2026-01-05, London = UTC


def candle(time, open_, close, high=None, low=None):
    return Candle(time=time, open=open_, close=close,
                  high=max(open_, close) + .5 if high is None else high,
                  low=min(open_, close) - .5 if low is None else low)


def rising_daily(day, days=90):
    """Đủ lịch sử ngày với xu hướng tăng; ngày trước có đỉnh 130, đáy 90."""
    rows = [(day - n, 100.0 - n * .1, 130.0, 90.0) for n in range(days, 0, -1)]
    return [row for row in rows if g.weekday(row[0])]


def session(closes_after_asia):
    """48 nến 30m: phiên Á đi ngang quanh 100 (đỉnh 100.5), sau 07:00 theo closes."""
    start = MONDAY * g.DAY
    closes = [100.0] * 14 + closes_after_asia
    closes += [closes[-1]] * (48 - len(closes))
    return [candle(start + i * STEP, closes[i - 1] if i else 100.0, close) for i, close in enumerate(closes)]


def london_asia(bars):
    return [p for p in g.build_plans(bars, "XAUUSD", "30m", "test", rising_daily(MONDAY))
            if p["setup"] == "London · biên Á"]


def test_fresh_break_enters_at_next_open():
    bars = session([100.0, 102.0, 102.0])
    plan = london_asia(bars)[0]
    assert plan["direction"] == "BUY"
    assert plan["time"] == bars[15].time
    assert plan["entry"] == bars[16].open
    assert plan["stop"] < bars[15].close < plan["targets"][0]


def test_price_already_beyond_level_is_not_chased():
    bars = session([102.0])
    # Phá ngay nến 07:00; các nến sau vẫn nằm ngoài mốc, không phát thêm tín hiệu.
    assert [p["time"] for p in london_asia(bars)] == [bars[14].time]


def test_take_profit_stop_and_session_exit():
    quiet = session([100.0, 102.0, 102.0])
    assert london_asia(quiet)[0]["reference_outcome"]["outcome"] == "time_exit"
    assert london_asia(session([100.0, 102.0, 102.0, 140.0]))[0]["reference_outcome"]["outcome"] == "tp"
    stopped = london_asia(session([100.0, 102.0, 102.0, 60.0]))[0]
    assert stopped["reference_outcome"]["outcome"] == "sl"
    assert stopped["status"] == "invalidated"
    exit_time = london_asia(quiet)[0]["reference_outcome"]["exit_time"]
    assert exit_time + STEP == MONDAY * g.DAY + 21 * 3600


def random_bars(days=100, seed=11):
    rng, price, bars = random.Random(seed), 2000.0, []
    for day in range(MONDAY, MONDAY + days):
        if not g.weekday(day):
            continue
        for slot in range(42):  # nghỉ 21:00-24:00 UTC
            close = price + rng.gauss(0, 3)
            bars.append(candle(day * g.DAY + slot * STEP, price, close,
                               max(price, close) + rng.random(), min(price, close) - rng.random()))
            price = close
    return bars


def test_no_lookahead_and_no_duplicate_entries():
    bars = random_bars()
    full = g.build_plans(bars, "XAUUSD", "30m", "test")
    assert len(full) > 20
    keys = [(p["time"], p["direction"]) for p in full if p["status"] != "cancelled"]
    assert len(keys) == len(set(keys))
    for cut in (len(bars) - 500, len(bars) - 137, len(bars) - 1):
        prefix = {p["id"]: p for p in g.build_plans(bars[:cut], "XAUUSD", "30m", "test")}
        last = bars[cut - 1].time
        assert set(prefix) == {p["id"] for p in full if p["time"] <= last}
        for plan in full:
            outcome = plan["reference_outcome"]
            if outcome["exit_time"] is not None and outcome["exit_time"] < last:
                assert prefix[plan["id"]]["reference_outcome"] == outcome


def test_engine_report_and_unsupported_inputs():
    bars = random_bars()
    result = analyze(bars, "XAUUSD", "30m", "test", True, "gold-breakout")
    assert result["version"] == g.VERSION and result["plans"]
    report = g.report(result["plans"])
    closed = [t for t in report["trades"] if t["outcome"] in g.CLOSED]
    assert report["metrics"]["trades"] == len(closed)
    assert report["equity"][-1]["r"] == round(sum(t["r"] for t in closed), 4)
    assert not analyze(bars, "BTCUSDT", "30m", "test", True, "gold-breakout")["plans"]
    assert not analyze(bars, "XAUUSD", "1d", "test", True, "gold-breakout")["plans"]
