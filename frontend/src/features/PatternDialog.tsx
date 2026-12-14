import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import type { CandleStats, Plan } from "../lib/types";

type Candle = [open: number, high: number, low: number, close: number];

/** Hình minh hoạ chiều tăng; chiều giảm lật theo trục giá. */
const SHAPES: Record<string, { note: string; candles: Candle[] }> = {
  hammer: { note: "Thân nhỏ ở một đầu, bóng phía đà cũ dài ít nhất gấp 2 lần thân.", candles: [[50, 59, 20, 58]] },
  invhammer: { note: "Thân nhỏ, bóng ngược phía đà cũ dài ít nhất gấp 2 lần thân.", candles: [[40, 72, 39, 48]] },
  dragonfly: { note: "Gần như không có thân, một bóng rất dài về phía đà cũ.", candles: [[55, 56, 20, 55]] },
  engulf: { note: "Thân nến sau bao trọn thân nến trước ngược màu.", candles: [[60, 63, 45, 48], [45, 70, 42, 68]] },
  harami: { note: "Nến nhỏ nằm gọn trong thân dài của nến trước.", candles: [[75, 77, 38, 40], [48, 60, 45, 56]] },
  piercing: { note: "Nến sau đóng vượt quá nửa thân nến trước.", candles: [[75, 77, 40, 42], [36, 66, 33, 63]] },
  tweezer: { note: "Hai nến ngược màu có cực trị gần bằng nhau.", candles: [[60, 62, 30, 40], [40, 60, 30, 56]] },
  star: { note: "Nến dài, nến thân nhỏ, rồi nến ngược chiều đóng quá nửa nến đầu.", candles: [[78, 80, 48, 50], [44, 47, 38, 42], [48, 75, 46, 72]] },
  soldiers: { note: "Ba nến thân dài cùng chiều, đóng cửa nối tiếp.", candles: [[30, 48, 28, 46], [42, 62, 40, 60], [56, 78, 54, 76]] },
  inside_up: { note: "Harami, nến thứ ba đóng vượt giá mở của nến đầu.", candles: [[75, 77, 38, 40], [46, 62, 44, 60], [60, 84, 58, 80]] },
  outside_up: { note: "Nhấn chìm, nến thứ ba tiếp tục cùng chiều.", candles: [[58, 60, 46, 48], [44, 68, 42, 64], [64, 80, 62, 76]] },
  bignen: { note: "Thân rất dài so với biến động gần đây.", candles: [[30, 80, 27, 75]] },
  marubozu: { note: "Thân dài, gần như không có bóng.", candles: [[30, 74, 30, 74]] },
  doji: { note: "Giá đóng gần bằng giá mở sau chuỗi nến cùng chiều: đà đang chững.", candles: [[45, 56, 34, 45]] },
};

function Drawing({ code, up, label }: { code: string; up: boolean; label: string }) {
  const own = SHAPES[code].candles;
  const first = own[0][0];
  // Hai nến mờ phía trước thể hiện đà ngược trước khi mô hình xuất hiện.
  const trend: Candle[] = [
    [first + 34, first + 36, first + 18, first + 20],
    [first + 19, first + 21, first + 3, first + 5],
  ];
  const all = [...trend, ...own].map(([o, h, l, c]): Candle => (up ? [o, h, l, c] : [-o, -l, -h, -c]));
  const top = Math.max(...all.map((c) => c[1])), bottom = Math.min(...all.map((c) => c[2]));
  const y = (v: number) => 12 + ((top - v) / (top - bottom)) * 156;
  return (
    <svg viewBox={`0 0 ${all.length * 36 + 8} 180`} height="180" role="img" aria-label={`Hình minh hoạ ${label}`}>
      <rect x={2 * 36 + 4} y="2" width={own.length * 36} height="176" rx="6" className="pattern-focus" />
      {all.map(([o, h, l, c], i) => {
        const x = 22 + i * 36, color = c > o ? "#26a69a" : "#f23645";
        return (
          <g key={i} opacity={i < 2 ? 0.35 : 1} stroke={color} fill={color}>
            <line x1={x} x2={x} y1={y(h)} y2={y(l)} strokeWidth="2" />
            <rect x={x - 10} y={Math.min(y(o), y(c))} width="20" height={Math.max(2, Math.abs(y(o) - y(c)))} />
          </g>
        );
      })}
    </svg>
  );
}

