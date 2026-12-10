"""Reference-price simulation, next-bar entries, no claims of actual fills."""

from bisect import bisect_left

from app.models import Candle, INTERVALS
from app.analysis.exits import after_entry

SIMULATOR_VERSION = "reference-fill/1.1.0"
STOP_ENTRY_VERSION = "reference-stop-fill/1.0.0"


def simulate_plan(
    plan: dict, bars: list[Candle], fee_bps: float = 5, slippage_bps: float = 2,
    *, closed_times: list[int] | None = None,
) -> dict:
    version = STOP_ENTRY_VERSION if plan.get("entry_mode") == "stop_trigger" else SIMULATOR_VERSION
    return _simulate_plan(plan, bars, fee_bps, slippage_bps, closed_times) | {"execution_model": version}


def _simulate_plan(
    plan: dict, bars: list[Candle], fee_bps: float, slippage_bps: float,
    closed_times: list[int] | None,
) -> dict:
    if closed_times is None:
        bars = [b for b in bars if b.closed and b.time >= plan["confirmed_at"]]
        first = 0
    else:
        first = bisect_left(closed_times, plan["confirmed_at"])
    filled = False
    entry_time = None
    buy = plan["direction"] == "BUY"
    sign = 1 if buy else -1
    entry, stop, target = plan["entry"], plan["stop"], plan["targets"][0]
    risk = abs(entry - stop)
    round_trip_cost = plan.get("round_trip_cost_usd_per_oz")
    shared = plan.get("shared_exit_signals")
    signals = shared if shared is not None else sorted(plan.get("exit_signals", []), key=lambda s: (s["confirmed_at"], s["event_id"]))
    signal_start = bisect_left(signals, plan["confirmed_at"], key=lambda s: s["time"]) if shared is not None else 0
    next_signal = signal_start
    seconds = INTERVALS.get(plan.get("timeframe", "1m"), 60)

    def finish(result):
        if entry_time is not None:
            cutoff = result.get("exit_time")
            if cutoff is None:
                cutoff = bars[-1].time + seconds if first < len(bars) else 0
            warnings = []
            for i in range(signal_start, len(signals)):
                s = signals[i]
                if s["confirmed_at"] > cutoff:
                    break
                if s["time"] < entry_time or s["confirmed_at"] <= entry_time:
                    continue
                if not after_entry(s, entry_time):
                    s = s | {"action": "warn", "confirming_ids": [s["event_id"]],
                             "supporting_time": None,
                             "reason": f"{s['kind']} ngược hướng; sự kiện hỗ trợ có trước Entry, chưa đủ điều kiện thoát"}
                warnings.append(s)
            if warnings:
                result["warning_signal"] = next((s for s in warnings if s["action"] == "exit"), warnings[-1])
        return result

    def resolved(outcome, exit_price, exit_time, signal=None):
        gross = (exit_price - entry) * sign / risk
        costs = (round_trip_cost if round_trip_cost is not None else
                 (entry + exit_price) * (fee_bps + slippage_bps) / 10000) / risk
        result = dict(outcome=outcome, r=round(gross-costs, 4), entry_time=entry_time,
                      exit_time=exit_time, entry_price=entry, exit_price=exit_price)
        if signal:
            result["exit_signal"] = signal
        return finish(result)
    if risk <= 0:
        return {"outcome": "unfilled", "r": 0, "entry_time": None, "exit_time": None}
    for i in range(first, len(bars)):
        b = bars[i]
        newly_filled = False
        if not filled:
            if b.time >= plan["expires_at"]:
                break
            mode = plan.get("entry_mode")
            if mode in ("next_open", "stop_trigger"):
                actual = b.open
                if mode == "stop_trigger":
                    boundary = plan.get("pending_invalidation_price")
                    if (b.open - stop) * sign <= 0 or (boundary is not None and (b.open - boundary) * sign < 0):
                        return dict(outcome="cancelled", r=0, entry_time=None, exit_time=b.time,
                                    cancel_reason="Opening quote invalidated setup before stop entry")
                    reached = b.high >= entry if buy else b.low <= entry
                    touched_sl = b.low <= stop if buy else b.high >= stop
                    if not reached:
                        if touched_sl or (boundary is not None and (b.close - boundary) * sign < 0):
                            return dict(outcome="cancelled", r=0, entry_time=None, exit_time=b.time,
                                        cancel_reason="Stop reached before entry trigger")
                        continue
                    actual = max(entry, b.open) if buy else min(entry, b.open)
                    if actual != b.open and touched_sl:
                        return dict(outcome="ambiguous_entry", r=0, entry_time=None, exit_time=b.time,
                                    cancel_reason="OHLC cannot order stop entry and protective stop")
                modeled_rate = plan.get("entry_cost_bps", fee_bps + slippage_bps) / 10000
                stop_cost = round_trip_cost if round_trip_cost is not None else (actual + stop) * modeled_rate
                target_cost = round_trip_cost if round_trip_cost is not None else (actual + target) * modeled_rate
                net_risk=abs(actual-stop)+stop_cost
                net_reward=(target-actual)*sign-target_cost
                cost_r=stop_cost/max(abs(actual-stop),1e-12)
                if ((actual-stop)*sign<=0 or (target-actual)*sign<=0 or net_risk<=0
                        or net_reward/net_risk<plan.get("min_net_rr",1.5) or cost_r>plan.get("max_cost_risk",float("inf"))):
                    return {"outcome":"cancelled","r":0,"entry_time":None,"exit_time":b.time,"cancel_reason":"Reference fill fails stop/target/netRR/cost gate"}
                obstacle = plan.get("entry_room_target")
                if obstacle is not None and ((obstacle-actual)*sign-target_cost)/net_risk < plan["min_entry_room_rr"]:
                    return dict(outcome="cancelled", r=0, entry_time=None, exit_time=b.time,
                                cancel_reason="Reference fill fails first obstacle room")
                entry=actual;risk=abs(entry-stop)
                filled,entry_time=True,b.time;newly_filled=True
            elif mode == "retest_limit":
                if (b.open - stop) * sign <= 0:
                    return dict(outcome="cancelled", r=0, entry_time=None, exit_time=b.time,
                                cancel_reason="Opening quote invalidated retest limit")
                if (b.low if buy else b.high) * sign > entry * sign:
                    continue
                # Use the limit as the reference even when the opening quote is more favorable.
                filled, entry_time, newly_filled = True, b.time, True
            elif (b.open <= stop if buy else b.open >= stop):
                # The opening quote is known to precede every later Entry retouch.
                # A broken pending setup must not become an uncertain filled trade.
                return {"outcome": "cancelled", "r": 0, "entry_time": None,
                        "exit_time": b.time, "cancel_reason": "Opening quote invalidated setup before Entry"}
            elif b.low <= entry <= b.high:
                filled, entry_time = True, b.time
                newly_filled = True
            else:
                if b.low <= stop if buy else b.high >= stop:
                    return {
                        "outcome": "cancelled",
                        "r": 0,
                        "entry_time": None,
                        "exit_time": b.time,
                    }
                continue
        sl = b.low <= stop if buy else b.high >= stop
        tp = b.high >= target if buy else b.low <= target
        if not newly_filled:
            open_sl = b.open <= stop if buy else b.open >= stop
            open_tp = b.open >= target if buy else b.open <= target
            if open_sl:
                return resolved("sl", min(stop, b.open) if buy else max(stop, b.open), b.time)
            if open_tp:
                return resolved("tp", target, b.time)
            while next_signal < len(signals) and signals[next_signal]["confirmed_at"] <= b.time:
                decision = signals[next_signal]
                next_signal += 1
                if decision["action"] == "exit" and after_entry(decision, entry_time):
                    return resolved("structure_exit", b.open, b.time, decision)
        if newly_filled and plan.get("entry_mode") == "retest_limit" and (b.open - entry) * sign > 0:
            # After an intrabar limit touch, SL lies past the fill. TP might have
            # happened before the fill; require a later bar to realize it.
            tp = False
        if newly_filled and plan.get("entry_mode") not in ("stop_trigger", "retest_limit") and b.open != entry and (sl or tp):
            # OHLC cannot tell whether the extreme preceded the first entry touch.
            # Exclude this unknowable fill path from performance metrics.
            return finish({
                "outcome": "ambiguous_entry",
                "r": 0,
                "entry_time": entry_time,
                "exit_time": b.time,
                "entry_price": entry,
                "exit_price": None,
            })
        if sl or tp:
            outcome = "ambiguous" if sl and tp else "sl" if sl else "tp"
            exit_price = (
                (min(stop, b.open) if buy else max(stop, b.open)) if sl else target
            )
            return resolved(outcome, exit_price, b.time)
    return finish({
        "outcome": "open" if filled else "unfilled",
        "r": 0,
        "entry_time": entry_time,
        "exit_time": None,
        **({"entry_price":entry} if filled else {}),
    })


