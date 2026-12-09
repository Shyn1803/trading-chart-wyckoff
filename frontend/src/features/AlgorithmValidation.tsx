import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Strategy } from "../lib/types";

interface Receipt {
  engine: string;
  validation: null | {
    raw_bars: number;
    datasets: number;
    candidates: number;
    calendar_splits: Record<string, number[]>;
    baseline_final: { trades: number; net_r: number; expectancy: number };
    promotion: { promote: boolean; production: string };
  };
}

export function AlgorithmValidation({
  strategy = "legacy",
}: {
  strategy?: Strategy;
}) {
  const [data, setData] = useState<Receipt | null>(null);
  useEffect(() => {
    let dead = false;
    api<Receipt>("/algorithm")
      .then((r) => {
        if (!dead) setData(r);
      })
      .catch(() => {});
    return () => {
      dead = true;
    };
  }, []);
  const v = data?.validation;
  if (!v) return null;
  const day = (t: number) => new Date(t * 1000).toISOString().slice(0, 10);
  return (
    <details
      className="algorithm-validation"
      data-testid="algorithm-validation"
    >
      <summary>
        {strategy !== "legacy" && "Hồ sơ V1 tham chiếu · "}
        {v.promotion.promote
          ? "Đã qua điều kiện kiểm định đã công bố"
          : "Thuật toán thử nghiệm · chưa có lợi thế được kiểm chứng"}
        <span>
          {v.raw_bars.toLocaleString("en-US")} nến thật · {v.datasets} bộ dữ
          liệu
        </span>
      </summary>
      {strategy === "retest-v2" && (
        <p>
          V2 là bản retest thử nghiệm, chưa đạt kiểm định lợi nhuận đa khung.
          Các số bên dưới thuộc V1.{" "}
          <a
            href="https://github.com/Shyn1803/trading-chart-wyckoff/blob/main/docs/verification/algorithm-v2.md"
            target="_blank"
            rel="noreferrer"
          >
            Xem so sánh V1/V2 và các giai đoạn lỗ ↗
          </a>
        </p>
      )}
      <p>
        BTC / Gold · 15m / 1h / 4h · {v.candidates} cấu hình được khai báo
        trước. Giữ {v.promotion.production}; chưa chọn lại tham số từ kết quả
        ngoài mẫu.
      </p>
      <p>
        Giai đoạn cuối {day(v.calendar_splits.final[0])} →{" "}
        {day(v.calendar_splits.final[1])} UTC: bản mặc định{" "}
        {v.baseline_final.trades} giao dịch tham chiếu, tổng{" "}
        {v.baseline_final.net_r.toFixed(2)}R sau phí; trung bình{" "}
        {v.baseline_final.expectancy.toFixed(3)}R/lệnh. Các khung dùng chung nến
        nên mẫu có tương quan; tổng R này không phải lợi nhuận danh mục thực.
      </p>
      <a
        href="https://github.com/Shyn1803/trading-chart-wyckoff/blob/main/docs/verification/multi-data-study.md"
        target="_blank"
        rel="noreferrer"
      >
        Đọc phương pháp, kết quả và giới hạn ↗
      </a>
    </details>
  );
}
