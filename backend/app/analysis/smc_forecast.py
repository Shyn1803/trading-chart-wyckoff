"""Dự phóng kịch bản giá đa điều kiện (Mô hình Kênh/Trendline + SMC S/D-FVG-OTE + EMA21 + Cụm nến + D1 + S/R).

Tách hoàn toàn độc lập khỏi các bộ quy tắc vào lệnh hiện có (gold-breakout),
chỉ dùng tiền sử nến đã đóng (causal) để vẽ lớp dự báo trực quan trên biểu đồ.
Ưu tiên đồng thuận xu hướng D1 + EMA 21, chỉ dựng vùng vào sát giá (<= 1,1 ATR)
với sàn SL chống quét râu nhiễu và TP1/TP2 khả thi theo kiểm chứng walk-forward.
"""

from __future__ import annotations

from app.analysis import candle_patterns, trendlines, zones
from app.analysis.gold_breakout import atr_series, daily_rows
from app.models import Candle, INTERVALS, SYMBOL_META, is_crypto, spread_for


def _format_zone_span(low: float, high: float, dec: int) -> str:
    if dec <= 1 or low >= 500:
        lo_i = round(low)
        hi_i = round(high)
        if lo_i // 100 == hi_i // 100 and hi_i != lo_i:
            return f"{lo_i}/{hi_i % 100:02d}"
        return f"{lo_i}/{hi_i}"
    return f"{low:.{dec}f}/{high:.{dec}f}"


def _ema_series(bars: list[Candle], period: int = 21) -> list[float]:
    if not bars:
        return []
    k = 2.0 / (period + 1)
    val = bars[0].close
    out = [val]
    for b in bars[1:]:
        val = b.close * k + val * (1.0 - k)
        out.append(val)
    return out


def _causal_swings(bars: list[Candle], k: int = 2) -> tuple[list[int], list[int]]:
    highs: list[int] = []
    lows: list[int] = []
    for j in range(k, len(bars) - k):
        win = bars[j - k : j + k + 1]
        if bars[j].high >= max(b.high for b in win):
            highs.append(j)
        if bars[j].low <= min(b.low for b in win):
            lows.append(j)
    return highs, lows


def _daily_bias(bars: list[Candle], symbol: str, daily: list[Candle] | None) -> tuple[int, bool]:
    """Trả về (xu hướng D1 ∈ {-1, 0, +1}, có đủ lịch sử ngày >= 5 hay không)."""
    rows = daily_rows(daily or bars, include_weekends=is_crypto(symbol))
    if not rows or not bars:
        return 0, False
    cur_day = bars[-1].time // 86400
    past = [r for r in rows if r[0] < cur_day]
    if len(past) < 5:
        return 0, False
    closes = [r[1] for r in past[-20:]]
    ema5 = sum(closes[-5:]) / 5
    ema10 = sum(closes[-10:]) / min(10, len(closes))
    if closes[-1] > ema5 and ema5 >= ema10 and closes[-1] > closes[-2]:
        return 1, True
    if closes[-1] < ema5 and ema5 <= ema10 and closes[-1] < closes[-2]:
        return -1, True
    return 0, True


def _trend_aligned(
    direction: str,
    live_price: float,
    emas: list[float],
    d1_bias: int,
    has_d1: bool,
    atr: float,
) -> bool:
    """Khi có đủ lịch sử ngày: bắt buộc đồng thuận cả D1 (EMA5/10) và EMA 21 khung đang xem."""
    if not has_d1:
        return True
    sign = 1 if direction == "BUY" else -1
    if d1_bias != sign:
        return False
    ema_now = emas[-1]
    ema_prev = emas[max(0, len(emas) - 4)]
    return (live_price - ema_now) * sign >= -0.25 * atr and (ema_now - ema_prev) * sign > 0


def _recent_candle_signals(bars: list[Candle], atrs: list[float], direction: str) -> tuple[int, list[str]]:
    sign = 1 if direction == "BUY" else -1
    n = len(bars)
    start = max(2, n - 6)
    with_cnt = 0
    against_cnt = 0
    names: list[str] = []
    for j in range(start, n):
        atr = max(atrs[j], bars[j].close * 1e-5)
        u = candle_patterns.match(bars, j, sign, atr)
        d = candle_patterns.match(bars, j, -sign, atr)
        if u:
            with_cnt += 1
            for code in u:
                pair = candle_patterns.NAMES.get(code)
                vn = (pair[0][0] if sign == 1 else pair[1][0]) if pair else code
                if vn not in names:
                    names.append(vn)
        if d:
            against_cnt += 1
    return with_cnt - against_cnt, names[:2]


def _find_fvg(
    bars: list[Candle],
    start_idx: int,
    end_idx: int,
    direction: str,
) -> list[dict]:
    """Mọi FVG chưa bị lấp hoàn toàn trong cửa sổ [start_idx .. end_idx]."""
    lo_scan = max(1, start_idx)
    hi_scan = min(len(bars) - 2, end_idx)
    out: list[dict] = []
    for j in range(lo_scan, hi_scan + 1):
        prev_b, next_b = bars[j - 1], bars[j + 1]
        after = bars[j + 2 :]
        if direction == "SHORT":
            if prev_b.low <= next_b.high:
                continue
            f_low, f_high = next_b.high, prev_b.low
            if max((b.high for b in after), default=f_low) >= f_high:
                continue
        else:
            if prev_b.high >= next_b.low:
                continue
            f_low, f_high = prev_b.high, next_b.low
            if min((b.low for b in after), default=f_high) <= f_low:
                continue
        out.append({"low": f_low, "high": f_high, "start": bars[j - 1].time, "idx": j})
    return out


