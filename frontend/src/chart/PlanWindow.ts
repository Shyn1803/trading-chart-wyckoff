import type {
  IPrimitive,
  PrimitiveHit,
  PrimitiveHost,
  PrimitiveRenderContext,
  Chart,
} from "openalgo-charts";
import type { Plan } from "../lib/types";
import { TIMEFRAMES, getInstrument, isGoldStrategy } from "../lib/types";
import { chartTargets, planEnded, planEndTime } from "../lib/planLifecycle";
import { overlayPalette } from "./theme";
import { price } from "../lib/format";
import { drawPositionLevels } from "./positionLevels";
import { drawPositionReadout, positionStyle } from "./positionStyle";

export interface PlanDisplaySettings {
  accountSize: number;
  lotSize: number;
  riskPercent: number;
  leverage: number;
  qtyPrecision: number;
  extendBars: number;
  lineColor: string;
  showLines: boolean;
  rewardColor: string;
  riskColor: string;
  fillOpacity: number;
  textColor: string;
  fontSize: number;
  showAxisPrices: boolean;
  statsMode: "full" | "short";
  compactStats: boolean;
  alwaysShowStats: boolean;
  visibleTimeframes: string[];
}

export const DEFAULT_PLAN_DISPLAY: PlanDisplaySettings = {
  accountSize: 1000,
  lotSize: 1,
  riskPercent: 1,
  leverage: 100,
  qtyPrecision: 2,
  extendBars: 8,
  lineColor: "#64748b",
  showLines: true,
  rewardColor: "#26a69a",
  riskColor: "#ef5350",
  fillOpacity: 0.22,
  textColor: "#ffffff",
  fontSize: 12,
  showAxisPrices: false,
  statsMode: "full",
  compactStats: false,
  alwaysShowStats: false,
  visibleTimeframes: [...TIMEFRAMES],
};

function hexToRgba(hex: string, alpha: number, fallback: string): string {
  const m = /^#([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return fallback;
  const n = parseInt(m[1], 16);
  const r = (n >> 16) & 255;
  const g = (n >> 8) & 255;
  const b = n & 255;
  return `rgba(${r}, ${g}, ${b}, ${Math.max(0.05, Math.min(0.85, alpha))})`;
}

function drawPill(
  ctx: CanvasRenderingContext2D,
  xCenter: number,
  yTop: number,
  lines: string[],
  bg: string,
  fg: string,
  fontSize: number,
  plotWidth: number,
  plotHeight: number,
  borderColor?: string,
) {
  ctx.font = `600 ${fontSize}px "Be Vietnam Pro", "IBM Plex Mono", sans-serif`;
  const padX = 9;
  const padY = 5;
  const lineH = fontSize + 4;
  const w = Math.max(...lines.map((l) => Math.ceil(ctx.measureText(l).width))) + padX * 2;
  const h = lines.length * lineH + padY * 2 - 2;
  const left = Math.max(4, Math.min(plotWidth - w - 4, xCenter - w / 2));
  const top = Math.max(4, Math.min(plotHeight - h - 4, yTop));
  ctx.fillStyle = bg;
  ctx.beginPath();
  ctx.roundRect(left, top, w, h, 4);
  ctx.fill();
  if (borderColor) {
    ctx.strokeStyle = borderColor;
    ctx.lineWidth = 1;
    ctx.stroke();
  }
  ctx.fillStyle = fg;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  lines.forEach((l, idx) => {
    ctx.fillText(l, left + w / 2, top + padY + idx * lineH + lineH / 2 - 1);
  });
}

function drawSquareHandle(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  size: number,
  fill = "#ffffff",
  stroke = "#2962ff",
) {
  const half = size / 2;
  ctx.fillStyle = fill;
  ctx.strokeStyle = stroke;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.roundRect(cx - half, cy - half, size, size, 2);
  ctx.fill();
  ctx.stroke();
}

