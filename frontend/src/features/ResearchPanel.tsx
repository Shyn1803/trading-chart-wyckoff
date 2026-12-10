import { useState } from "react";
import { FlaskConical, LoaderCircle, Play } from "lucide-react";
import { api } from "../lib/api";
import type { BacktestReport, Strategy, SymbolCode } from "../lib/types";
import { isGoldStrategy } from "../lib/types";
import { date, price } from "../lib/format";
import { ResearchValidation } from "./ResearchValidation";
import { AlgorithmValidation } from "./AlgorithmValidation";

export function ResearchPanel({
  symbol,
  timeframe,
  strategy,
  minScore,
  onToast,
}: {
  symbol: SymbolCode;
  timeframe: string;
  strategy: Strategy;
  minScore: number;
  onToast: (s: string) => void;
}) {
  const [fee, setFee] = useState(5),
    [slippage, setSlippage] = useState(2),
    [busy, setBusy] = useState(false),
    [report, setReport] = useState<BacktestReport | null>(null);
  async function run() {
    setBusy(true);
    try {
      setReport(
        await api<BacktestReport>("/backtest", {
          method: "POST",
          body: JSON.stringify({
            symbol,
            timeframe,
            strategy,
            fee_bps: fee,
            slippage_bps: slippage,
            min_score: minScore,
          }),
        }),
      );
    } catch (e) {
      onToast((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const values = report?.equity.map((x) => x.r) ?? [],
    min = Math.min(0, ...values),
    max = Math.max(1, ...values),
    span = max - min;
  const points = values
    .map(
      (v, i) =>
        `${20 + (i / Math.max(1, values.length - 1)) * 500},${105 - ((v - min) / span) * 85}`,
    )
    .join(" ");
  return (
    <div className="research-panel" data-testid="research-panel">
      <AlgorithmValidation strategy={strategy} />
      <div className="research-toolbar">
        <div>
          <FlaskConical size={16} />
          <b>Strategy Lab</b>
          <span className="muted small">
            {strategy === "gold-entry" ? "Gold Entry thử nghiệm · " : ""}{strategy === "gold-breakout" ? "TP/SL + đóng theo giờ · tối đa 4 lệnh song song" : "TP/SL + thoát cấu trúc · một vị thế"}
          </span>
        </div>
        <div>
          {strategy === "confirmed-retest" || isGoldStrategy(strategy) ? (
            <span className="muted small">Spread tham chiếu $0,26/oz khứ hồi</span>
          ) : <>
          <label>
            Phí / chiều{" "}
            <input
              aria-label="Phí backtest"
              type="number"
              min="0"
              max="100"
              value={fee}
              onChange={(e) => setFee(Number(e.target.value))}
            />
            <span>bps</span>
          </label>
          <label>
            Trượt giá{" "}
            <input
              aria-label="Trượt giá backtest"
              type="number"
              min="0"
              max="100"
              value={slippage}
              onChange={(e) => setSlippage(Number(e.target.value))}
            />
            <span>bps</span>
          </label>
          </>}
          <button className="primary-button" onClick={run} disabled={busy}>
            {busy ? (
              <LoaderCircle className="spin" size={13} />
            ) : (
              <Play size={13} />
            )}
            Chạy backtest
          </button>
        </div>
      </div>
      {report ? (
        <>
          <div className="research-results">
            <div className="metric-grid">
              {[
                ["Giao dịch", report.metrics.trades],
                ["Win rate", `${report.metrics.win_rate}%`],
                ["Net return", `${report.metrics.net_r} R`],
                ["Max drawdown", `${report.metrics.max_drawdown_r} R`],
                ["Expectancy", `${report.metrics.expectancy} R`],
                ["Profit factor", report.metrics.profit_factor ?? "—"],
              ].map(([label, value]) => (
                <div className="metric" key={label}>
                  <span>{label}</span>
                  <strong className="mono">{value}</strong>
                </div>
              ))}
            </div>
            <svg
              className="equity-chart"
              viewBox="0 0 540 125"
              role="img"
              aria-label="Đường vốn backtest theo R"
            >
              <line
                x1="20"
                x2="520"
                y1={105 - ((0 - min) / span) * 85}
                y2={105 - ((0 - min) / span) * 85}
                stroke="var(--border)"
                strokeDasharray="4 4"
              />
              <polyline
                fill="none"
                stroke="#70ddba"
                strokeWidth="2"
                points={points}
              />
              <text x="20" y="122" fill="var(--muted)" fontSize="9">
                {date(report.from)} → {date(report.to)}
              </text>
            </svg>
          </div>
          <p className="research-scope">
            {report.scope} · {report.bars} nến · {report.source} ·{" "}
            {report.symbol} {report.timeframe} · SL/TP cùng nến:{" "}
            {report.metrics.ambiguous}
          </p>
          <details className="assumptions">
            <summary>Giả định và giới hạn mô phỏng</summary>
            <ul>
              {report.assumptions.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
          </details>
          <ResearchValidation report={report} />
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Setup</th>
                  <th>Hướng</th>
                  <th>Entry</th>
                  <th>Kết quả</th>
                  <th>R sau phí</th>
                  <th>Thời gian</th>
                </tr>
              </thead>
              <tbody>
                {report.trades
                  .slice(-30)
                  .reverse()
                  .map((t) => (
                    <tr key={t.id}>
                      <td>{t.setup}</td>
                      <td
                        className={
                          t.direction === "BUY" ? "bullish" : "bearish"
                        }
                      >
                        {t.direction}
                      </td>
                      <td className="mono">{price(t.entry)}</td>
                      <td>
                        {
                          (
                            {
                              tp: "Chạm TP1",
                              structure_exit: "Thoát cấu trúc",
                              sl: "Chạm SL",
                              ambiguous: "Không rõ thứ tự",
                              open: "Đang mở",
                              unfilled: "Chưa vào",
                              cancelled: "Vô hiệu trước Entry",
                              ambiguous_entry: "Không rõ Entry/thoát",
                            } as Record<string, string>
                          )[t.outcome]
                        }
                      </td>
                      <td
                        className={`mono ${t.r >= 0 ? "bullish" : "bearish"}`}
                      >
                        {t.r.toFixed(2)} R
                      </td>
                      <td className="mono muted">
                        {t.entry_time ? date(t.entry_time) : "—"}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <div className="research-empty">
          <FlaskConical size={28} />
          <div>
            <b>Kiểm chứng cấu trúc bằng dữ liệu thật</b>
            <p>
              Chạy quy tắc trên cửa sổ đang tải, tính phí và trượt giá. Kết quả
              trong mẫu không đảm bảo hiệu quả tương lai.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
