export const price = (n: number | null | undefined, decimals?: number) => {
  if (n == null) return "—";
  const d =
    decimals ??
    (Math.abs(n) > 0 && Math.abs(n) < 5
      ? 5
      : Math.abs(n) >= 5 && Math.abs(n) < 30
        ? 3
        : 2);
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: d,
    maximumFractionDigits: d,
  }).format(n);
};
export const compact = (n: number | null | undefined) =>
  n == null
    ? "—"
    : new Intl.NumberFormat("en-US", {
        notation: "compact",
        maximumFractionDigits: 2,
      }).format(n);
export const date = (n: number, full = false) =>
  new Date(n * 1000).toLocaleString("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh",
    day: "2-digit",
    month: "2-digit",
    ...(full ? { year: "numeric" as const } : {}),
    hour: "2-digit",
    minute: "2-digit",
  });
const dayFormat = new Intl.DateTimeFormat("vi-VN", {
  timeZone: "Asia/Ho_Chi_Minh",
  dateStyle: "short",
});
const timeFormat = new Intl.DateTimeFormat("vi-VN", {
  timeZone: "Asia/Ho_Chi_Minh",
  hour: "2-digit",
  minute: "2-digit",
});
export function dateWithinSession(time: number, reference: number): string {
  return dayFormat.format(time * 1000) === dayFormat.format(reference * 1000)
    ? timeFormat.format(time * 1000)
    : date(time);
}
export const statusLabel: Record<string, string> = {
  manual: "Kịch bản chỉnh tay",
  structure_exit: "Đã thoát cấu trúc",
  ambiguous_entry: "Không rõ thứ tự Entry",
  cancelled: "Vô hiệu trước Entry",
  confirmed: "Đã xác nhận",
  watching: "Đang theo dõi",
  expired: "Hết hạn",
  tracking: "Giá đã vào vùng",
  target_hit: "Đã chạm TP1",
  invalidated: "Đã chạm SL",
  ambiguous: "SL/TP cùng nến",
  data_paused: "Tạm dừng · dữ liệu",
};
export const biasLabel: Record<string, string> = {
  bullish: "Nghiêng tăng",
  bearish: "Nghiêng giảm",
  neutral: "Trung tính",
};
export const sourceLabel: Record<string, string> = {
  binance: "Binance Spot",
  deriv: "Deriv Live",
  yahoo: "Yahoo Finance",
  "twelve-data": "Twelve Data",
};
