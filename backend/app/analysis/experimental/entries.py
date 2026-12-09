"""Predeclared causal regime-entry research; never registered in production API."""
from bisect import bisect_right
from app.models import INTERVALS
from app.analysis.engine import atr_at
from app.analysis.v2 import ema, net_geometry

VERSION = "wyckoff-regime/4.0.0-entry-research"
CANDIDATES = ("range_test", "trend_pullback", "regime_hybrid")
HIGHER_SECONDS = {"15m": 3600, "30m": 14400, "1h": 14400, "4h": 86400}


def higher_context(higher_bars, seconds):
    rows = [b for b in (higher_bars or []) if b.closed]
    if any(a.time >= b.time for a, b in zip(rows, rows[1:])):
        raise ValueError("Higher bars must be chronological and unique")
    if not rows:
        return rows, [], [], []
    closes = [b.close for b in rows]
    return rows, [b.time + seconds for b in rows], ema(closes, 20), ema(closes, 50)


def known_higher_bias(context, confirmed_at):
    rows, closes_at, fast, slow = context
    j = bisect_right(closes_at, confirmed_at) - 1
    if j < 54:
        return 0, None
    direction = (1 if rows[j].close >= fast[j] >= slow[j] and slow[j] > slow[j-5]
                 else -1 if rows[j].close <= fast[j] <= slow[j] and slow[j] < slow[j-5]
                 else 0)
    return direction, closes_at[j]


