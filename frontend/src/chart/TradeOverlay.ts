import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
  PrimitiveHit,
} from "openalgo-charts";
import { getInstrument, isGoldStrategy, type Plan } from "../lib/types";
import { price as fmtPrice } from "../lib/format";
import { tradeMarkers, type TradeMarker } from "../lib/planLifecycle";
import { overlayPalette } from "./theme";
import { positionStyle } from "./positionStyle";

type MarkerBox = { x: number; y: number; w: number; h: number };
const ENTRY_SOURCE_TAGS: Record<string, string> = {
  tl_break: "TL", ema_pb: "EMA", sr_retest: "SR",
  candle_qualified: "N", volman_crown: "V",
};

function segmentDistance(p: { x: number; y: number }, x1: number, y1: number, x2: number, y2: number) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const k = Math.max(0, Math.min(1, ((p.x - x1) * dx + (p.y - y1) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(p.x - x1 - k * dx, p.y - y1 - k * dy);
}

type HoverPill = {
  anchorX: number;
  anchorY: number;
  label: string;
  bg: string;
  fg: string;
  border?: string;
};

function drawTagPill(
  ctx: CanvasRenderingContext2D,
  plotWidth: number,
  plotHeight: number,
  anchorX: number,
  anchorY: number,
  label: string,
  bg: string,
  fg: string,
  avoid: MarkerBox[] = [],
  border?: string,
): MarkerBox {
  ctx.save();
  ctx.globalAlpha = 1;
  ctx.font = '600 10.5px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  const lw = Math.ceil(ctx.measureText(label).width) + 12;
  const h = 19;
  const lx = Math.max(4, Math.min(plotWidth - lw - 4, anchorX));
  let ly = Math.max(4, Math.min(plotHeight - h - 4, anchorY));
  const overlaps = (yPos: number) =>
    avoid.some((b) => lx < b.x + b.w + 4 && lx + lw + 4 > b.x && yPos < b.y + b.h + 4 && yPos + h + 4 > b.y);
  if (overlaps(ly)) {
    for (const dy of [-22, 22, -44, 44, -66, 66]) {
      const cand = Math.max(4, Math.min(plotHeight - h - 4, anchorY + dy));
      if (!overlaps(cand)) {
        ly = cand;
        break;
      }
    }
  }
  ctx.fillStyle = bg;
  ctx.beginPath();
  ctx.roundRect(lx, ly, lw, h, 4);
  ctx.fill();
  if (border) {
    ctx.strokeStyle = border;
    ctx.lineWidth = 1;
    ctx.stroke();
  }
  ctx.fillStyle = fg;
  ctx.fillText(label, lx + 6, ly + h / 2);
  ctx.restore();
  return { x: lx, y: ly, w: lw, h };
}

function placeTradePin(
  rc: PrimitiveRenderContext,
  px: number,
  py: number,
  w: number,
  h: number,
  direction: number,
  candles: MarkerBox[],
  occupied: MarkerBox[],
): MarkerBox | undefined {
  const spacing = Math.max(12, Math.min(24, rc.timeScale.barSpacing));
  for (const shift of [0, -spacing, spacing, -2 * spacing, 2 * spacing]) {
    const x = Math.max(1, Math.min(rc.plotWidth - w - 1, px + shift - w / 2));
    let upper = py;
    let lower = py;
    for (const candle of candles) {
      if (Math.max(x + w, px) + 3 < candle.x || candle.x + candle.w + 3 < Math.min(x, px)) continue;
      upper = Math.min(upper, candle.y);
      lower = Math.max(lower, candle.y + candle.h);
    }
    for (const side of [direction, -direction]) {
      for (const gap of [7, 31, 55]) {
        const y = side > 0 ? lower + gap : upper - gap - h;
        if (y < 1 || y + h > rc.plotHeight - 1) continue;
        if (occupied.every((box) =>
          x + w + 3 <= box.x || box.x + box.w + 3 <= x ||
          y + h + 3 <= box.y || box.y + box.h + 3 <= y,
        )) return { x, y, w, h };
      }
    }
  }
}

function drawTradePin(
  ctx: CanvasRenderingContext2D,
  rc: PrimitiveRenderContext,
  marker: TradeMarker,
  px: number,
  py: number,
  direction: number,
  candles: MarkerBox[],
  occupied: MarkerBox[],
  active: boolean,
) {
  const buy = marker.entry && marker.plan.direction === "BUY";
  const earlyExit = marker.label === "XL" || marker.label === "XS";
  const sourceTag = ENTRY_SOURCE_TAGS[marker.plan.entry_factors?.kind ?? ""];
  const name = marker.entry && isGoldStrategy(marker.plan.strategy) && sourceTag
    ? `${marker.label}·${sourceTag}`
    : earlyExit && isGoldStrategy(marker.plan.strategy) ? "TH" : marker.label;
  const color = buy || marker.label === "TP1" ? positionStyle.target.badge
    : marker.entry || marker.label === "SL" ? positionStyle.stop.badge
    : "#805511";
  ctx.font = '600 11px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = "center";
  const w = Math.ceil(ctx.measureText(name).width) + 12;
  const h = 20;
  const placement = placeTradePin(rc, px, py, w, h, direction, candles, occupied);
  if (!placement) return;
  const { x, y } = placement;
  const centerX = x + w / 2;
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, 5);
  ctx.fill();
  if (active) {
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1;
    ctx.stroke();
  }
  if (marker.price !== null) {
    const above = y + h / 2 < py;
    const edge = above ? y + h - 1 : y + 1;
    const tip = edge + (above ? 6 : -6);
    ctx.beginPath();
    ctx.moveTo(centerX - 4, edge);
    ctx.lineTo(centerX + 4, edge);
    ctx.lineTo(centerX, tip);
    ctx.closePath();
    ctx.fill();
  }
  ctx.fillStyle = positionStyle.text;
  ctx.fillText(name, centerX, y + h / 2);
  occupied.push(placement);
  return placement;
}

/** Reference entries/exits use the same time and price transforms as candles. */
export class TradeOverlay implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private hits: { id: string; x: number; y: number; w: number; h: number; tip?: string }[] =
    [];
  private hover: { x: number; y: number } | null = null;
  private plans: Plan[] = [];
  private selected: Plan | null = null;
  private theme: "dark" | "light" = "dark";
  private firstTime = Infinity;
  private lastTime = -Infinity;
  setHover(point: { x: number; y: number } | null) {
    this.hover = point;
    this.host?.requestUpdate();
  }
  zOrder() {
    return "top" as const;
  }
  attached(host: PrimitiveHost) {
    this.host = host;
  }
  detached() {
    this.host = null;
    this.hits = [];
  }
  update(
    plans: Plan[],
    selected: Plan | null,
    theme: "dark" | "light",
    firstTime: number,
    lastTime: number,
  ) {
    this.plans = plans;
    this.selected = selected;
    this.theme = theme;
    this.firstTime = firstTime;
    this.lastTime = lastTime;
    this.host?.requestUpdate();
  }
  draw(ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) {
    this.hits = [];
    const palette = overlayPalette(this.theme);
    const x = (t: number) =>
      rc.timeScale.indexToX(rc.dataLayer.timeToIndexFloat(t));
    const y = (p: number) => rc.priceScale.priceToY(p);
    const markers = tradeMarkers(this.plans).filter(
      (m) =>
        m.time >= this.firstTime &&
        m.time <= this.lastTime &&
        (m.label !== "W" || m.plan.id === this.selected?.id) &&
        (m.label !== "DỜI" || m.plan.id === this.selected?.id),
    );
    if (!markers.length) return;
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.beginPath();
    ctx.rect(0, 0, rc.plotWidth, rc.plotHeight);
    ctx.clip();
    ctx.textBaseline = "middle";
    const compact = isGoldStrategy((this.selected ?? this.plans[0])?.strategy);
    if (!compact) {
      const [entry, exit] = markers.filter(
        (marker) => marker.plan.id === this.selected?.id && marker.price !== null,
      );
      if (entry?.price != null && exit?.price != null) {
        ctx.strokeStyle = palette[exit.tone];
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 4]);
        ctx.beginPath();
        ctx.moveTo(x(entry.time), y(entry.price));
        ctx.lineTo(x(exit.time), y(exit.price));
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }
    const occupied: MarkerBox[] = [];
    const hoverPills: HoverPill[] = [];
    const halfBar = Math.max(0.5, rc.timeScale.barSpacing / 2);

    // Hình học chỉ thuộc kế hoạch đang chọn. Dấu entry/exit của các kế hoạch
    // khác vẫn hiện để người dùng có thể chọn chúng trên chart.
    for (const plan of this.plans) {
      if (plan.id !== this.selected?.id) continue;
      const ef = plan.entry_factors;
      if (!ef) continue;
      const active = plan.id === this.selected?.id;
      const buy = plan.direction === "BUY";

      // 1. Cụm 5 nến mô hình (chỉ vẽ hộp gọn quanh 5 nến khi người dùng click chọn lệnh)
      if (active) {
        const cx0 = x(ef.cluster.start) - halfBar;
        const cx1 = x(ef.cluster.end) + halfBar;
        const clusterPrices = [
          ...(rc.bars?.() ?? [])
            .filter((b) => b.time >= ef.cluster.start && b.time <= ef.cluster.end)
            .flatMap((b) => [b.high, b.low]),
          ...ef.cluster.events.map((ev) => ev.price),
          ef.break_candle.wick_price,
          plan.entry,
        ];
        const clusterYs = clusterPrices.map(y).filter(Number.isFinite);
        const cyTop = clusterYs.length ? Math.max(8, Math.min(...clusterYs) - 10) : 8;
        const cyBot = clusterYs.length
          ? Math.min(rc.plotHeight - 8, Math.max(...clusterYs) + 10)
          : rc.plotHeight - 8;
        const cyHeight = Math.max(24, cyBot - cyTop);
        if (Number.isFinite(cx0 + cx1) && cx1 >= 0 && cx0 <= rc.plotWidth) {
          const cw = Math.max(4, cx1 - cx0);
          const clusterHover = Boolean(
            this.hover &&
              this.hover.x >= cx0 - 4 &&
              this.hover.x <= cx0 + cw + 4 &&
              this.hover.y >= cyTop - 4 &&
              this.hover.y <= cyTop + cyHeight + 4,
          );
          ctx.fillStyle = this.theme === "dark" ? "rgba(139, 92, 246, 0.16)" : "rgba(124, 58, 237, 0.12)";
          ctx.beginPath();
          ctx.roundRect(cx0, cyTop, cw, cyHeight, 4);
          ctx.fill();
          ctx.strokeStyle = clusterHover ? "rgba(196, 181, 253, 0.95)" : "rgba(167, 139, 250, 0.7)";
          ctx.lineWidth = clusterHover ? 1.5 : 1;
          ctx.stroke();
          if (clusterHover) {
            hoverPills.push({
              anchorX: cx0,
              anchorY: cyTop > 26 ? cyTop - 23 : cyTop + cyHeight + 4,
              label: `Cụm 5 nến (+${ef.cluster.with_count}/-${ef.cluster.against_count})`,
              bg: this.theme === "dark" ? "rgba(76, 29, 149, 0.95)" : "rgba(109, 40, 217, 0.94)",
              fg: "#ede9fe",
              border: "rgba(196, 181, 253, 0.75)",
            });
          }
          // Dấu tam giác mô hình nến trong cụm 5 nến
          for (const ev of ef.cluster.events) {
            const ex = x(ev.time);
            const ey = y(ev.price);
            if (!Number.isFinite(ex + ey) || ex < 0 || ex > rc.plotWidth) continue;
            const upArrow = (ev.kind === "with") === buy;
            const sz = 4.5;
            const py = ey + (upArrow ? 8 : -8);
            ctx.fillStyle = ev.kind === "with" ? positionStyle.target.badge : positionStyle.stop.badge;
            ctx.globalAlpha = 0.95;
            ctx.beginPath();
            ctx.moveTo(ex, py + (upArrow ? -sz : sz));
            ctx.lineTo(ex - sz, py + (upArrow ? sz : -sz));
            ctx.lineTo(ex + sz, py + (upArrow ? sz : -sz));
            ctx.closePath();
            ctx.fill();
            ctx.globalAlpha = 1;
            this.hits.push({
              id: plan.id,
              x: ex - 7,
              y: py - 7,
              w: 14,
              h: 14,
              tip: `${ev.kind === "with" ? "MH thuận" : "MH ngược"}: ${ev.names.join(", ")}`,
            });
          }
        }
      }

      // 2a. Đường Trendline bị phá + điểm chạm + hình thoi tại điểm phá
      const tl = ef.trendline;
      if (tl) {
        const tx1 = x(tl.start), ty1 = y(tl.start_price);
        const tx2 = x(tl.end), ty2 = y(tl.end_price);
        if (Number.isFinite(tx1 + ty1 + tx2 + ty2) && Math.max(tx1, tx2) >= 0 && Math.min(tx1, tx2) <= rc.plotWidth) {
          const touchHover = tl.touches.some((pt) => {
            const px = x(pt.time), py = y(pt.price);
            return Number.isFinite(px + py) && this.hover != null && Math.hypot(this.hover.x - px, this.hover.y - py) <= 9;
          });
          const tlHover = Boolean(
            this.hover &&
              (segmentDistance(this.hover, tx1, ty1, tx2, ty2) <= 9 ||
                Math.hypot(this.hover.x - tx2, this.hover.y - ty2) <= 11 ||
                touchHover),
          );
          const tlColor = this.theme === "dark" ? "#fbbf24" : "#d97706";
          ctx.strokeStyle = tlColor;
          ctx.globalAlpha = active || tlHover ? 1 : 0.45;
          ctx.lineWidth = tlHover ? 3 : active ? 2.6 : 1.5;
          ctx.beginPath();
          ctx.moveTo(tx1, ty1);
          ctx.lineTo(tx2, ty2);
          ctx.stroke();

          // Chấm tròn tại các điểm chạm trendline
          for (const pt of tl.touches) {
            const px = x(pt.time), py = y(pt.price);
            if (!Number.isFinite(px + py)) continue;
            ctx.fillStyle = tlColor;
            ctx.beginPath();
            ctx.arc(px, py, active || tlHover ? 4 : 2.5, 0, Math.PI * 2);
            ctx.fill();
            if (active || tlHover) {
              ctx.strokeStyle = palette.surface;
              ctx.lineWidth = 1.5;
              ctx.stroke();
            }
          }

          // Hình thoi cam tại điểm phá trendline
          ctx.fillStyle = "#f97316";
          ctx.beginPath();
          ctx.moveTo(tx2, ty2 - 6);
          ctx.lineTo(tx2 + 6, ty2);
          ctx.lineTo(tx2, ty2 + 6);
          ctx.lineTo(tx2 - 6, ty2);
          ctx.closePath();
          ctx.fill();
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1;
          ctx.stroke();

          if (tlHover && this.hover) {
            hoverPills.push({
              anchorX: this.hover.x - 60,
              anchorY: this.hover.y > 28 ? this.hover.y - 26 : this.hover.y + 12,
              label: `Phá TL (${tl.touch_count} chạm · ${tl.age} nến)`,
              bg: this.theme === "dark" ? "rgba(146, 64, 14, 0.95)" : "rgba(217, 119, 6, 0.94)",
              fg: "#fef3c7",
              border: "rgba(251, 191, 36, 0.78)",
            });
          }
          ctx.globalAlpha = 1;
        }
      }

      // 2b. Đường EMA 1D khi vào bằng Pullback EMA
      const ema = ef.ema;
      if (ema && ema.points.length >= 2) {
        const pts = ema.points
          .map((pt) => ({ px: x(pt.time), py: y(pt.price) }))
          .filter((p) => Number.isFinite(p.px + p.py));
        if (pts.length >= 2 && Math.max(...pts.map((p) => p.px)) >= 0 && Math.min(...pts.map((p) => p.px)) <= rc.plotWidth) {
          const emaColor = this.theme === "dark" ? "#38bdf8" : "#0284c7";
          ctx.strokeStyle = emaColor;
          ctx.globalAlpha = active ? 0.95 : 0.4;
          ctx.lineWidth = active ? 2.4 : 1.4;
          ctx.beginPath();
          pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.px, p.py) : ctx.lineTo(p.px, p.py)));
          ctx.stroke();

          const lastPt = pts[pts.length - 1];
          ctx.fillStyle = "#0ea5e9";
          ctx.beginPath();
          ctx.arc(lastPt.px, lastPt.py, active ? 5 : 3, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1.2;
          ctx.stroke();

          if (active) {
            const emaLabel = `Hồi EMA ${ema.period}${ema.pattern ? ` · ${ema.pattern}` : ""}`;
            ctx.font = '600 10.5px "Be Vietnam Pro", sans-serif';
            ctx.textAlign = "left";
            const lw = Math.ceil(ctx.measureText(emaLabel).width) + 12;
            const lx = Math.max(4, Math.min(rc.plotWidth - lw - 4, lastPt.px - lw - 10));
            const ly = Math.max(24, Math.min(rc.plotHeight - 24, buy ? lastPt.py + 8 : lastPt.py - 24));
            ctx.fillStyle = this.theme === "dark" ? "rgba(7, 89, 133, 0.92)" : "rgba(2, 132, 199, 0.92)";
            ctx.beginPath();
            ctx.roundRect(lx, ly, lw, 18, 4);
            ctx.fill();
            ctx.fillStyle = "#e0f2fe";
            ctx.fillText(emaLabel, lx + 6, ly + 9);
          }
          ctx.globalAlpha = 1;
        }
      }

      // 2c. Vùng S/R mạnh vừa phá & hồi Retest (Role Reversal)
      const srRetest = ef.sr_retest;
      if (srRetest) {
        const rx1 = x(srRetest.break_time) - halfBar;
        const rx2 = x(ef.break_candle.time) + halfBar;
        const ryTop = y(srRetest.high);
        const ryBot = y(srRetest.low);
        const ryEdge = y(srRetest.break_price);
        if (Number.isFinite(rx1 + rx2 + ryTop + ryBot) && Math.max(rx1, rx2) >= 0 && Math.min(rx1, rx2) <= rc.plotWidth) {
          const zColor = this.theme === "dark" ? "#2dd4bf" : "#0d9488";
          ctx.globalAlpha = active ? 1 : 0.45;
          ctx.fillStyle = this.theme === "dark" ? "rgba(45, 212, 191, 0.16)" : "rgba(13, 148, 136, 0.14)";
          ctx.fillRect(rx1, Math.min(ryTop, ryBot), Math.max(6, rx2 - rx1), Math.max(4, Math.abs(ryBot - ryTop)));
          ctx.strokeStyle = zColor;
          ctx.lineWidth = active ? 1.8 : 1.1;
          ctx.setLineDash([4, 3]);
          ctx.strokeRect(rx1, Math.min(ryTop, ryBot), Math.max(6, rx2 - rx1), Math.max(4, Math.abs(ryBot - ryTop)));
          ctx.setLineDash([]);

          // Điểm phá vùng (tròn nhỏ) + điểm Retest (hình thoi)
          const bx0 = x(srRetest.break_time);
          const bx1 = x(ef.break_candle.time);
          if (Number.isFinite(bx0 + ryEdge)) {
            ctx.fillStyle = zColor;
            ctx.beginPath();
            ctx.arc(bx0, ryEdge, active ? 3.8 : 2.4, 0, Math.PI * 2);
            ctx.fill();
          }
          if (Number.isFinite(bx1 + ryEdge)) {
            ctx.fillStyle = "#14b8a6";
            ctx.beginPath();
            ctx.moveTo(bx1, ryEdge - 6);
            ctx.lineTo(bx1 + 6, ryEdge);
            ctx.lineTo(bx1, ryEdge + 6);
            ctx.lineTo(bx1 - 6, ryEdge);
            ctx.closePath();
            ctx.fill();
            ctx.strokeStyle = "#ffffff";
            ctx.lineWidth = 1;
            ctx.stroke();

            if (active) {
              const srLabel = `Retest S/R (${srRetest.touches} chạm · ${srRetest.wait_bars} nến)`;
              ctx.font = '600 10.5px "Be Vietnam Pro", sans-serif';
              ctx.textAlign = "left";
              const lw = Math.ceil(ctx.measureText(srLabel).width) + 12;
              const lx = Math.max(4, Math.min(rc.plotWidth - lw - 4, bx1 - lw - 10));
              const ly = Math.max(24, Math.min(rc.plotHeight - 24, buy ? Math.max(ryTop, ryBot) + 6 : Math.min(ryTop, ryBot) - 24));
              ctx.fillStyle = this.theme === "dark" ? "rgba(17, 94, 89, 0.94)" : "rgba(13, 148, 136, 0.92)";
              ctx.beginPath();
              ctx.roundRect(lx, ly, lw, 18, 4);
              ctx.fill();
              ctx.fillStyle = "#ccfbf1";
              ctx.fillText(srLabel, lx + 6, ly + 9);
            }
          }
          ctx.globalAlpha = 1;
        }
      }

      // 2e. Bob Volman: EMA 20 dùng indicator sẵn có của chart.
      const vm = ef.volman;
      if (vm) {
        const bxBreak = x(ef.break_candle.time);
        const byBarrier = y(vm.barrier);
        if (active) {
          if (vm.full_box_start !== undefined && vm.full_box_end !== undefined &&
              vm.full_box_low !== undefined && vm.full_box_high !== undefined) {
            const fx1 = x(vm.full_box_start) - halfBar;
            const fx2 = x(vm.full_box_end) + halfBar;
            const fy1 = y(vm.full_box_high);
            const fy2 = y(vm.full_box_low);
            if (Number.isFinite(fx1 + fx2 + fy1 + fy2)) {
              ctx.strokeStyle = this.theme === "dark" ? "#60a5fa" : "#2563eb";
              ctx.lineWidth = 1.3;
              ctx.setLineDash([5, 4]);
              ctx.strokeRect(fx1, Math.min(fy1, fy2), Math.max(6, fx2 - fx1), Math.max(5, Math.abs(fy2 - fy1)));
              ctx.setLineDash([]);
            }
          }
          // Hộp cụm nén Build-up / Squeeze
          const sx1 = x(vm.box_start) - halfBar;
          const sx2 = x(vm.box_end) + halfBar;
          const syTop = y(vm.box_high);
          const syBot = y(vm.box_low);
          if (Number.isFinite(sx1 + sx2 + syTop + syBot)) {
            ctx.fillStyle = this.theme === "dark" ? "rgba(245, 158, 11, 0.16)" : "rgba(217, 119, 6, 0.13)";
            ctx.fillRect(sx1, Math.min(syTop, syBot), Math.max(6, sx2 - sx1), Math.max(5, Math.abs(syBot - syTop)));
            ctx.strokeStyle = this.theme === "dark" ? "#fbbf24" : "#b45309";
            ctx.lineWidth = 1.6;
            ctx.setLineDash([4, 3]);
            ctx.strokeRect(sx1, Math.min(syTop, syBot), Math.max(6, sx2 - sx1), Math.max(5, Math.abs(syBot - syTop)));
            ctx.setLineDash([]);
          }

          // Biên phá ngang: với SB/PB chỉ bắt đầu khi các nến tạo ngưỡng xuất hiện.
          const lx0 = x(vm.barrier_start) - halfBar;
          if (Number.isFinite(lx0 + bxBreak + byBarrier)) {
            ctx.strokeStyle = this.theme === "dark" ? "#fde68a" : "#92400e";
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.moveTo(lx0, byBarrier);
            ctx.lineTo(bxBreak, byBarrier);
            ctx.stroke();
          }

          // SB: nối hai đỉnh/đáy hồi. PB: kéo đường hồi tới chính nến phá.
          if (vm.leg1 && vm.leg2) {
            const p1x = x(vm.leg1.time), p1y = y(vm.leg1.price);
            const p2x = x(vm.leg2.time), p2y = y(vm.leg2.price);
            const lineEndX = vm.pattern === "PB" && vm.line_break_price != null ? bxBreak : p2x;
            const lineEndY = vm.pattern === "PB" && vm.line_break_price != null
              ? y(vm.line_break_price) : p2y;
            if (Number.isFinite(p1x + p1y + p2x + p2y + lineEndX + lineEndY)) {
              ctx.strokeStyle = "#38bdf8";
              ctx.lineWidth = 1.6;
              ctx.beginPath();
              ctx.moveTo(p1x, p1y);
              ctx.lineTo(lineEndX, lineEndY);
              ctx.stroke();
              for (const [px, py] of [[p1x, p1y], [p2x, p2y]]) {
                ctx.fillStyle = "#38bdf8";
                ctx.beginPath();
                ctx.arc(px, py, 3.8, 0, Math.PI * 2);
                ctx.fill();
                ctx.strokeStyle = "#ffffff";
                ctx.lineWidth = 1;
                ctx.stroke();
              }
            }
          }

          if (vm.pattern === "SB" && vm.first_break_at !== undefined &&
              vm.failure_at !== undefined && vm.first_break_level !== undefined) {
            const marks: [number, number, string][] = [
              [vm.first_break_at, vm.first_break_level, "1"],
              [vm.failure_at, vm.first_break_level, "F"],
              [vm.second_break_at ?? ef.break_candle.time, vm.barrier, "2"],
            ];
            ctx.fillStyle = this.theme === "dark" ? "#7dd3fc" : "#0369a1";
            ctx.font = '700 11px "Be Vietnam Pro", sans-serif';
            ctx.textAlign = "center";
            for (const [time, level, label] of marks) {
              const px = x(time), py = y(level);
              if (!Number.isFinite(px + py)) continue;
              ctx.beginPath();
              ctx.arc(px, py, 4, 0, Math.PI * 2);
              ctx.fill();
              ctx.fillText(label, px, py - 13);
            }
          }

          if (Number.isFinite(bxBreak + byBarrier)) {
            const vmLabel = `Volman · ${vm.label} (EMA 20)`;
            ctx.font = '600 10.5px "Be Vietnam Pro", sans-serif';
            ctx.textAlign = "left";
            const lw = Math.ceil(ctx.measureText(vmLabel).width) + 12;
            const lx = Math.max(4, Math.min(rc.plotWidth - lw - 4, bxBreak - lw - 10));
            const ly = Math.max(24, Math.min(rc.plotHeight - 24, buy ? byBarrier + 8 : byBarrier - 24));
            ctx.fillStyle = this.theme === "dark" ? "rgba(120, 53, 15, 0.94)" : "rgba(180, 83, 9, 0.92)";
            ctx.beginPath();
            ctx.roundRect(lx, ly, lw, 18, 4);
            ctx.fill();
            ctx.fillStyle = "#fef3c7";
            ctx.fillText(vmLabel, lx + 6, ly + 9);
          }
          ctx.globalAlpha = 1;
        }
        // Hình thoi cam vàng tại điểm phá biên.
        if (Number.isFinite(bxBreak + byBarrier) && bxBreak >= 0 && bxBreak <= rc.plotWidth) {
          ctx.globalAlpha = active ? 1 : 0.45;
          ctx.fillStyle = "#f59e0b";
          ctx.beginPath();
          ctx.moveTo(bxBreak, byBarrier - 5.5);
          ctx.lineTo(bxBreak + 5.5, byBarrier);
          ctx.lineTo(bxBreak, byBarrier + 5.5);
          ctx.lineTo(bxBreak - 5.5, byBarrier);
          ctx.closePath();
          ctx.fill();
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1;
          ctx.stroke();
          ctx.globalAlpha = 1;
        }
      }

      // 2d. Mô hình nến đủ điều kiện (đánh dấu nến mô hình + nhãn Đủ ĐK)
      const cp = ef.candle_pattern;
      if (cp) {
        const px0 = x(cp.pattern_time);
        const py0 = y(ef.break_candle.wick_price);
        if (Number.isFinite(px0 + py0) && px0 >= 0 && px0 <= rc.plotWidth) {
          ctx.globalAlpha = active ? 1 : 0.45;
          ctx.fillStyle = "#f43f5e";
          ctx.beginPath();
          ctx.moveTo(px0, py0 - 6);
          ctx.lineTo(px0 + 6, py0);
          ctx.lineTo(px0, py0 + 6);
          ctx.lineTo(px0 - 6, py0);
          ctx.closePath();
          ctx.fill();
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1;
          ctx.stroke();

          if (active) {
            const skipTag = cp.skipped === "session" ? " · 24/24" : cp.skipped === "confirm" ? " · hồi nhẹ" : "";
            const cpLabel = `${cp.name} · ${cp.passed}/${cp.total} ĐK${skipTag}`;
            ctx.font = '600 10.5px "Be Vietnam Pro", sans-serif';
            ctx.textAlign = "left";
            const lw = Math.ceil(ctx.measureText(cpLabel).width) + 12;
            const lx = Math.max(4, Math.min(rc.plotWidth - lw - 4, px0 - lw / 2));
            const ly = Math.max(24, Math.min(rc.plotHeight - 24, buy ? py0 + 10 : py0 - 26));
            ctx.fillStyle = this.theme === "dark" ? "rgba(136, 19, 55, 0.94)" : "rgba(225, 29, 72, 0.92)";
            ctx.beginPath();
            ctx.roundRect(lx, ly, lw, 18, 4);
            ctx.fill();
            ctx.fillStyle = "#ffe4e6";
            ctx.fillText(cpLabel, lx + 6, ly + 9);
          }
          ctx.globalAlpha = 1;
        }
      }

      // 3. Dấu neo SL dưới râu nến phá + khoảng trống tới vùng cản S/R (cho lệnh đang chọn)
      if (active) {
        const bx = x(ef.break_candle.time);
        const wy = y(ef.break_candle.wick_price);
        const sy = y(plan.stop);
        if (Number.isFinite(bx + wy + sy) && bx >= 0 && bx <= rc.plotWidth) {
          ctx.strokeStyle = positionStyle.stop.badge;
          ctx.lineWidth = 1.5;
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.moveTo(bx, wy);
          ctx.lineTo(bx, sy);
          ctx.stroke();
          ctx.setLineDash([]);
        }
        if (ef.sr.ahead_price !== null) {
          const ey = y(plan.entry);
          const ay = y(ef.sr.ahead_price);
          const gx = bx + halfBar * 2.5;
          if (Number.isFinite(gx + ey + ay) && gx >= 0 && gx <= rc.plotWidth) {
            ctx.strokeStyle = this.theme === "dark" ? "rgba(248, 113, 113, 0.65)" : "rgba(220, 38, 38, 0.55)";
            ctx.lineWidth = 1;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            ctx.moveTo(gx, ey);
            ctx.lineTo(gx, ay);
            ctx.stroke();
            ctx.setLineDash([]);
          }
        }
      }
    }

    // SL đã dời: đường ngang màu cam từ nến quyết định tới lần dời kế tiếp (chỉ hiện khi chọn vị thế đó).
    ctx.strokeStyle = "#f59e0b";
    ctx.lineWidth = 2;
    for (const plan of this.plans) {
      if (plan.id !== this.selected?.id) continue;
      const outcome = plan.reference_outcome;
      const moves = outcome?.stop_moves ?? [];
      moves.forEach((move, k) => {
        const end = moves[k + 1]?.time ?? outcome?.exit_time ?? this.lastTime;
        const left = x(move.time) - halfBar, right = x(end) + halfBar, level = y(move.price);
        if (!Number.isFinite(left + right + level)) return;
        ctx.beginPath();
        ctx.moveTo(left, level);
        ctx.lineTo(right, level);
        ctx.stroke();
        // Bước nối dọc khi SL siết lên từ mức trước
        const prevPrice = k === 0 ? plan.stop : moves[k - 1].price;
        const prevY = y(prevPrice);
        if (Number.isFinite(prevY)) {
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.moveTo(left, prevY);
          ctx.lineTo(left, level);
          ctx.stroke();
          ctx.setLineDash([]);
        }
      });
    }
    ctx.lineWidth = 1;
    const candles: MarkerBox[] = [];
    for (const bar of rc.bars?.() ?? []) {
      const center = x(bar.time);
      if (center + halfBar < 0 || center - halfBar > rc.plotWidth) continue;
      const high = y(bar.high), low = y(bar.low);
      if (!Number.isFinite(high + low)) continue;
      candles.push({ x: center - halfBar, y: Math.min(high, low), w: 2 * halfBar, h: Math.abs(low - high) });
    }
    for (const marker of [...markers].sort(
      (a, b) => Number(a.plan.id === this.selected?.id) - Number(b.plan.id === this.selected?.id),
    )) {
      const index = rc.dataLayer.timeToIndexFloat(marker.time);
      const px = rc.timeScale.indexToX(index);
      const py = marker.price === null ? (marker.label === "W" ? 56 : 28) : y(marker.price);
      if (
        !Number.isFinite(px + py) || px < 0 || px > rc.plotWidth ||
        py < 0 || py > rc.plotHeight
      ) continue;
      // Dấu DỜI nằm cùng phía với SL: dưới giá cho lệnh mua, trên giá cho lệnh bán.
      const below = marker.price === null ||
        ((marker.entry || marker.label === "DỜI") === (marker.plan.direction === "BUY"));
      const active = marker.plan.id === this.selected?.id;
      const hit = drawTradePin(ctx, rc, marker, px, py, below ? 1 : -1, candles, occupied, active);
      if (hit)
        this.hits.unshift({
          ...hit,
          id: marker.plan.id,
          tip: marker.from === undefined
            ? marker.entry ? marker.plan.setup : undefined
            : `SL dời ${fmtPrice(marker.from, getInstrument(marker.plan.symbol).decimals)} → ${fmtPrice(marker.price!, getInstrument(marker.plan.symbol).decimals)} · ${
                marker.why === "pinbar"
                  ? "pinbar ngược ở nến đầu"
                  : marker.why === "volume"
                    ? "pinbar ngược, khối lượng lớn"
                    : marker.why && marker.why !== "reversal"
                      ? marker.why
                      : "đảo chiều cấu trúc (Swing)"
              }`,
        });
    }
    // Hộp tóm tắt nhanh đủ yếu tố vào entry ở góc trên trái khi chọn lệnh 3 trụ cột.
    const selEf = this.selected?.entry_factors;
    if (selEf && this.selected && rc.plotWidth >= 460) {
      const p = this.selected;
      const d1Txt = selEf.d1_vote > 0 ? `Tăng (+${selEf.d1_vote}/3)` : `Giảm (${selEf.d1_vote}/3)`;
      const aheadTxt = selEf.sr.ahead_atr < 50 ? `${selEf.sr.ahead_atr.toFixed(1)} ATR` : "thoáng (>10 ATR)";
      const patsTxt = selEf.cluster.patterns.slice(0, 3).join(", ") || "thuận chiều";
      const mvCnt = p.reference_outcome?.stop_moves?.length ?? 0;
      const dec = getInstrument(p.symbol).decimals;
      const leadLine = selEf.volman
        ? {
            k: "1. Bob Volman:",
            v: `${selEf.volman.label} · EMA 20 @ ${fmtPrice(selEf.volman.ema20_value, dec)} · nến phá ${selEf.break_candle.range_atr} ATR`,
            c: "#f59e0b",
          }
        : selEf.candle_pattern
        ? {
            k: "1. Mô hình nến:",
            v: `${selEf.candle_pattern.name} · ${selEf.candle_pattern.passed}/${selEf.candle_pattern.total} ĐK${
              selEf.candle_pattern.skipped === "session"
                ? " (ngoài phiên)"
                : selEf.candle_pattern.skipped === "confirm"
                  ? " (hồi nhẹ)"
                  : selEf.candle_pattern.wait_bars
                    ? " (đã xác nhận)"
                    : ""
            }`,
            c: "#fb7185",
          }
        : selEf.ema
          ? {
              k: "1. Hồi EMA 1D:",
              v: `EMA ${selEf.ema.period} @ ${fmtPrice(selEf.ema.value, dec)}${selEf.ema.pattern ? ` · ${selEf.ema.pattern}` : ""} · nến biên ${selEf.break_candle.range_atr} ATR`,
              c: "#38bdf8",
            }
          : selEf.sr_retest
            ? {
                k: "1. Retest S/R:",
                v: `vùng ${selEf.sr_retest.touches} chạm (phá trước ${selEf.sr_retest.wait_bars} nến) · nến biên ${selEf.break_candle.range_atr} ATR`,
                c: "#2dd4bf",
              }
            : {
                k: "1. Phá TL:",
                v: `${selEf.trendline?.side === "resistance" ? "kháng cự" : "hỗ trợ"} (${selEf.trendline?.touch_count ?? 2} chạm · ${selEf.trendline?.age ?? 6} nến) · nến biên ${selEf.break_candle.range_atr} ATR`,
                c: "#fbbf24",
              };
      const hudLines = [
        leadLine,
        { k: "2. Cụm 5 nến:", v: `+${selEf.cluster.with_count} (${patsTxt}) ≥ -${selEf.cluster.against_count}`, c: "#c4b5fd" },
        { k: "3. Vùng S/R & D1:", v: `trống ${aheadTxt} · D1 ${d1Txt}`, c: "#6ee7b7" },
        ...(selEf.volman?.entry_gap_atr !== undefined ? [{
          k: "4. Entry nến kế:",
          v: `open so biên ${selEf.volman.entry_from_barrier_atr?.toFixed(2) ?? "—"} ATR · gap ${selEf.volman.entry_gap_atr.toFixed(2)} ATR · phí ${selEf.volman.spread_r?.toFixed(2) ?? "—"}R`,
          c: "#fbbf24",
        }] : []),
        {
          k: selEf.volman?.entry_gap_atr !== undefined ? "5. SL & Dời SL:" : "4. SL & Dời SL:",
          v: `SL ${selEf.volman ? "Tipping Point" : p.direction === "BUY" ? "dưới râu" : "trên râu"} ${fmtPrice(p.stop, dec)} · TP ${selEf.volman ? selEf.volman.target_rr : 3}R · ${selEf.volman ? "Trail swing + phá cực trị" : "Trail T1+C2+Doji"} (${mvCnt} lần)`,
          c: "#93c5fd",
        },
      ];
      ctx.font = '600 11px "Be Vietnam Pro", sans-serif';
      ctx.textAlign = "left";
      const maxLineW = Math.max(
        220,
        ...hudLines.map((l) => ctx.measureText(`${l.k} ${l.v}`).width),
      );
      const boxW = Math.min(rc.plotWidth - 20, maxLineW + 22);
      const boxH = 18 + hudLines.length * 17 + 8;
      const bx = Math.max(10, rc.plotWidth - boxW - 10), by = 10;
      ctx.fillStyle = this.theme === "dark" ? "rgba(15, 22, 32, 0.88)" : "rgba(255, 255, 255, 0.92)";
      ctx.strokeStyle = this.theme === "dark" ? "rgba(71, 85, 105, 0.8)" : "rgba(148, 163, 184, 0.8)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(bx, by, boxW, boxH, 6);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = palette.ink;
      ctx.font = '700 11px "Be Vietnam Pro", sans-serif';
      ctx.fillText(
        `YẾU TỐ ENTRY · ${p.direction === "BUY" ? "MUA" : "BÁN"} @ ${fmtPrice(p.entry, dec)}`,
        bx + 10,
        by + 12,
      );
      let ly = by + 29;
      for (const line of hudLines) {
        ctx.font = '700 10.5px "Be Vietnam Pro", sans-serif';
        ctx.fillStyle = line.c;
        ctx.fillText(line.k, bx + 10, ly);
        const kw = ctx.measureText(line.k).width + 5;
        ctx.font = '500 10.5px "Be Vietnam Pro", sans-serif';
        ctx.fillStyle = palette.ink;
        ctx.fillText(line.v, bx + 10 + kw, ly);
        ly += 17;
      }
    }

    const over = this.hover;
    const found = over && this.hits.find(
      (b) => b.tip && over.x >= b.x && over.x <= b.x + b.w && over.y >= b.y && over.y <= b.y + b.h,
    );
    const tipBoxes: MarkerBox[] = [];
    if (found?.tip) {
      ctx.font = '600 11px "Be Vietnam Pro", sans-serif';
      ctx.textAlign = "left";
      const width = ctx.measureText(found.tip).width + 14;
      const left = Math.max(4, Math.min(found.x + found.w / 2 - width / 2, rc.plotWidth - width - 4));
      const top = found.y > 30 ? found.y - 26 : found.y + found.h + 6;
      ctx.fillStyle = palette.surface;
      ctx.strokeStyle = palette.ink;
      ctx.beginPath();
      ctx.roundRect(left, top, width, 20, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = palette.ink;
      ctx.fillText(found.tip, left + 7, top + 10);
      tipBoxes.push({ x: left, y: top, w: width, h: 20 });
    }
    for (const pill of hoverPills) {
      tipBoxes.push(
        drawTagPill(
          ctx,
          rc.plotWidth,
          rc.plotHeight,
          pill.anchorX,
          pill.anchorY,
          pill.label,
          pill.bg,
          pill.fg,
          tipBoxes,
          pill.border,
        ),
      );
    }
    ctx.restore();
  }
  hitTest(x: number, y: number): PrimitiveHit | null {
    const h = this.hits.find(
      (b) => x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h,
    );
    return h
      ? {
          externalId: `trade:${h.id}`,
          zOrder: "top",
          distance: 0,
          cursor: "pointer",
        }
      : null;
  }
}