function Outcome({ title, count }: { title: string; count: { n: number; right: number; wrong: number } }) {
  const unclear = Math.max(0, 100 - count.right - count.wrong);
  return (
    <div className="pattern-outcome">
      <span>{title} <small>({count.n.toLocaleString("vi")} lần{count.n < 100 ? ", ít mẫu" : ""})</small></span>
      <div className="pattern-bar" aria-hidden="true">
        <i className="right" style={{ width: `${count.right}%` }} />
        <i className="unclear" style={{ width: `${unclear}%` }} />
        <i className="wrong" style={{ width: `${count.wrong}%` }} />
      </div>
      <span>Đúng hướng <b>{count.right}%</b> · Ngược <b>{count.wrong}%</b> · Chưa rõ {unclear}%</span>
    </div>
  );
}

function History({ stats, up }: { stats: CandleStats | null; up: boolean }) {
  if (!stats) return <p className="muted tiny">Chưa có số liệu đo cho khung này.</p>;
  const edge = stats.all.right - stats.base;
  return (
    <div className="pattern-history">
      <p>Thực tế trong {stats.horizon} nến sau đó: giá đi {up ? "lên" : "xuống"} 1 ATR trước (đúng) hay đi ngược 1 ATR trước.</p>
      <Outcome title="Mọi lần xuất hiện" count={stats.all} />
      {stats.context && <Outcome title="Khi đủ điều kiện (chưa tính volume)" count={stats.context} />}
      <p>
        Nến bất kỳ: đúng {stats.base}%.{" "}
        <b>{Math.abs(edge) <= 5 ? "Gần như không khác nến bất kỳ." : edge > 0 ? `Hơn ${edge} điểm %.` : `Kém ${-edge} điểm %.`}</b>
      </p>
      <small className="muted">XAUUSD {stats.timeframe}, {stats.period}. Quá khứ không bảo đảm tương lai.</small>
    </div>
  );
}

export function PatternDialog({ plan, onClose }: { plan: Plan | null; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (plan && !dialog.current?.open) dialog.current?.showModal();
  }, [plan]);
  if (!plan?.candle_patterns) return null;
  const up = plan.direction === "BUY";
  return (
    <dialog ref={dialog} className="pattern-dialog" onClose={onClose} onClick={(e) => e.target === e.currentTarget && dialog.current?.close()}>
      <header>
        <b>Mô hình nến {up ? "tăng" : "giảm"} · {plan.context}</b>
        <button type="button" className="icon-button" aria-label="Đóng hình mô hình nến" onClick={() => dialog.current?.close()}>
          <X size={15} />
        </button>
      </header>
      {plan.checks && (
        <ol className="pattern-checks">
          {plan.checks.map((c) => (
            <li key={c.key} className={c.status}>
              <i aria-hidden="true">{{ pass: "✓", fail: "✗", pending: "…", na: "–" }[c.status]}</i>
              <b>{c.label}</b>
              <span>{c.detail}</span>
            </li>
          ))}
        </ol>
      )}
      <div className="pattern-list">
        {plan.candle_patterns.map((p) => (
          <figure key={p.code}>
            <Drawing code={p.code} up={up} label={p.name} />
            <figcaption>
              <b>{p.name}</b>
              <i>{p.english}</i>
              <span>{SHAPES[p.code].note}</span>
              <span>
                Theo lý thuyết: {p.continuation ? `đà ${up ? "tăng" : "giảm"} tiếp diễn` : `giá có thể đảo chiều ${up ? "tăng" : "giảm"}`}.
              </span>
            </figcaption>
            <History stats={p.stats} up={up} />
          </figure>
        ))}
      </div>
      <p className="muted tiny">Hình minh hoạ dạng chuẩn, không phải nến thật trên chart. Hai nến mờ là đà giá trước đó.</p>
    </dialog>
  );
}
