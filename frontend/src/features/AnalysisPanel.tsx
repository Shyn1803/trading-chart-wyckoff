import {
  ArrowDownRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  Copy,
  GitBranch,
  Info,
  Layers3,
  ShieldCheck,
  Target,
  Undo2,
  X,
} from "lucide-react";
import type { Context, Plan, Snapshot, WyckoffEvent } from "../lib/types";
import { PlanLifecycle } from "./PlanLifecycle";
import {
  biasLabel,
  date,
  price,
  sourceLabel,
  statusLabel,
} from "../lib/format";

interface Props {
  snapshot: Snapshot | null;
  plan: Plan | null;
  event: WyckoffEvent | null;
  contexts: Context[];
  replay: boolean;
  capital: number;
  riskPercent: number;
  onSelect: (p: Plan) => void;
  onReset: () => void;
  onToast: (s: string) => void;
  onClose: () => void;
  onFocus: (time: number) => void;
}
export function AnalysisPanel({
  snapshot,
  plan,
  event,
  contexts,
  replay,
  capital,
  riskPercent,
  onSelect,
  onReset,
  onToast,
  onClose,
  onFocus,
}: Props) {
  const summary = snapshot?.analysis.summary;
  const plans = snapshot?.analysis.plans ?? [];
  const risk = plan ? Math.abs(plan.entry - plan.stop) : 0;
  const quantity = risk ? (capital * riskPercent) / 100 / risk : 0;
  const score = event?.score ?? plan?.score ?? 0;
  const evidence =
    event && event.id !== plan?.event_id
      ? event.evidence
      : (plan?.evidence ?? event?.evidence ?? []);
  const copy = async () => {
    if (!plan) return;
    try {
      await navigator.clipboard.writeText(
        `${plan.symbol} ${plan.timeframe} ${plan.direction} · ${plan.setup}\nEntry ${plan.entry.toFixed(2)}\nSL ${plan.stop.toFixed(2)}\n${plan.targets.map((t, i) => `TP${i + 1} ${t.toFixed(2)}`).join("\n")}\n${statusLabel[plan.status] ?? plan.status}`,
      );
      onToast("Đã sao chép kế hoạch");
    } catch {
      onToast("Trình duyệt chưa cho phép sao chép");
    }
  };
  return (
    <aside className="analysis-panel" aria-label="Phân tích Wyckoff">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">WYCKOFF ENGINE</span>
          <h2>Góc nhìn thị trường</h2>
        </div>
        <span
          className="engine-dot"
          title="Phân tích theo quy tắc có phiên bản"
        />
        <button
          className="icon-button mobile-panel-close"
          aria-label="Đóng panel phân tích"
          onClick={onClose}
        >
          <X size={16} />
        </button>
      </div>
      <section className="context-section">
        <div className="section-label">
          <GitBranch size={14} />
          <span>BỐI CẢNH ĐA KHUNG</span>
        </div>
        {replay ? (
          <div className="notice small">
            Replay: tạm ẩn bối cảnh live để không lộ dữ liệu tương lai.
          </div>
        ) : (
          <div className="context-grid">
            {["15m", "1h", "4h"].map((tf) => {
              const c = contexts.find((x) => x.timeframe === tf);
              return (
                <div className="context-cell" key={tf}>
                  <span>{tf.toUpperCase()}</span>
                  <b className={c?.bias ?? "neutral"}>
                    {c?.bias === "bullish" ? (
                      <ArrowUpRight size={16} />
                    ) : c?.bias === "bearish" ? (
                      <ArrowDownRight size={16} />
                    ) : (
                      <span className="neutral-dash">—</span>
                    )}
                  </b>
                  <small>{c ? biasLabel[c.bias] : "Đang đọc…"}</small>
                </div>
              );
            })}
          </div>
        )}
        <div className="phase-line">
          <span className={`bias-dot ${summary?.bias ?? "neutral"}`} />
          <span>{summary?.phase ?? "Đang chờ dữ liệu thị trường"}</span>
        </div>
        <p className="muted tiny">
          Giả thuyết cấu trúc · không phải xác suất thắng.
        </p>
      </section>
      <section className="plan-section">
        <div className="section-label">
          <Target size={14} />
          <span>KẾ HOẠCH TRÊN CHART</span>
          {plan && (
            <button
              className="icon-button"
              title="Sao chép kế hoạch"
              aria-label="Sao chép kế hoạch"
              onClick={copy}
            >
              <Copy size={13} />
            </button>
          )}
        </div>
        {plan ? (
          <>
            <PlanLifecycle plan={plan} onFocus={onFocus} />
            <div
              className={`plan-card ${plan.direction === "BUY" ? "long" : "short"}`}
            >
              <div className="plan-top">
                <span
                  className={`direction-tag ${plan.direction === "BUY" ? "bullish" : "bearish"}`}
                >
                  {plan.direction === "BUY" ? (
                    <ArrowUpRight size={15} />
                  ) : (
                    <ArrowDownRight size={15} />
                  )}{" "}
                  {plan.direction}
                </span>
                <span className="mono small">
                  {plan.setup} <span className="muted">/ {plan.timeframe}</span>
                </span>
              </div>
              <div className="plan-status">
                <span className="status-dot" />
                {statusLabel[plan.status] ?? plan.status}
                {plan.manual && <span className="manual-tag">CHỈNH TAY</span>}
              </div>
              <div className="entry-row">
                <span>Vùng Entry</span>
                <strong className="mono" data-testid="plan-entry">
                  {price(plan.entry)}
                </strong>
              </div>
              <div className="entry-zone mono">
                {price(plan.entry_low)} — {price(plan.entry_high)}
              </div>
              <div className="price-level">
                <span>
                  <i className="level-dot red" />
                  Stop Loss
                </span>
                <b className="mono bearish" data-testid="plan-stop">
                  {price(plan.stop)}
                </b>
              </div>
              {plan.targets.map((t, i) => (
                <div className="price-level" key={i}>
                  <span>
                    <i className="level-dot green" />
                    {i === 0 ? "TP1 · Chốt toàn bộ" : `TP${i + 1} · Mở rộng`}
                  </span>
                  <b className="mono bullish">{price(t)}</b>
                </div>
              ))}
              <div className="risk-reward">
                <span>
                  Reward / Risk <b className="mono">1 : {plan.rr.toFixed(2)}</b>
                </span>
                <span className="score-pill">{plan.score}/100</span>
              </div>
            </div>
            <p className="plan-reason">{plan.reason}</p>
            {plan.strategy === "retest-v2" && (
              <p className="muted tiny">
                V2: Entry là open nến kế tiếp khi đã có dữ liệu đóng; trước đó
                chỉ là giá dự kiến.
                {plan.net_rr !== undefined &&
                  ` R:R sau phí 7bps/chiều: 1:${plan.net_rr.toFixed(2)}.`}
                {plan.planned_entry !== undefined &&
                  ` Giá dự kiến: ${price(plan.planned_entry)}.`}
              </p>
            )}
            <p className="muted tiny">
              {plan.exit_policy
                ? "Chính sách tham chiếu: TP1 / SL hoặc thoát sớm khi cặp cấu trúc ngược được xác nhận."
                : "Chính sách gốc: chốt toàn bộ tại TP1 hoặc SL."}{" "}
              TP2 / TP3 là phương án mở rộng, không được tính là các lần chốt
              tiếp theo.
            </p>
            {plan.direction === "SHORT" && snapshot?.symbol === "BTCUSDT" && (
              <p className="muted tiny">
                Kịch bản giảm tham chiếu; BTC Spot không hỗ trợ mở vị thế short.
              </p>
            )}
            <p className="muted tiny">
              {plan.version} · {sourceLabel[plan.source] ?? plan.source}
            </p>
            <div className="plan-meta">
              <span>Xác nhận</span>
              <span className="mono">{date(plan.confirmed_at)}</span>
            </div>
            <div className="plan-meta">
              <span>Hết hạn vào vùng</span>
              <span className="mono">{date(plan.expires_at)}</span>
            </div>
            <div className="risk-budget">
              <ShieldCheck size={14} />
              <span>
                Rủi ro giả định{" "}
                <b className="mono">${price((capital * riskPercent) / 100)}</b>
                <small>
                  {quantity.toFixed(snapshot?.symbol === "BTCUSDT" ? 5 : 3)}{" "}
                  {snapshot?.symbol === "BTCUSDT" ? "BTC" : "oz tham chiếu"} ·{" "}
                  {riskPercent}% vốn
                </small>
              </span>
            </div>
            {plan.manual && (
              <button className="text-button" onClick={onReset}>
                <Undo2 size={13} />
                Khôi phục gợi ý gốc
              </button>
            )}
            <p className="muted tiny">
              Kéo đường Entry / SL / TP trên chart để thử phương án riêng. Chạm
              giá không xác nhận giao dịch thực.
            </p>
          </>
        ) : (
          <div className="empty-state compact">
            <Target size={25} />
            <b>Chờ một setup rõ ràng</b>
            <p>
              Engine chỉ tạo kế hoạch khi có đủ cấu trúc. Không có tín hiệu cũng
              là một kết quả phân tích.
            </p>
          </div>
        )}
      </section>
      <section className="evidence-section">
        <div className="section-label">
          <Layers3 size={14} />
          <span>
            {event ? `BẰNG CHỨNG · ${event.kind}` : "BẰNG CHỨNG SETUP"}
          </span>
        </div>
        {evidence.length ? (
          <>
            <div className="evidence-score">
              <span>Điểm quy tắc</span>
              <strong className="mono">
                {score}
                <small>/100</small>
              </strong>
            </div>
            <div className="score-track">
              <i style={{ width: `${score}%` }} />
            </div>
            <ul className="evidence-list">
              {evidence.map((e, i) => (
                <li key={i}>
                  <Check size={13} />
                  <span>{e}</span>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <p className="muted small">
            Chọn nhãn Wyckoff trên chart hoặc một dòng tín hiệu để xem bằng
            chứng.
          </p>
        )}
        {summary && (
          <div className="alternative">
            <GitBranch size={13} />
            <p>
              <b>Kịch bản đối lập</b>
              {summary.alternative}
            </p>
          </div>
        )}
      </section>
      {plans.length > 1 && (
        <section className="recent-setups">
          <div className="section-label">SETUP GẦN ĐÂY</div>
          {[...plans]
            .reverse()
            .slice(0, 4)
            .map((p) => (
              <button
                key={p.id}
                className={`setup-option ${plan?.id === p.id ? "selected" : ""}`}
                onClick={() => onSelect(p)}
              >
                <span className={p.direction === "BUY" ? "bullish" : "bearish"}>
                  {p.direction === "BUY" ? (
                    <ArrowUpRight size={15} />
                  ) : (
                    <ArrowDownRight size={15} />
                  )}
                </span>
                <span>
                  <b>{p.setup}</b>
                  <small>{date(p.confirmed_at)}</small>
                </span>
                <span className="mono muted">{p.score}</span>
                <ChevronRight size={13} />
              </button>
            ))}
        </section>
      )}
      <section className="source-section">
        <Info size={14} />
        <p>
          <b>{sourceLabel[snapshot?.source ?? ""] ?? "Nguồn dữ liệu"}</b>
          {snapshot?.volume_type === "exchange"
            ? "Volume giao dịch của riêng sàn Binance."
            : "Không có volume giao dịch. Các quy tắc cần volume bị hạn chế."}
          <small>
            {snapshot?.transport ?? "Đang kết nối"} ·{" "}
            {snapshot?.latency_ms ?? "—"} ms
          </small>
        </p>
      </section>
      <section className="chart-legend-section">
        <p className="muted small">
          <b>Chú giải trên chart</b>B: vào Buy · S: vào Sell/Short · XL: thoát
          Buy · XS: thoát Sell · W: cảnh báo · E: Entry · TP1/SL: chốt/cắt · ?:
          chưa rõ thứ tự. SP: Spring · T: Test. REF: tham chiếu · H: lịch sử ·
          SIM: chỉnh tay · EXT: mục tiêu mở rộng.
        </p>
      </section>
    </aside>
  );
}
