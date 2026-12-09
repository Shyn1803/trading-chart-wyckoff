import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
  Chart,
} from "openalgo-charts";
import type { Plan } from "../lib/types";
import { planEnded, planEndTime } from "../lib/planLifecycle";
import { overlayPalette } from "./theme";
import { price } from "../lib/format";

/** A historical bracket is a bounded time interval, never a right-axis order. */
export class PlanWindow implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private plan: Plan | null = null;
  private theme: "dark" | "light" = "dark";
  private first = Infinity;
  private last = -Infinity;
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
    this.plan = plan;
    this.theme = theme;
    this.first = first;
    this.last = last;
    this.host?.requestUpdate();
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
    return {
      min: Math.min(p.entry, p.stop, ...p.targets),
      max: Math.max(p.entry, p.stop, ...p.targets),
    };
  }
  draw(ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) {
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
    const entry = y(p.entry),
      stop = y(p.stop),
      target = y(p.targets[0]);
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.beginPath();
    ctx.rect(start, 0, end - start, rc.plotHeight);
    ctx.clip();
    ctx.fillStyle = "rgba(64,195,151,.055)";
    ctx.fillRect(
      start,
      Math.min(entry, target),
      end - start,
      Math.abs(entry - target),
    );
    ctx.fillStyle = "rgba(237,112,121,.065)";
    ctx.fillRect(
      start,
      Math.min(entry, stop),
      end - start,
      Math.abs(entry - stop),
    );
    ctx.fillStyle = "rgba(111,162,231,.13)";
    ctx.fillRect(
      start,
      Math.min(y(p.entry_high), y(p.entry_low)),
      end - start,
      Math.abs(y(p.entry_high) - y(p.entry_low)),
    );
    if (ended) {
      const levels = [
        { value: p.entry, name: "ENTRY", color: palette.entry },
        { value: p.stop, name: "SL", color: palette.loss },
        ...p.targets.map((value, i) => ({
          value,
          name: `TP${i + 1}`,
          color: palette.profit,
        })),
      ];
      ctx.font = '11px "IBM Plex Mono", monospace';
      ctx.textBaseline = "middle";
      for (const level of levels) {
        const py = y(level.value);
        ctx.strokeStyle = level.color;
        ctx.lineWidth = 1.5;
        ctx.setLineDash([5, 4]);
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
          ctx.fillRect(start + 2, py - 17, width, 16);
          ctx.fillStyle = level.color;
          ctx.fillText(text, start + 7, py - 9);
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
  }
}
