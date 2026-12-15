"""Trendline theo từng đoạn xu hướng, chỉ dùng nến đã đóng.

Hỗ trợ nối đáy thấp nhất của đoạn với một đáy cao hơn; kháng cự nối đỉnh cao
nhất với một đỉnh thấp hơn. Đường sống tới khi có nến đóng xuyên qua quá
0,2 ATR. Đường bị bỏ xa (đáy/đỉnh mới cách nó hơn FAR ATR) thì ngừng ở đó để
nhường chỗ cho đường mới của đoạn xu hướng đang chạy.
"""

from app.analysis.gold_breakout import atr_series
from app.models import Candle, INTERVALS, is_price_action_symbol

PIVOT = 3  # đỉnh/đáy cao/thấp nhất trong ±3 nến
RECENT = 8  # số swing gần nhất được xét làm điểm neo
FAR = 3.0  # ATR
SIDES = {"support": 1, "resistance": -1}


def pivots(bars: list[Candle]) -> tuple[list[int], list[int]]:
    highs, lows = [], []
    for j in range(PIVOT, len(bars) - PIVOT):
        window = bars[j - PIVOT:j + PIVOT + 1]
        if bars[j].high >= max(b.high for b in window):
            highs.append(j)
        if bars[j].low <= min(b.low for b in window):
            lows.append(j)
    return highs, lows


def segments(bars: list[Candle], atr: list[float], sign: int) -> list[dict]:
    """Các đường theo thứ tự thời gian (sign=1 hỗ trợ, -1 kháng cự).

    formed: nến mà tại đó đường được biết; broke: nến đóng xuyên (None nếu còn);
    retired: nến đường bị bỏ vì giá đã đi quá xa;
    touches: chỉ số nến tại đó mỗi lần chạm được xác nhận.
    """
    points = pivots(bars)[1 if sign == 1 else 0]
    price = (lambda j: bars[j].low) if sign == 1 else (lambda j: bars[j].high)
    confirmed = {j + PIVOT: j for j in points}
    found, active, known = [], None, []

    def value(line, j):
        return line["start_price"] + line["slope"] * (j - line["first"])

    for i, bar in enumerate(bars):
        if active:
            c_gap = (bar.close - value(active, i)) * sign
            w_gap = (price(i) - value(active, i)) * sign
            if c_gap < -.2 * atr[i]:
                active["broke"] = i
                # Đường mới không được neo vào trước điểm neo của đường vừa gãy.
                known = [j for j in known if j > active["first"]]
                active = None
            elif (
                w_gap < -.05 * atr[i]
                and i > active["first"] + PIVOT
                and (price(i) - active["start_price"]) * sign > 0
            ):
                new_slope = (price(i) - active["start_price"]) / (i - active["first"])
                if all(
                    (price(k) - active["start_price"] - new_slope * (k - active["first"])) * sign >= -.05 * atr[k]
                    for k in range(active["first"], i + 1)
                ):
                    active["slope"] = new_slope
                    if i not in active["touches"]:
                        active["touches"].append(i)
        j = confirmed.get(i)
        if j is None:
            continue
        if active:
            gap = (price(j) - value(active, j)) * sign
            if abs(gap) <= .2 * atr[i]:
                active["touches"].append(i)
            elif gap > FAR * atr[i]:
                active["retired"] = i
                known = [k for k in known if k > active["first"]]
                active = None
        if not active:
            candidates = []
            for first in known[-RECENT:]:
                if j - first < 2 * PIVOT or (price(j) - price(first)) * sign <= 0:
                    continue
                slope = (price(j) - price(first)) / (j - first)
                if all((bars[k].close - price(first) - slope * (k - first)) * sign >= -.2 * atr[k]
                       for k in range(first, i + 1)):
                    candidates.append((price(first) * sign, first, slope))
            if candidates:
                _, first, slope = min(candidates)
                for k in range(first + 1, i + 1):
                    if (
                        (price(k) - price(first) - slope * (k - first)) * sign < -.05 * atr[k]
                        and (price(k) - price(first)) * sign > 0
                    ):
                        cand_s = (price(k) - price(first)) / (k - first)
                        if all(
                            (price(m) - price(first) - cand_s * (m - first)) * sign >= -.05 * atr[m]
                            for m in range(first, i + 1)
                        ):
                            slope = cand_s
                active = dict(first=first, start_price=price(first), slope=slope, formed=i, broke=None,
                              retired=None, touches=[first, i])
                found.append(active)
        known.append(j)
    return found


