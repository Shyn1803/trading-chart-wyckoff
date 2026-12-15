"""Causal, versioned price/volume rules. Every event uses a closed prefix only."""

from statistics import median
from app.models import Candle, INTERVALS
from app.analysis.policy import POLICY

VERSION = "wyckoff-rules/1.2.1"


def atr_at(bars: list[Candle], end: int, length: int = 14) -> float:
    start = max(1, end - length + 1)
    values = [
        max(
            bars[j].high - bars[j].low,
            abs(bars[j].high - bars[j - 1].close),
            abs(bars[j].low - bars[j - 1].close),
        )
        for j in range(start, end + 1)
    ]
    return sum(values) / len(values) if values else bars[end].high - bars[end].low


def analyze(
    bars: list[Candle],
    symbol: str,
    timeframe: str,
    source: str,
    full_history: bool = False,
    strategy: str = "legacy",
    *,
    include_legacy_plans: bool = True,
    daily: list[Candle] | None = None,
) -> dict:
    if strategy == "gold-breakout":
        from app.analysis.gold_breakout import analyze_gold_breakout
        return analyze_gold_breakout(bars, symbol, timeframe, source, full_history, daily=daily)
    if strategy=="retest-v2":
        from app.analysis.v2 import analyze_retest
        return analyze_retest(bars,symbol,timeframe,source,full_history)
    if strategy in ("confirmed-retest", "gold-retest", "gold-entry"):
        from app.analysis.confirmed_retest import analyze_confirmed_retest
        return analyze_confirmed_retest(bars, symbol, timeframe, source, full_history,
                                        focused=strategy != "confirmed-retest", entry_preview=strategy == "gold-entry")
    if strategy!="legacy":raise ValueError("Unsupported strategy")
    bars = [b for b in bars if b.closed]
    seconds = INTERVALS[timeframe]
    events, plans, ranges, swings = [], [], [], []
    recent: dict[str, tuple[int, dict]] = {}
    linked_events: set[tuple[str, str]] = set()
    volume_available = (
        bool(bars)
        and sum(b.volume is not None for b in bars[-40:]) >= min(40, len(bars)) * 0.9
    )
    last_atr = atr_at(bars, len(bars) - 1) if bars else 0
    for i in range(24, len(bars)):
        b, prev = bars[i], bars[i - 1]
        history = bars[max(0, i - 48) : i]
        # The range belongs to the prior window, never the bar being classified.
        low = sorted(x.low for x in history)[max(0, int(len(history) * 0.12))]
        high = sorted(x.high for x in history)[
            min(len(history) - 1, int(len(history) * 0.88))
        ]
        atr = max(atr_at(bars, i - 1), b.close * 0.00001)
        width = high - low
        if width <= 0:
            continue
        vols = [x.volume for x in history[-20:] if x.volume is not None]
        typical_volume = median(vols) if vols else None
        rvol = (
            b.volume / typical_volume
            if b.volume is not None and typical_volume and len(vols) >= 15
            else None
        )
        close_position = (b.close - b.low) / max(b.high - b.low, 0.000001)
        trend = (history[-1].close - history[0].close) / atr
        range_quality = min(
            1, sum(low <= x.close <= high for x in history) / len(history)
        )
        if i == len(bars) - 1 or i % 24 == 0:
            ranges.append(
                {
                    "id": f"range:{b.time}",
                    "start": history[0].time,
                    "end": b.time + seconds * 6,
                    "low": low,
                    "high": high,
                    "quality": round(range_quality * 100),
                }
            )
        pivot = bars[i - 2]
        neighbors = bars[i - 4 : i + 1]
        if (
            pivot.low == min(x.low for x in neighbors)
            and sum(x.low == pivot.low for x in neighbors) == 1
        ):
            swings.append(
                {
                    "kind": "low",
                    "time": pivot.time,
                    "price": pivot.low,
                    "confirmed_at": b.time + seconds,
                }
            )
        if (
            pivot.high == max(x.high for x in neighbors)
            and sum(x.high == pivot.high for x in neighbors) == 1
        ):
            swings.append(
                {
                    "kind": "high",
                    "time": pivot.time,
                    "price": pivot.high,
                    "confirmed_at": b.time + seconds,
                }
            )
        found = []
        if (
            range_quality >= 0.55
            and b.low < low - 0.08 * atr
            and low < b.close < high
            and close_position >= 0.55
        ):
            found.append(
                (
                    "Spring",
                    "bullish",
                    68,
                    [
                        "Quét xuống dưới hỗ trợ của range trước đó",
                        "Nến đóng trở lại trong range",
                    ],
                )
            )
        if (
            range_quality >= 0.55
            and b.high > high + 0.08 * atr
            and low < b.close < high
            and close_position <= 0.45
        ):
            found.append(
                (
                    "UTAD" if trend > 1 else "UT",
                    "bearish",
                    68,
                    [
                        "Quét lên trên kháng cự của range trước đó",
                        "Nến đóng trở lại dưới kháng cự",
                    ],
                )
            )
        if b.close > high + 0.12 * atr and prev.close <= high and b.close > b.open:
            found.append(
                (
                    "SOS",
                    "bullish",
                    65,
                    ["Đóng cửa vượt kháng cự", "Biên tăng vượt khoảng đệm ATR"],
                )
            )
        if b.close < low - 0.12 * atr and prev.close >= low and b.close < b.open:
            found.append(
                (
                    "SOW",
                    "bearish",
                    65,
                    ["Đóng cửa xuyên hỗ trợ", "Biên giảm vượt khoảng đệm ATR"],
                )
            )
        if rvol is not None and rvol >= 1.8 and b.high - b.low >= atr * 1.3:
            if trend < -0.8 and close_position >= 0.55:
                found.append(
                    (
                        "SC",
                        "bullish",
                        66,
                        [
                            "Khối lượng cao và biên giá mở rộng sau nhịp giảm",
                            "Giá đóng rời đáy nến",
                        ],
                    )
                )
            if trend > 0.8 and close_position <= 0.45:
                found.append(
                    (
                        "BC",
                        "bearish",
                        66,
                        [
                            "Khối lượng cao và biên giá mở rộng sau nhịp tăng",
                            "Giá đóng rời đỉnh nến",
                        ],
                    )
                )
        for origin, kind, direction in [
            ("Spring", "Test", "bullish"),
            ("SOS", "LPS", "bullish"),
            ("UTAD", "Test", "bearish"),
            ("UT", "Test", "bearish"),
            ("SOW", "LPSY", "bearish"),
            ("SC", "AR", "bullish"),
            ("BC", "AR", "bearish"),
        ]:
            prior = recent.get(origin)
            if not prior or not 2 <= i - prior[0] <= 18:
                continue
            e = prior[1]
            if origin not in ("SC", "BC"):
                interval = bars[prior[0] + 1 : i + 1]
                broken = (
                    any(x.low < e["extreme"] for x in interval)
                    if direction == "bullish"
                    else any(x.high > e["extreme"] for x in interval)
                )
                if broken:
                    continue
            level = (
                e["range_low"]
                if direction == "bullish" and origin != "SOS" or origin == "SOW"
                else e["range_high"]
            )
            if origin in ("SC", "BC"):
                match = (
                    b.close > e["price"] + atr
                    if direction == "bullish"
                    else b.close < e["price"] - atr
                )
            elif direction == "bullish":
                match = (
                    abs(b.low - level) <= 0.5 * atr
                    and b.close > level
                    and b.close > b.open
                    and b.low > e["extreme"]
                )
            else:
                match = (
                    abs(b.high - level) <= 0.5 * atr
                    and b.close < level
                    and b.close < b.open
                    and b.high < e["extreme"]
                )
            if match and (kind, e["id"]) not in linked_events:
                found.append(
                    (
                        kind,
                        direction,
                        76,
                        [
                            f"Kiểm tra lại cấu trúc sau {origin}",
                            "Giữ được mức vô hiệu của sự kiện trước",
                            f"parent:{e['id']}",
                        ],
                    )
                )
        emitted = set()
        for kind, direction, score, evidence in found:
            # One deterministic parent per event kind/direction/bar. Origin loop
            # order gives UTAD priority over UT when both would describe a Test.
            if (kind, direction) in emitted:
                continue
            emitted.add((kind, direction))
            parent = next((x[7:] for x in evidence if x.startswith("parent:")), None)
            evidence = [x for x in evidence if not x.startswith("parent:")]
            structure_score = min(score, 95)
            volume_confirmed = False
            if rvol is not None:
                evidence.append(f"RVOL {rvol:.2f}x so với trung vị 20 nến")
                if (kind in ("Test", "LPS", "LPSY") and rvol < 0.9) or (
                    kind in ("SOS", "SOW") and rvol > 1.2
                ):
                    score += 8
                    volume_confirmed = True
                    evidence.append("Volume xác nhận theo quy tắc setup")
            else:
                score -= 10
                evidence.append("Thiếu volume phù hợp: chỉ xác nhận cấu trúc giá")
            if kind in ("Spring", "UT", "UTAD"):
                evidence.append("Cần theo dõi Test; giả thuyết có thể thất bại")
            e = {
                "id": f"{source}:{symbol}:{timeframe}:{kind}:{direction}:{b.time}",
                "kind": kind,
                "direction": direction,
                "time": b.time,
                "confirmed_at": b.time + seconds,
                "price": b.low if direction == "bullish" else b.high,
                "extreme": b.low if direction == "bullish" else b.high,
                "range_low": low,
                "range_high": high,
                "score": min(score, 95),
                "structure_score": structure_score,
                "volume_available": rvol is not None,
                "volume_confirmed": volume_confirmed,
                "evidence": evidence,
                "parent_id": parent,
                "version": VERSION,
            }
            events.append(e)
            if parent is not None:
                linked_events.add((kind, parent))
            recent[kind] = (i, e)
            if include_legacy_plans and kind in ("Spring", "UT", "UTAD", "Test", "SOS", "SOW", "LPS", "LPSY"):
                bullish = direction == "bullish"
                entry = b.close
                stop = (
                    min(b.low, low) - atr * 0.2
                    if bullish
                    else max(b.high, high) + atr * 0.2
                )
                risk = abs(entry - stop)
                target1 = high if bullish else low
                rr = (target1 - entry) / risk if bullish else (entry - target1) / risk
                # Do not extend targets through a known barrier just to manufacture R:R.
                if kind in ("SOS", "SOW", "LPS", "LPSY") and (
                    target1 <= entry if bullish else target1 >= entry
                ):
                    target1 = entry + (1 if bullish else -1) * risk * 2
                    rr = 2
                sign = 1 if bullish else -1
                distance1 = abs(target1 - entry)
                distance2 = max(distance1 * 1.25, risk * 2.5)
                distance3 = max(distance1 * 1.6, risk * 3.5, distance2 + risk * 0.5)
                targets = [target1, entry + sign * distance2, entry + sign * distance3]
                eligible = (rr >= POLICY.entry_min_rr and risk <= atr * POLICY.entry_max_risk_atr
                            and score >= POLICY.entry_min_score)
                plans.append(
                    {
                        "id": f"plan:{e['id']}",
                        "event_id": e["id"],
                        "symbol": symbol,
                        "source": source,
                        "timeframe": timeframe,
                        "setup": kind,
                        "direction": "BUY" if bullish else "SHORT",
                        "entry": entry,
                        "entry_low": entry - atr * 0.12,
                        "entry_high": entry + atr * 0.12,
                        "stop": stop,
                        "targets": targets,
                        "rr": round(rr, 2),
                        "score": e["score"],
                        "time": b.time,
                        "confirmed_at": b.time + seconds,
                        "expires_at": b.time + seconds * (POLICY.entry_expiry_intervals + 1),
                        "eligible": eligible,
                        "status": "confirmed" if eligible else "watching",
                        "reason": "Đủ điều kiện cấu trúc và R:R ≥ 1.5"
                        if eligible
                        else "Chờ: R:R, điểm số hoặc khoảng SL chưa đạt",
                        "evidence": evidence,
                        "version": VERSION,
                    }
                )
    # Lifecycle is derived from subsequent reference prices, never from an execution account.
    from app.analysis.backtest import simulate_plan, SIMULATOR_VERSION
    from app.analysis.exits import build_exit_signals

    for p in plans:
        if not p["eligible"]:
            continue
        p["exit_policy"] = "structure-v1.1"
        p["exit_signals"] = build_exit_signals(p, events, seconds)
        outcome = simulate_plan(p, bars, fee_bps=0, slippage_bps=0)
        p["status"] = {
            "unfilled": "expired"
            if bars and bars[-1].time >= p["expires_at"]
            else "confirmed",
            "open": "tracking",
            "tp": "target_hit",
            "sl": "invalidated",
            "cancelled": "cancelled",
            "ambiguous": "ambiguous",
            "ambiguous_entry": "ambiguous_entry",
            "structure_exit": "structure_exit",
        }[outcome["outcome"]]
        p["reference_outcome"] = outcome
    last_events = events[-8:]
    bull = sum(e["score"] for e in last_events if e["direction"] == "bullish")
    bear = sum(e["score"] for e in last_events if e["direction"] == "bearish")
    bias = (
        "bullish"
        if bull > bear * 1.2
        else "bearish"
        if bear > bull * 1.2
        else "neutral"
    )
    phase = "Chưa rõ cấu trúc"
    if last_events:
        latest = last_events[-1]["kind"]
        phase = {
            "Spring": "Giả thuyết pha C · tích lũy",
            "UTAD": "Giả thuyết pha C · phân phối",
            "UT": "Kiểm tra cung · phân phối",
            "SOS": "Giả thuyết pha D · sức mạnh",
            "LPS": "Giả thuyết pha D · tích lũy",
            "SOW": "Giả thuyết pha D · suy yếu",
            "LPSY": "Giả thuyết pha D · phân phối",
            "SC": "Giả thuyết pha A · dừng giảm",
            "BC": "Giả thuyết pha A · dừng tăng",
            "AR": "Giả thuyết pha A/B · tạo range",
            "Test": "Kiểm tra lại cung / cầu",
        }.get(latest, phase)
    from app.analysis.smc_forecast import build_smc_forecasts

    return {
        "version": VERSION,
        "execution_model": SIMULATOR_VERSION,
        "events": events if full_history else events[-120:],
        "plans": plans if full_history else plans[-80:],
        "forecasts": build_smc_forecasts(bars, symbol, timeframe) if not full_history else [],
        "ranges": ranges[-8:],
        "swings": swings[-80:],
        "summary": {
            "bias": bias,
            "phase": phase,
            "volume_available": volume_available,
            "atr": last_atr,
            "closed_bars": len(bars),
            "score": min(95, round(abs(bull - bear) / max(1, bull + bear) * 100)),
            "alternative": "Mất hỗ trợ sẽ phủ nhận kịch bản tăng"
            if bias == "bullish"
            else "Vượt kháng cự sẽ phủ nhận kịch bản giảm"
            if bias == "bearish"
            else "Chờ phá range và retest xác nhận",
        },
    }