def _clamp_targets(
    direction: str,
    entry: float,
    risk: float,
    struct_tp1: float,
    struct_tp2: float,
    dec: int,
    *,
    has_d1: bool,
) -> tuple[float, float, float, float]:
    """Giữ TP1/TP2 thực tế (1.6R–1.95R và 2.6R–3.1R) khi chạy live đủ lịch sử ngày."""
    sign = 1 if direction == "BUY" else -1
    if has_d1:
        lo_tp1 = entry + sign * 1.60 * risk
        hi_tp1 = entry + sign * 1.95 * risk
        lo_tp2 = entry + sign * 2.60 * risk
        hi_tp2 = entry + sign * 3.15 * risk
        if sign == 1:
            tp1 = round(min(max(struct_tp1, lo_tp1), hi_tp1), dec)
            tp2 = round(min(max(struct_tp2, tp1 + 0.85 * risk, lo_tp2), hi_tp2), dec)
        else:
            tp1 = round(max(min(struct_tp1, lo_tp1), hi_tp1), dec)
            tp2 = round(max(min(struct_tp2, tp1 - 0.85 * risk, lo_tp2), hi_tp2), dec)
    else:
        tp1 = round(struct_tp1, dec)
        tp2 = round(struct_tp2, dec)
    rr1 = round(((tp1 - entry) * sign) / risk, 2)
    rr2 = round(((tp2 - entry) * sign) / risk, 2)
    return tp1, tp2, rr1, rr2


