"""Gold 15m/30m preview with causal breakout acceptance and stop entries."""

from app.analysis.backtest import SIMULATOR_VERSION, STOP_ENTRY_VERSION, simulate_plan
from app.analysis.engine import analyze, atr_at
from app.analysis.exits import build_exit_signals
from app.analysis.v2 import build_retest_plans
from app.analysis.gold_entry import GoldEntryChecks, LABELS, PROFILES, STRATEGY as ENTRY_STRATEGY, VERSION as ENTRY_VERSION
from app.models import INTERVALS

STRATEGY = "confirmed-retest"
VERSION = "wyckoff-confirmed-retest/1.0.0-preview"
GOLD_STRATEGY = "gold-retest"
GOLD_VERSION = "gold-retest/1.0.0"
ROUND_TRIP_SPREAD = .26
MIN_RR = {"15m": 2.0, "30m": 1.5}
GOLD_MIN_RR = 2.0
STATUS = {"open": "tracking", "tp": "target_hit", "sl": "invalidated", "cancelled": "cancelled",
          "ambiguous": "ambiguous", "ambiguous_entry": "ambiguous_entry", "structure_exit": "structure_exit"}


def price_geometry(entry, stop, target, cost):
    risk = abs(entry - stop)
    return ((abs(target - entry) - cost) / (risk + cost) if risk + cost else 0,
            cost / risk if risk else float("inf"))


def confirmation(bars, parent_index, retest_index, edge, direction, breakout_atr):
    intermediate = bars[parent_index + 1:retest_index]
    distances = [(bar.close - edge) * direction for bar in intermediate]
    return sum(distance > 0 for distance in distances) >= 2 and all(
        distance >= -.1 * breakout_atr for distance in distances
    )


def prepare_plans(bars, events, symbol, timeframe, source, *, minimum_rr, cost=ROUND_TRIP_SPREAD,
                  acceptance=True, trigger=True, entry_filters=None):
    """Hold V2 SL, TP and exit rules fixed while varying only entry and cost gates."""
    index = {b.time: i for i, b in enumerate(bars)}
    by_id = {event["id"]: event for event in events}
    entry_checks = GoldEntryChecks(bars, timeframe) if entry_filters is not None else None
    for original in build_retest_plans(bars, events, symbol, timeframe, source):
        retest_event = by_id[original["event_id"]]
        i = index[original["time"]]
        bar = bars[i]
        atr = max(atr_at(bars, i - 1), bar.close * .00001)
        buy = original["direction"] == "BUY"
        direction = 1 if buy else -1
        stop, target = original["stop"], original["targets"][0]
        entry = original["entry"]
        failures = [failure for failure in original["gate_failures"] if failure in ("trend", "score", "geometry")]
        evidence = [row for row in original["evidence"] if not row.startswith(("R:R dự kiến", "Vào tại open"))]
        pending_invalidation = None
        mode = "next_open"
        if original["setup"] in ("LPS", "LPSY"):
            parent = by_id[retest_event["parent_id"]]
            j = index[parent["time"]]
            edge = parent["range_high"] if buy else parent["range_low"]
            breakout_atr = max(atr_at(bars, j - 1), bars[j].close * .00001)
            if acceptance:
                if not confirmation(bars, j, i, edge, direction, breakout_atr):
                    failures.append("breakout_acceptance")
                pending_invalidation = edge - direction * .1 * breakout_atr
                evidence.append("Cần hai nến trung gian đóng ngoài biên và giữ vùng đến khi retest.")
            if trigger:
                width = bar.high - bar.low
                tail = bar.high - bar.close if buy else bar.close - bar.low
                if width < atr or tail > width / 3 or (bar.close - bar.open) * direction <= 0:
                    failures.append("trigger_candle")
                mode = "stop_trigger"
                entry = bar.high + .01 if buy else bar.low - .01
                evidence.append("Stop-entry cách cực trị nến retest 0,01 USD. Hết hạn sau 3 nến.")
        risk = (entry - stop) * direction
        reward = (target - entry) * direction
        ratio, cost_risk = price_geometry(entry, stop, target, cost)
        if (risk <= 0 or reward <= 0) and "geometry" not in failures:
            failures.append("geometry")
        if ratio < minimum_rr:
            failures.append("net_rr")
        if cost_risk > .25:
            failures.append("cost_risk")
        if risk > 5 * atr:
            failures.append("stop_atr")
        labels = {"trend": "xu hướng EMA", "score": "điểm tín hiệu", "geometry": "vị trí Entry/SL/TP",
                  "breakout_acceptance": "giữ vùng sau breakout", "trigger_candle": "nến kích hoạt",
                  "net_rr": "R:R sau spread", "cost_risk": "spread trên rủi ro", "stop_atr": "độ rộng SL"}
        room_guard = {}
        if entry_checks is not None:
            parent = by_id[retest_event["parent_id"]]
            entry_failures, entry_evidence, obstacle = entry_checks.apply(
                original | {"round_trip_cost_usd_per_oz": cost}, parent, index[parent["time"]], i
            )
            failures.extend(failure for failure in entry_failures if failure in entry_filters)
            evidence.extend(entry_evidence)
            labels.update(LABELS)
            if "entry_room" in entry_filters and obstacle is not None:
                room_guard = {"entry_room_target": obstacle, "min_entry_room_rr": entry_checks.profile.room_rr}
        yield original | dict(id=f"confirmed:{original['event_id']}", strategy=STRATEGY, version=VERSION,
                              entry=entry, entry_low=entry, entry_high=entry, entry_mode=mode,
                              volume_available=retest_event.get("volume_available"),
                              volume_confirmed=retest_event.get("volume_confirmed", False),
                              pending_invalidation_price=pending_invalidation, min_net_rr=minimum_rr,
                              round_trip_cost_usd_per_oz=cost, rr=round(reward / risk, 3) if risk > 0 else 0,
                              net_rr=round(ratio, 3), cost_risk=round(cost_risk, 3) if risk > 0 else None,
                              eligible=not failures, status="watching" if failures else "confirmed",
                              gate_failures=failures, evidence=evidence + [f"Spread khứ hồi ${cost:.2f}/oz. R:R tối thiểu {minimum_rr:g}."],
                              reason="Chưa đạt " + ", ".join(labels[f] for f in failures) if failures else
                              "Chờ stop-entry qua cực trị nến xác nhận" if mode == "stop_trigger" else "Chờ open nến sau") | room_guard


