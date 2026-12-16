"""Five independent price-action entries with structural stop trailing.

Trendline break, daily EMA pullback, S/R retest, qualified candle and Volman
Crown-3 each confirm on a closed bar. Reference entry is the next bar open.
The Volman branch additionally checks contiguous timeframe bars to exclude
partial history rows that can inflate next-open returns.
"""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.models import Candle, INTERVALS, SYMBOL_META, is_crypto, is_price_action_symbol, spread_for

STRATEGY = "gold-breakout"
VERSION = "gold-breakout/3.5.2"
ROUND_TRIP_SPREAD = .26
DAY = 86400
TRENDS = (10, 20, 50)

# Tham số chung cho các nguồn entry
MIN_TL_TOUCHES = 2
MIN_TL_AGE = 6
MAX_BREAK_RANGE_ATR = 2.4
MAX_BREAK_OVER_ATR = 1.8
MIN_BREAK_BODY_ATR = 0.45
MIN_BREAK_CLOSEPOS = 0.65
MIN_SR_ROOM_ATR = 2.0
MIN_SR_RETEST_TOUCHES = 3
SR_RETEST_MIN_WAIT = 2
SR_RETEST_MAX_WAIT = 12
SL_WICK_BUFFER_ATR = 0.25
MIN_RISK_ATR = 1.0
TARGET_RR = 3.0
VOLMAN_MIN_ROOM_ATR = 1.8
VOLMAN_PS_WINDOWS = (3,)
VOLMAN_BB_WINDOWS = (12,)
VOLMAN_SB_LEG2_WINDOWS = (2,)
VOLMAN_PB_ENABLED = True
VOLMAN_MAX_OPEN_GAP_ATR = 0.5
SWING_PIVOT = 3
SAME_SETUP_COOLDOWN_BARS = 3

STRONG_REVERSAL_CODES = {
    "engulf", "star", "outside_up", "piercing", "tweezer",
    "hammer", "invhammer", "dragonfly", "soldiers", "bignen", "marubozu",
}
CONTINUATION_TRAIL_CODES = {"marubozu", "bignen", "soldiers", "outside_up", "engulf"}
STRONG_EMA_ENTRY_CODES = {"marubozu", "bignen", "engulf", "outside_up", "soldiers", "piercing"}


@dataclass(frozen=True)
class Sleeve:
    key: str
    label: str
    session: int
    level: str
    rr: float
    stop_atr: float
    trend: bool
    exit_hour: int


CONFLUENCE_SLEEVE = Sleeve("tl-confluence", "Phá TL · Nến · S/R", 0, "tl", TARGET_RR, MIN_RISK_ATR, True, 24)
EMA_PB_SLEEVE = Sleeve("ema-pb", "Hồi EMA 1D · Nến · S/R", 0, "ema", TARGET_RR, MIN_RISK_ATR, True, 24)
SR_RETEST_SLEEVE = Sleeve("sr-retest", "Retest S/R · Nến", 0, "sr", TARGET_RR, MIN_RISK_ATR, True, 24)
CANDLE_QUALIFIED_SLEEVE = Sleeve("candle-qualified", "Mô hình nến · Đủ ĐK", 0, "candle", TARGET_RR, MIN_RISK_ATR, True, 24)
VOLMAN_SLEEVE = Sleeve("volman-crown", "Volman · EMA20", 0, "volman", TARGET_RR, 0.95, True, 24)
SLEEVES = (CONFLUENCE_SLEEVE, EMA_PB_SLEEVE, SR_RETEST_SLEEVE, CANDLE_QUALIFIED_SLEEVE, VOLMAN_SLEEVE)
VOLMAN_LABELS = {
    "BB": "Block Squeeze",
    "PS": "Pullback Squeeze · biến thể",
    "PB": "Pattern Break Pullback · biến thể",
    "SB": "Second Break",
}
_SLEEVE_PRIORITY = {s.key: idx for idx, s in enumerate(SLEEVES)}

TIMEFRAMES = ("1m", "5m", "15m", "30m", "1h", "4h", "1d")
TIMEFRAME_NOTES: dict[str, str] = {
    "1m": "Bob Volman dùng cùng quy tắc với các khung khác; chưa có archive 1m đủ dài để đánh giá kết quả riêng của khung này.",
}

_STEP_TO_TF = {seconds: name for name, seconds in INTERVALS.items()}


def london_offset(day: int) -> int:
    noon = datetime.fromtimestamp(day * DAY + 43200, timezone.utc)

    def last_sunday(month):
        last = datetime(noon.year, month + 1, 1, tzinfo=timezone.utc) - timedelta(days=1)
        return last - timedelta(days=(last.weekday() + 1) % 7)

    return 1 if last_sunday(3) <= noon < last_sunday(10) else 0


def weekday(day: int) -> bool:
    return (day + 3) % 7 < 5  # 1970-01-01 là thứ Năm


def daily_rows(bars: list[Candle], *, include_weekends: bool = False) -> list[tuple[int, float, float, float]]:
    """(day, close, high, low) theo ngày, sắp theo thời gian (Crypto 24/7 tính cả cuối tuần)."""
    rows: dict[int, list[float]] = {}
    for bar in bars:
        day = bar.time // DAY
        if not include_weekends and not weekday(day):
            continue
        row = rows.get(day)
        if row is None:
            rows[day] = [bar.close, bar.high, bar.low]
        else:
            row[0], row[1], row[2] = bar.close, max(row[1], bar.high), min(row[2], bar.low)
    return [(day, *rows[day]) for day in sorted(rows)]


def atr_series(bars: list[Candle], length: int) -> list[float]:
    if not bars:
        return []
    floor = max(bars[0].close * 1e-5, 1e-6)
    out, ranges, total = [], [], 0.0
    for i, bar in enumerate(bars):
        value = bar.high - bar.low
        if i:
            previous = bars[i - 1].close
            value = max(value, abs(bar.high - previous), abs(bar.low - previous))
        ranges.append(value)
        total += value - (ranges[i - length] if i >= length else 0)
        out.append(max(total / min(i + 1, length), floor))
    return out


def _d1_swings(daily: list[tuple[int, float, float, float]], k: int = SWING_PIVOT) -> list[tuple[int, int, float]]:
    """(formed_ts, confirm_ts, price) của swing đỉnh/đáy D1, xác nhận sau k ngày."""
    swings = []
    for j in range(k, len(daily) - k):
        win = daily[j - k:j + k + 1]
        conf_ts = (daily[j + k][0] + 1) * DAY
        if daily[j][2] >= max(r[2] for r in win):
            swings.append((daily[j][0] * DAY, conf_ts, daily[j][2]))
        if daily[j][3] <= min(r[3] for r in win):
            swings.append((daily[j][0] * DAY, conf_ts, daily[j][3]))
    return swings


def _rev6_hits(bars: list[Candle], atr: list[float], sign: int, j: int) -> list[str]:
    """6 mô hình đảo chiều ngược hướng lệnh `sign` tại nến `j` (đúng định nghĩa pat_lock)."""
    if j < 1:
        return []

    def view(k: int):
        bar = bars[k]
        o, c = bar.open * sign, bar.close * sign
        hi, lo = (bar.high, bar.low) if sign == 1 else (-bar.low, -bar.high)
        return o, hi, lo, c

    o, h, l, c = view(j)
    po, ph, pl, pc = view(j - 1)
    a = atr[j]
    rg = max(h - l, 1e-9)
    body = abs(c - o)
    out = []
    if c < o and max(o, c) >= max(po, pc) and min(o, c) <= min(po, pc) and pc > po:
        out.append("nhấn chìm")
    if (h - max(o, c)) >= .6 * rg and body <= .3 * rg and rg >= .8 * a and c <= l + .45 * rg:
        out.append("pinbar")
    if pc > po and (pc - po) >= .6 * a and c < o and o >= pc and c < (po + pc) / 2 and c > po:
        out.append("mây đen/xuyên")
    if j >= 2:
        qo, _, _, qc = view(j - 2)
        if (qc > qo and (qc - qo) >= .6 * a and abs(pc - po) <= .35 * (qc - qo)
                and min(po, pc) >= qc - .3 * a and c < o and c < (qo + qc) / 2):
            out.append("sao hôm/mai")
    if pc > po and c < o and abs(h - ph) <= .1 * a and body >= .4 * a:
        out.append("nhíp")
    if c < o and body >= 1.5 * a and c <= l + .25 * rg:
        out.append("nến thân lớn ngược")
    return out


def _is_doji_small(bar: Candle, atr_val: float) -> bool:
    """Nến Doji / thân nhỏ đi ngang (thân ≤ 40% biên nến hoặc ≤ 0,2 ATR)."""
    rng = max(bar.high - bar.low, 1e-9)
    body = abs(bar.close - bar.open)
    return body <= 0.40 * rng or body <= 0.2 * atr_val
def _pat_vn(code: str, sign: int) -> str:
    from app.analysis import candle_patterns

    pair = candle_patterns.NAMES.get(code)
    if not pair:
        return code
    return pair[0][0] if sign == 1 else pair[1][0]


def _ahead_distance_atr(
    zones_list: list[tuple[float, float]], price: float, atr_val: float, sign: int
) -> tuple[float, float | None]:
    ahead = 99.0
    nearest_edge: float | None = None
    for lo, hi in zones_list:
        if sign == 1 and lo > price:
            dist = (lo - price) / atr_val
            if dist < ahead:
                ahead, nearest_edge = dist, lo
        elif sign == -1 and hi < price:
            dist = (price - hi) / atr_val
            if dist < ahead:
                ahead, nearest_edge = dist, hi
    return ahead, nearest_edge