def _channel_forecast(
    bars: list[Candle],
    atrs: list[float],
    emas: list[float],
    shape: dict | None,
    active_lines: list[dict],
    sr_zones: list[dict],
    d1_bias: int,
    has_d1: bool,
    symbol: str,
    timeframe: str,
    dec: int,
    spread: float,
    live_price: float,
) -> dict | None:
    """Kịch bản thuận mô hình Kênh tăng/giảm hoặc Trendline đang đỡ/ép giá."""
    if not shape:
        return None
    name = shape.get("name", "")
    if name not in ("Kênh tăng", "Kênh giảm", "Tam giác tăng", "Tam giác giảm", "Nêm tăng", "Nêm giảm", "Hộp đi ngang"):
        return None

    if name in ("Kênh tăng", "Tam giác tăng", "Nêm giảm"):
        direction = "BUY"
    elif name in ("Kênh giảm", "Tam giác giảm", "Nêm tăng"):
        direction = "SHORT"
    else:
        direction = "BUY" if live_price >= emas[-1] else "SHORT"

    n = len(bars)
    last_time = bars[-1].time
    step = INTERVALS[timeframe]
    last_atr = max(atrs[-1], live_price * 1e-5)
    min_risk = max((1.30 if timeframe == "1m" else 1.15) * last_atr, spread * 3.0) if has_d1 else 0.0
    max_dist = 1.10 * last_atr if has_d1 else 4.0 * last_atr

    if not _trend_aligned(direction, live_price, emas, d1_bias, has_d1, last_atr):
        return None

    ema_now = emas[-1]
    ema_rising = len(emas) >= 4 and emas[-1] > emas[-4]
    ema_falling = len(emas) >= 4 and emas[-1] < emas[-4]

    up = shape["upper"]
    lo = shape["lower"]
    up_bars = max(1.0, (up["end"] - up["start"]) / step)
    lo_bars = max(1.0, (lo["end"] - lo["start"]) / step)
    up_slope = (up["end_price"] - up["start_price"]) / up_bars
    lo_slope = (lo["end_price"] - lo["start_price"]) / lo_bars
    up_now = up["end_price"]
    lo_now = lo["end_price"]
    width = up_now - lo_now
    if width < 0.8 * last_atr:
        return None

    net_pat, pat_names = _recent_candle_signals(bars, atrs, direction)
    confluence: list[str] = [name]
    score = 45

    if direction == "BUY":
        if live_price < lo_now - 0.35 * last_atr:
            return None
        pos = (live_price - lo_now) / width
        if pos > 0.86:
            return None

        has_support_tl = any(tl["side"] == "support" and tl["active"] for tl in active_lines)
        if has_support_tl:
            confluence.append("Trendline hỗ trợ")
            score += 12
        if live_price >= ema_now - 0.3 * last_atr and ema_rising:
            confluence.append("EMA 21 hướng lên")
            score += 14
        if d1_bias == 1:
            confluence.append("D1 Tăng")
            score += 12
        elif d1_bias == -1:
            score -= 8
        if net_pat > 0 or bars[-1].close > bars[-1].open:
            confluence.append(f"Nến: {pat_names[0]}" if pat_names else "Cụm nến tăng")
            score += 12

        fvgs = _find_fvg(bars, max(1, n - 25), n - 2, "BUY")
        valid_fvgs = [f for f in fvgs if f["high"] >= lo_now - 0.1 * last_atr and f["low"] <= live_price]
        best_fvg = max(valid_fvgs, key=lambda f: f["idx"]) if valid_fvgs else None
        if best_fvg:
            confluence.append("FVG hợp lưu")
            score += 14

        has_sr_support = any(z["kind"] == "support" and abs(z["high"] - lo_now) <= 1.2 * last_atr for z in sr_zones)
        if has_sr_support:
            confluence.append("Vùng S/R đỡ")
            score += 8

        if len(confluence) < 3 or score < 70:
            return None

        future_lo = lo_now + max(0.0, lo_slope) * 4
        if best_fvg:
            z_low = min(lo_now, best_fvg["low"])
            z_high = max(future_lo, best_fvg["high"])
        else:
            z_low = lo_now - 0.15 * last_atr
            z_high = max(future_lo + 0.25 * last_atr, min(live_price - 0.1 * last_atr, ema_now + 0.15 * last_atr))
        if z_high - z_low < 0.25 * last_atr:
            z_low = z_high - 0.4 * last_atr
        if z_high - z_low > 1.35 * last_atr:
            z_low = z_high - 1.0 * last_atr

        in_zone = live_price <= z_high
        entry = round(min(live_price - 0.08 * last_atr, z_high) if not in_zone else live_price, dec)
        if abs(entry - live_price) > max_dist:
            return None
        raw_stop = min(lo_now, z_low) - max(0.35 * last_atr, spread * 2)
        stop = round(min(raw_stop, entry - min_risk) if has_d1 else raw_stop, dec)
        risk = entry - stop
        if risk <= 0:
            return None

        upper_target = up_now + max(0.0, up_slope) * 13
        struct_tp1 = max(live_price + max(0.4 * risk, 0.35 * last_atr), entry + 1.2 * risk, upper_target)
        struct_tp2 = max(struct_tp1 + max(1.1 * risk, 0.35 * width), entry + 2.4 * risk)
        tp1, tp2, rr1, rr2 = _clamp_targets(direction, entry, risk, struct_tp1, struct_tp2, dec, has_d1=has_d1)

        if in_zone:
            touch = round(max(z_low + 0.15 * (z_high - z_low), live_price - 0.15 * last_atr), dec)
            path = [
                {"bar_offset": 0, "price": round(live_price, dec)},
                {"bar_offset": 3, "price": touch},
                {"bar_offset": 11, "price": tp1},
                {"bar_offset": 18, "price": round(tp2 + 0.2 * risk, dec)},
            ]
        else:
            path = [
                {"bar_offset": 0, "price": round(live_price, dec)},
                {"bar_offset": 5, "price": entry},
                {"bar_offset": 13, "price": tp1},
                {"bar_offset": 20, "price": round(tp2 + 0.2 * risk, dec)},
            ]

        zone_low_r, zone_high_r = round(z_low, dec), round(z_high, dec)
        prefix = f"{name.upper()} {symbol[:3]}" if symbol in ("XAUUSD", "XAGUSD") else name.upper()
        zone_label = f"{prefix} {_format_zone_span(zone_low_r, zone_high_r, dec)}"
        z_start = best_fvg["start"] if best_fvg else bars[max(0, n - 12)].time
        ote_lo = round(entry - 0.15 * last_atr, dec)
        ote_hi = round(z_high, dec)
        imp_start = lo["start"]
        imp_end = last_time
    else:
        if live_price > up_now + 0.35 * last_atr:
            return None
        pos = (up_now - live_price) / width
        if pos > 0.86:
            return None

        has_res_tl = any(tl["side"] == "resistance" and tl["active"] for tl in active_lines)
        if has_res_tl:
            confluence.append("Trendline kháng cự")
            score += 12
        if live_price <= ema_now + 0.3 * last_atr and ema_falling:
            confluence.append("EMA 21 hướng xuống")
            score += 14
        if d1_bias == -1:
            confluence.append("D1 Giảm")
            score += 12
        elif d1_bias == 1:
            score -= 8
        if net_pat > 0 or bars[-1].close < bars[-1].open:
            confluence.append(f"Nến: {pat_names[0]}" if pat_names else "Cụm nến giảm")
            score += 12

        fvgs = _find_fvg(bars, max(1, n - 25), n - 2, "SHORT")
        valid_fvgs = [f for f in fvgs if f["low"] <= up_now + 0.1 * last_atr and f["high"] >= live_price]
        best_fvg = max(valid_fvgs, key=lambda f: f["idx"]) if valid_fvgs else None
        if best_fvg:
            confluence.append("FVG hợp lưu")
            score += 14

        has_sr_res = any(z["kind"] == "resistance" and abs(z["low"] - up_now) <= 1.2 * last_atr for z in sr_zones)
        if has_sr_res:
            confluence.append("Vùng S/R cản")
            score += 8

        if len(confluence) < 3 or score < 70:
            return None

        future_up = up_now + min(0.0, up_slope) * 4
        if best_fvg:
            z_high = max(up_now, best_fvg["high"])
            z_low = min(future_up, best_fvg["low"])
        else:
            z_high = up_now + 0.15 * last_atr
            z_low = min(future_up - 0.25 * last_atr, max(live_price + 0.1 * last_atr, ema_now - 0.15 * last_atr))
        if z_high - z_low < 0.25 * last_atr:
            z_high = z_low + 0.4 * last_atr
        if z_high - z_low > 1.35 * last_atr:
            z_high = z_low + 1.0 * last_atr

        in_zone = live_price >= z_low
        entry = round(max(live_price + 0.08 * last_atr, z_low) if not in_zone else live_price, dec)
        if abs(entry - live_price) > max_dist:
            return None
        raw_stop = max(up_now, z_high) + max(0.35 * last_atr, spread * 2)
        stop = round(max(raw_stop, entry + min_risk) if has_d1 else raw_stop, dec)
        risk = stop - entry
        if risk <= 0:
            return None

        lower_target = lo_now + min(0.0, lo_slope) * 13
        struct_tp1 = min(live_price - max(0.4 * risk, 0.35 * last_atr), entry - 1.2 * risk, lower_target)
        struct_tp2 = min(struct_tp1 - max(1.1 * risk, 0.35 * width), entry - 2.4 * risk)
        tp1, tp2, rr1, rr2 = _clamp_targets(direction, entry, risk, struct_tp1, struct_tp2, dec, has_d1=has_d1)

        if in_zone:
            touch = round(min(z_high - 0.15 * (z_high - z_low), live_price + 0.15 * last_atr), dec)
            path = [
                {"bar_offset": 0, "price": round(live_price, dec)},
                {"bar_offset": 3, "price": touch},
                {"bar_offset": 11, "price": tp1},
                {"bar_offset": 18, "price": round(tp2 - 0.2 * risk, dec)},
            ]
        else:
            path = [
                {"bar_offset": 0, "price": round(live_price, dec)},
                {"bar_offset": 5, "price": entry},
                {"bar_offset": 13, "price": tp1},
                {"bar_offset": 20, "price": round(tp2 - 0.2 * risk, dec)},
            ]

        zone_low_r, zone_high_r = round(z_low, dec), round(z_high, dec)
        prefix = f"{name.upper()} {symbol[:3]}" if symbol in ("XAUUSD", "XAGUSD") else name.upper()
        zone_label = f"{prefix} {_format_zone_span(zone_low_r, zone_high_r, dec)}"
        z_start = best_fvg["start"] if best_fvg else bars[max(0, n - 12)].time
        ote_lo = round(z_low, dec)
        ote_hi = round(entry + 0.15 * last_atr, dec)
        imp_start = up["start"]
        imp_end = last_time

    return {
        "id": f"smc:{symbol}:{timeframe}:channel:{direction}:{last_time}",
        "symbol": symbol,
        "timeframe": timeframe,
        "direction": direction,
        "zone_label": zone_label,
        "zone_low": zone_low_r,
        "zone_high": zone_high_r,
        "zone_start": z_start,
        "impulse_start": imp_start,
        "impulse_end": imp_end,
        "fvg": (
            {
                "low": round(best_fvg["low"], dec),
                "high": round(best_fvg["high"], dec),
                "start": best_fvg["start"],
            }
            if best_fvg
            else None
        ),
        "ote": {"low": min(ote_lo, ote_hi), "high": max(ote_lo, ote_hi)},
        "entry": entry,
        "stop": stop,
        "tp1": tp1,
        "tp2": tp2,
        "rr_tp1": rr1,
        "rr_tp2": rr2,
        "score": min(100, score),
        "confluence": confluence,
        "status": "in_zone" if in_zone else "pending",
        "path": path,
        "_priority": 100 + score,
    }


