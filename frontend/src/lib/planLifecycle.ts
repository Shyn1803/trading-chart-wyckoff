import type { Plan } from "./types";
import { isGoldStrategy } from "./types";

export type Tone = "profit" | "loss" | "entry" | "warning" | "neutral";
export function chartTargets(plan: Plan): number[] {
  return isGoldStrategy(plan.strategy) ? plan.targets.slice(0, 1) : plan.targets;
}

export function applyPlanLevels(
  plan: Plan,
  levels: { entry?: number; stop?: number; target0?: number },
): Plan | null {
  const next: Plan = {
    ...plan,
    targets: [...chartTargets(plan)],
    manual: true,
  };
  if (levels.entry !== undefined) {
    if (!Number.isFinite(levels.entry)) return null;
    const delta = levels.entry - next.entry;
    next.entry = levels.entry;
    next.entry_low += delta;
    next.entry_high += delta;
  }
  if (levels.stop !== undefined) {
    if (!Number.isFinite(levels.stop)) return null;
    next.stop = levels.stop;
  }
  if (levels.target0 !== undefined) {
    if (!Number.isFinite(levels.target0)) return null;
    next.targets[0] = levels.target0;
  }
  return finalizeEditedPlan(next);
}

export function applyPlanEdit(plan: Plan, field: string, value: number): Plan | null {
  if (!Number.isFinite(value)) return null;
  if (field === "entry") return applyPlanLevels(plan, { entry: value });
  if (field === "stop") return applyPlanLevels(plan, { stop: value });
  if (field === "target0") return applyPlanLevels(plan, { target0: value });
  const next: Plan = {
    ...plan,
    targets: [...chartTargets(plan)],
    manual: true,
  };
  if (field.startsWith("target")) {
    next.targets[Number(field.slice(6))] = value;
  }
  return finalizeEditedPlan(next);
}

function finalizeEditedPlan(next: Plan): Plan | null {
  const sign = next.direction === "BUY" ? 1 : -1;
  if (
    (next.entry - next.stop) * sign <= 0 ||
    next.targets.some(
      (t, i) =>
        (t - next.entry) * sign <= 0 ||
        (i > 0 && (t - next.targets[i - 1]) * sign < 0),
    )
  )
    return null;
  const reward = (next.targets[0] - next.entry) * sign;
  const risk = Math.abs(next.entry - next.stop);
  next.rr = reward / risk;
  if (isGoldStrategy(next.strategy)) {
    const spread = next.round_trip_cost_usd_per_oz ?? 0;
    next.net_rr = (reward - spread) / (risk + spread);
  }
  return next;
}