export interface BoxRect {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

/** A historical bracket is a bounded time interval, never a right-axis order. */
export class PlanWindow implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private plan: Plan | null = null;
  private theme: "dark" | "light" = "dark";
  private first = Infinity;
  private last = -Infinity;
  private lastClose: number | null = null;
  private timeframe = "1h";
  private pointer: { x: number; y: number } | null = null;
  private hoverBounds: BoxRect | null = null;
  private editing = false;
  private locked = false;
  private display: PlanDisplaySettings = { ...DEFAULT_PLAN_DISPLAY };
  private customTimes = new Map<string, { start?: number; end?: number }>();
  private currentStep = 3600;
  private onAnchor?: (rect: BoxRect | null, editing: boolean) => void;
  private onEditingChange?: (editing: boolean) => void;
  private editZones: {
    left: number;
    right: number;
    top: number;
    bottom: number;
    entryY: number;
    levels: { id: string; y: number; color: string }[];
    priceScale: PrimitiveRenderContext["priceScale"];
  } | null = null;
  constructor(private chart: Pick<Chart, "timeScale" | "dataLayer">) {}
  setAnchorListeners(
    onAnchor: (rect: BoxRect | null, editing: boolean) => void,
    onEditingChange: (editing: boolean) => void,
  ) {
    this.onAnchor = onAnchor;
    this.onEditingChange = onEditingChange;
  }
  zOrder() {
    return "normal" as const;
  }
  attached(host: PrimitiveHost) {
    this.host = host;
  }
  detached() {
    this.host = null;
  }
  update(
    plan: Plan | null,
    theme: "dark" | "light",
    first: number,
    last: number,
    timeframe = "1h",
    lastClose: number | null = null,
  ) {
    const changedId = plan?.id !== this.plan?.id;
    if (changedId) {
      this.hoverBounds = null;
      this.editZones = null;
      if (this.editing) {
        this.editing = false;
        this.onEditingChange?.(false);
      }
      if (!plan) this.onAnchor?.(null, false);
    }
    this.plan = plan;
    this.theme = theme;
    this.first = first;
    this.last = last;
    this.timeframe = timeframe;
    this.lastClose = lastClose;
    this.host?.requestUpdate();
  }
  toggleEditing(force?: boolean) {
    const next = force ?? !this.editing;
    if (next !== this.editing) {
      this.editing = next;
      this.onEditingChange?.(next);
      this.host?.requestUpdate();
    }
  }
  setLocked(locked: boolean) {
    this.locked = locked;
    this.host?.requestUpdate();
  }
  isLocked(): boolean {
    return this.locked;
  }
  setDisplay(next: PlanDisplaySettings) {
    this.display = { ...next, visibleTimeframes: [...next.visibleTimeframes] };
    this.host?.requestUpdate();
  }
  setRightTime(time: number) {
    if (this.locked) return;
    const p = this.plan;
    if (!p || !Number.isFinite(time)) return;
    const prev = this.customTimes.get(p.id) ?? {};
    const startT = prev.start ?? p.confirmed_at;
    const minEnd = startT + Math.max(60, this.currentStep);
    this.customTimes.set(p.id, { ...prev, end: Math.max(minEnd, time) });
    this.host?.requestUpdate();
  }
  setLeftTime(time: number) {
    if (this.locked) return;
    const p = this.plan;
    if (!p || !Number.isFinite(time)) return;
    const prev = this.customTimes.get(p.id) ?? {};
    const curEnd =
      prev.end ?? this.last + this.display.extendBars * Math.max(60, this.currentStep);
    const maxStart = curEnd - Math.max(60, this.currentStep);
    this.customTimes.set(p.id, { ...prev, start: Math.min(maxStart, time) });
    this.host?.requestUpdate();
  }
  resetCustomTimes(planId?: string) {
    if (planId) this.customTimes.delete(planId);
    else this.customTimes.clear();
    this.host?.requestUpdate();
  }
  getCustomTimes(planId: string): { start?: number; end?: number } | null {
    const v = this.customTimes.get(planId);
    return v ? { ...v } : null;
  }
  setCustomTimes(planId: string, times: { start?: number; end?: number } | null) {
    if (times) this.customTimes.set(planId, { ...times });
    else this.customTimes.delete(planId);
    this.host?.requestUpdate();
  }
  containsPoint(x: number, y: number): boolean {
    const z = this.editZones;
    return !!z && x >= z.left - 8 && x <= z.right + 8 && y >= z.top - 6 && y <= z.bottom + 6;
  }
  setHover(pointer: { x: number; y: number } | null) {
    const before = this.isHovered();
    this.pointer = pointer;
    if (before !== this.isHovered()) this.host?.requestUpdate();
  }
  private isHovered() {
    const p = this.pointer;
    const bounds = this.hoverBounds;
    return (
      !!p &&
      !!bounds &&
      p.x >= bounds.left &&
      p.x <= bounds.right &&
      p.y >= bounds.top &&
      p.y <= bounds.bottom
    );
  }
  autoscaleInfo() {
    const p = this.plan;
    if (!p || !planEnded(p, this.last)) return null;
    const end = planEndTime(p, this.last);
    if (end === null || end < this.first || p.confirmed_at > this.last)
      return null;
    const visible = this.chart.timeScale.getVisibleLogicalRange();
    const from = this.chart.dataLayer.timeToIndexFloat(p.confirmed_at) - 0.5;
    const to = this.chart.dataLayer.timeToIndexFloat(end) + 0.5;
    if (to < visible.from || from > visible.to) return null;
    const targets = chartTargets(p);
    return {
      min: Math.min(p.entry, p.stop, ...targets),
      max: Math.max(p.entry, p.stop, ...targets),
    };
  }
  draw(ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) {
    this.hoverBounds = null;
    this.editZones = null;
    const p = this.plan;
    if (!p) {
      this.onAnchor?.(null, this.editing);
      return;
    }
    const ended = planEnded(p, this.last),
      finish = planEndTime(p, this.last);
    if (
      (ended && (finish === null || finish < this.first)) ||
      p.confirmed_at > this.last
    ) {
      this.onAnchor?.(null, this.editing);
      return;
    }
    if (
      !ended &&
      this.display.visibleTimeframes.length > 0 &&
      !this.display.visibleTimeframes.includes(this.timeframe)
    ) {
      this.onAnchor?.(null, this.editing);
      return;
    }
    const x = (t: number) =>
      rc.timeScale.indexToX(rc.dataLayer.timeToIndexFloat(t));
    const y = (v: number) => rc.priceScale.priceToY(v);
    const halfBar =
      Math.abs(rc.timeScale.indexToX(1) - rc.timeScale.indexToX(0)) / 2;
    const stepGuess = Math.abs(
      rc.dataLayer.indexToTimeFloat(1) - rc.dataLayer.indexToTimeFloat(0),
    );
    if (Number.isFinite(stepGuess) && stepGuess > 0) this.currentStep = stepGuess;
    const custom = !ended ? this.customTimes.get(p.id) : undefined;
    const startTime = custom?.start ?? p.confirmed_at;
    const start = Math.max(0, x(startTime) - halfBar);
    const lastX = x(this.last);
    const barW = Math.max(1, halfBar * 2);
    const defaultOpenEnd = Number.isFinite(lastX)
      ? Math.max(start, lastX) + halfBar + this.display.extendBars * barW
      : rc.plotWidth - 4;
    const customOpenEnd = custom?.end != null ? x(custom.end) + halfBar : null;
    const rawEnd = ended
      ? x(finish!) + halfBar
      : Math.max(start + barW, customOpenEnd ?? defaultOpenEnd);
    const end = Math.min(ended ? rc.plotWidth : rc.plotWidth - 4, rawEnd);
    if (!Number.isFinite(start + end) || end <= start) {
      this.onAnchor?.(null, this.editing);
      return;
    }
    const palette = overlayPalette(this.theme);
    const compactHistory = ended && isGoldStrategy(p.strategy);
    const entry = y(p.entry),
      stop = y(p.stop),
      target = y(p.targets[0]);
    const boxRect: BoxRect = {
      left: start,
      right: end,
      top: Math.max(0, Math.min(entry, target, stop)),
      bottom: Math.min(rc.plotHeight, Math.max(entry, target, stop)),
    };
    this.hoverBounds = boxRect;
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.beginPath();
    ctx.rect(start, 0, end - start, rc.plotHeight);
    ctx.clip();
    ctx.save();
    if (compactHistory) ctx.globalAlpha = 0.2;
    ctx.fillStyle = compactHistory
      ? positionStyle.target.fill
      : ended
        ? palette.rewardFill
        : hexToRgba(
            this.display.rewardColor,
            this.display.fillOpacity,
            palette.rewardFill,
          );
    ctx.fillRect(
      start,
      Math.min(entry, target),
      end - start,
      Math.abs(entry - target),
    );
    ctx.fillStyle = compactHistory
      ? positionStyle.stop.fill
      : ended
        ? palette.riskFill
        : hexToRgba(
            this.display.riskColor,
            this.display.fillOpacity,
            palette.riskFill,
          );
    ctx.fillRect(
      start,
      Math.min(entry, stop),
      end - start,
      Math.abs(entry - stop),
    );
    ctx.restore();
    if (compactHistory) {
      ctx.strokeStyle = palette.entry;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(start, entry);
      ctx.lineTo(end, entry);
      ctx.stroke();
      const outcome = p.reference_outcome;
      if (outcome?.entry_time != null && outcome.exit_price != null && finish != null) {
        ctx.setLineDash([4, 5]);
        ctx.beginPath();
        ctx.moveTo(x(outcome.entry_time), entry);
        ctx.lineTo(x(finish), y(outcome.exit_price));
        ctx.stroke();
      }
    } else {
      ctx.fillStyle = palette.entryFill;
      ctx.fillRect(
        start,
        Math.min(y(p.entry_high), y(p.entry_low)),
        end - start,
        Math.abs(y(p.entry_high) - y(p.entry_low)),
      );
    }
    if (ended && !compactHistory) {
      const levels = [
        { value: p.entry, name: "E", color: palette.entry },
        { value: p.stop, name: "SL", color: palette.loss },
        ...chartTargets(p).map((value, index) => ({
          value,
          name: `TP${index + 1}`,
          color: palette.profit,
        })),
      ];
      ctx.font = '11px "IBM Plex Mono", monospace';
      ctx.textBaseline = "middle";
      for (const level of levels) {
        const py = y(level.value);
        ctx.strokeStyle = level.color;
        ctx.lineWidth = 1;
        ctx.setLineDash([3, 4]);
        ctx.beginPath();
        ctx.moveTo(start, py);
        ctx.lineTo(end, py);
        ctx.stroke();
        ctx.setLineDash([]);
        const full = `${level.name} ${price(level.value)}`;
        const text =
          ctx.measureText(full).width + 12 < end - start ? full : level.name;
        const width = ctx.measureText(text).width + 10;
        if (width < end - start) {
          ctx.fillStyle = palette.surface;
          const labelX = end - width - 3;
          ctx.fillRect(labelX, py - 17, width, 16);
          ctx.fillStyle = level.color;
          ctx.fillText(text, labelX + 5, py - 9);
        }
      }
      if (rawEnd >= 0 && rawEnd <= rc.plotWidth) {
        ctx.strokeStyle =
          p.status === "target_hit"
            ? palette.profit
            : p.status === "invalidated"
              ? palette.loss
              : palette.warning;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(end - 1, Math.min(stop, target));
        ctx.lineTo(end - 1, Math.max(stop, target));
        ctx.stroke();
      }
    }
    ctx.restore();

    if (!ended) {
      const levels = [
        { id: "plan-line:target0", y: target, color: this.display.rewardColor },
        { id: "plan-line:entry", y: entry, color: this.display.lineColor },
        { id: "plan-line:stop", y: stop, color: this.display.riskColor },
      ];
      this.editZones = {
        left: start,
        right: end,
        top: boxRect.top,
        bottom: boxRect.bottom,
        entryY: entry,
        levels,
        priceScale: rc.priceScale,
      };
      this.onAnchor?.(boxRect, this.editing);
      const showHandles = this.editing || this.isHovered();
      ctx.save();
      ctx.scale(rc.dpr, rc.dpr);
      if (this.display.showLines || showHandles) {
        for (const lv of levels) {
          if (!Number.isFinite(lv.y) || lv.y < 0 || lv.y > rc.plotHeight) continue;
          ctx.strokeStyle = lv.color;
          ctx.globalAlpha = showHandles ? 0.9 : 0.6;
          ctx.lineWidth = lv.id === "plan-line:entry" ? 1.2 : 1;
          ctx.beginPath();
          ctx.moveTo(start, lv.y);
          ctx.lineTo(end, lv.y);
          ctx.stroke();
        }
        ctx.globalAlpha = 1;
      }
      if (showHandles && !this.locked) {
        const sqSize = this.editing ? 9 : 7;
        for (const [hx, hy] of [
          [start, target],
          [start, entry],
          [start, stop],
          [end, entry],
        ]) {
          if (Number.isFinite(hy) && hy >= 0 && hy <= rc.plotHeight) {
            drawSquareHandle(ctx, hx, hy, sqSize);
          }
        }
      }
      if (this.display.alwaysShowStats || showHandles) {
        this.drawTradingViewPills(ctx, rc, p, start, end, entry, target, stop);
      }
      ctx.restore();
    } else {
      this.onAnchor?.(null, false);
    }

    if (compactHistory || (!ended && this.display.showAxisPrices)) {
      drawPositionLevels(ctx, rc, [
        { y: entry, label: price(p.entry), level: "entry" },
        { y: target, label: price(p.targets[0]), level: "target" },
        { y: stop, label: price(p.stop), level: "stop" },
      ]);
    }
    if (ended && this.isHovered()) {
      this.drawDetails(ctx, rc, p, start, end, entry, palette);
    }
  }