def build_stop_context(bars: list[Candle], timeframe: str, daily_bars=None) -> dict:
    """Dựng toàn bộ dữ kiện cấu trúc (100% nhân quả) dùng chung cho cả entry V2-G lẫn dời SL P6."""
    from app.analysis import candle_patterns, trendlines, zones

    step = INTERVALS[timeframe]
    atr = atr_series(bars, max(14, 56 * 900 // step))
    n = len(bars)

    tl_segments = {side: trendlines.segments(bars, atr, side) for side in (1, -1)}
    broke_tl = {
        side: {seg["broke"] for seg in tl_segments[side] if seg["broke"] is not None}
        for side in (1, -1)
    }

    pat_up: list[tuple[str, ...] | None] = [None] * n
    pat_dn: list[tuple[str, ...] | None] = [None] * n
    for i in range(2, n):
        u = candle_patterns.match(bars, i, 1, atr[i])
        d = candle_patterns.match(bars, i, -1, atr[i])
        if u:
            pat_up[i] = tuple(u)
        if d:
            pat_dn[i] = tuple(d)

    rev6 = {
        sign: [tuple(_rev6_hits(bars, atr, sign, j)) if j >= 1 else () for j in range(n)]
        for sign in (1, -1)
    }

    # Swing cục bộ nhân quả (±3 nến → xác nhận khi đóng nến j + 3)
    piv_lo: list[float | None] = [None] * n
    piv_hi: list[float | None] = [None] * n
    last_lo = last_hi = None
    for j in range(SWING_PIVOT, n - SWING_PIVOT):
        win = bars[j - SWING_PIVOT:j + SWING_PIVOT + 1]
        conf = j + SWING_PIVOT
        if bars[j].low <= min(x.low for x in win):
            last_lo = bars[j].low
        if bars[j].high >= max(x.high for x in win):
            last_hi = bars[j].high
        piv_lo[conf] = last_lo
        piv_hi[conf] = last_hi

    zat = zones.builder(bars, timeframe, daily=daily_bars)
    return dict(
        atr=atr, tl_segments=tl_segments, broke_tl=broke_tl,
        pat_up=pat_up, pat_dn=pat_dn, rev6=rev6,
        piv_lo=piv_lo, piv_hi=piv_hi, zat=zat, zcache={},
    )


def _zones_at(ctx: dict, j: int) -> list[dict]:
    if j not in ctx["zcache"]:
        ctx["zcache"][j] = ctx["zat"](j, ctx["atr"][j])
    return ctx["zcache"][j]


def _at_resistance(bars: list[Candle], ctx: dict, sign: int, j: int) -> bool:
    a = ctx["atr"][j]
    bar = bars[j]
    ext = bar.high if sign == 1 else bar.low
    for z in _zones_at(ctx, j):
        if z["low"] - .25 * a <= ext <= z["high"] + .25 * a:
            if (sign == 1 and z["high"] >= bar.close and bar.close < ext - .1 * a) or (
                sign == -1 and z["low"] <= bar.close and bar.close > ext + .1 * a
            ):
                return True
    return False


def _ema_series(closes: list[float], period: int) -> list[float]:
    if not closes:
        return []
    k = 2.0 / (period + 1)
    out = [closes[0]]
    for c in closes[1:]:
        out.append(c * k + out[-1] * (1.0 - k))
    return out


def _volman_regular_context(bars: list[Candle], idx: int, step: int) -> bool:
    """The 12-bar pattern and next-open fill must use actual timeframe bars.

    Deriv history can contain short, partially formed candles among 15m/30m
    rows. Treating their next open as a full new bar inflated historical R.
    Daily bars may skip weekends, but must keep the same session timestamp.
    """
    if idx < 12 or idx + 1 >= len(bars):
        return False
    if step < DAY and bars[idx].time % step != 0:
        return False
    for k in range(idx - 11, idx + 2):
        delta = bars[k].time - bars[k - 1].time
        if step < DAY:
            # A complete 4h XAU candle is absent across the daily market
            # break. The next complete candle is 8h later; weekends remain
            # too large and are rejected.
            daily_break = (step == INTERVALS["4h"] and delta == 2 * step
                           and bars[k - 1].time % DAY == 16 * 3600
                           and bars[k].time % DAY == 0)
            if delta != step and not daily_break:
                return False
        elif delta < step or delta > 3 * step or delta % step != 0:
            return False
    return True


def _collect_cluster(bars: list[Candle], ctx: dict, idx: int, sign: int) -> tuple[list[str], list[str], list[dict]]:
    mine_arr = ctx["pat_up"] if sign == 1 else ctx["pat_dn"]
    opp_arr = ctx["pat_dn"] if sign == 1 else ctx["pat_up"]
    my_codes, opp_codes, pat_events = [], [], []
    for k in range(max(0, idx - 4), idx + 1):
        if mine_arr[k]:
            my_codes.extend(mine_arr[k])
            pat_events.append(dict(
                time=bars[k].time,
                price=round(bars[k].low if sign == 1 else bars[k].high, 5),
                kind="with",
                names=list(dict.fromkeys(_pat_vn(c, sign) for c in mine_arr[k])),
            ))
        if opp_arr[k]:
            opp_codes.extend(opp_arr[k])
            pat_events.append(dict(
                time=bars[k].time,
                price=round(bars[k].high if sign == 1 else bars[k].low, 5),
                kind="against",
                names=list(dict.fromkeys(_pat_vn(c, -sign) for c in opp_arr[k])),
            ))
    return my_codes, opp_codes, pat_events


def _sr_check_and_zones(
    bars: list[Candle],
    ctx: dict,
    d1_swings: list[tuple[int, int, float]],
    step: int,
    idx: int,
    sign: int,
    stop: float,
    target: float,
    skip_zone: dict | None = None,
    min_room: float = MIN_SR_ROOM_ATR,
) -> tuple[float, float | None, list[dict]]:
    bar = bars[idx]
    a = ctx["atr"][idx]
    now = bar.time + step
    raw_zones = _zones_at(ctx, idx)
    z_bounds: list[tuple[float, float]] = []
    for z in raw_zones:
        if skip_zone is not None and z["low"] == skip_zone["low"] and z["high"] == skip_zone["high"]:
            continue
        z_bounds.append((z["low"], z["high"]))
    d1_zone_objs = []
    d1_lookback = 180 * DAY
    for fts, cts, pr in d1_swings:
        if cts <= now and fts >= now - d1_lookback:
            lo, hi = pr - .15 * a, pr + .15 * a
            z_bounds.append((lo, hi))
            kind = "support" if hi < bar.close else "resistance" if lo > bar.close else "testing"
            d1_zone_objs.append(dict(low=lo, high=hi, kind=kind, start=fts, touches=3, sources=["swing 1D"]))
    ahead, ahead_price = _ahead_distance_atr(z_bounds, bar.close, a, sign)
    if ahead < min_room:
        return ahead, ahead_price, []

    p_lo = min(bar.low, stop, target) - 2.0 * a
    p_hi = max(bar.high, stop, target) + 2.0 * a
    recent_lo = min(bars[k].low for k in range(max(0, idx - 5), idx + 1))
    recent_hi = max(bars[k].high for k in range(max(0, idx - 5), idx + 1))
    plan_zones = []
    for z in raw_zones + d1_zone_objs:
        if z["high"] < p_lo or z["low"] > p_hi:
            continue
        hit = (
            (skip_zone is not None and z["low"] == skip_zone["low"] and z["high"] == skip_zone["high"])
            or (sign == 1 and recent_lo <= z["high"] + .25 * a and bar.close >= z["low"])
            or (sign == -1 and recent_hi >= z["low"] - .25 * a and bar.close <= z["high"])
        )
        plan_zones.append({**z, "hit": hit})
    return ahead, ahead_price, plan_zones[:8]


def _wick_stop_target(bar: Candle, a: float, sign: int) -> tuple[float, float]:
    if sign == 1:
        stop = min(bar.low - SL_WICK_BUFFER_ATR * a, bar.close - MIN_RISK_ATR * a)
        risk = bar.close - stop
    else:
        stop = max(bar.high + SL_WICK_BUFFER_ATR * a, bar.close + MIN_RISK_ATR * a)
        risk = stop - bar.close
    return stop, bar.close + sign * TARGET_RR * risk


def find_signals(
    bars: list[Candle],
    step: int,
    daily=None,
    *,
    timeframe: str | None = None,
    daily_bars=None,
    ctx: dict | None = None,
    symbol: str = "XAUUSD",
    volman_diagnostics: dict[str, int] | None = None,
) -> list[dict]:
    """Tín hiệu 5 nguồn độc lập, dùng dữ kiện đã đóng và kiểm tra giá mở nến kế."""
    if len(bars) < 22:
        return []
    tf = timeframe or _STEP_TO_TF.get(step, "30m")
    daily = daily_rows(daily_bars or bars) if daily is None else daily
    if len(daily) < max(TRENDS):
        return []
    if ctx is None:
        ctx = build_stop_context(bars, tf, daily_bars=daily_bars)

    atr = ctx["atr"]
    pat_up, pat_dn = ctx["pat_up"], ctx["pat_dn"]
    n = len(bars)

    # Xu hướng D1 (đa số MA10/20/50 trên các ngày đã đóng)
    day_keys = [row[0] for row in daily]
    day_vote: dict[int, int] = {}
    for day in sorted({bar.time // DAY for bar in bars}):
        past = bisect_right(day_keys, day - 1)
        if past >= max(TRENDS):
            closes = [row[1] for row in daily[past - max(TRENDS):past]]
            day_vote[day] = sum(1 if closes[-1] > sum(closes[-m:]) / m else -1 for m in TRENDS)

    d1_swings = _d1_swings(daily)
    signals: list[dict] = []

    # ── 1. PHÁ TRENDLINE (tl-confluence) ────────────────────────────────────
    # BUY (+1) phá trendline kháng cự (-1); SELL (-1) phá trendline hỗ trợ (+1)
    for tl_side, sign in ((-1, 1), (1, -1)):
        for seg in ctx["tl_segments"][tl_side]:
            br = seg["broke"]
            if br is None or br < 20 or br + 1 >= n:
                continue
            touches = sum(1 for q in seg["touches"] if q <= br)
            age = br - seg["first"]
            if touches < MIN_TL_TOUCHES or age < MIN_TL_AGE:
                continue

            bar = bars[br]
            if (bar.time % DAY) // 3600 >= CONFLUENCE_SLEEVE.exit_hour:
                continue
            vote = day_vote.get(bar.time // DAY, 0)
            if vote * sign <= 0:
                continue

            a = atr[br]
            line_val = seg["start_price"] + seg["slope"] * (br - seg["first"])
            rng = max(bar.high - bar.low, 1e-9)
            body = (bar.close - bar.open) * sign
            over = (bar.close - line_val) * sign
            cpos = ((bar.close - bar.low) if sign == 1 else (bar.high - bar.close)) / rng

            # Chống FOMO (nến quá lớn hoặc đóng vượt quá điểm bắt đầu trendline) + nến phá dứt khoát
            if rng > MAX_BREAK_RANGE_ATR * a or over > MAX_BREAK_OVER_ATR * a:
                continue
            if (bar.close - seg["start_price"]) * sign >= 0:
                continue
            if body < MIN_BREAK_BODY_ATR * a or cpos < MIN_BREAK_CLOSEPOS:
                continue

            my_codes, opp_codes, pat_events = _collect_cluster(bars, ctx, br, sign)
            if len(my_codes) < 1 or len(my_codes) < len(opp_codes):
                continue

            stop, target = _wick_stop_target(bar, a, sign)
            ahead, ahead_price, plan_zones = _sr_check_and_zones(
                bars, ctx, d1_swings, step, br, sign, stop, target,
            )
            if ahead < MIN_SR_ROOM_ATR:
                continue

            touches_idx = [q for q in seg["touches"] if q <= br]
            touch_pts = [
                dict(
                    time=bars[q].time,
                    price=round(seg["start_price"] + seg["slope"] * (q - seg["first"]), 5),
                )
                for q in touches_idx
            ]
            my_names = list(dict.fromkeys(_pat_vn(c, sign) for c in my_codes))
            signals.append(dict(
                index=br, sign=sign, sleeve=CONFLUENCE_SLEEVE, level=line_val,
                stop=stop, target=target, end=bar.time + 2 * step,
                zones=plan_zones,
                entry_factors=dict(
                    kind="tl_break",
                    trendline=dict(
                        side="resistance" if sign == 1 else "support",
                        start=bars[seg["first"]].time,
                        start_price=round(seg["start_price"], 5),
                        end=bar.time,
                        end_price=round(line_val, 5),
                        touches=touch_pts,
                        touch_count=touches,
                        age=age,
                    ),
                    cluster=dict(
                        start=bars[max(0, br - 4)].time,
                        end=bar.time,
                        with_count=len(my_codes),
                        against_count=len(opp_codes),
                        patterns=my_names,
                        events=pat_events,
                    ),
                    break_candle=dict(
                        time=bar.time,
                        body_atr=round(body / a, 2),
                        range_atr=round(rng / a, 2),
                        wick_price=round(bar.low if sign == 1 else bar.high, 5),
                    ),
                    sr=dict(
                        ahead_atr=round(ahead, 1),
                        ahead_price=round(ahead_price, 5) if ahead_price is not None else None,
                    ),
                    d1_vote=vote,
                ),
                meta=dict(
                    tl_touches=touches, tl_age=age,
                    br_rng_atr=round(rng / a, 2), br_body_atr=round(body / a, 2),
                    my_pats=my_names, my_cnt=len(my_codes), opp_cnt=len(opp_codes),
                    ahead_atr=round(ahead, 1), d1_vote=vote,
                ),
            ))

    # ── 2. HỒI EMA 1D + MÔ HÌNH NẾN MẠNH (ema-pb) ──────────────────────────
    # Trên 15m/30m/1h/4h/1d giữ nguyên chuẩn đã kiểm định (96/48/24/10/21);
    # trên 1m/5m dùng EMA 50 (~cùng nhịp nến như EMA 48 trên 30m) để tránh cháy warmup & độ dốc phẳng.
    if step >= DAY:
        ema_len = 21
    elif step < 900:
        ema_len = 50
    else:
        ema_len = min(200, max(10, round(DAY / step)))
    e1d = _ema_series([b.close for b in bars], ema_len)
    ema_start = max(25 if step >= DAY else 55, ema_len + 5)
    for i in range(ema_start, n - 1):
        bar, prev = bars[i], bars[i - 1]
        if (bar.time % DAY) // 3600 >= EMA_PB_SLEEVE.exit_hour:
            continue
        vote = day_vote.get(bar.time // DAY, 0)
        if abs(vote) < 3:
            continue
        sign = 1 if vote > 0 else -1
        a = atr[i]
        # EMA 1D phải dốc rõ đúng hướng và giá từng tách khỏi EMA trước khi kéo hồi
        if (e1d[i] - e1d[i - 8]) * sign <= 0.15 * a:
            continue
        if not any((bars[k].close - e1d[k]) * sign > 0.6 * a for k in range(i - 12, i - 2)):
            continue
        lo2, hi2 = min(prev.low, bar.low), max(prev.high, bar.high)
        touched = (
            (lo2 <= e1d[i] + 0.2 * a and lo2 >= e1d[i] - 0.8 * a and bar.close > e1d[i] + 0.15 * a)
            if sign == 1 else
            (hi2 >= e1d[i] - 0.2 * a and hi2 <= e1d[i] + 0.8 * a and bar.close < e1d[i] - 0.15 * a)
        )
        if not touched:
            continue
        rng = max(bar.high - bar.low, 1e-9)
        body = (bar.close - bar.open) * sign
        cpos = ((bar.close - bar.low) if sign == 1 else (bar.high - bar.close)) / rng
        if rng > MAX_BREAK_RANGE_ATR * a or body < MIN_BREAK_BODY_ATR * a or cpos < MIN_BREAK_CLOSEPOS:
            continue
        mine_now = pat_up[i] if sign == 1 else pat_dn[i]
        if not mine_now or not (set(mine_now) & STRONG_EMA_ENTRY_CODES):
            continue
        my_codes, opp_codes, pat_events = _collect_cluster(bars, ctx, i, sign)
        if len(my_codes) < 2 or len(my_codes) < len(opp_codes):
            continue

        stop, target = _wick_stop_target(bar, a, sign)
        ahead, ahead_price, plan_zones = _sr_check_and_zones(
            bars, ctx, d1_swings, step, i, sign, stop, target,
        )
        if ahead < MIN_SR_ROOM_ATR:
            continue

        my_names = list(dict.fromkeys(_pat_vn(c, sign) for c in my_codes))
        now_names = list(dict.fromkeys(_pat_vn(c, sign) for c in mine_now if c in STRONG_EMA_ENTRY_CODES))
        ema_pts = [
            dict(time=bars[k].time, price=round(e1d[k], 5))
            for k in range(max(0, i - 24), i + 1)
        ]
        signals.append(dict(
            index=i, sign=sign, sleeve=EMA_PB_SLEEVE, level=e1d[i],
            stop=stop, target=target, end=bar.time + 2 * step,
            zones=plan_zones,
            entry_factors=dict(
                kind="ema_pb",
                ema=dict(
                    period=ema_len,
                    value=round(e1d[i], 5),
                    points=ema_pts,
                    pattern=now_names[0] if now_names else (my_names[0] if my_names else ""),
                ),
                cluster=dict(
                    start=bars[max(0, i - 4)].time,
                    end=bar.time,
                    with_count=len(my_codes),
                    against_count=len(opp_codes),
                    patterns=my_names,
                    events=pat_events,
                ),
                break_candle=dict(
                    time=bar.time,
                    body_atr=round(body / a, 2),
                    range_atr=round(rng / a, 2),
                    wick_price=round(bar.low if sign == 1 else bar.high, 5),
                ),
                sr=dict(
                    ahead_atr=round(ahead, 1),
                    ahead_price=round(ahead_price, 5) if ahead_price is not None else None,
                ),
                d1_vote=vote,
            ),
            meta=dict(
                ema_len=ema_len, ema_pat=", ".join(now_names[:2]),
                br_rng_atr=round(rng / a, 2), br_body_atr=round(body / a, 2),
                my_pats=my_names, my_cnt=len(my_codes), opp_cnt=len(opp_codes),
                ahead_atr=round(ahead, 1), d1_vote=vote,
            ),
        ))

    # ── 3. RETEST VÙNG S/R MẠNH VỪA PHÁ (sr-retest) ────────────────────────
    broken_sr: list[tuple[int, int, dict]] = []
    for i in range(25, n - 1):
        bar, prev = bars[i], bars[i - 1]
        a = atr[i]
        # Ghi nhận vùng S/R ≥3 chạm vừa bị phá tại nến i (nhân quả)
        for z in _zones_at(ctx, i):
            if z["touches"] < MIN_SR_RETEST_TOUCHES:
                continue
            for s_dir in (1, -1):
                edge = z["high"] if s_dir == 1 else z["low"]
                if (prev.close - edge) * s_dir <= 0 < (bar.close - edge) * s_dir:
                    broken_sr.append((i, s_dir, z))
        broken_sr = [x for x in broken_sr if i - x[0] <= SR_RETEST_MAX_WAIT]

        if (bar.time % DAY) // 3600 >= SR_RETEST_SLEEVE.exit_hour:
            continue
        vote = day_vote.get(bar.time // DAY, 0)
        if vote == 0:
            continue
        sign = 1 if vote > 0 else -1
        rng = max(bar.high - bar.low, 1e-9)
        body = (bar.close - bar.open) * sign
        cpos = ((bar.close - bar.low) if sign == 1 else (bar.high - bar.close)) / rng
        if rng > MAX_BREAK_RANGE_ATR * a or body < MIN_BREAK_BODY_ATR * a or cpos < MIN_BREAK_CLOSEPOS:
            continue
        mine_now = pat_up[i] if sign == 1 else pat_dn[i]
        if not mine_now:
            continue
        my_codes, opp_codes, pat_events = _collect_cluster(bars, ctx, i, sign)
        if len(my_codes) < 2 or len(my_codes) < len(opp_codes):
            continue

        hit_entry = None
        lo2, hi2 = min(prev.low, bar.low), max(prev.high, bar.high)
        for bi, bdir, z in reversed(broken_sr):
            if bdir != sign or i - bi < SR_RETEST_MIN_WAIT:
                continue
            if sign == 1 and lo2 <= z["high"] + 0.25 * a and lo2 >= z["low"] - 0.3 * a and bar.close > z["high"] + 0.1 * a:
                hit_entry = (bi, z)
                break
            if sign == -1 and hi2 >= z["low"] - 0.25 * a and hi2 <= z["high"] + 0.3 * a and bar.close < z["low"] - 0.1 * a:
                hit_entry = (bi, z)
                break
        if hit_entry is None:
            continue

        break_idx, hit_z = hit_entry
        stop, target = _wick_stop_target(bar, a, sign)
        ahead, ahead_price, plan_zones = _sr_check_and_zones(
            bars, ctx, d1_swings, step, i, sign, stop, target, skip_zone=hit_z,
        )
        if ahead < MIN_SR_ROOM_ATR:
            continue

        edge = hit_z["high"] if sign == 1 else hit_z["low"]
        my_names = list(dict.fromkeys(_pat_vn(c, sign) for c in my_codes))
        now_names = list(dict.fromkeys(_pat_vn(c, sign) for c in mine_now))
        signals.append(dict(
            index=i, sign=sign, sleeve=SR_RETEST_SLEEVE, level=edge,
            stop=stop, target=target, end=bar.time + 2 * step,
            zones=plan_zones,
            entry_factors=dict(
                kind="sr_retest",
                sr_retest=dict(
                    low=round(hit_z["low"], 5),
                    high=round(hit_z["high"], 5),
                    touches=hit_z["touches"],
                    sources=list(hit_z.get("sources") or []),
                    break_time=bars[break_idx].time,
                    break_price=round(edge, 5),
                    wait_bars=i - break_idx,
                ),
                cluster=dict(
                    start=bars[max(0, i - 4)].time,
                    end=bar.time,
                    with_count=len(my_codes),
                    against_count=len(opp_codes),
                    patterns=my_names,
                    events=pat_events,
                ),
                break_candle=dict(
                    time=bar.time,
                    body_atr=round(body / a, 2),
                    range_atr=round(rng / a, 2),
                    wick_price=round(bar.low if sign == 1 else bar.high, 5),
                ),
                sr=dict(
                    ahead_atr=round(ahead, 1),
                    ahead_price=round(ahead_price, 5) if ahead_price is not None else None,
                ),
                d1_vote=vote,
            ),
            meta=dict(
                sr_touches=hit_z["touches"], sr_wait=i - break_idx,
                sr_sources=", ".join(hit_z.get("sources") or ["S/R"]),
                sr_pat=", ".join(now_names[:2]),
                br_rng_atr=round(rng / a, 2), br_body_atr=round(body / a, 2),
                my_pats=my_names, my_cnt=len(my_codes), opp_cnt=len(opp_codes),
                ahead_atr=round(ahead, 1), d1_vote=vote,
            ),
        ))

    # ── 4. MÔ HÌNH NẾN ĐỦ ĐIỀU KIỆN + 9/10 CHỌN LỌC (candle-qualified) ─────
    # Chấp nhận: đủ 100% tiêu chí, HOẶC chỉ trượt duy nhất [session] (chạy 24/24) hoặc [confirm] (hồi nhẹ đỡ FOMO).
    # Không bao giờ chấp nhận nến pending (chưa đóng nến xác nhận) hay trượt reward/trend/location/higher/shape/size.
    from app.analysis import candle_patterns

    t2i = {bar.time: idx for idx, bar in enumerate(bars)}
    vols = {b.time: b.volume for b in bars if b.volume is not None} or None
    detected = candle_patterns.detect(bars, symbol, tf, "signal", daily=daily_bars, volumes=vols)
    for pat in detected:
        checks = pat.get("checks") or []
        applicable = [c for c in checks if c.get("status") != "na"]
        if not applicable or any(c.get("status") == "pending" for c in applicable):
            continue
        fails = [c["key"] for c in applicable if c.get("status") != "pass"]
        if len(fails) > 1 or (len(fails) == 1 and fails[0] not in ("session", "confirm")):
            continue
        pi = t2i.get(pat["time"])
        if pi is None:
            continue
        wait = int(pat.get("confirm_bars", 0))
        si = pi + wait
        if si < 2 or si + 1 >= n:
            continue
        sign = 1 if pat["direction"] == "BUY" else -1
        bar = bars[si]
        vote = day_vote.get(bar.time // DAY, 0)
        if fails == ["confirm"] and vote * sign <= 0:
            continue
        a = atr[si]
        if sign == 1:
            stop = min(float(pat["stop"]), bar.close - MIN_RISK_ATR * a)
            risk = bar.close - stop
        else:
            stop = max(float(pat["stop"]), bar.close + MIN_RISK_ATR * a)
            risk = stop - bar.close
        if risk <= 0:
            continue
        target = bar.close + sign * TARGET_RR * risk
        rng = max(bar.high - bar.low, 1e-9)
        body = abs(bar.close - bar.open)
        my_codes, opp_codes, pat_events = _collect_cluster(bars, ctx, si, sign)
        my_names = list(dict.fromkeys(_pat_vn(c, sign) for c in my_codes)) or [pat["setup"]]
        now = bar.time + step
        raw_zones = _zones_at(ctx, si)
        z_bounds = [(z["low"], z["high"]) for z in raw_zones]
        for fts, cts, pr in d1_swings:
            if cts <= now and fts >= now - 180 * DAY:
                z_bounds.append((pr - .15 * a, pr + .15 * a))
        ahead, ahead_price = _ahead_distance_atr(z_bounds, bar.close, a, sign)
        passed_n = len(applicable) - len(fails)
        skipped = fails[0] if fails else None
        signals.append(dict(
            index=si, sign=sign, sleeve=CANDLE_QUALIFIED_SLEEVE, level=float(pat["entry"]),
            stop=stop, target=target, end=bar.time + 2 * step,
            zones=(pat.get("zones") or [])[:8],
            entry_factors=dict(
                kind="candle_qualified",
                candle_pattern=dict(
                    name=pat["setup"],
                    pattern_time=bars[pi].time,
                    confirm_time=bar.time,
                    wait_bars=wait,
                    passed=passed_n,
                    total=len(applicable),
                    skipped=skipped,
                ),
                cluster=dict(
                    start=bars[max(0, si - 4)].time,
                    end=bar.time,
                    with_count=max(1, len(my_codes)),
                    against_count=len(opp_codes),
                    patterns=my_names,
                    events=pat_events,
                ),
                break_candle=dict(
                    time=bar.time,
                    body_atr=round(body / a, 2),
                    range_atr=round(rng / a, 2),
                    wick_price=round(bars[pi].low if sign == 1 else bars[pi].high, 5),
                ),
                sr=dict(
                    ahead_atr=round(ahead, 1),
                    ahead_price=round(ahead_price, 5) if ahead_price is not None else None,
                ),
                d1_vote=vote,
            ),
            meta=dict(
                pat_name=pat["setup"],
                pat_passed=passed_n, pat_total=len(applicable),
                pat_wait=wait, pat_skipped=skipped,
                pat_evidence=list(pat.get("evidence") or []),
                br_rng_atr=round(rng / a, 2), br_body_atr=round(body / a, 2),
                my_pats=my_names, my_cnt=max(1, len(my_codes)), opp_cnt=len(opp_codes),
                ahead_atr=round(ahead, 1), d1_vote=vote,
            ),
        ))

    # ── 5. BOB VOLMAN CROWN-3 (BB + PS + SB · EMA 20 + TP THÍCH ỨNG) ────────
    # Cùng bộ BB/PS/SB/PB và dời SL trên mọi khung được hỗ trợ.
    if step >= INTERVALS["1m"] and n >= 47:
        def vm_count(key: str) -> None:
            if volman_diagnostics is not None:
                volman_diagnostics[key] = volman_diagnostics.get(key, 0) + 1

        sp_sym = spread_for(symbol)
        closes_all = [b.close for b in bars]
        e20_v = _ema_series(closes_all, 20)
        e50_v = _ema_series(closes_all, 50)
        cat_sym = SYMBOL_META.get(symbol, {}).get("category", "")
        volman_rr = 1.8 if cat_sym in ("Forex", "Chỉ số") else TARGET_RR

        for i in range(45, n - 1):
            bar = bars[i]
            if (bar.time % DAY) // 3600 >= VOLMAN_SLEEVE.exit_hour:
                continue
            vm_count("bars")
            a = atr[i]
            if not _volman_regular_context(bars, i, step):
                vm_count("irregular_bars")
                continue
            if abs(bars[i + 1].open - bar.close) > VOLMAN_MAX_OPEN_GAP_ATR * a:
                vm_count("entry_gap")
                continue
            if sp_sym > 0 and a < 6.5 * sp_sym:
                vm_count("spread")
                continue
            rng = max(bar.high - bar.low, 1e-9)
            vote = day_vote.get(bar.time // DAY, 0)

            for sign in (1, -1):
                vm_count("directions")
                if vote * sign <= 0:
                    vm_count("daily_trend")
                    continue
                if (e20_v[i] - e20_v[i - 5]) * sign <= 0.13 * a:
                    vm_count("ema20_slope")
                    continue
                if (e20_v[i] - e50_v[i]) * sign <= 0.05 * a or (e50_v[i] - e50_v[i - 5]) * sign < -0.02 * a:
                    vm_count("ema50_alignment")
                    continue

                body = (bar.close - bar.open) * sign
                cpos = ((bar.close - bar.low) if sign == 1 else (bar.high - bar.close)) / rng
                opp_wick = (bar.high - bar.close) if sign == 1 else (bar.close - bar.low)
                if rng > 2.10 * a or body < 0.40 * a or cpos < 0.64 or opp_wick > 0.30 * rng:
                    vm_count("break_candle")
                    continue
                dist_e20 = (bar.close - e20_v[i]) * sign
                if dist_e20 < 0.10 * a or dist_e20 > 1.75 * a:
                    vm_count("ema20_distance")
                    continue

                my_codes, opp_codes, pat_events = _collect_cluster(bars, ctx, i, sign)
                if len(my_codes) < len(opp_codes):
                    vm_count("candle_cluster")
                    continue
                vm_count("pattern_candidates")

                v_kind = None
                raw_stop = None
                v_geom: dict | None = None

                # Mẫu BB: Block / Range Build-up Squeeze Break
                for box_len in VOLMAN_BB_WINDOWS:
                    box = bars[i - box_len:i]
                    b_hi, b_lo = max(x.high for x in box), min(x.low for x in box)
                    if not (0.50 * a <= (b_hi - b_lo) <= 2.30 * a):
                        continue
                    barrier = b_hi if sign == 1 else b_lo
                    touches = sum(1 for x in box if (barrier - (x.high if sign == 1 else x.low)) * sign <= 0.25 * a)
                    bu4 = bars[i - 4:i]
                    bu_hi, bu_lo = max(x.high for x in bu4), min(x.low for x in bu4)
                    over = (bar.close - barrier) * sign
                    ema_near = abs((bu_lo if sign == 1 else bu_hi) - e20_v[i - 1]) <= 0.80 * a
                    squeezed = (bu_hi - bu_lo) <= 1.30 * a and (
                        bu_lo >= b_lo + 0.35 * (b_hi - b_lo) if sign == 1 else bu_hi <= b_hi - 0.35 * (b_hi - b_lo)
                    )
                    if touches >= 2 and squeezed and ema_near and 0.06 * a <= over <= 1.20 * a:
                        v_kind = "BB"
                        raw_stop = (min(bu_lo, bar.low) - 0.18 * a) if sign == 1 else (max(bu_hi, bar.high) + 0.18 * a)
                        v_geom = dict(
                            box_start=bars[i - 4].time, box_end=bars[i - 1].time,
                            box_low=round(bu_lo, 5), box_high=round(bu_hi, 5),
                            barrier_start=bars[i - box_len].time, barrier=round(barrier, 5),
                            touches=touches, leg1=None, leg2=None,
                        )
                        break

                # Mẫu PS: Pullback Squeeze trên EMA 20
                if v_kind is None:
                    for sq_len in VOLMAN_PS_WINDOWS:
                        extra = sq_len - 3
                        above_cnt = sum(1 for k in range(i - 14 - extra, i - 3 - extra) if (bars[k].close - e20_v[k]) * sign > 0)
                        had_imp = any(
                            ((bars[k].high if sign == 1 else -bars[k].low) - e20_v[k] * sign) >= 0.85 * a
                            for k in range(i - 12 - extra, i - 2 - extra)
                        )
                        if above_cnt < 7 or not had_imp:
                            continue
                        sq = bars[i - sq_len:i]
                        sq_hi, sq_lo = max(x.high for x in sq), min(x.low for x in sq)
                        small_bars = sum(1 for x in sq if (x.high - x.low) <= 0.95 * a)
                        ema_touch = (
                            (sq_lo <= e20_v[i - 1] + 0.30 * a and sq_lo >= e20_v[i - 1] - 0.50 * a)
                            if sign == 1 else
                            (sq_hi >= e20_v[i - 1] - 0.30 * a and sq_hi <= e20_v[i - 1] + 0.50 * a)
                        )
                        broke_sq = (bar.close - sq_hi) > 0.06 * a if sign == 1 else (sq_lo - bar.close) > 0.06 * a
                        recent_ext = (
                            max(bars[k].high for k in range(i - 12 - extra, i - 2 - extra)) if sign == 1
                            else min(bars[k].low for k in range(i - 12 - extra, i - 2 - extra))
                        )
                        room_or_broke = (
                            ((recent_ext - bar.close) * sign >= 0.40 * a)
                            or ((bar.close - recent_ext) * sign >= 0.05 * a)
                        )
                        if (sq_hi - sq_lo) <= 1.20 * a and small_bars >= sq_len - 1 and ema_touch and broke_sq and room_or_broke:
                            v_kind = "PS"
                            raw_stop = (min(sq_lo, bar.low) - 0.18 * a) if sign == 1 else (max(sq_hi, bar.high) + 0.18 * a)
                            edge_sq = sq_hi if sign == 1 else sq_lo
                            v_geom = dict(
                                box_start=bars[i - sq_len].time, box_end=bars[i - 1].time,
                                box_low=round(sq_lo, 5), box_high=round(sq_hi, 5),
                                barrier_start=bars[i - sq_len].time, barrier=round(edge_sq, 5),
                                touches=small_bars, leg1=None, leg2=None,
                            )
                            break

                # Mẫu SB: Second Break (2-Leg Higher-Low / Lower-High tại EMA 20)
                if v_kind is None:
                    for leg_len in VOLMAN_SB_LEG2_WINDOWS:
                        first_leg = range(i - 11, i - leg_len - 1)
                        second_leg = range(i - leg_len, i)
                        if sign == 1:
                            low1_idx = min(first_leg, key=lambda k: bars[k].low)
                            low1 = bars[low1_idx].low
                            neck = max(bars[k].high for k in range(low1_idx + 1, i))
                            l2_idx = min(second_leg, key=lambda k: bars[k].low)
                            low2 = bars[l2_idx].low
                            trig_sb = max(bars[k].high for k in second_leg)
                            passed = (
                                abs(low1 - e20_v[low1_idx]) <= 0.60 * a
                                and 0.45 * a <= (neck - low1) <= 2.30 * a
                                and low2 >= low1 - 0.06 * a
                                and low2 <= e20_v[i - 1] + 0.35 * a
                                and bar.close > trig_sb + 0.05 * a
                                and sum(1 for k in range(max(0, low1_idx - 7), low1_idx) if bars[k].close > e20_v[k]) >= 4
                            )
                            raw_candidate = min(low2, bar.low) - 0.18 * a
                            box_low, box_high = low2, trig_sb
                        else:
                            hi1_idx = max(first_leg, key=lambda k: bars[k].high)
                            hi1 = bars[hi1_idx].high
                            neck = min(bars[k].low for k in range(hi1_idx + 1, i))
                            h2_idx = max(second_leg, key=lambda k: bars[k].high)
                            hi2 = bars[h2_idx].high
                            trig_sb = min(bars[k].low for k in second_leg)
                            passed = (
                                abs(hi1 - e20_v[hi1_idx]) <= 0.60 * a
                                and 0.45 * a <= (hi1 - neck) <= 2.30 * a
                                and hi2 <= hi1 + 0.06 * a
                                and hi2 >= e20_v[i - 1] - 0.35 * a
                                and bar.close < trig_sb - 0.05 * a
                                and sum(1 for k in range(max(0, hi1_idx - 7), hi1_idx) if bars[k].close < e20_v[k]) >= 4
                            )
                            raw_candidate = max(hi2, bar.high) + 0.18 * a
                            box_low, box_high = trig_sb, hi2
                        if passed:
                            first_idx = low1_idx if sign == 1 else hi1_idx
                            second_idx = l2_idx if sign == 1 else h2_idx
                            first_price = low1 if sign == 1 else hi1
                            second_price = low2 if sign == 1 else hi2
                            v_kind = "SB"
                            raw_stop = raw_candidate
                            v_geom = dict(
                                box_start=bars[i - leg_len].time, box_end=bars[i - 1].time,
                                box_low=round(box_low, 5), box_high=round(box_high, 5),
                                barrier_start=bars[i - leg_len].time, barrier=round(trig_sb, 5),
                                touches=2,
                                leg1=dict(time=bars[first_idx].time, price=round(first_price, 5)),
                                leg2=dict(time=bars[second_idx].time, price=round(second_price, 5)),
                            )
                            break

                # Ứng viên PB: phá đường hồi trật tự về EMA 20 sau một xung lực.
                if v_kind is None and symbol == "XAUUSD" and VOLMAN_PB_ENABLED:
                    if sign == 1:
                        peak_i = max(range(i - 10, i - 3), key=lambda k: bars[k].high)
                        peak = bars[peak_i].high
                        impulse = peak - e20_v[peak_i] >= 0.85 * a and sum(
                            bars[k].close > e20_v[k] for k in range(peak_i - 6, peak_i + 1)
                        ) >= 5
                        anchor = i - 1 if bars[i - 1].high <= peak - 0.25 * a else i - 2
                        slope = (bars[anchor].high - peak) / (anchor - peak_i)
                        def line_at(k: int) -> float:
                            return peak + slope * (k - peak_i)
                        pb_ext = min(bars[k].low for k in range(peak_i + 1, i))
                        barrier = bars[i - 1].high
                        passed_pb = (
                            impulse and slope < -0.04 * a
                            and all(bars[k].close <= line_at(k) + 0.05 * a for k in range(peak_i + 1, i))
                            and e50_v[i - 1] - 0.20 * a <= pb_ext <= e20_v[i - 1] + 0.25 * a
                            and bars[i - 1].high - bars[i - 1].low <= 1.05 * a
                            and 0.08 * a <= bar.close - line_at(i) <= 1.15 * a
                            and bar.close > barrier
                        )
                        raw_pb_stop = min(pb_ext, bar.low) - 0.18 * a
                        box_low = pb_ext
                        box_high = max(bars[k].high for k in range(peak_i + 1, i))
                    else:
                        trough_i = min(range(i - 10, i - 3), key=lambda k: bars[k].low)
                        trough = bars[trough_i].low
                        impulse = e20_v[trough_i] - trough >= 0.85 * a and sum(
                            bars[k].close < e20_v[k] for k in range(trough_i - 6, trough_i + 1)
                        ) >= 5
                        anchor = i - 1 if bars[i - 1].low >= trough + 0.25 * a else i - 2
                        slope = (bars[anchor].low - trough) / (anchor - trough_i)
                        def line_at(k: int) -> float:
                            return trough + slope * (k - trough_i)
                        pb_ext = max(bars[k].high for k in range(trough_i + 1, i))
                        barrier = bars[i - 1].low
                        passed_pb = (
                            impulse and slope > 0.04 * a
                            and all(bars[k].close >= line_at(k) - 0.05 * a for k in range(trough_i + 1, i))
                            and e20_v[i - 1] - 0.25 * a <= pb_ext <= e50_v[i - 1] + 0.20 * a
                            and bars[i - 1].high - bars[i - 1].low <= 1.05 * a
                            and 0.08 * a <= line_at(i) - bar.close <= 1.15 * a
                            and bar.close < barrier
                        )
                        raw_pb_stop = max(pb_ext, bar.high) + 0.18 * a
                        box_low = min(bars[k].low for k in range(trough_i + 1, i))
                        box_high = pb_ext
                        peak_i = trough_i
                    if passed_pb:
                        v_kind, raw_stop = "PB", raw_pb_stop
                        v_geom = dict(
                            box_start=bars[peak_i + 1].time, box_end=bars[i - 1].time,
                            box_low=round(box_low, 5), box_high=round(box_high, 5),
                            barrier_start=bars[i - 1].time, barrier=round(barrier, 5),
                            line_break_price=round(line_at(i), 5),
                            touches=1,
                            leg1=dict(time=bars[peak_i].time,
                                      price=round(bars[peak_i].high if sign == 1 else bars[peak_i].low, 5)),
                            leg2=dict(time=bars[anchor].time,
                                      price=round(bars[anchor].high if sign == 1 else bars[anchor].low, 5)),
                        )

                if v_kind is None or raw_stop is None or v_geom is None:
                    vm_count("pattern_geometry")
                    continue
                vm_count(f"pattern_{v_kind}")

                min_stop = bar.close - sign * 0.95 * a
                stop = min(raw_stop, min_stop) if sign == 1 else max(raw_stop, min_stop)
                risk = (bar.close - stop) * sign
                if risk <= 0:
                    vm_count("invalid_risk")
                    continue
                next_open = bars[i + 1].open
                entry_risk = (next_open - stop) * sign
                if entry_risk <= 0:
                    vm_count("invalid_entry_risk")
                    continue
                target = bar.close + sign * volman_rr * risk
                ahead, ahead_price, plan_zones = _sr_check_and_zones(
                    bars, ctx, d1_swings, step, i, sign, stop, target, min_room=VOLMAN_MIN_ROOM_ATR,
                )
                if ahead < VOLMAN_MIN_ROOM_ATR:
                    vm_count("sr_room")
                    continue
                vm_count("signals")

                v_label = VOLMAN_LABELS[v_kind]
                my_names = list(dict.fromkeys(_pat_vn(c, sign) for c in my_codes))
                signals.append(dict(
                    index=i, sign=sign, sleeve=VOLMAN_SLEEVE, level=v_geom["barrier"],
                    stop=stop, target=target, end=bars[i + 1].time + step,
                    zones=plan_zones,
                    entry_factors=dict(
                        kind="volman_crown",
                        volman=dict(
                            pattern=v_kind,
                            label=v_label,
                            ema20_value=round(e20_v[i], 5),
                            target_rr=volman_rr,
                            entry_gap_atr=round(abs(next_open - bar.close) / a, 2),
                            entry_from_barrier_atr=round((next_open - v_geom["barrier"]) * sign / a, 2),
                            entry_risk_atr=round(entry_risk / a, 2),
                            spread_r=round(sp_sym / entry_risk, 3),
                            **v_geom,
                        ),
                        cluster=dict(
                            start=bars[max(0, i - 4)].time,
                            end=bar.time,
                            with_count=len(my_codes),
                            against_count=len(opp_codes),
                            patterns=my_names,
                            events=pat_events,
                        ),
                        break_candle=dict(
                            time=bar.time,
                            body_atr=round(body / a, 2),
                            range_atr=round(rng / a, 2),
                            wick_price=round(bar.low if sign == 1 else bar.high, 5),
                        ),
                        sr=dict(
                            ahead_atr=round(ahead, 1),
                            ahead_price=round(ahead_price, 5) if ahead_price is not None else None,
                        ),
                        d1_vote=vote,
                    ),
                    meta=dict(
                        volman_kind=v_kind,
                        volman_label=v_label,
                        volman_rr=volman_rr,
                        ema20_val=round(e20_v[i], dec if "dec" in locals() else 5),
                        br_rng_atr=round(rng / a, 2),
                        br_body_atr=round(body / a, 2),
                        entry_gap_atr=round(abs(next_open - bar.close) / a, 2),
                        entry_from_barrier_atr=round((next_open - v_geom["barrier"]) * sign / a, 2),
                        my_pats=my_names,
                        my_cnt=len(my_codes),
                        opp_cnt=len(opp_codes),
                        ahead_atr=round(ahead, 1),
                        d1_vote=vote,
                    ),
                ))

    return sorted(signals, key=lambda s: (s["index"], _SLEEVE_PRIORITY.get(s["sleeve"].key, 99)))


def simulate(
    bars: list[Candle],
    step: int,
    signal: dict,
    stops=None,
    atr=None,
    *,
    stop_ctx: dict | None = None,
    spread: float = ROUND_TRIP_SPREAD,
) -> tuple[dict, int | None]:
    """-> (reference_outcome, chỉ số nến thoát). r đã trừ spread khứ hồi, tính theo SL ban đầu."""
    sign, stop, target = signal["sign"], signal["stop"], signal["target"]
    first = signal["index"] + 1
    empty = dict(r=0, entry_time=None, exit_time=None)
    if first >= len(bars):
        return empty | {"outcome": "unfilled"}, None
    entry = bars[first].open
    risk = (entry - stop) * sign
    if risk <= 0 or (target - entry) * sign <= 0 or bars[first].time >= signal["end"]:
        return empty | {"outcome": "cancelled", "exit_time": bars[first].time}, first
    current, moves = stop, []

    def done(outcome, price, j):
        if outcome == "sl" and moves:
            outcome = "trail"
        return dict(outcome=outcome, r=round(((price - entry) * sign - spread) / risk, 4),
                    entry_time=bars[first].time, exit_time=bars[j].time,
                    entry_price=entry, exit_price=price, stop_moves=moves), j

    opp_cp = None
    same_cp = None
    if stop_ctx is not None:
        opp_cp = stop_ctx["pat_dn"] if sign == 1 else stop_ctx["pat_up"]
        same_cp = stop_ctx["pat_up"] if sign == 1 else stop_ctx["pat_dn"]
    is_volman = getattr(signal.get("sleeve"), "key", None) == VOLMAN_SLEEVE.key
    armed_reason: str | None = None

    for j in range(first, len(bars)):
        bar = bars[j]
        if j > first and (bar.open - current) * sign <= 0:
            return done("sl", bar.open, j)
        if j > first and (bar.open - target) * sign >= 0:
            return done("tp", target, j)
        if (bar.low if sign == 1 else bar.high) * sign <= current * sign:
            return done("sl", current, j)
        if (bar.high if sign == 1 else bar.low) * sign >= target * sign:
            return done("tp", target, j)

        # SL mới có hiệu lực từ nến sau, chỉ siết chặt và phải còn nằm sau giá đóng (không dùng ngưỡng +R).
        candidates: list[tuple[float, str]] = []
        manual = (stops or {}).get(j, {}).get(sign)
        if manual is not None:
            candidates.append((manual, "reversal"))

        if stop_ctx is not None:
            a = stop_ctx["atr"][j]
            rev6 = stop_ctx["rev6"][sign]
            bars_pat5 = sum(1 for k in range(max(first, j - 4), j + 1) if opp_cp[k] or rev6[k])
            f_cluster = bars_pat5 >= 2
            f_pat_now = bool(set(opp_cp[j] or ()) & STRONG_REVERSAL_CODES) or bool(rev6[j])
            # Volman chỉ dời theo cấu trúc giá; gãy TL chung không phải điều kiện của nhánh này.
            f_tl_broke = not is_volman and any(
                k in stop_ctx["broke_tl"][sign] for k in range(max(first, j - 2), j + 1)
            )

            f_sr_reject = False
            f_bos = False
            if f_pat_now and not (f_cluster or f_tl_broke):
                f_sr_reject = _at_resistance(bars, stop_ctx, sign, j)
                if j >= first + 2:
                    prev_ext = (min(bars[k].low for k in range(max(first, j - 4), j)) if sign == 1 else
                                max(bars[k].high for k in range(max(first, j - 4), j)))
                    f_bos = (bar.close < prev_ext) if sign == 1 else (bar.close > prev_ext)

            if f_cluster or f_tl_broke or (f_pat_now and (f_sr_reject or f_bos)):
                tags = []
                if f_cluster:
                    tags.append("cụm mô hình nến")
                if f_tl_broke:
                    tags.append("gãy trendline đỡ")
                if not tags and f_pat_now:
                    tags.append("mô hình + từ chối S/R" if f_sr_reject else "mô hình + phá cấu trúc")
                armed_reason = " · ".join(tags)

            # Giữ trạng thái cảnh báo sau khi đã có dấu hiệu đảo chiều: hễ swing mới xác nhận là kéo SL ngay.
            if armed_reason is not None:
                piv = stop_ctx["piv_lo"][j] if sign == 1 else stop_ctx["piv_hi"][j]
                if piv is not None:
                    new_lv = piv - sign * .1 * a
                    candidates.append((new_lv, armed_reason))
                elif not is_volman:
                    ext5 = (min(bars[k].low for k in range(max(first, j - 4), j + 1)) if sign == 1 else
                            max(bars[k].high for k in range(max(first, j - 4), j + 1)))
                    new_lv = ext5 - sign * .1 * a
                    candidates.append((new_lv, armed_reason))

            # Volman: chỉ dời tipping point sau khi swing hồi mới đã được xác nhận
            # và giá đóng phá cực trị trước nhịp hồi. Không dùng mốc lợi nhuận R.
            if is_volman and j >= first + 4:
                pivot_i = j - 2
                pivot_bar = bars[pivot_i]
                pivot_window = bars[pivot_i - 2:j + 1]
                if sign == 1:
                    pivot_ok = pivot_bar.low <= min(x.low for x in pivot_window)
                    broke_prior = bar.close > max(
                        max(bars[k].high for k in range(first, pivot_i)), bars[pivot_i + 1].high
                    ) + 0.05 * a
                    pivot_price = pivot_bar.low
                else:
                    pivot_ok = pivot_bar.high >= max(x.high for x in pivot_window)
                    broke_prior = bar.close < min(
                        min(bars[k].low for k in range(first, pivot_i)), bars[pivot_i + 1].low
                    ) - 0.05 * a
                    pivot_price = pivot_bar.high
                if pivot_ok and broke_prior:
                    candidates.append((pivot_price - sign * 0.12 * a,
                                       "swing hồi xác nhận + phá cực trị cũ"))

            # Nhánh tiếp diễn thuận chiều (C2): cụm ≥2 nến mang mô hình tiếp diễn mạnh trong 4 nến gần nhất
            # → siết SL sát cực trị 2 nến cuối của cụm tiếp diễn (không dùng ngưỡng +R).
            same_strong = [
                k for k in range(max(first, j - 3), j + 1)
                if set(same_cp[k] or ()) & CONTINUATION_TRAIL_CODES
            ]
            if not is_volman and len(same_strong) >= 2 and j in same_strong:
                lo_i = max(first, j - 1)
                ext2 = (min(bars[k].low for k in range(lo_i, j + 1)) if sign == 1 else
                        max(bars[k].high for k in range(lo_i, j + 1)))
                candidates.append((ext2 - sign * .1 * a, "cụm tiếp diễn thuận chiều"))

            # Nhánh nền Doji + tín hiệu thuận chiều (D-Base): trong 4 nến gần nhất có ≥2 nến Doji/thân nhỏ
            # tạo nền đi ngang kèm ≥2 nến có tín hiệu mô hình thuận chiều → kéo SL sát dưới/trên cụm Doji đó.
            if not is_volman and j >= first + 2:
                win_lo = max(first, j - 3)
                dojis = [k for k in range(win_lo, j + 1) if _is_doji_small(bars[k], a)]
                same_pats = [k for k in range(win_lo, j + 1) if same_cp[k]]
                if len(dojis) >= 2 and len(same_pats) >= 2 and j in same_pats:
                    ext_d = (min(bars[k].low for k in dojis) if sign == 1 else
                             max(bars[k].high for k in dojis))
                    candidates.append((ext_d - sign * .1 * a, "nền doji + tín hiệu thuận chiều"))

        min_step = 0.05 * stop_ctx["atr"][j] if stop_ctx is not None else 0.0
        valid = [(price, why) for price, why in candidates
                 if (price - current) * sign > min_step and (bar.close - price) * sign > 0]
        if valid:
            current, why = max(valid, key=lambda c: c[0] * sign)
            moves.append({"time": bar.time, "price": round(current, 5), "reason": why})
    return dict(outcome="open", r=0, entry_time=bars[first].time, exit_time=None, entry_price=entry,
                stop_moves=moves), None


STATUS = {"open": "tracking", "tp": "target_hit", "sl": "invalidated", "cancelled": "cancelled",
          "trail": "trailing_stop", "unfilled": "confirmed"}


def _plan_copy(sleeve: Sleeve, sign: int, level: float, meta: dict, dec: int, pats: str, ahead_txt: str) -> tuple[str, list[str]]:
    if sleeve.key == "candle-qualified":
        pname = meta.get("pat_name") or pats
        passed = meta.get("pat_passed", 0)
        total = meta.get("pat_total", 0)
        wait = meta.get("pat_wait", 0)
        skipped = meta.get("pat_skipped")
        note = " (ngoài phiên Á/Mỹ)" if skipped == "session" else " (nến kế hồi nhẹ)" if skipped == "confirm" else ""
        conf_txt = "sau nến xác nhận" if wait else "ngay khi đóng nến mô hình"
        reason = f"Mô hình nến đạt {passed}/{total} tiêu chí{note} ({pname}) {conf_txt} tại {level:.{dec}f}."
        extra = [line for line in meta.get("pat_evidence", [])[1:5]]
        evidence = [
            f"Đạt {passed}/{total} tiêu chí mô hình nến{note} ({pname}); vào ngay open nến kế tiếp.",
            *extra,
            "SL đặt ngoài râu mô hình (sàn 1 ATR), TP 3R; dời SL thuần cấu trúc T1+C2+Doji.",
        ]
        return reason, evidence
    if sleeve.key == "volman-crown":
        v_label = meta.get("volman_label", "Squeeze Break")
        v_rr = meta.get("volman_rr", TARGET_RR)
        e20_txt = f"{meta.get('ema20_val', level):.{dec}f}"
        breakout_text = "phá đường hồi" if meta.get("volman_kind") == "PB" else "phá biên nén"
        reason = (
            f"Bob Volman {v_label} tựa EMA 20 ({e20_txt}) {breakout_text} tại {level:.{dec}f} "
            f"thuận xu hướng D1 ({meta.get('d1_vote', 0):+d}/3)."
        )
        evidence = [
            f"Bob Volman ({v_label}) sát EMA 20 @ {e20_txt}: nến phá đóng xác nhận "
            f"(thân {meta.get('br_body_atr', 0):.2f} ATR, biên {meta.get('br_rng_atr', 0):.2f} ATR ≤ 2,1, râu ngược ≤ 30%).",
            f"Cụm 5 nến: {meta.get('my_cnt', 0)} mô hình thuận ({pats}) ≥ {meta.get('opp_cnt', 0)} ngược.",
            f"Đường trống tới vùng cản phía trước: {ahead_txt} (≥ 1,8 ATR); xu hướng D1 ({meta.get('d1_vote', 0):+d}/3).",
            f"Entry tại open nến kế sau xác nhận, cách biên phá {meta.get('entry_from_barrier_atr', 0):+.2f} ATR; "
            f"gap từ close nến tín hiệu {meta.get('entry_gap_atr', 0):.2f} ATR (≤ 0,5 ATR).",
            f"SL dưới/trên Tipping Point cụm nén (sàn 0,95 ATR), TP thích ứng {v_rr:.1f}R; "
            "dời SL khi cấu trúc giá xác nhận điểm vô hiệu mới.",
        ]
        return reason, evidence
    if sleeve.key == "ema-pb":
        ema_len = meta.get("ema_len", 24)
        ema_pat = meta.get("ema_pat") or pats
        reason = (
            f"Giá hồi về EMA {ema_len} (~1D) thuận xu hướng D1 ({meta.get('d1_vote', 0):+d}/3) "
            f"và bật lên bằng {ema_pat} tại {level:.{dec}f}."
        )
        lead = (
            f"Hồi EMA {ema_len} dốc thuận chiều + nến bật {ema_pat} "
            f"(thân {meta.get('br_body_atr', 0):.2f} ATR, biên {meta.get('br_rng_atr', 0):.2f} ATR ≤ 2,4 → không FOMO)."
        )
    elif sleeve.key == "sr-retest":
        touches = meta.get("sr_touches", 3)
        wait = meta.get("sr_wait", 2)
        sr_pat = meta.get("sr_pat") or pats
        reason = (
            f"Retest vùng S/R mạnh ({touches} chạm) vừa phá cách {wait} nến "
            f"và bật {sr_pat} tại {level:.{dec}f}."
        )
        lead = (
            f"Retest mặt ngoài vùng S/R ({touches} chạm · {meta.get('sr_sources', 'S/R')}) "
            f"bằng {sr_pat} (biên {meta.get('br_rng_atr', 0):.2f} ATR ≤ 2,4 → không FOMO)."
        )
    else:
        reason = (
            f"Phá trendline {'kháng cự' if sign == 1 else 'hỗ trợ'} "
            f"({meta.get('tl_touches', 2)} chạm, {meta.get('tl_age', 6)} nến) dứt khoát tại {level:.{dec}f}."
        )
        lead = (
            f"Nến phá dứt khoát (thân {meta.get('br_body_atr', 0):.2f} ATR, "
            f"biên {meta.get('br_rng_atr', 0):.2f} ATR ≤ 2,4 → không FOMO)."
        )
    evidence = [
        lead,
        f"Cụm 5 nến: {meta.get('my_cnt', 1)} mô hình thuận ({pats}) ≥ {meta.get('opp_cnt', 0)} ngược.",
        f"Đường trống tới vùng cản phía trước: {ahead_txt} (≥ 2 ATR); xu hướng D1 ({meta.get('d1_vote', 0):+d}/3).",
        "SL đặt dưới/trên râu nến tín hiệu (+0,25 ATR, sàn 1 ATR), TP 3R; dời SL thuần cấu trúc T1+C2.",
    ]
    return reason, evidence


def _apply_live_bar(outcome: dict, signal: dict, live_bar: Candle, closed_len: int, spread: float) -> dict:
    """Cập nhật tức thời trạng thái SL/TP và R tạm tính của lệnh đã xác nhận theo nến live đang chạy."""
    status_name = outcome["outcome"]
    if status_name not in ("open", "unfilled"):
        return outcome
    sign, target = signal["sign"], signal["target"]
    moves = outcome.get("stop_moves") or []
    if status_name == "unfilled":
        if signal["index"] != closed_len - 1:
            return outcome
        entry = live_bar.open
        risk = (entry - signal["stop"]) * sign
        if risk <= 0 or (target - entry) * sign <= 0 or live_bar.time >= signal["end"]:
            return outcome
        cur_stop = signal["stop"]
        entry_time = live_bar.time
        gap_check = False
    else:
        entry = outcome["entry_price"]
        risk = (entry - signal["stop"]) * sign
        if risk <= 0:
            return outcome
        cur_stop = moves[-1]["price"] if moves else signal["stop"]
        entry_time = outcome["entry_time"]
        gap_check = True

    def finish(kind: str, exit_price: float) -> dict:
        if kind == "sl" and moves:
            kind = "trail"
        return {
            **outcome,
            "outcome": kind,
            "r": round(((exit_price - entry) * sign - spread) / risk, 4),
            "entry_time": entry_time,
            "exit_time": live_bar.time,
            "entry_price": entry,
            "exit_price": exit_price,
            "stop_moves": moves,
        }

    if gap_check and (live_bar.open - cur_stop) * sign <= 0:
        return finish("sl", live_bar.open)
    if gap_check and (live_bar.open - target) * sign >= 0:
        return finish("tp", target)
    if (live_bar.low if sign == 1 else live_bar.high) * sign <= cur_stop * sign:
        return finish("sl", cur_stop)
    if (live_bar.high if sign == 1 else live_bar.low) * sign >= target * sign:
        return finish("tp", target)
    return {
        **outcome,
        "outcome": "open",
        "r": round(((live_bar.close - entry) * sign - spread) / risk, 4),
        "entry_time": entry_time,
        "exit_time": None,
        "entry_price": entry,
        "stop_moves": moves,
    }


def build_plans(bars, symbol, timeframe, source, daily=None, daily_bars=None, live_bar: Candle | None = None) -> list[dict]:
    if not is_price_action_symbol(symbol) or timeframe not in TIMEFRAMES or len(bars) < 22:
        return []
    step = INTERVALS[timeframe]
    spread = spread_for(symbol)
    dec = int(SYMBOL_META.get(symbol, {}).get("decimals", 2))
    if daily is None:
        daily = daily_rows(daily_bars or bars, include_weekends=is_crypto(symbol))
    plans, busy, last_bar, taken = [], {}, {}, set()
    ctx = build_stop_context(bars, timeframe, daily_bars=daily_bars)
    # Nến live chỉ cung cấp giá mở của nến kế để xác nhận entry. Mọi yếu tố
    # phát hiện và cấu trúc vẫn được tính trên các nến đã đóng trong ctx.
    live_delta = live_bar.time - bars[-1].time if live_bar is not None and bars else 0
    valid_next = live_delta == step or (
        step == INTERVALS["4h"] and live_delta == 2 * step
        and bars[-1].time % DAY == 16 * 3600 and live_bar.time % DAY == 0
    ) or (
        step == DAY and 0 < live_delta <= 3 * DAY and live_delta % DAY == 0
    )
    signal_bars = bars + [live_bar] if live_bar is not None and valid_next else bars
    signals = find_signals(signal_bars, step, daily, timeframe=timeframe,
                           daily_bars=daily_bars, ctx=ctx, symbol=symbol)
    for signal in signals:
        i, sign, sleeve = signal["index"], signal["sign"], signal["sleeve"]
        if (sleeve.key, i, sign) in taken:
            continue
        is_open_same = i < busy.get(sleeve.key, 0)
        if is_open_same and i - last_bar.get((sleeve.key, sign), -SAME_SETUP_COOLDOWN_BARS) < SAME_SETUP_COOLDOWN_BARS:
            continue
        outcome, exit_index = simulate(bars, step, signal, stop_ctx=ctx, spread=spread)
        if outcome["outcome"] != "cancelled":
            taken.add((sleeve.key, i, sign))
            last_bar[(sleeve.key, sign)] = i
            next_busy = len(bars) + 1 if exit_index is None else exit_index
            if next_busy > busy.get(sleeve.key, 0):
                busy[sleeve.key] = next_busy
        if live_bar is not None:
            outcome = _apply_live_bar(outcome, signal, live_bar, len(bars), spread)
        bar = bars[i]
        confirmed = signal_bars[i + 1].time if sleeve.key == VOLMAN_SLEEVE.key else bar.time + step
        planned = bar.close
        entry = outcome.get("entry_price") or planned
        risk, reward = abs(entry - signal["stop"]), abs(signal["target"] - entry)
        meta = signal.get("meta") or {}
        pats = ", ".join(meta.get("my_pats", [])[:4]) or "cụm nến thuận"
        ahead_txt = f"{meta['ahead_atr']:.1f} ATR" if meta.get("ahead_atr", 99) < 50 else "thoáng (>10 ATR)"
        reason, evidence = _plan_copy(sleeve, sign, signal["level"], meta, dec, pats, ahead_txt)
        identity = f"{STRATEGY}:{source}:{symbol}:{timeframe}:{bar.time}:{sleeve.key}:{sign}"
        if sleeve.key == "candle-qualified" and meta.get("pat_name"):
            setup_label = f"Nến · {meta['pat_name']}"
        elif sleeve.key == "volman-crown" and meta.get("volman_label"):
            setup_label = f"Volman · {meta['volman_label']}"
        else:
            setup_label = sleeve.label
        plans.append(dict(
            id=identity, event_id=identity, strategy=STRATEGY, version=VERSION,
            symbol=symbol, source=source, timeframe=timeframe, setup=setup_label,
            direction="BUY" if sign == 1 else "SHORT",
            time=bar.time, confirmed_at=confirmed, expires_at=confirmed + step,
            entry=entry, entry_low=entry, entry_high=entry, planned_entry=planned, entry_mode="next_open",
            stop=signal["stop"], targets=[signal["target"]],
            rr=round(reward / risk, 3) if risk else 0,
            net_rr=round((reward - spread) / (risk + spread), 3),
            round_trip_cost_usd_per_oz=spread,
            score=80, eligible=True, gate_failures=[], status=STATUS[outcome["outcome"]],
            exit_policy="swing-structure-trail",
            reason=reason,
            evidence=evidence,
            zones=signal.get("zones") or [],
            entry_factors=signal.get("entry_factors"),
            reference_outcome=outcome,
        ))
    return plans


CLOSED = ("tp", "sl", "trail")


def metrics(trades: list[dict]) -> dict:
    wins = [t["r"] for t in trades if t["r"] > 0]
    loss = -sum(t["r"] for t in trades if t["r"] <= 0)
    total = peak = drawdown = 0.0
    for trade in sorted(trades, key=lambda t: t["exit_time"]):
        total += trade["r"]
        peak = max(peak, total)
        drawdown = max(drawdown, peak - total)
    return {
        "trades": len(trades), "wins": len(wins),
        "win_rate": round(len(wins) / len(trades) * 100, 1) if trades else 0,
        "net_r": round(total, 2),
        "expectancy": round(total / len(trades), 3) if trades else 0,
        "max_drawdown_r": round(drawdown, 2),
        "profit_factor": round(sum(wins) / loss, 2) if loss else None,
        "ambiguous": 0,
    }


def report(plans: list[dict]) -> dict:
    """Báo cáo cho Strategy Lab."""
    trades = [
        {"id": p["id"], "setup": p["setup"], "direction": p["direction"], "entry": p["entry"],
         "stop": p["stop"], "target": p["targets"][0], "score": p["score"], **p["reference_outcome"]}
        for p in plans
    ]
    closed = sorted((t for t in trades if t["outcome"] in CLOSED), key=lambda t: t["exit_time"])
    equity, total = [{"index": 0, "r": 0}], 0.0
    for trade in closed:
        total += trade["r"]
        equity.append({"index": len(equity), "r": round(total, 4)})
    return {
        "execution_model": "swing-trail/3.1.0", "trades": trades, "equity": equity,
        "metrics": metrics(closed),
        "assumptions": [
            "5 nguồn entry độc lập: Phá trendline, Hồi EMA 1D, Retest S/R, Mô hình nến đủ điều kiện, Bob Volman BB/PS/SB/PB trên mọi khung XAUUSD.",
            "Nguồn Volman chạy trên 1m–1d, yêu cầu 12 nến cấu trúc và nến vào đúng khung thời gian, gap mở nến kế ≤0,5 ATR, S/R phía trước ≥1,8 ATR.",
            "Volman dùng SL ngoài cụm nén (sàn 0,95 ATR); TP 1,8R Forex/Chỉ số hoặc 3R nhóm còn lại. Các nguồn cũ giữ ngưỡng riêng.",
            "Volman chỉ dời SL khi swing hồi xác nhận và giá phá cực trị trước, hoặc khi đảo chiều cấu trúc có pivot xác nhận; SL mới có hiệu lực từ nến kế. Không dùng mốc +R.",
            f"Khi cùng nguồn setup đang có lệnh mở vẫn cho phép mở thêm lệnh mới nếu cách tín hiệu cùng chiều trước ≥{SAME_SETUP_COOLDOWN_BARS} nến (tránh trùng 1 nhịp); áp dụng mọi mã & mọi khung 1m–1d",
            f"Đã trừ spread khứ hồi ${ROUND_TRIP_SPREAD:.2f}/oz (vàng) / spread chuẩn từng mã",
        ],
        "fee_bps": 0, "slippage_bps": 0, "holdout": None, "walk_forward": [], "sensitivity": [],
    }


def analyze_gold_breakout(bars, symbol, timeframe, source, full_history, *, daily=None) -> dict:
    from app.analysis.engine import analyze

    legacy = analyze(bars, symbol, timeframe, source, True)
    closed = [b for b in bars if b.closed]
    live_bar = bars[-1] if bars and not bars[-1].closed and (not closed or bars[-1].time > closed[-1].time) else None
    supported = is_price_action_symbol(symbol) and timeframe in TIMEFRAMES
    rows = daily_rows(daily, include_weekends=is_crypto(symbol)) if daily else None
    plans = build_plans(closed, symbol, timeframe, source, rows, daily, live_bar=live_bar) if supported else []
    from app.analysis import trendlines

    trendlines.annotate(plans[-80:] if not full_history else plans, closed, timeframe)
    from app.analysis.smc_forecast import build_smc_forecasts

    forecasts = build_smc_forecasts(closed, symbol, timeframe, daily=daily) if not full_history else []
    summary = legacy["summary"] | {"strategy": STRATEGY, "trade_gate": "experimental"}
    note = TIMEFRAME_NOTES.get(timeframe)
    if note:
        summary["alternative"] = note
    events = legacy["events"]
    return legacy | dict(version=VERSION, execution_model="swing-trail/3.1.0", summary=summary,
                         plans=plans if full_history else plans[-80:],
                         events=events if full_history else events[-120:],
                         forecasts=forecasts)