def _smc_bos_candidate(
    bars: list[Candle],
    atrs: list[float],
    emas: list[float],
    highs: list[int],
    lows: list[int],
    sr_zones: list[dict],
    d1_bias: int,
    has_d1: bool,
    direction: str,
    symbol: str,
    timeframe: str,
    dec: int,
    spread: float,
    live_price: float,
) -> dict | None:
    """Kịch bản cấu trúc BOS + Supply/Demand nguyên vẹn + FVG/OTE + hội tụ tín hiệu."""
    n = len(bars)
    p0 = live_price
    last_atr = max(atrs[-1], p0 * 1e-5)
    min_risk = max((1.30 if timeframe == "1m" else 1.15) * last_atr, spread * 3.0) if has_d1 else 0.0
    max_dist = 1.10 * last_atr if has_d1 else 4.0 * last_atr
    max_age = 38 if has_d1 else 65

    if not _trend_aligned(direction, p0, emas, d1_bias, has_d1, last_atr):
        return None

    ema_now = emas[-1]
    net_pat, pat_names = _recent_candle_signals(bars, atrs, direction)

    pivots = highs if direction == "SHORT" else lows
    for idx in reversed(pivots):
        if idx < 4 or n - idx < 4 or n - idx > max_age:
            continue
        atr = max(atrs[idx], last_atr, p0 * 1e-5)
        if direction == "SHORT":
            origin_price = bars[idx].high
            post = bars[idx + 1 :]
            extreme_rel = min(range(len(post)), key=lambda k: post[k].low)
            extreme_idx = idx + 1 + extreme_rel
            extreme_price = bars[extreme_idx].low
            rng = origin_price - extreme_price
            if rng < 1.5 * atr:
                continue

            prior_lows = [bars[j].low for j in lows if idx - 40 <= j < idx]
            if not prior_lows:
                continue
            broken_low = min(prior_lows)
            if not any(bars[j].close < broken_low - 0.08 * atr for j in range(idx + 1, extreme_idx + 1)):
                continue

            win_start = max(0, idx - 2)
            win_end = min(extreme_idx - 1, idx + 1)
            bulls = [j for j in range(win_start, win_end + 1) if bars[j].close > bars[j].open]
            ob_idx = bulls[-1] if bulls else idx
            ob = bars[ob_idx]
            z_high = max(origin_price, ob.high)
            z_low = min(ob.open, ob.close)
            if z_high - z_low < 0.25 * atr:
                z_low = z_high - 0.45 * atr
            elif z_high - z_low > 1.25 * atr:
                z_low = z_high - 0.85 * atr

            after_zone = bars[max(idx + 2, ob_idx + 2) :]
            if any(b.close > z_high + 0.15 * atr or b.high > z_high + 0.5 * atr for b in after_zone):
                continue
            prior_retests = bars[extreme_idx + 1 : n - 1] if extreme_idx + 1 < n - 1 else []
            if any(b.high >= z_low for b in prior_retests):
                continue
            if p0 > z_high or abs(z_low - p0) > max_dist:
                continue
            in_zone = p0 >= z_low

            fvgs = _find_fvg(bars, min(idx, ob_idx), extreme_idx, "SHORT")
            near_fvgs = [f for f in fvgs if max(0.0, z_low - f["high"], f["low"] - z_high) <= 0.75 * atr]
            fvg = min(near_fvgs, key=lambda c: abs((c["low"] + c["high"]) / 2 - (z_low + z_high) / 2)) if near_fvgs else None

            ote_low = extreme_price + 0.618 * rng
            ote_high = extreme_price + 0.786 * rng
            ote_overlap = max(z_low, ote_low) <= min(z_high, ote_high) + 0.2 * atr
            if not (fvg or ote_overlap):
                continue

            entry_raw = min(z_low, fvg["low"]) if (fvg and fvg["low"] >= z_low - 0.35 * atr) else z_low
            entry = round(entry_raw if not in_zone else min(z_high - 0.15 * atr, max(z_low, p0)), dec)
            if abs(entry - p0) > max_dist:
                continue
            raw_stop = z_high + max(0.25 * atr, spread * 2)
            stop = round(max(raw_stop, entry + min_risk) if has_d1 else raw_stop, dec)
            risk = stop - entry
            if risk <= 0:
                continue

            struct_tp1 = min(p0 - max(0.35 * risk, 0.25 * atr), entry - 1.1 * risk)
            struct_tp2 = min(extreme_price - 0.35 * rng, struct_tp1 - 1.1 * risk, entry - 2.4 * risk)
            tp1, tp2, rr1, rr2 = _clamp_targets(direction, entry, risk, struct_tp1, struct_tp2, dec, has_d1=has_d1)

            if in_zone:
                touch = round(min(z_high - 0.1 * (z_high - z_low), max(entry, p0 + 0.2 * (z_high - p0))), dec)
                path = [
                    {"bar_offset": 0, "price": round(p0, dec)},
                    {"bar_offset": 3, "price": touch},
                    {"bar_offset": 10, "price": tp1},
                    {"bar_offset": 17, "price": round(tp2 - 0.2 * risk, dec)},
                ]
            else:
                path = [
                    {"bar_offset": 0, "price": round(p0, dec)},
                    {"bar_offset": 6, "price": entry},
                    {"bar_offset": 13, "price": tp1},
                    {"bar_offset": 20, "price": round(tp2 - 0.2 * risk, dec)},
                ]
            prefix = f"S ZONE {symbol[:3]}" if symbol in ("XAUUSD", "XAGUSD") else "S ZONE"
        else:
            origin_price = bars[idx].low
            post = bars[idx + 1 :]
            extreme_rel = max(range(len(post)), key=lambda k: post[k].high)
            extreme_idx = idx + 1 + extreme_rel
            extreme_price = bars[extreme_idx].high
            rng = extreme_price - origin_price
            if rng < 1.5 * atr:
                continue

            prior_highs = [bars[j].high for j in highs if idx - 40 <= j < idx]
            if not prior_highs:
                continue
            broken_high = max(prior_highs)
            if not any(bars[j].close > broken_high + 0.08 * atr for j in range(idx + 1, extreme_idx + 1)):
                continue

            win_start = max(0, idx - 2)
            win_end = min(extreme_idx - 1, idx + 1)
            bears = [j for j in range(win_start, win_end + 1) if bars[j].close < bars[j].open]
            ob_idx = bears[-1] if bears else idx
            ob = bars[ob_idx]
            z_low = min(origin_price, ob.low)
            z_high = max(ob.open, ob.close)
            if z_high - z_low < 0.25 * atr:
                z_high = z_low + 0.45 * atr
            elif z_high - z_low > 1.25 * atr:
                z_high = z_low + 0.85 * atr

            after_zone = bars[max(idx + 2, ob_idx + 2) :]
            if any(b.close < z_low - 0.15 * atr or b.low < z_low - 0.5 * atr for b in after_zone):
                continue
            prior_retests = bars[extreme_idx + 1 : n - 1] if extreme_idx + 1 < n - 1 else []
            if any(b.low <= z_high for b in prior_retests):
                continue
            if p0 < z_low or abs(p0 - z_high) > max_dist:
                continue
            in_zone = p0 <= z_high

            fvgs = _find_fvg(bars, min(idx, ob_idx), extreme_idx, "BUY")
            near_fvgs = [f for f in fvgs if max(0.0, z_low - f["high"], f["low"] - z_high) <= 0.75 * atr]
            fvg = min(near_fvgs, key=lambda c: abs((c["low"] + c["high"]) / 2 - (z_low + z_high) / 2)) if near_fvgs else None

            ote_high = extreme_price - 0.618 * rng
            ote_low = extreme_price - 0.786 * rng
            ote_overlap = max(z_low, ote_low) <= min(z_high, ote_high) + 0.2 * atr
            if not (fvg or ote_overlap):
                continue

            entry_raw = max(z_high, fvg["high"]) if (fvg and fvg["high"] <= z_high + 0.35 * atr) else z_high
            entry = round(entry_raw if not in_zone else max(z_low + 0.15 * atr, min(z_high, p0)), dec)
            if abs(entry - p0) > max_dist:
                continue
            raw_stop = z_low - max(0.25 * atr, spread * 2)
            stop = round(min(raw_stop, entry - min_risk) if has_d1 else raw_stop, dec)
            risk = entry - stop
            if risk <= 0:
                continue

            struct_tp1 = max(p0 + max(0.35 * risk, 0.25 * atr), entry + 1.1 * risk, extreme_price)
            struct_tp2 = max(extreme_price + 0.35 * rng, struct_tp1 + 1.1 * risk, entry + 2.4 * risk)
            tp1, tp2, rr1, rr2 = _clamp_targets(direction, entry, risk, struct_tp1, struct_tp2, dec, has_d1=has_d1)

            if in_zone:
                touch = round(max(z_low + 0.1 * (z_high - z_low), min(entry, p0 - 0.2 * (p0 - z_low))), dec)
                path = [
                    {"bar_offset": 0, "price": round(p0, dec)},
                    {"bar_offset": 3, "price": touch},
                    {"bar_offset": 10, "price": tp1},
                    {"bar_offset": 17, "price": round(tp2 + 0.2 * risk, dec)},
                ]
            else:
                path = [
                    {"bar_offset": 0, "price": round(p0, dec)},
                    {"bar_offset": 6, "price": entry},
                    {"bar_offset": 13, "price": tp1},
                    {"bar_offset": 20, "price": round(tp2 + 0.2 * risk, dec)},
                ]
            prefix = f"D ZONE {symbol[:3]}" if symbol in ("XAUUSD", "XAGUSD") else "D ZONE"

        confluence: list[str] = ["BOS"]
        score = 45
        if fvg:
            confluence.append("FVG hợp lưu")
            score += 20
        if ote_overlap:
            confluence.append("OTE 0.618–0.786")
            score += 12
        if (direction == "BUY" and entry >= ema_now - 0.8 * atr and d1_bias >= 0) or (
            direction == "SHORT" and entry <= ema_now + 0.8 * atr and d1_bias <= 0
        ):
            if d1_bias != 0:
                confluence.append("D1 Tăng" if d1_bias == 1 else "D1 Giảm")
                score += 12
        if net_pat > 0:
            confluence.append(f"Nến: {pat_names[0]}" if pat_names else "Cụm nến thuận")
            score += 10
        sr_match = any(
            (z["kind"] == ("support" if direction == "BUY" else "resistance"))
            and max(z["low"], z_low) <= min(z["high"], z_high) + 0.4 * atr
            for z in sr_zones
        )
        if sr_match:
            confluence.append("S/R hội tụ")
            score += 8
        if rng >= 2.0 * atr:
            confluence.append(f"Lực đẩy {rng / atr:.1f} ATR")
            score += 6

        if len(confluence) < 3 or score < 68:
            continue

        zone_low_r = round(z_low, dec)
        zone_high_r = round(z_high, dec)
        zone_label = f"{prefix} {_format_zone_span(zone_low_r, zone_high_r, dec)}"
        return {
            "id": f"smc:{symbol}:{timeframe}:{direction}:{bars[ob_idx].time}",
            "symbol": symbol,
            "timeframe": timeframe,
            "direction": direction,
            "zone_label": zone_label,
            "zone_low": zone_low_r,
            "zone_high": zone_high_r,
            "zone_start": bars[ob_idx].time,
            "impulse_start": bars[idx].time,
            "impulse_end": bars[extreme_idx].time,
            "fvg": (
                {
                    "low": round(fvg["low"], dec),
                    "high": round(fvg["high"], dec),
                    "start": fvg["start"],
                }
                if fvg
                else None
            ),
            "ote": {
                "low": round(min(ote_low, ote_high), dec),
                "high": round(max(ote_low, ote_high), dec),
            },
            "entry": entry,
            "stop": stop,
            "tp1": tp1,
            "tp2": tp2,
            "rr_tp1": rr1,
            "rr_tp2": rr2,
            "score": min(100, score),
            "confluence": confluence,
            "status": "in_zone" if in_zone else "pending",
            "path": path,
            "_priority": idx + score * 0.2,
        }
    return None