  private drawTradingViewPills(
    ctx: CanvasRenderingContext2D,
    rc: PrimitiveRenderContext,
    p: Plan,
    start: number,
    end: number,
    entryY: number,
    targetY: number,
    stopY: number,
  ) {
    const sign = p.direction === "BUY" ? 1 : -1;
    const dec = getInstrument(p.symbol).decimals;
    const tick = Math.pow(10, -dec);
    const gain = Math.abs(p.targets[0] - p.entry);
    const risk = Math.abs(p.entry - p.stop);
    const gainTicks = Math.round(gain / tick);
    const riskTicks = Math.round(risk / tick);
    const pctGain = p.entry > 0 ? (gain / p.entry) * 100 : 0;
    const pctRisk = p.entry > 0 ? (risk / p.entry) * 100 : 0;
    const rr = risk > 0 ? gain / risk : p.rr;
    const lotSize = Math.max(0.0001, this.display.lotSize || 1);
    const leverage = Math.max(1, this.display.leverage || 100);
    const budget = (this.display.accountSize * this.display.riskPercent) / 100;
    const rawUnits = risk > 0 && budget > 0 ? budget / risk : 0;
    const maxUnits = p.entry > 0 ? (this.display.accountSize * leverage) / p.entry : Infinity;
    const units = Math.min(rawUnits, maxUnits);
    const lots = units / lotSize;
    const targetValue = this.display.accountSize + units * gain;
    const stopValue = Math.max(0, this.display.accountSize - units * risk);
    const liveMove = this.lastClose != null ? (this.lastClose - p.entry) * sign : null;
    const livePnl = liveMove != null && units > 0 ? liveMove * units : null;
    const liveR = liveMove != null && risk > 0 ? liveMove / risk : null;
    const cx = (start + end) / 2;
    const fs = this.display.fontSize;
    const compact = this.display.compactStats || this.display.statsMode === "short";
    const lineH = fs + 4;
    const pillH = lineH + 8;

    const tpLines = compact
      ? [`+${pctGain.toFixed(2)}% · ${price(p.targets[0])}`]
      : [`Mục tiêu: ${price(gain)} (${pctGain.toFixed(2)}%) ${gainTicks}, Giá trị: ${targetValue.toFixed(2)}`];
    const slLines = compact
      ? [`-${pctRisk.toFixed(2)}% · ${price(p.stop)}`]
      : [`Dừng: ${price(risk)} (${pctRisk.toFixed(2)}%) ${riskTicks}, Giá trị: ${stopValue.toFixed(2)}`];
    const pnlLabel =
      livePnl != null
        ? `${livePnl >= 0 ? "+" : ""}${livePnl.toFixed(2)}`
        : liveMove != null
          ? `${liveMove >= 0 ? "+" : ""}${price(liveMove)}`
          : null;
    const midLines = compact
      ? [`R:R 1:${rr.toFixed(2)}`]
      : [
          ...(pnlLabel != null
            ? [`Mở Lãi/lỗ: ${pnlLabel}${lots > 0 ? `, S.Lg: ${lots.toFixed(this.display.qtyPrecision)}` : ""}`]
            : []),
          `Tỷ lệ rủi ro/lợi nhuận: 1:${rr.toFixed(2)}`,
        ];

    const midBg = liveR != null && liveR < 0 ? this.display.riskColor : this.display.rewardColor;
    const tpTop = sign === 1 ? targetY - pillH - 6 : targetY + 6;
    const slTop = sign === 1 ? stopY + 6 : stopY - pillH - 6;
    const midH = midLines.length * lineH + 8;
    const midTop = sign === 1 ? entryY + 6 : entryY - midH - 6;

    drawPill(ctx, cx, tpTop, tpLines, this.display.rewardColor, this.display.textColor, fs, rc.plotWidth, rc.plotHeight);
    drawPill(ctx, cx, midTop, midLines, midBg, this.display.textColor, fs, rc.plotWidth, rc.plotHeight, "#ffffff");
    drawPill(ctx, cx, slTop, slLines, this.display.riskColor, this.display.textColor, fs, rc.plotWidth, rc.plotHeight);
  }