def run_backtest(
    plans: list[dict],
    bars: list[Candle],
    fee_bps: float,
    slippage_bps: float,
    min_score: int,
) -> dict:
    bars = [b for b in bars if b.closed]
    closed_times = [b.time for b in bars]
    trades, equity = [], [{"index": 0, "r": 0}]
    total = peak = drawdown = 0
    busy_until = 0
    for p in sorted(plans, key=lambda p: (p["confirmed_at"], p["id"])):
        if (
            not p["eligible"]
            or p["score"] < min_score
            or p["confirmed_at"] < busy_until
        ):
            continue
        result = simulate_plan(p, bars, fee_bps, slippage_bps, closed_times=closed_times)
        trade = {
            "id": p["id"],
            "setup": p["setup"],
            "direction": p["direction"],
            "entry": result.get("entry_price",p["entry"]),
            "stop": p["stop"],
            "target": p["targets"][0],
            "score": p["score"],
            **result,
        }
        trades.append(trade)
        # A pending plan reserves the slot from confirmation, regardless of whether
        # future data eventually fills it. This makes past selection prefix invariant.
        if result["exit_time"] is not None:
            busy_until = result["exit_time"] + 1
        elif result["entry_time"] is not None:
            busy_until = 2**62
        else:
            busy_until = p["expires_at"]
        if result["outcome"] in ("tp", "sl", "ambiguous", "structure_exit"):
            total += result["r"]
            peak = max(peak, total)
            drawdown = max(drawdown, peak - total)
            equity.append({"index": len(equity), "r": round(total, 4)})
    closed = [t for t in trades if t["outcome"] in ("tp", "sl", "ambiguous", "structure_exit")]
    wins = [t for t in closed if t["r"] > 0]
    losses = [t for t in closed if t["r"] <= 0]
    loss_sum = abs(sum(t["r"] for t in losses))
    fixed_spreads = {p["round_trip_cost_usd_per_oz"] for p in plans if "round_trip_cost_usd_per_oz" in p}
    return {
        "execution_model": STOP_ENTRY_VERSION if any(p.get("entry_mode") == "stop_trigger" for p in plans) else SIMULATOR_VERSION,
        "trades": trades,
        "equity": equity,
        "metrics": {
            "trades": len(closed),
            "wins": len(wins),
            "win_rate": round(len(wins) / len(closed) * 100, 1) if closed else 0,
            "net_r": round(total, 2),
            "expectancy": round(total / len(closed), 3) if closed else 0,
            "max_drawdown_r": round(drawdown, 2),
            "profit_factor": round(sum(t["r"] for t in wins) / loss_sum, 2)
            if loss_sum
            else None,
            "ambiguous": sum(t["outcome"] == "ambiguous" for t in closed),
            "ambiguous_entry": sum(t["outcome"] == "ambiguous_entry" for t in trades),
        },
        "assumptions": [
            "Thoát cấu trúc thử nghiệm: cặp ngược hướng sau Entry, xác nhận nến đóng, thoát tại open nến tiếp theo; gap SL/TP tại open ưu tiên trước",
            "Mô phỏng TP1 / SL hoặc thoát cấu trúc, một vị thế tham chiếu tại một thời điểm",
            "Một kế hoạch chờ hoặc đang mở từ lúc xác nhận; kế hoạch khác bị bỏ qua trong thời gian đó",
            "Entry và SL/TP cùng nến với open khác Entry: không xác định thứ tự, loại khỏi chỉ số hiệu quả",
            ("Stop-entry LPS/LPSY; hết hạn sau 3 nến. Giá gap dùng open bất lợi; nến chạm cả entry và SL không rõ thứ tự được loại."
             if any(p.get("entry_mode") == "stop_trigger" for p in plans) else
             "V2 vào open nến tiếp theo; kiểm tra lại phía SL/TP, R:R sau phí và chi phí/rủi ro; hết hạn sau 3 nến"
             if any(p.get("entry_mode") == "next_open" for p in plans) else
             "Không vào trước nến kế tiếp; giá phải giao mức Entry tham chiếu, hết hạn sau 12 nến"),
            "Gap xuyên SL sau khi vào: dùng giá mở cửa xấu hơn; cấu trúc vỡ trước Entry: hủy kế hoạch",
            "SL và TP cùng nến: không rõ thứ tự, tính SL trước",
            (f"Spread khứ hồi cố định ${next(iter(fixed_spreads)):.2f}/oz; kết quả tổng là trong mẫu."
             if len(fixed_spreads) == 1 else
             "Phí và trượt giá tính hai chiều; báo cáo tổng là trong mẫu, xem holdout/walk-forward riêng"),
        ],
        "fee_bps": fee_bps,
        "slippage_bps": slippage_bps,
    }
