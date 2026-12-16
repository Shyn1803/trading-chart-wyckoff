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
import { isGoldStrategy } from "../lib/types";
import { PlanLifecycle } from "./PlanLifecycle";
import { chartTargets, lifecycle } from "../lib/planLifecycle";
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
  const budget = (capital * riskPercent) / 100;
  const focused = isGoldStrategy(plan?.strategy);
  const goldAnalysis = isGoldStrategy(snapshot?.strategy) || focused;
  const riskPerOunce = risk + (plan?.round_trip_cost_usd_per_oz ?? 0);
  const ounces = focused && plan && risk > 0
    ? Math.floor(Math.min(budget / riskPerOunce, (capital * .30 * 100) / plan.entry) + 1e-12)
    : 0;
  const quantity = risk ? budget / risk : 0;
  const score = event?.score ?? plan?.score ?? 0;
  const evidence =
    event && event.id !== plan?.event_id
      ? event.evidence
      : (plan?.evidence ?? event?.evidence ?? []);
  const copy = async () => {
    if (!plan) return;
    try {
      await navigator.clipboard.writeText(
        `${plan.symbol} ${plan.timeframe} ${plan.direction} · ${plan.setup}\nEntry ${plan.entry.toFixed(2)}\nSL ${plan.stop.toFixed(2)}\n${chartTargets(plan).map((t, i) => `TP${i + 1} ${t.toFixed(2)}`).join("\n")}\n${statusLabel[plan.status] ?? plan.status}`,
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
              {plan.manual && <span className="manual-tag">CHỈNH TAY</span>}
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
              {chartTargets(plan).map((t, i) => (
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
                  {plan.strategy === "candle-pattern" ? "R:R tham khảo (chưa trừ spread)" : focused ? "R:R sau spread" : "Reward / Risk"}{" "}
                  <b className="mono">1 : {(focused ? plan.net_rr ?? plan.rr : plan.rr).toFixed(2)}</b>
                </span>
                {!focused && plan.strategy !== "candle-pattern" && <span className="score-pill">{plan.score}/100</span>}
              </div>
            </div>
            {!plan.manual && plan.reason !== lifecycle(plan).action && (
              <p className="plan-reason">{plan.reason}</p>
            )}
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
            {(plan.strategy === "confirmed-retest" || focused) && (
              <p className="muted tiny">
                {plan.strategy === "candle-pattern" ? "Entry tham khảo khi giá vượt cực trị nến tín hiệu." : plan.entry_factors?.kind === "volman_crown" ? "Entry tại open nến kế sau khi nến phá đóng xác nhận; gap tối đa 0,5 ATR. Chart tạm ẩn trendline chung để hiện rõ biên của setup Volman." : plan.entry_mode === "stop_trigger" ? "Stop-entry qua cực trị nến retest." : "Entry tham chiếu tại open nến kế tiếp."}
                {!focused && plan.net_rr !== undefined && ` R:R sau spread: 1:${plan.net_rr.toFixed(2)}.`}
              </p>
            )}
            <p className="muted tiny">
              {plan.exit_policy === "reversal-trail"
                ? "Chính sách tham chiếu: TP1 / SL, dời SL khi có dấu hiệu đảo chiều; không đóng theo giờ."
                : plan.entry_factors?.kind === "volman_crown"
                ? "Chính sách tham chiếu: TP1 / SL; dời SL khi cấu trúc giá xác nhận điểm vô hiệu mới."
                : plan.exit_policy
                ? "Chính sách tham chiếu: TP1 / SL hoặc thoát sớm khi cặp cấu trúc ngược được xác nhận."
                : plan.strategy === "candle-pattern"
                  ? "Mô hình nến chỉ để quan sát, app không theo dõi kết quả."
                  : "Chính sách gốc: chốt toàn bộ tại TP1 hoặc SL."}
              {!focused && " TP2 / TP3 là mục tiêu mở rộng để tham khảo."}
            </p>
            {plan.direction === "SHORT" && snapshot?.source === "binance" && (
              <p className="muted tiny">
                Kịch bản giảm tham chiếu; Spot không hỗ trợ mở vị thế short.
              </p>
            )}
            <p className="muted tiny">
              {plan.version} · {sourceLabel[plan.source] ?? plan.source}
            </p>
            <div className="plan-meta">
              <span>Hết hạn vào vùng</span>
              <span className="mono">{date(plan.expires_at)}</span>
            </div>
            <div className="risk-budget">
              <ShieldCheck size={14} />
              <span>
                Rủi ro giả định{" "}
                <b className="mono">${price(budget)}</b>
                {focused ? <small data-testid="gold-lot-sizing">
                  {ounces ? `${(ounces / 100).toFixed(2)} lot · Rủi ro dự kiến $${price(ounces * riskPerOunce)}`
                    : `Bỏ qua · 0,01 lot cần ngân sách $${price(riskPerOunce)} và đủ ký quỹ`}
                </small> : <small>
                  {quantity.toFixed(snapshot?.source === "binance" ? 5 : 3)}{" "}
                  {snapshot?.symbol ?? "đơn vị"} ·{" "}
                  {riskPercent}% vốn
                </small>}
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
            {snapshot?.analysis.plans.length ? (
              <>
                <b>Chưa chọn tín hiệu</b>
                <p>Chọn một dòng trong bảng hoặc dấu giao dịch trên biểu đồ để xem kế hoạch.</p>
              </>
            ) : (
              <b>{snapshot ? "Chưa có tín hiệu trong dữ liệu đã tải" : "Chờ dữ liệu biểu đồ"}</b>
            )}
            {snapshot?.symbol === "XAUUSD" && (
              <p>Bob Volman: chờ nến phá đóng ngoài biên, rồi xét open nến kế và gap tối đa 0,5 ATR.</p>
            )}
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
            {goldAnalysis ? <p className="muted tiny" data-testid="gold-price-evidence">
              {(event?.volume_confirmed ?? plan?.volume_confirmed) ? "Cấu trúc giá và volume xác nhận."
                : "Xác nhận bằng cấu trúc giá."}
            </p> : <>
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
            </>}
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
            : snapshot?.volume_type === "proxy"
              ? "Volume tham khảo từ hợp đồng XAUUSDT trên Binance, không phải toàn thị trường vàng."
              : "Không có volume giao dịch. Các quy tắc cần volume bị hạn chế."}
          <small>
            {snapshot?.transport ?? "Đang kết nối"} ·{" "}
            {snapshot?.latency_ms ?? "—"} ms
          </small>
        </p>
      </section>
      <section className="chart-legend-section">
        <p className="muted small">
          <b>Chú giải trên chart</b>
          {goldAnalysis
            ? "B/S: vào Buy/Sell · V: Volman · TL: phá trendline · EMA: hồi EMA · SR: retest · N: mô hình nến. Chọn dấu để xem riêng cấu trúc setup; ?: chưa rõ thứ tự."
            : "B: vào Buy · S: vào Sell/Short · XL: thoát Buy · XS: thoát Sell · W: cảnh báo · E: Entry · TP1/SL: chốt/cắt · ?: chưa rõ thứ tự. SP: Spring · T: Test. REF: tham chiếu · SIM: chỉnh tay · EXT: mục tiêu mở rộng."}
        </p>
      </section>
    </aside>
  );
}
