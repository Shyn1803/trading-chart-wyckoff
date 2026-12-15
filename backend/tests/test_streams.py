from app.market.providers import _deriv_history_candles
from app.market.streams import parse_binance, parse_deriv


def test_binance_forming_and_confirmed_candle_keep_real_volume():
    payload = {
        "E": 1700000000000,
        "k": {
            "t": 1700000000000,
            "o": "100",
            "h": "102",
            "l": "99",
            "c": "101",
            "v": "42",
            "x": False,
        },
    }
    bar, event = parse_binance(payload)
    assert bar.volume == 42 and bar.closed is False and event == 1700000000000
    payload["k"]["x"] = True
    assert parse_binance(payload)[0].closed is True
    assert parse_binance({"ping": 1}) is None


def test_gold_stream_does_not_invent_volume():
    bar, event = parse_deriv(
        {
            "ohlc": {
                "open_time": 1700000000,
                "epoch": 1700000100,
                "open": "100",
                "high": "102",
                "low": "99",
                "close": "101",
            }
        },
        900,
    )
    assert bar.time == 1700000000 and bar.volume is None and event == 1700000100000


def test_deriv_history_drops_partial_boundary_candle():
    aligned = 1_800_000_000
    rows = [
        {"epoch": aligned + 76, "open": "100", "high": "102", "low": "99", "close": "101"},
        {"epoch": aligned + 900, "open": "101", "high": "103", "low": "100", "close": "102"},
    ]
    bars = _deriv_history_candles(rows, 900, aligned + 1800)
    assert len(bars) == 1
    assert bars[0].time == aligned + 900
