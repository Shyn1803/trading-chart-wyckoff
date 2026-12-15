"""Compare Volman detection variants on the local candle store.

This is a diagnostic, not an independent validation set: the Crown-3 rules were
previously selected using this database. Run from backend/ with
``PYTHONPATH=. .venv/bin/python scripts/study_volman_variants.py --family sb``.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from app.analysis import gold_breakout as g
from app.models import INTERVALS, SYMBOL_META, is_crypto, spread_for
from app.storage import Storage

VARIANTS = {
    "room": {
        "baseline": (1.8, (3,), (12,), (2,)),
        "room_1_5": (1.5, (3,), (12,), (2,)),
        "room_1_2": (1.2, (3,), (12,), (2,)),
    },
    "ps": {
        "baseline": (1.8, (3,), (12,), (2,)),
        "ps_2_3": (1.8, (3, 2), (12,), (2,)),
        "ps_3_4_5": (1.8, (3, 4, 5), (12,), (2,)),
    },
    "bb": {
        "baseline": (1.8, (3,), (12,), (2,)),
        "bb_10_12": (1.8, (3,), (12, 10), (2,)),
        "bb_8_10_12": (1.8, (3,), (12, 10, 8), (2,)),
    },
    "sb": {
        "baseline": (1.8, (3,), (12,), (2,)),
        "sb_2_3": (1.8, (3,), (12,), (2, 3)),
        "sb_2_3_4": (1.8, (3,), (12,), (2, 3, 4)),
    },
}


def main(family: str) -> None:
    store = Storage("data/wyckoff.db")
    rows = store.db.execute(
        "SELECT symbol, timeframe, COUNT(*) AS n FROM candles "
        "GROUP BY symbol, timeframe HAVING n >= 180 ORDER BY symbol, timeframe"
    ).fetchall()
    variants = VARIANTS[family]
    results = {name: defaultdict(list) for name in variants}
    rejections = {name: Counter() for name in variants}
    samples = Counter()
    for row in rows:
        symbol, timeframe = row["symbol"], row["timeframe"]
        if symbol not in SYMBOL_META or timeframe not in INTERVALS or timeframe == "1m":
            continue
        _, bars = store.load_bars(symbol, timeframe, limit=4000)
        _, daily_bars = store.load_bars(symbol, "1d", limit=1000)
        bars = [bar for bar in bars if bar.closed]
        if len(bars) < 150:
            continue
        daily = g.daily_rows(daily_bars or bars, include_weekends=is_crypto(symbol))
        if len(daily) < max(g.TRENDS):
            continue
        samples["series"] += 1
        samples["bars"] += len(bars)
        ctx = g.build_stop_context(bars, timeframe, daily_bars=daily_bars)
        cutoff = bars[int(len(bars) * 0.7)].time
        for name, (room, ps_windows, bb_windows, sb_windows) in variants.items():
            g.VOLMAN_MIN_ROOM_ATR = room
            g.VOLMAN_PS_WINDOWS = ps_windows
            g.VOLMAN_BB_WINDOWS = bb_windows
            g.VOLMAN_SB_LEG2_WINDOWS = sb_windows
            diagnostics: dict[str, int] = {}
            signals = g.find_signals(
                bars, INTERVALS[timeframe], daily, timeframe=timeframe,
                daily_bars=daily_bars, ctx=ctx, symbol=symbol,
                volman_diagnostics=diagnostics,
            )
            rejections[name].update(diagnostics)
            busy: dict[str, int] = {}
            last_bar: dict[tuple[str, int], int] = {}
            for signal in signals:
                sleeve = signal["sleeve"]
                if sleeve.key != g.VOLMAN_SLEEVE.key:
                    continue
                i, sign = signal["index"], signal["sign"]
                if i < busy.get(sleeve.key, 0) and i - last_bar.get(
                    (sleeve.key, sign), -g.SAME_SETUP_COOLDOWN_BARS
                ) < g.SAME_SETUP_COOLDOWN_BARS:
                    continue
                outcome, exit_index = g.simulate(
                    bars, INTERVALS[timeframe], signal, stop_ctx=ctx,
                    spread=spread_for(symbol),
                )
                if outcome["outcome"] not in g.CLOSED:
                    continue
                last_bar[(sleeve.key, sign)] = i
                busy[sleeve.key] = max(busy.get(sleeve.key, 0), exit_index or 0)
                results[name]["early" if bars[i].time < cutoff else "late"].append({
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "pattern": signal["meta"]["volman_kind"],
                    "time": bars[i].time,
                    "r": outcome["r"],
                })
        print(f"{symbol} {timeframe}: {len(bars)} bars", flush=True)

    report: dict = {"family": family, "sample": dict(samples), "variants": {}}
    for name, buckets in results.items():
        item = {"config": variants[name], "rejections": dict(rejections[name]), "buckets": {}}
        for bucket_name, trades in buckets.items():
            item["buckets"][bucket_name] = {
                "count": len(trades),
                "wins": sum(t["r"] > 0 for t in trades),
                "net_r": round(sum(t["r"] for t in trades), 4),
                "by_pattern": dict(Counter(t["pattern"] for t in trades)),
                "trades": trades,
            }
        report["variants"][name] = item
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", choices=VARIANTS, default="sb")
    main(parser.parse_args().family)
