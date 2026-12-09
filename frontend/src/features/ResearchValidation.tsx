import { useState } from "react";
import type { BacktestReport } from "../lib/types";
import { date } from "../lib/format";

export function ResearchValidation({ report }: { report: BacktestReport }) {
  const [view, setView] = useState<"holdout" | "walk" | "sensitivity">(
    "holdout",
  );
  if (!report.holdout) return null;
  return (
    <section className="research-validation" data-testid="research-validation">
      <div className="validation-tabs">
        <button
          className={view === "holdout" ? "active" : ""}
          onClick={() => setView("holdout")}
        >
          Holdout 70 / 30
        </button>
        <button
          className={view === "walk" ? "active" : ""}
          onClick={() => setView("walk")}
        >
          Walk-forward
        </button>
        {report.sensitivity.length > 0 && <button
          className={view === "sensitivity" ? "active" : ""}
          onClick={() => setView("sensitivity")}
        >
          Độ nhạy ngưỡng điểm
        </button>}
        <span>KIỂM ĐỊNH NGOÀI MẪU</span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>
                {view === "holdout"
                  ? "Tập dữ liệu"
                  : view === "walk"
                    ? "Cửa sổ tương lai"
                    : "Ngưỡng điểm"}
              </th>
              <th>{view === "walk" && report.sensitivity.length ? "Điểm chọn từ train" : "Số nến"}</th>
              <th>Giao dịch</th>
              <th>Win rate</th>
              <th>Net R</th>
              <th>Drawdown R</th>
            </tr>
          </thead>
          <tbody>
            {view === "holdout" &&
              (
                [
                  [
                    "Train · 70%",
                    report.holdout.training_bars,
                    report.holdout.training,
                  ],
                  [
                    "Test · 30%",
                    report.holdout.test_bars,
                    report.holdout.testing,
                  ],
                ] as const
              ).map(([label, count, m]) => (
                <tr key={label}>
                  <td>{label}</td>
                  <td className="mono">{count}</td>
                  <td>{m.trades}</td>
                  <td className="mono">{m.win_rate}%</td>
                  <td
                    className={`mono ${m.net_r >= 0 ? "bullish" : "bearish"}`}
                  >
                    {m.net_r} R
                  </td>
                  <td className="mono">{m.max_drawdown_r} R</td>
                </tr>
              ))}
            {view === "walk" &&
              report.walk_forward.map((fold, i) => (
                <tr key={i}>
                  <td>
                    {date(fold.from)} → {date(fold.to)}
                  </td>
                  <td className="mono">
                    {report.sensitivity.length ? `≥ ${fold.selected_score}` : fold.test_bars}
                    {!!report.sensitivity.length && !fold.sufficient_training && (
                      <span className="muted"> · thiếu mẫu train</span>
                    )}
                  </td>
                  <td>{fold.metrics.trades}</td>
                  <td className="mono">{fold.metrics.win_rate}%</td>
                  <td
                    className={`mono ${fold.metrics.net_r >= 0 ? "bullish" : "bearish"}`}
                  >
                    {fold.metrics.net_r} R
                  </td>
                  <td className="mono">{fold.metrics.max_drawdown_r} R</td>
                </tr>
              ))}
            {view === "sensitivity" &&
              report.sensitivity.map((s) => (
                <tr key={s.min_score}>
                  <td className="mono">≥ {s.min_score} / 100</td>
                  <td className="mono">{report.bars}</td>
                  <td>{s.metrics.trades}</td>
                  <td className="mono">{s.metrics.win_rate}%</td>
                  <td
                    className={`mono ${s.metrics.net_r >= 0 ? "bullish" : "bearish"}`}
                  >
                    {s.metrics.net_r} R
                  </td>
                  <td className="mono">{s.metrics.max_drawdown_r} R</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      <p className="research-note">{report.research_note}</p>
    </section>
  );
}
