"""Experimental structure-exit candidates; decisions retain causal event times."""
from app.analysis.policy import POLICY


def build_exit_signals(plan: dict, events: list[dict], seconds: int) -> list[dict]:
    buy = plan["direction"] == "BUY"
    opposite = "bearish" if buy else "bullish"
    kinds = {"UT", "UTAD", "SOW", "LPSY"} if buy else {"Spring", "SOS", "LPS"}
    rejection = {"UT", "UTAD"} if buy else {"Spring"}
    breakout, retest = ("SOW", "LPSY") if buy else ("SOS", "LPS")
    known, recent_rejections, signals = {}, [], []
    for e in sorted(events, key=lambda e: (e["confirmed_at"], e["id"])):
        if (e["direction"] != opposite or e["kind"] not in kinds
                or e.get("structure_score", e["score"]) < POLICY.exit_structure_min_score or e["time"] < plan["confirmed_at"]):
            continue
        support = None
        if e["kind"] == breakout:
            for earlier in reversed(recent_rejections):
                age = e["time"] - earlier["time"]
                if age > POLICY.exit_pair_intervals * seconds:
                    break
                if age > 0 and earlier["confirmed_at"] <= e["time"]:
                    support = earlier
                    break
        elif e["kind"] == retest:
            parent = known.get(e.get("parent_id"))
            if parent and parent["kind"] == breakout and parent["confirmed_at"] <= e["time"]:
                support = parent
        action = "exit" if support else "warn"
        reason = (f"{support['kind']} → {e['kind']} ngược hướng, xác nhận trên nến đóng"
                  if support else f"{e['kind']} ngược hướng; chưa đủ cặp xác nhận để thoát")
        price_only = not e.get("volume_confirmed", False) or (support is not None and not support.get("volume_confirmed", False))
        if price_only:
            reason += " · cấu trúc giá, không có xác nhận volume"
        signals.append(dict(event_id=e["id"], kind=e["kind"], time=e["time"],
                            confirmed_at=e["confirmed_at"], action=action, reason=reason,
                            supporting_time=support["time"] if support else None,
                            score_basis="price_structure" if "structure_score" in e else "legacy_score", volume_confirmed=not price_only,
                            confirming_ids=[support["id"], e["id"]] if support else [e["id"]]))
        known[e["id"]] = e
        if e["kind"] in rejection:
            recent_rejections.append(e)
    return signals


def after_entry(signal: dict, entry_time: int) -> bool:
    return (signal["time"] >= entry_time and signal["confirmed_at"] > entry_time
            and (signal["action"] != "exit" or signal["supporting_time"] >= entry_time))