export function planEnded(p: Plan, lastTime: number): boolean {
  return (
    !p.manual &&
    p.status !== "manual" &&
    ([
      "target_hit",
      "invalidated",
      "ambiguous",
      "ambiguous_entry",
      "cancelled",
      "expired",
      "structure_exit",
      "time_exit",
      "trailing_stop",
    ].includes(p.status) ||
      (p.status === "watching" && lastTime >= p.expires_at))
  );
}
export function planEndTime(p: Plan, lastTime: number): number | null {
  if (!planEnded(p, lastTime)) return null;
  if (p.status === "expired" || p.status === "watching") return p.expires_at;
  return p.reference_outcome?.exit_time ?? null;
}
function movedText(o: Plan["reference_outcome"]) {
  const moves = o?.stop_moves ?? [];
  const last = moves[moves.length - 1];
  return last ? `Dấu hiệu đảo chiều: SL đã dời ${moves.length} lần, mức mới nhất ${last.price.toFixed(2)}.` : "";
}
export function lifecycle(p: Plan) {
  const empty = {
    entryTime: null,
    exitTime: null,
    exitPrice: null,
    cancelledTime: null as number | null,
    uncertainTime: null as number | null,
    tone: "neutral" as Tone,
  };
  if (p.manual || p.status === "manual")
    return {
      ...empty,
      title: "Kịch bản chỉnh tay",
      action: "Chưa đánh giá lại điểm vào / thoát của phương án này.",
    };
  if (p.strategy === "candle-pattern")
    return { ...empty, title: p.context ?? "Mô hình nến", action: p.reason };
  if (!p.eligible || p.status === "watching")
    return {
      ...empty,
      title: "Chỉ theo dõi",
      action:
        p.strategy === "retest-v2" || p.strategy === "confirmed-retest" || isGoldStrategy(p.strategy)
          ? p.reason
          : "Chưa có tín hiệu vào lệnh. Điều kiện R:R, điểm số hoặc khoảng SL chưa đạt.",
    };
  const o = p.reference_outcome;
  const result = {
    ...empty,
    entryTime: o?.entry_time ?? null,
    exitTime: o?.exit_time ?? null,
    exitPrice: o?.exit_price ?? null,
    tone: "entry" as Tone,
  };
  switch (p.status) {
    case "structure_exit":
      return {
        ...result,
        tone: "warning" as Tone,
        title: "Đã thoát sớm · cấu trúc ngược",
        action: `${o?.exit_signal?.reason ?? "Cặp sự kiện ngược hướng được xác nhận"}. Thoát tham chiếu tại giá mở cửa nến kế tiếp, trước TP1 / SL.`,
      };
    case "trailing_stop":
      return {
        ...result,
        tone: ((o?.r ?? 0) > 0 ? "profit" : "loss") as Tone,
        title: "Chạm SL đã dời",
        action: `${movedText(o)} Đóng ${(o?.r ?? 0) > 0 ? "lãi +" : "lỗ "}${(o?.r ?? 0).toFixed(2)}R.`,
      };
    case "time_exit":
      return {
        ...result,
        tone: ((o?.r ?? 0) > 0 ? "profit" : "loss") as Tone,
        title: "Đã đóng theo giờ",
        action: `Đóng tại giá cuối phiên, chưa chạm TP1 hay SL (${(o?.r ?? 0) > 0 ? "+" : ""}${(o?.r ?? 0).toFixed(2)}R).`,
      };
    case "target_hit":
      return {
        ...result,
        tone: "profit" as Tone,
        title: "Đã chốt TP1",
        action: "Đã kết thúc kịch bản tại TP1. Không dùng Entry cũ để vào mới.",
      };
    case "invalidated":
      return {
        ...result,
        tone: "loss" as Tone,
        title: "Đã cắt SL",
        action:
          "Đã kết thúc kịch bản tại Stop Loss; gap có thể cho giá thoát xấu hơn mức SL.",
      };
    case "ambiguous":
      return {
        ...result,
        tone: "warning" as Tone,
        title: "Không rõ thứ tự SL / TP",
        action:
          "Cùng nến chạm cả SL và TP1. Mô phỏng bảo thủ tính SL trước, không khẳng định điểm chốt thực tế.",
      };
    case "ambiguous_entry":
      return {
        ...empty,
        uncertainTime: o?.exit_time ?? o?.entry_time ?? null,
        tone: "warning" as Tone,
        title: "Không rõ thứ tự Entry / thoát",
        action:
          "Entry và SL/TP1 cùng nến; không xác định thứ tự. Loại khỏi chỉ số hiệu quả.",
      };
    case "tracking":
      return {
        ...result,
        title: o?.warning_signal
          ? "Đang mở · cảnh báo cấu trúc"
          : "Đang mở theo giá tham chiếu",
        action: o?.warning_signal
          ? `${o.warning_signal.reason}. ${o.warning_signal.action === "exit" ? "Đã xác nhận gợi ý thoát; chờ nến tiếp theo để ghi giá thoát tham chiếu." : "Cảnh báo chưa phải điểm thoát."}`
          : p.exit_policy === "reversal-trail"
            ? `Theo dõi TP1 / SL, không đóng theo giờ. ${o?.stop_moves?.length ? movedText(o) : "SL chưa dời."}`
          : p.entry_factors?.volman?.breakeven_after_close_r
            ? `Theo dõi TP1 / SL; dời SL theo cấu trúc hoặc về hòa vốn sau khi nến đóng đạt ${p.entry_factors.volman.breakeven_after_close_r.toFixed(1).replace(".", ",")}R. ${o?.stop_moves?.length ? movedText(o) : "SL chưa dời."}`
          : p.exit_policy
            ? "Theo dõi TP1 / SL và cặp cấu trúc ngược để gợi ý thoát sớm."
            : "Chốt toàn bộ tại TP1; cắt lỗ tại SL. Chưa có nến đóng xác nhận thoát.",
      };
    case "confirmed":
      if (p.entry_mode === "stop_trigger")
        return { ...result, title: "Chờ kích hoạt stop-entry", action: "Giá cần vượt cực trị nến retest trước khi hết hạn hoặc bị vô hiệu." };
      return {
        ...result,
        title:
          p.entry_mode === "next_open"
            ? "Chờ open nến kế tiếp"
            : "Chờ giá chạm Entry",
        action:
          p.entry_mode === "next_open"
            ? "Entry dự kiến; ghi giá open nến kế tiếp khi nến đã đóng. Hủy nếu gap làm phía SL/TP, R:R sau phí hoặc chi phí/rủi ro không đạt."
            : "Chưa vào theo giá tham chiếu. Chờ chạm Entry trước hạn; chỉ sau đó mới theo dõi TP / SL.",
      };
    case "expired":
      return {
        ...empty,
        tone: "warning" as Tone,
        title: "Hết hạn · chưa vào",
        action:
          "Không có Entry trước hạn. Không có điểm chốt cho kịch bản này.",
      };
    case "cancelled":
      return {
        ...empty,
        cancelledTime: result.exitTime,
        tone: "warning" as Tone,
        title: "Hủy trước Entry",
        action:
          p.entry_mode === "next_open" || p.entry_mode === "stop_trigger"
            ? p.reason
            : "Cấu trúc bị vô hiệu trước khi giá chạm Entry. Không có vị thế tham chiếu.",
      };
    default:
      return {
        ...empty,
        title: "Chưa có kết quả tham chiếu",
        action: "Không đủ dữ liệu để kết luận điểm vào / thoát.",
      };
  }
}