def analyze_confirmed_retest(bars, symbol, timeframe, source, full_history, *, focused=False, entry_preview=False):
    legacy = analyze(bars, symbol, timeframe, source, True)
    closed = [bar for bar in bars if bar.closed]
    events = legacy["events"]
    strategy = ENTRY_STRATEGY if entry_preview else GOLD_STRATEGY if focused else STRATEGY
    version = ENTRY_VERSION if entry_preview else GOLD_VERSION if focused else VERSION
    supported = symbol == "XAUUSD" and timeframe in (PROFILES if entry_preview else INTERVALS if focused else MIN_RR)
    plans = list(prepare_plans(closed, events, symbol, timeframe, source,
                               minimum_rr=GOLD_MIN_RR if focused else MIN_RR[timeframe],
                               acceptance=not focused, trigger=not focused,
                               entry_filters=LABELS if entry_preview else None)) if supported else []
    for plan in plans:
        if focused:
            plan.update(id=f"{strategy}:{plan['event_id']}", strategy=strategy, version=version)
        if not plan["eligible"]:
            continue
        plan["exit_signals"] = build_exit_signals(plan, events, INTERVALS[timeframe])
        outcome = simulate_plan(plan, closed)
        status = outcome["outcome"]
        plan["status"] = STATUS.get(status, "expired" if closed[-1].time >= plan["expires_at"] else "confirmed")
        plan["reference_outcome"] = outcome
        plan["planned_entry"] = plan["entry"]
        if outcome.get("entry_price") is not None:
            actual = outcome["entry_price"]
            plan.update(entry=actual, entry_low=actual, entry_high=actual)
            ratio, cost_risk = price_geometry(actual, plan["stop"], plan["targets"][0], ROUND_TRIP_SPREAD)
            plan.update(rr=round(abs(plan["targets"][0] - actual) / abs(actual - plan["stop"]), 3),
                        net_rr=round(ratio, 3), cost_risk=round(cost_risk, 3))
        if status == "cancelled":
            plan["reason"] = ("Giá mở cửa thu hẹp khoảng trống tới vùng cản."
                              if outcome.get("cancel_reason") == "Reference fill fails first obstacle room" else
                              "Giá đã vô hiệu kịch bản trước khi khớp hoặc không còn đạt R:R sau spread.")
    summary = legacy["summary"] | {"strategy": strategy, "trade_gate": "experimental"}
    if not supported:
        summary["alternative"] = ("Gold Entry thử nghiệm hỗ trợ 1m, 5m, 15m, 1h và 4h." if entry_preview else
                                  "Chọn khung Gold được hỗ trợ để xem kế hoạch vào lệnh." if focused else
                                  "Bản xác nhận breakout chỉ có kịch bản cho Gold 15m và 30m.")
    return legacy | dict(version=version, execution_model=SIMULATOR_VERSION if focused else STOP_ENTRY_VERSION,
                         summary=summary,
                         plans=plans if full_history else plans[-80:], events=events if full_history else events[-120:])
