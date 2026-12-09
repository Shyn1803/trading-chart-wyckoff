export const price = (n: number | null | undefined) =>
  n == null
    ? "—"
    : new Intl.NumberFormat("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(n);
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
  deriv: "Deriv · XAU/USD",
  "twelve-data": "Twelve Data",
};