  private drawDetails(
    ctx: CanvasRenderingContext2D,
    rc: PrimitiveRenderContext,
    plan: Plan,
    start: number,
    end: number,
    entryY: number,
    palette: ReturnType<typeof overlayPalette>,
  ) {
    if (isGoldStrategy(plan.strategy)) {
      drawPositionReadout(
        ctx,
        rc,
        {
          start,
          end,
          entryY,
          targetY: rc.priceScale.priceToY(plan.targets[0]),
          stopY: rc.priceScale.priceToY(plan.stop),
        },
        [
          { label: "TP1", value: price(plan.targets[0]), level: "target" },
          { label: "Giá vào", value: price(plan.entry) },
          { label: "SL", value: price(plan.stop), level: "stop" },
          {
            label: plan.net_rr === undefined ? "R:R" : "R:R sau spread",
            value: `1:${(plan.net_rr ?? plan.rr).toFixed(2)}`,
          },
        ],
      );
      return;
    }
    const rows = [
      { label: "TP1", value: price(plan.targets[0]), color: palette.profit },
      { label: "Entry", value: price(plan.entry), color: palette.entry },
      { label: "SL", value: price(plan.stop), color: palette.loss },
      {
        label: "R:R",
        value: `1:${plan.rr.toFixed(2)}`,
        color: palette.ink,
      },
    ];
    const width = 174;
    const height = 90;
    if (rc.plotWidth < width + 12 || rc.plotHeight < height + 12) return;
    const x = Math.min(rc.plotWidth - width - 6, end + 10);
    const left = x >= end ? x : Math.max(6, start - width - 10);
    const top = Math.max(
      6,
      Math.min(rc.plotHeight - height - 6, entryY - height / 2),
    );
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.fillStyle = palette.surface;
    ctx.strokeStyle = palette.entry;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(left, top, width, height, 7);
    ctx.fill();
    ctx.stroke();
    ctx.font = '11px "IBM Plex Mono", monospace';
    ctx.textBaseline = "middle";
    rows.forEach(({ label, value, color }, i) => {
      const y = top + 16 + i * 19;
      ctx.textAlign = "left";
      ctx.fillStyle = palette.ink;
      ctx.fillText(label, left + 10, y);
      ctx.textAlign = "right";
      ctx.fillStyle = color;
      ctx.fillText(value, left + width - 10, y);
    });
    ctx.restore();
  }
  hitTest(x: number, y: number, rc?: PrimitiveRenderContext): PrimitiveHit | null {
    const z = this.editZones;
    if (!z) return null;
    if (x < z.left - 10 || x > z.right + 10) return null;
    if (!this.locked) {
      const dRightEntry = Math.hypot(x - z.right, y - z.entryY);
      if (dRightEntry <= 10 || (y >= z.top - 6 && y <= z.bottom + 6 && Math.abs(x - z.right) <= 8)) {
        return {
          externalId: "plan-box:width",
          hoverKey: "plan-box:width",
          zOrder: "top",
          distance: Math.max(0.25, Math.min(dRightEntry, Math.abs(x - z.right))),
          cursor: "ew-resize",
          priceScale: rc?.priceScale ?? z.priceScale,
          draggable: true,
        };
      }
      let best: { id: string; dist: number } | null = null;
      for (const lv of z.levels) {
        if (!Number.isFinite(lv.y)) continue;
        const d = Math.abs(y - lv.y);
        if (d <= 8 && (!best || d < best.dist)) best = { id: lv.id, dist: d };
      }
      if (best) {
        return {
          externalId: best.id,
          hoverKey: best.id,
          zOrder: "top",
          distance: Math.max(0.25, best.dist),
          cursor: "ns-resize",
          priceScale: rc?.priceScale ?? z.priceScale,
          draggable: true,
        };
      }
      if (y >= z.top - 6 && y <= z.bottom + 6 && Math.abs(x - z.left) <= 8) {
        return {
          externalId: "plan-box:start",
          hoverKey: "plan-box:start",
          zOrder: "top",
          distance: Math.max(0.25, Math.abs(x - z.left)),
          cursor: "ew-resize",
          priceScale: rc?.priceScale ?? z.priceScale,
          draggable: true,
        };
      }
    }
    if (x >= z.left && x <= z.right && y >= z.top && y <= z.bottom) {
      return {
        externalId: "plan-box:edit",
        hoverKey: "plan-box:edit",
        zOrder: "normal",
        distance: 2,
        cursor: "pointer",
      };
    }
    return null;
  }
}
