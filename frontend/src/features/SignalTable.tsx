import { Crosshair, Download } from "lucide-react";
import type { Plan } from "../lib/types";
import { date, price, statusLabel } from "../lib/format";

export function SignalTable({
  plans,
  selected,
  onSelect,
  history = false,
}: {
  plans: Plan[];
  selected: string | null;
  onSelect: (p: Plan) => void;
  history?: boolean;
}) {
  function download() {
    const rows = [
      [
        "symbol",
        "source",
        "timeframe",
        "setup",
        "direction",
        "entry",
        "sl",
        "tp1",
        "rr",
        "score",
        "status",
        "confirmed_at",
      ],
      ...plans.map((p) => [
        p.symbol,
        p.source,
        p.timeframe,
        p.setup,
        p.direction,
        p.entry,
        p.stop,
        p.targets[0],
        p.rr,
        p.score,
        p.status,
        new Date(p.confirmed_at * 1000).toISOString(),
      ]),
    ];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([rows.map((r) => r.join(",")).join("\n")], {
        type: "text/csv;charset=utf-8",
      }),
    );
    a.download = "wyckoff-signals.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }
  return (
    <div className="signal-table">
      <div className="table-caption">
        <span>
          {history
            ? "Lịch sử được lưu bền vững · bản gốc và thay đổi trạng thái"
            : "Kế hoạch theo giá tham chiếu · chọn một dòng để xem trên chart"}
        </span>
        <button
          className="text-button"
          onClick={download}
          disabled={!plans.length}
        >
          <Download size={12} />
          Xuất CSV
        </button>
      </div>
      {plans.length ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Thời gian xác nhận</th>
                <th>Thị trường</th>
                <th>Setup / Hướng</th>
                <th>Entry</th>
                <th>Stop Loss</th>
                <th>TP1</th>
                <th>R:R</th>
                <th>Điểm</th>
                <th>Trạng thái</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {[...plans]
                .reverse()
                .slice(0, 80)
                .map((p) => (
                  <tr
                    key={p.id}
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") onSelect(p);
                    }}
                    onClick={() => onSelect(p)}
                    className={p.id === selected ? "selected-row" : ""}
                    data-testid="signal-row"
                  >
                    <td className="mono muted">{date(p.confirmed_at)}</td>
                    <td>
                      {p.symbol === "BTCUSDT" ? "BTC / USDT" : "XAU / USD"}{" "}
                      <small className="muted">{p.timeframe}</small>
                    </td>
                    <td>
                      <b>{p.setup}</b>{" "}
                      <span
                        className={`table-direction ${p.direction === "BUY" ? "bullish" : "bearish"}`}
                      >
                        {p.direction}
                      </span>
                    </td>
                    <td className="mono">{price(p.entry)}</td>
                    <td className="mono bearish">{price(p.stop)}</td>
                    <td className="mono bullish">{price(p.targets[0])}</td>
                    <td className="mono">1:{p.rr.toFixed(1)}</td>
                    <td>
                      <span className="table-score mono">{p.score}</span>
                    </td>
                    <td>
                      <span
                        className={`table-status ${p.status === "confirmed" ? "active" : ""}`}
                      >
                        {statusLabel[p.status] ?? p.status}
                      </span>
                    </td>
                    <td>
                      <Crosshair size={12} />
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="empty-inline">
          Chưa có kế hoạch phù hợp với bộ lọc. Engine tiếp tục theo dõi cấu
          trúc.
        </div>
      )}
    </div>
  );
}