def _sr_trendline_forecast(
    bars: list[Candle],
    atrs: list[float],
    emas: list[float],
    active_lines: list[dict],
    sr_zones: list[dict],
    d1_bias: int,
    has_d1: bool,
    symbol: str,
    timeframe: str,
    dec: int,
    spread: float,
    live_price: float,
) -> dict | None:
    """Dự phóng theo Trendline hoạt động + Vùng S/R + EMA21 + Nến khi chưa có Kênh/BOS rõ."""
    n = len(bars)
    if n < 20:
        return None
    last_time = bars[-1].time
    last_atr = max(atrs[-1], live_price * 1e-5)
    min_risk = max((1.30 if timeframe == "1m" else 1.15) * last_atr, spread * 3.0) if has_d1 else 0.0
    max_dist = 1.10 * last_atr if has_d1 else 4.0 * last_atr

    ema_now = emas[-1]
    ema_rising = len(emas) >= 5 and emas[-1] > emas[-5]
    ema_falling = len(emas) >= 5 and emas[-1] < emas[-5]

    sup_tl = [tl for tl in active_lines if tl["side"] == "support" and tl["end_price"] <= live_price + 0.35 * last_atr and live_price - tl["end_price"] <= max_dist]
    res_tl = [tl for tl in active_lines if tl["side"] == "resistance" and tl["end_price"] >= live_price - 0.35 * last_atr and tl["end_price"] - live_price <= max_dist]
    sup_zones = sorted(
        [z for z in sr_zones if z["high"] <= live_price + 0.3 * last_atr and live_price - z["high"] <= max_dist],
        key=lambda z: live_price - z["high"],
    )
    res_zones = sorted(
        [z for z in sr_zones if z["low"] >= live_price - 0.3 * last_atr and z["low"] - live_price <= max_dist],
        key=lambda z: z["low"] - live_price,
    )

    cands: list[dict] = []
    for direction in ("BUY", "SHORT"):
        if not _trend_aligned(direction, live_price, emas, d1_bias, has_d1, last_atr):
            continue
        confluence: list[str] = []
        score = 38
        net_pat, pat_names = _recent_candle_signals(bars, atrs, direction)
        fvgs = _find_fvg(bars, max(1, n - 30), n - 2, direction)

        if direction == "BUY":
            if not (sup_tl or sup_zones):
                continue
            if live_price >= ema_now - 0.3 * last_atr and ema_rising:
                confluence.append("EMA 21 hướng lên")
                score += 14
            elif ema_rising:
                score += 6
            if d1_bias == 1:
                confluence.append("D1 Tăng")
                score += 14
            elif d1_bias == -1:
                score -= 6
            if sup_tl:
                confluence.append("Trendline hỗ trợ")
                score += 14
            if sup_zones:
                confluence.append(f"S/R hỗ trợ ({sup_zones[0]['touches']} chạm)")
                score += 14
            if net_pat > 0 or bars[-1].close > bars[-1].open:
                confluence.append(f"Nến: {pat_names[0]}" if pat_names else "Lực nến tăng")
                score += 10

            min_score = 72 if has_d1 else 55
            if len(confluence) < (3 if has_d1 else 2) or score < min_score:
                continue

            if sup_zones:
                sz = sup_zones[0]
                z_low, z_high = sz["low"], sz["high"]
                z_start = sz["start"]
                tag = "S/R HỖ TRỢ"
            else:
                tl = max(sup_tl, key=lambda t: t["end"])
                z_high = min(live_price, tl["end_price"] + 0.15 * last_atr)
                z_low = z_high - 0.65 * last_atr
                z_start = tl["start"]
                tag = "TL HỖ TRỢ"

            if z_high - z_low < 0.3 * last_atr:
                z_low = z_high - 0.55 * last_atr
            elif z_high - z_low > 1.35 * last_atr:
                z_low = z_high - 1.0 * last_atr

            best_fvg = max(
                (f for f in fvgs if max(0.0, z_low - f["high"], f["low"] - z_high) <= 0.8 * last_atr),
                key=lambda f: f["idx"],
                default=None,
            )
            if best_fvg:
                confluence.append("FVG hợp lưu")
                score += 10

            in_zone = live_price <= z_high
            entry = round(z_high if not in_zone else max(z_low + 0.15 * last_atr, live_price), dec)
            if abs(entry - live_price) > max_dist:
                continue
            raw_stop = min(z_low, entry - 0.6 * last_atr) - max(0.3 * last_atr, spread * 2)
            stop = round(min(raw_stop, entry - min_risk) if has_d1 else raw_stop, dec)
            risk = entry - stop
            if risk <= 0:
                continue

            recent_hi = max(b.high for b in bars[max(0, n - 24) :])
            struct_tp1 = max(live_price + max(0.35 * risk, 0.3 * last_atr), entry + 1.2 * risk, recent_hi)
            struct_tp2 = max(struct_tp1 + 1.15 * risk, entry + 2.4 * risk)
            tp1, tp2, rr1, rr2 = _clamp_targets(direction, entry, risk, struct_tp1, struct_tp2, dec, has_d1=has_d1)
            path = (
                [
                    {"bar_offset": 0, "price": round(live_price, dec)},
                    {"bar_offset": 3, "price": round(max(z_low + 0.15 * (z_high - z_low), live_price - 0.15 * last_atr), dec)},
                    {"bar_offset": 11, "price": tp1},
                    {"bar_offset": 18, "price": round(tp2 + 0.2 * risk, dec)},
                ]
                if in_zone
                else [
                    {"bar_offset": 0, "price": round(live_price, dec)},
                    {"bar_offset": 6, "price": entry},
                    {"bar_offset": 13, "price": tp1},
                    {"bar_offset": 20, "price": round(tp2 + 0.2 * risk, dec)},
                ]
            )
            ote_lo, ote_hi = round(z_low, dec), round(z_high, dec)
        else:
            if not (res_tl or res_zones):
                continue
            if live_price <= ema_now + 0.3 * last_atr and ema_falling:
                confluence.append("EMA 21 hướng xuống")
                score += 14
            elif ema_falling:
                score += 6
            if d1_bias == -1:
                confluence.append("D1 Giảm")
                score += 14
            elif d1_bias == 1:
                score -= 6
            if res_tl:
                confluence.append("Trendline kháng cự")
                score += 14
            if res_zones:
                confluence.append(f"S/R kháng cự ({res_zones[0]['touches']} chạm)")
                score += 14
            if net_pat > 0 or bars[-1].close < bars[-1].open:
                confluence.append(f"Nến: {pat_names[0]}" if pat_names else "Lực nến giảm")
                score += 10

            min_score = 72 if has_d1 else 55
            if len(confluence) < (3 if has_d1 else 2) or score < min_score:
                continue

            if res_zones:
                rz = res_zones[0]
                z_low, z_high = rz["low"], rz["high"]
                z_start = rz["start"]
                tag = "S/R KHÁNG CỰ"
            else:
                tl = max(res_tl, key=lambda t: t["end"])
                z_low = max(live_price, tl["end_price"] - 0.15 * last_atr)
                z_high = z_low + 0.65 * last_atr
                z_start = tl["start"]
                tag = "TL KHÁNG CỰ"

            if z_high - z_low < 0.3 * last_atr:
                z_high = z_low + 0.55 * last_atr
            elif z_high - z_low > 1.35 * last_atr:
                z_high = z_low + 1.0 * last_atr

            best_fvg = max(
                (f for f in fvgs if max(0.0, z_low - f["high"], f["low"] - z_high) <= 0.8 * last_atr),
                key=lambda f: f["idx"],
                default=None,
            )
            if best_fvg:
                confluence.append("FVG hợp lưu")
                score += 10

            in_zone = live_price >= z_low
            entry = round(z_low if not in_zone else min(z_high - 0.15 * last_atr, live_price), dec)
            if abs(entry - live_price) > max_dist:
                continue
            raw_stop = max(z_high, entry + 0.6 * last_atr) + max(0.3 * last_atr, spread * 2)
            stop = round(max(raw_stop, entry + min_risk) if has_d1 else raw_stop, dec)
            risk = stop - entry
            if risk <= 0:
                continue

            recent_lo = min(b.low for b in bars[max(0, n - 24) :])
            struct_tp1 = min(live_price - max(0.35 * risk, 0.3 * last_atr), entry - 1.2 * risk, recent_lo)
            struct_tp2 = min(struct_tp1 - 1.15 * risk, entry - 2.4 * risk)
            tp1, tp2, rr1, rr2 = _clamp_targets(direction, entry, risk, struct_tp1, struct_tp2, dec, has_d1=has_d1)
            path = (
                [
                    {"bar_offset": 0, "price": round(live_price, dec)},
                    {"bar_offset": 3, "price": round(min(z_high - 0.15 * (z_high - z_low), live_price + 0.15 * last_atr), dec)},
                    {"bar_offset": 11, "price": tp1},
                    {"bar_offset": 18, "price": round(tp2 - 0.2 * risk, dec)},
                ]
                if in_zone
                else [
                    {"bar_offset": 0, "price": round(live_price, dec)},
                    {"bar_offset": 6, "price": entry},
                    {"bar_offset": 13, "price": tp1},
                    {"bar_offset": 20, "price": round(tp2 - 0.2 * risk, dec)},
                ]
            )
            ote_lo, ote_hi = round(z_low, dec), round(z_high, dec)

        z_low_r, z_high_r = round(z_low, dec), round(z_high, dec)
        cands.append(
            {
                "id": f"smc:{symbol}:{timeframe}:sr:{direction}:{last_time}",
                "symbol": symbol,
                "timeframe": timeframe,
                "direction": direction,
                "zone_label": f"{tag} {_format_zone_span(z_low_r, z_high_r, dec)}",
                "zone_low": z_low_r,
                "zone_high": z_high_r,
                "zone_start": z_start,
                "impulse_start": z_start,
                "impulse_end": last_time,
                "fvg": (
                    {
                        "low": round(best_fvg["low"], dec),
                        "high": round(best_fvg["high"], dec),
                        "start": best_fvg["start"],
                    }
                    if best_fvg
                    else None
                ),
                "ote": {"low": min(ote_lo, ote_hi), "high": max(ote_lo, ote_hi)},
                "entry": entry,
                "stop": stop,
                "tp1": tp1,
                "tp2": tp2,
                "rr_tp1": rr1,
                "rr_tp2": rr2,
                "score": min(100, score),
                "confluence": confluence,
                "status": "in_zone" if in_zone else "pending",
                "path": path,
                "_score": score,
            }
        )

    if not cands:
        return None
    best = max(cands, key=lambda c: c["_score"])
    best.pop("_score", None)
    return best