export interface TradeMarker {
  plan: Plan;
  time: number;
  price: number | null;
  label: string;
  tone: Tone;
  entry: boolean;
  /** Dấu DỜI: mức SL trước khi dời. */
  from?: number;
  why?: "pinbar" | "reversal" | "volume";
}
export function tradeMarkers(plans: Plan[]): TradeMarker[] {
  return plans.flatMap<TradeMarker>((p) => {
    const l = lifecycle(p);
    if (l.uncertainTime)
      return [
        {
          plan: p,
          time: l.uncertainTime,
          price: null,
          label: "?",
          tone: "warning",
          entry: false,
        },
      ];
    if (!l.entryTime) return [];
    const markers: TradeMarker[] = [
      {
        plan: p,
        time: l.entryTime,
        price: p.entry,
        label: p.direction === "BUY" ? "B" : "S",
        tone: "entry",
        entry: true,
      },
    ];
    if (l.exitTime)
      markers.push({
        plan: p,
        time: l.exitTime,
        price: l.exitPrice,
        label:
          p.status === "target_hit"
            ? "TP1"
            : p.status === "invalidated"
              ? "SL"
              : p.status === "structure_exit"
                ? p.direction === "BUY"
                  ? "XL"
                  : "XS"
                : p.status === "time_exit"
                  ? "TG"
                  : p.status === "trailing_stop"
                  ? "SL"
                  : "?",
        tone: l.tone,
        entry: false,
      });
    let from = p.stop;
    for (const move of p.reference_outcome?.stop_moves ?? []) {
      markers.push({ plan: p, time: move.time, price: move.price, from, why: move.reason, label: "DỜI", tone: "warning", entry: false });
      from = move.price;
    }
    const warning = p.reference_outcome?.warning_signal;
    if (warning && warning.time !== l.exitTime)
      markers.push({
        plan: p,
        time: warning.time,
        price: null,
        label: "W",
        tone: "warning",
        entry: false,
      });
    return markers;
  });
}
