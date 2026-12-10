"""Price-action comparison setups for the Gold entry study."""

from collections import deque

from app.analysis.v2 import ema
from app.models import INTERVALS


def price_action_plans(rows, timeframe):
    """Two hypotheses: failed auction at a prior extreme and trend pullback to a reclaimed area."""
    step = INTERVALS[timeframe]
    closes = [bar.close for bar in rows]
    fast, slow = ema(closes, 20), ema(closes, 50)
    tr = deque(maxlen=14)
    for i in range(1, len(rows)):
        b, prev = rows[i], rows[i - 1]
        if i >= 55 and b.time - rows[i - 4].time == 4 * step:
            atr = max(sum(tr) / len(tr), b.close * .00001)
            recent = rows[i - 12:i]
            prior = rows[i - 48:i]
            high, low = max(x.high for x in prior), min(x.low for x in prior)
            short_high, short_low = max(x.high for x in recent), min(x.low for x in recent)
            width = b.high - b.low
            for side in (1, -1):
                body = (b.close - b.open) * side
                location = (b.close - b.low if side == 1 else b.high - b.close) / width if width else 0
                if body < .08 * atr or location < .60:
                    continue
                probe = b.low if side == 1 else b.high
                edge = low if side == 1 else high
                sweep = (probe - edge) * side <= -.08 * atr and (b.close - edge) * side >= .05 * atr
                trend = ((fast[i - 1] - slow[i - 1]) * side > .15 * atr
                         and (slow[i - 1] - slow[i - 6]) * side > .05 * atr)
                base = dict(timeframe=timeframe, direction="BUY" if side == 1 else "SHORT", score=60,
                            time=b.time, confirmed_at=b.time + step, expires_at=b.time + 4 * step,
                            entry=b.close, eligible=True)
                if sweep and high - low >= 2 * atr:
                    yield base | dict(id=f"sweep48:{side}:{b.time}", setup="Sweep range 48",
                                      retest_edge=edge, stop=probe - side * .2 * atr,
                                      targets=[high if side == 1 else low], gate_failures=[])
                pullback = (probe - fast[i - 1]) * side <= .15 * atr and (b.close - fast[i - 1]) * side >= .05 * atr
                preceding_impulse = (recent[0].close - rows[i - 24].close) * side >= atr
                if trend and pullback and preceding_impulse and (probe - slow[i - 1]) * side >= -.2 * atr:
                    stop = (min(probe, short_low) if side == 1 else max(probe, short_high)) - side * .2 * atr
                    yield base | dict(id=f"trendpullback:{side}:{b.time}", setup="Pullback xu hướng",
                                      retest_edge=fast[i - 1], stop=stop, targets=[short_high if side == 1 else short_low],
                                      gate_failures=[])
        tr.append(max(b.high - b.low, abs(b.high - prev.close), abs(b.low - prev.close)))
