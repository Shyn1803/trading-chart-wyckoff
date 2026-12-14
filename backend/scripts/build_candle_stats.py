"""Đo chuyện gì xảy ra sau mỗi mô hình nến, ghi ra app/analysis/candle_stats.json.

Dữ liệu nghiên cứu không có volume nên "Đủ điều kiện" ở đây chưa tính điều kiện khối lượng.

  python -m scripts.build_candle_stats --data <thư mục có xauusd_15m.csv, xauusd_5m.csv>

CSV: time(giây UTC),open,high,low,close. Dữ liệu dùng: Dukascopy XAUUSD BID từ 2016.
Đo: trong 10 nến kế tiếp, giá đi 1 ATR theo hướng báo trước hay 1 ATR ngược lại trước.
"""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from app.analysis import candle_patterns as cp
from app.analysis.gold_breakout import atr_series
from app.models import Candle, INTERVALS

HORIZON = 10
START = int(datetime(2016, 1, 1, tzinfo=timezone.utc).timestamp())
CHUNK, WARMUP = 2000, 1200  # đủ 20 nến 4h trên khung 5m
OUT = Path(cp.__file__).with_name("candle_stats.json")


def load(data: Path, timeframe: str) -> list[Candle]:
    base = "5m" if timeframe == "5m" else "15m"
    with open(data / f"xauusd_{base}.csv") as handle:
        rows = csv.reader(handle)
        next(rows)
        bars = [Candle.model_construct(time=int(r[0]), open=float(r[1]), high=float(r[2]), low=float(r[3]),
                                       close=float(r[4]), volume=None, closed=True) for r in rows]
    if timeframe == base:
        return bars
    seconds, groups = INTERVALS[timeframe], {}
    for bar in bars:
        groups.setdefault(bar.time // seconds * seconds, []).append(bar)
    return [Candle.model_construct(time=start, open=g[0].open, high=max(b.high for b in g),
                                   low=min(b.low for b in g), close=g[-1].close, volume=None, closed=True)
            for start, g in groups.items() if len(g) == seconds // 900]


def outcome(bars, atr, i, sign):
    """0 = đúng hướng, 1 = ngược hướng, 2 = chưa rõ (không tới, hoặc chạm cả hai trong một nến)."""
    price, distance = bars[i].close, atr[i]
    for bar in bars[i + 1:i + 1 + HORIZON]:
        right = (bar.high >= price + distance) if sign == 1 else (bar.low <= price - distance)
        wrong = (bar.low <= price - distance) if sign == 1 else (bar.high >= price + distance)
        if right or wrong:
            return 2 if right and wrong else 0 if right else 1
    return 2


def summary(counts):
    total = sum(counts)
    if not total:
        return None
    return {"n": total, "right": round(100 * counts[0] / total), "wrong": round(100 * counts[1] / total)}


def measure(bars, timeframe):
    atr = atr_series(bars, max(1, 56 * 900 // INTERVALS[timeframe]))
    index = {bar.time: i for i, bar in enumerate(bars)}
    base = {1: [0, 0, 0], -1: [0, 0, 0]}
    for i, bar in enumerate(bars[:-HORIZON - 2]):
        if bar.time >= START:
            for sign in (1, -1):
                base[sign][outcome(bars, atr, i, sign)] += 1
    counts: dict[tuple, list] = {}
    for first in range(0, len(bars), CHUNK):
        begin = max(0, first - WARMUP)
        for plan in cp.detect(bars[begin:first + CHUNK + 1], "XAUUSD", timeframe, "stats"):
            i = index[plan["time"]]
            if not (first <= i < first + CHUNK) or plan["time"] < START or i + HORIZON + 2 >= len(bars):
                continue
            sign = 1 if plan["direction"] == "BUY" else -1
            result = outcome(bars, atr, i, sign)
            # Đủ điều kiện có thể cần nến xác nhận nên chỉ được đo từ sau nến đó.
            later = outcome(bars, atr, i + plan["confirm_bars"], sign) if plan["context"] == "Đủ điều kiện" else None
            for item in plan["candle_patterns"]:
                row = counts.setdefault((item["code"], sign), [[0, 0, 0], [0, 0, 0]])
                row[0][result] += 1
                if later is not None:
                    row[1][later] += 1
    patterns = {f"{code}:{'up' if sign == 1 else 'down'}":
                {"all": summary(row[0]), "context": summary(row[1]), "base": summary(base[sign])["right"]}
                for (code, sign), row in sorted(counts.items())}
    years = [datetime.fromtimestamp(t, timezone.utc).year for t in (START, bars[-1].time)]
    return {"period": f"{years[0]}–{years[1]}", "patterns": patterns}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    data = parser.parse_args().data
    result = {"horizon": HORIZON, "timeframes": {}}
    for timeframe in ("5m", "15m", "30m", "1h", "4h"):
        result["timeframes"][timeframe] = measure(load(data, timeframe), timeframe)
        print(timeframe, "xong", flush=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