def _prepare(bars: list[Candle], timeframe: str):
    atr = atr_series(bars, max(1, 56 * 900 // INTERVALS[timeframe]))
    return atr, {side: segments(bars, atr, sign) for side, sign in SIDES.items()}


def _visual_slope(bars: list[Candle], line: dict, end: int, sign: int) -> float:
    """Nắn độ dốc về mép râu ngoài cùng trong đoạn [first..end] để đường vẽ không cắt qua nến."""
    first = line["first"]
    start_price = line["start_price"]
    slope = line["slope"]
    broke = line["broke"] is not None
    limit = end if broke else end + 1
    wick = (lambda j: bars[j].low) if sign == 1 else (lambda j: bars[j].high)
    for k in range(first + 1, limit):
        s_k = (wick(k) - start_price) / (k - first)
        if s_k * sign <= 0 or (s_k - slope) * sign >= 0:
            continue
        if broke and (bars[end].close - (start_price + s_k * (end - first))) * sign >= 0:
            continue
        slope = s_k
    return slope


def detect(bars: list[Candle], symbol: str, timeframe: str) -> list[dict]:
    """Mọi đường trong cửa sổ nến, để vẽ lên chart."""
    bars = [b for b in bars if b.closed]
    if not is_price_action_symbol(symbol) or len(bars) < 4 * PIVOT:
        return []
    _, lines = _prepare(bars, timeframe)
    result = []
    for side, items in lines.items():
        sign = SIDES[side]
        for line in items:
            stop = line["broke"] if line["broke"] is not None else line["retired"]
            end = stop if stop is not None else len(bars) - 1
            slope = _visual_slope(bars, line, end, sign)
            result.append(dict(
                side=side, start=bars[line["first"]].time, start_price=line["start_price"],
                formed=bars[line["formed"]].time, end=bars[end].time,
                end_price=line["start_price"] + slope * (end - line["first"]),
                touches=len(line["touches"]), broken=line["broke"] is not None, active=stop is None,
            ))
    return result


def annotate(plans: list[dict], bars: list[Candle], timeframe: str) -> None:
    """Ghi trạng thái trendline tại thời điểm tín hiệu; chỉ để tham khảo, không lọc lệnh."""
    if not plans or len(bars) < 4 * PIVOT:
        return
    atr, lines = _prepare(bars, timeframe)
    index = {bar.time: i for i, bar in enumerate(bars)}
    for plan in plans:
        i = index.get(plan["time"])
        if i is None:
            continue
        sign = 1 if plan["direction"] == "BUY" else -1
        close = bars[i].close
        notes, own = [], None
        for side, direction in SIDES.items():
            for line in lines[side]:
                if (line["formed"] > i or (line["broke"] is not None and line["broke"] < i)
                        or (line["retired"] is not None and line["retired"] <= i)):
                    continue
                value = line["start_price"] + line["slope"] * (i - line["first"])
                touches = sum(at <= i for at in line["touches"])
                if direction == sign and line["broke"] != i:
                    own = touches
                elif direction != sign and line["broke"] == i:
                    notes.append("Nến tín hiệu đồng thời phá trendline ngược hướng.")
                elif direction != sign and 0 < (value - close) * sign <= atr[i]:
                    notes.append(f"Có trendline cản ngay phía trước ({value:.2f}).")
        notes.insert(0, f"Thuận trendline {'hỗ trợ' if sign == 1 else 'kháng cự'} ({own} lần chạm)."
                     if own else "Không có trendline cùng hướng đỡ lệnh.")
        plan["evidence"] = plan["evidence"] + notes + ["Trendline chỉ để tham khảo, không dùng để lọc lệnh."]


FLAT = .05  # ATR mỗi nến: đổi chưa tới 1 ATR sau 20 nến thì coi là đi ngang


def shape(bars: list[Candle], symbol: str, timeframe: str) -> dict | None:
    """Mô hình tạo bởi hai cạnh qua các đỉnh và đáy gần nhất; chỉ để đọc chart."""
    bars = [b for b in bars if b.closed]
    if not is_price_action_symbol(symbol) or len(bars) < 4 * PIVOT:
        return None
    atr = atr_series(bars, max(1, 56 * 900 // INTERVALS[timeframe]))
    highs, lows = pivots(bars)
    last = len(bars) - 1
    edges = []
    for points, attr, sign in ((highs, "high", -1), (lows, "low", 1)):
        recent = [j for j in points[-3:] if j >= last - 80]
        if len(recent) < 2:
            return None
        first, end = recent[0], recent[-1]
        start = getattr(bars[first], attr)
        slope = (getattr(bars[end], attr) - start) / (end - first)
        if any((bars[k].close - start - slope * (k - first)) * sign < -.2 * atr[last] for k in range(first, last + 1)):
            return None
        edges.append((slope / atr[last], first, start, slope))
    top, bottom = (dict(start=bars[first].time, start_price=start, end=bars[last].time,
                        end_price=start + slope * (last - first))
                   for _, first, start, slope in edges)
    if top["end_price"] <= bottom["end_price"]:
        return None
    upper, lower = edges[0][0], edges[1][0]
    flat_up, flat_low = abs(upper) <= FLAT, abs(lower) <= FLAT
    if flat_up and lower > FLAT:
        name = "Tam giác tăng"
    elif flat_low and upper < -FLAT:
        name = "Tam giác giảm"
    elif upper < -FLAT and lower > FLAT:
        name = "Tam giác cân"
    elif upper > FLAT and lower > FLAT:
        name = "Nêm tăng" if lower - upper > FLAT / 2 else "Kênh tăng"
    elif upper < -FLAT and lower < -FLAT:
        name = "Nêm giảm" if lower - upper > FLAT / 2 else "Kênh giảm"
    elif flat_up and flat_low:
        name = "Hộp đi ngang"
    else:
        name = "Mô hình mở rộng"
    return {"name": name, "upper": top, "lower": bottom}
