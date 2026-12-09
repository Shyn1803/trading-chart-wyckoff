import type { Plan } from "./types";

export type Tone = "profit" | "loss" | "entry" | "warning" | "neutral";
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
    ].includes(p.status) ||
      (p.status === "watching" && lastTime >= p.expires_at))
  );
}
export function planEndTime(p: Plan, lastTime: number): number | null {
  if (!planEnded(p, lastTime)) return null;
  if (p.status === "expired" || p.status === "watching") return p.expires_at;
  return p.reference_outcome?.exit_time ?? null;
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
  if (!p.eligible || p.status === "watching")
    return {
      ...empty,
      title: "Chỉ theo dõi",
      action:
        "Chưa có tín hiệu vào lệnh. Điều kiện R:R, điểm số hoặc khoảng SL chưa đạt.",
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
        title: "Đang mở theo giá tham chiếu",
        action:
          "Chốt toàn bộ tại TP1; cắt lỗ tại SL. Chưa có nến đóng xác nhận thoát.",
      };
    case "confirmed":
      return {
        ...result,
        title: "Chờ giá chạm Entry",
        action:
          "Chưa vào theo giá tham chiếu. Chờ chạm Entry trước hạn; chỉ sau đó mới theo dõi TP / SL.",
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
          "Cấu trúc bị vô hiệu trước khi giá chạm Entry. Không có vị thế tham chiếu.",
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
          label: "ENTRY / THOÁT ?",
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
        label: p.direction === "BUY" ? "BUY" : "SELL",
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
            ? "CHỐT TP1"
            : p.status === "invalidated"
              ? "CẮT SL"
              : "THỨ TỰ ?",
        tone: l.tone,
        entry: false,
      });
    return markers;
  });
}