def build_smc_forecasts(
    bars: list[Candle],
    symbol: str,
    timeframe: str,
    *,
    daily: list[Candle] | None = None,
) -> list[dict]:
    """Trả về tối đa 1 kịch bản dự phóng hội tụ nhiều điều kiện nhất."""
    closed = [b for b in bars if b.closed]
    if len(closed) < 25 or timeframe not in INTERVALS:
        return []

    live_price = bars[-1].close
    window = closed[-140:]
    atrs = atr_series(window, 14)
    emas = _ema_series(window, 21)
    highs, lows = _causal_swings(window, k=2)
    dec = int(SYMBOL_META.get(symbol, {}).get("decimals", 2))
    spread = spread_for(symbol)
    d1_bias, has_d1 = _daily_bias(closed, symbol, daily)

    shape = trendlines.shape(closed, symbol, timeframe)
    lines = trendlines.detect(closed, symbol, timeframe)
    active_lines = [tl for tl in lines if tl.get("active")]
    sr_zones = zones.detect(closed, symbol, timeframe, daily)

    # 1. Ưu tiên mô hình Kênh/Tam giác/Nêm đang chạy nếu hội tụ đủ điều kiện
    channel_cand = _channel_forecast(
        window, atrs, emas, shape, active_lines, sr_zones, d1_bias, has_d1,
        symbol, timeframe, dec, spread, live_price,
    )
    if channel_cand is not None:
        channel_cand.pop("_priority", None)
        return [channel_cand]

    # 2. Cấu trúc BOS + S/D + FVG/OTE + đa điều kiện
    cands = [
        cand
        for direction in ("SHORT", "BUY")
        if (
            cand := _smc_bos_candidate(
                window, atrs, emas, highs, lows, sr_zones, d1_bias, has_d1,
                direction, symbol, timeframe, dec, spread, live_price,
            )
        )
        is not None
    ]
    if cands:
        cands.sort(key=lambda c: c["_priority"], reverse=True)
        best = cands[0]
        best.pop("_priority", None)
        return [best]

    # 3. Nếu chưa có Kênh/BOS rõ, dự phóng theo Trendline hoạt động + Vùng S/R + EMA21
    sr_cand = _sr_trendline_forecast(
        window, atrs, emas, active_lines, sr_zones, d1_bias, has_d1,
        symbol, timeframe, dec, spread, live_price,
    )
    return [sr_cand] if sr_cand is not None else []
