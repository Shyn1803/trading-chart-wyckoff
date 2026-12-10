import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
  Chart,
} from "openalgo-charts";
import type { Plan } from "../lib/types";
import { isGoldStrategy } from "../lib/types";
import { chartTargets, planEnded, planEndTime } from "../lib/planLifecycle";
import { overlayPalette } from "./theme";
import { price } from "../lib/format";
import { drawPositionLevels } from "./positionLevels";
import { drawPositionReadout, positionStyle } from "./positionStyle";

/** A historical bracket is a bounded time interval, never a right-axis order. */
export class PlanWindow implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private plan: Plan | null = null;
  private theme: "dark" | "light" = "dark";
  private first = Infinity;
  private last = -Infinity;
  private pointer: { x: number; y: number } | null = null;
  private hoverBounds: {
    left: number;
    right: number;
    top: number;
    bottom: number;
  } | null = null;
  constructor(private chart: Pick<Chart, "timeScale" | "dataLayer">) {}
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
  ) {
    if (plan?.id !== this.plan?.id) this.hoverBounds = null;
    this.plan = plan;
    this.theme = theme;
    this.first = first;
    this.last = last;
    this.host?.requestUpdate();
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
    const p = this.plan;
    if (!p) return;
    const ended = planEnded(p, this.last),
      finish = planEndTime(p, this.last);
    if (
      (ended && (finish === null || finish < this.first)) ||
      p.confirmed_at > this.last
    )
      return;
    const x = (t: number) =>
      rc.timeScale.indexToX(rc.dataLayer.timeToIndexFloat(t));
    const y = (v: number) => rc.priceScale.priceToY(v);
    const halfBar =
      Math.abs(rc.timeScale.indexToX(1) - rc.timeScale.indexToX(0)) / 2;
    const start = Math.max(0, x(p.confirmed_at) - halfBar);
    const rawEnd = ended ? x(finish!) + halfBar : rc.plotWidth - 4;
    const end = Math.min(rc.plotWidth, rawEnd);
    if (!Number.isFinite(start + end) || end <= start) return;
    const palette = overlayPalette(this.theme);
    const compactHistory = ended && isGoldStrategy(p.strategy);
    const entry = y(p.entry),
      stop = y(p.stop),
      target = y(p.targets[0]);
    this.hoverBounds = {
      left: start,
      right: end,
      top: Math.max(0, Math.min(entry, target, stop)),
      bottom: Math.min(rc.plotHeight, Math.max(entry, target, stop)),
    };
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.beginPath();
    ctx.rect(start, 0, end - start, rc.plotHeight);
    ctx.clip();
    ctx.save();
    if (compactHistory) ctx.globalAlpha = 0.2;
    ctx.fillStyle = compactHistory ? positionStyle.target.fill : palette.rewardFill;
    ctx.fillRect(
      start,
      Math.min(entry, target),
      end - start,
      Math.abs(entry - target),
    );
    ctx.fillStyle = compactHistory ? positionStyle.stop.fill : palette.riskFill;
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
    if (compactHistory) {
      drawPositionLevels(ctx, rc, [
        { y: entry, label: price(p.entry), level: "entry" },
        { y: target, label: price(p.targets[0]), level: "target" },
        { y: stop, label: price(p.stop), level: "stop" },
      ]);
    }
    if (this.isHovered())
      this.drawDetails(ctx, rc, p, start, end, entry, palette);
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
}