def build_entries(bars, symbol, timeframe, source, candidate, higher_bars=None):
    if candidate not in CANDIDATES:
        raise ValueError("Unsupported predeclared entry candidate")
    rows = [b for b in bars if b.closed]
    if any(a.time >= b.time for a, b in zip(rows, rows[1:])):
        raise ValueError("Bars must be chronological and unique")
    if not rows:
        return dict(plans=[], episodes=[], diagnostics={})
    seconds = INTERVALS[timeframe]
    higher = higher_context(higher_bars, HIGHER_SECONDS.get(timeframe, 86400))
    fast, slow = ema([b.close for b in rows], 20), ema([b.close for b in rows], 50)
    plans, episodes = [], []
    episode = None
    sweep = None
    pullback = None
    cooldown = -1
    counts = dict(range_sweeps=0, range_tests=0, trend_pullbacks=0, trend_confirmations=0,
                  cost_geometry_rejections=0, higher_unavailable_bars=0)

    def emit(i, direction, stop, target, branch, atr, episode_ref=None, higher_at=None):
        b = rows[i]
        sign = direction
        risk = abs(b.close-stop)
        net, cost = net_geometry(b.close, stop, target, 7)
        eligible = ((b.close-stop)*sign > 0 and (target-b.close)*sign > 0
                    and net >= 1.2 and cost <= .75 and target > 0)
        if not eligible:
            counts["cost_geometry_rejections"] += 1
        identifier = f"regime:{candidate}:{branch}:{source}:{symbol}:{timeframe}:{b.time}:{direction}"
        evidence = [f"Frozen candidate={candidate}; branch={branch}",
                    "Price-only evidence; missing Gold volume is not confirmation",
                    "Next-open entry; stop/target/netRR/cost rechecked at that open"]
        if episode_ref:
            evidence.append(f"Frozen range episode={episode_ref['id']}; no EMA alignment required for reversal")
        if higher_at is not None:
            evidence.append(f"Higher candle closed at {higher_at}, known by confirmation {b.time+seconds}")
        plans.append(dict(id=identifier, event_id=identifier, symbol=symbol, timeframe=timeframe,
                          source=source, setup="Spring-Test" if branch=="range" and sign==1 else
                          "UT-Test" if branch=="range" else "LPS-pullback" if sign==1 else "LPSY-pullback",
                          direction="BUY" if sign==1 else "SHORT", entry=b.close,
                          entry_low=b.close, entry_high=b.close, stop=stop, targets=[target],
                          rr=round((target-b.close)*sign/risk, 6) if risk else 0,
                          net_rr=round(net, 6), cost_risk=round(cost, 6),
                          confirmed_at=b.time+seconds, time=b.time, expires_at=b.time+4*seconds,
                          eligible=eligible, score=75, status="confirmed" if eligible else "watching",
                          entry_mode="next_open", entry_cost_bps=7, min_net_rr=1.2, max_cost_risk=.75,
                          exit_signals=[], exit_policy="fixed-tp-sl", strategy="regime-entry-research",
                          version=VERSION, reason=f"Research only: {branch} causal confirmation",
                          evidence=evidence, branch=branch,
                          range_id=episode_ref["id"] if episode_ref else None,
                          range_low=episode_ref["low"] if episode_ref else None,
                          range_high=episode_ref["high"] if episode_ref else None,
                          higher_closed_at=higher_at, signal_atr=atr))

    for i in range(55, len(rows)):
        b, prev = rows[i], rows[i-1]
        atr = max(atr_at(rows, i-1), b.close*.00001)
        if episode:
            outside = b.close < episode["low"]-.5*atr or b.close > episode["high"]+.5*atr
            episode["outside"] = episode["outside"]+1 if outside else 0
            if i-episode["index"] >= 48 or episode["outside"] >= 2:
                episode["ended_at"] = b.time+seconds
                episode = None
                sweep = None
        if episode is None:
            prior = rows[i-48:i]
            path = sum(abs(y.close-x.close) for x, y in zip(prior, prior[1:]))
            efficiency = abs(prior[-1].close-prior[0].close)/path if path else 0
            low = sorted(x.low for x in prior)[int(len(prior)*.1)]
            high = sorted(x.high for x in prior)[int(len(prior)*.9)]
            occupancy = sum(low <= x.close <= high for x in prior)/len(prior)
            if efficiency <= .30 and 3*atr <= high-low <= 12*atr and occupancy >= .7:
                episode = dict(id=f"range:{timeframe}:{b.time}", index=i, start=b.time,
                               low=low, high=high, outside=0, ended_at=None)
                episodes.append(episode)
        if episode and candidate != "trend_pullback":
            if sweep:
                invalid = (b.low < sweep["extreme"] if sweep["direction"]==1 else b.high > sweep["extreme"])
                if i-sweep["index"] > 6 or invalid:
                    sweep = None
            if sweep and 1 <= i-sweep["index"] <= 6:
                sign = sweep["direction"]
                near = b.low <= episode["low"]+atr if sign==1 else b.high >= episode["high"]-atr
                confirm = b.close > prev.high if sign==1 else b.close < prev.low
                if near and confirm:
                    stop = min(b.low, sweep["extreme"])-.2*atr if sign==1 else max(b.high, sweep["extreme"])+.2*atr
                    target = episode["high"] if sign==1 else episode["low"]
                    emit(i, sign, stop, target, "range", atr, episode_ref=episode)
                    counts["range_tests"] += 1
                    sweep = None
            if sweep is None:
                buy = b.low < episode["low"]-.1*atr and episode["low"] <= b.close <= episode["high"]
                short = b.high > episode["high"]+.1*atr and episode["low"] <= b.close <= episode["high"]
                if buy != short:
                    sweep = dict(index=i, direction=1 if buy else -1, extreme=b.low if buy else b.high)
                    counts["range_sweeps"] += 1
        if candidate == "range_test" or (candidate=="regime_hybrid" and episode):
            pullback = None
            continue
        higher_bias, higher_at = known_higher_bias(higher, b.time+seconds)
        if higher_at is None:
            counts["higher_unavailable_bars"] += 1
        own = (1 if b.close >= fast[i] >= slow[i] and slow[i] > slow[i-5]
               else -1 if b.close <= fast[i] <= slow[i] and slow[i] < slow[i-5] else 0)
        direction = own if own == higher_bias else 0
        if not direction or i < cooldown:
            pullback = None
            continue
        if pullback and (pullback["direction"] != direction or i-pullback["index"] > 4):
            pullback = None
        if pullback:
            pullback["extreme"] = min(pullback["extreme"], b.low) if direction==1 else max(pullback["extreme"], b.high)
            confirm = (b.close > prev.high and b.close > b.open if direction==1
                       else b.close < prev.low and b.close < b.open)
            if i > pullback["index"] and confirm and abs(b.close-b.open) >= .2*atr:
                stop = min(pullback["extreme"]-.2*atr, b.close-1.25*atr) if direction==1 else max(pullback["extreme"]+.2*atr, b.close+1.25*atr)
                target = b.close+direction*3*abs(b.close-stop)
                emit(i, direction, stop, target, "trend", atr, higher_at=higher_at)
                counts["trend_confirmations"] += 1
                pullback = None
                cooldown = i+5
                continue
        touch = b.low <= fast[i] if direction==1 else b.high >= fast[i]
        if pullback is None and touch:
            pullback = dict(index=i, direction=direction, extreme=b.low if direction==1 else b.high)
            counts["trend_pullbacks"] += 1
    return dict(plans=plans, episodes=episodes, diagnostics=counts)
