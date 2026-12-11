import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
  PrimitiveHit,
} from "openalgo-charts";
import type { Analysis, Layers, Plan } from "../lib/types";
import { overlayPalette } from "./theme";

type HitBox = {
  id: string;
  x: number;
  y: number;
  width: number;
  height: number;
};

/** All geometry uses the chart's time/price scales, including zoom, pan and DPR. */
export class WyckoffOverlay implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private hits: HitBox[] = [];
  private theme: "dark" | "light" = "dark";
  constructor(
    private analysis: Analysis | null,
    private layers: Layers,
    private plan: Plan | null,
    private selectedEvent: string | null,
  ) {}
  zOrder() {
    return "normal" as const;
  }
  attached(host: PrimitiveHost) {
    this.host = host;
  }
  detached() {
    this.host = null;
    this.hits = [];
  }
  update(
    analysis: Analysis | null,
    layers: Layers,
    plan: Plan | null,
    event: string | null,
    theme: "dark" | "light",
  ) {
    this.analysis = analysis;
    this.layers = layers;
    this.plan = plan;
    this.selectedEvent = event;
    this.theme = theme;
    this.host?.requestUpdate();
  }
  draw(ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) {
    this.hits = [];
    if (!this.analysis) return;
    const x = (time: number) =>
      rc.timeScale.indexToX(rc.dataLayer.timeToIndexFloat(time));
    const y = (p: number) => rc.priceScale.priceToY(p);
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    const palette = overlayPalette(this.theme);
    ctx.font = '11px "IBM Plex Mono", monospace';
    ctx.textBaseline = "middle";
    const w = rc.plotWidth,
      h = rc.plotHeight;
    if (this.plan) {
      const at = x(this.plan.time);
      if (at >= 0 && at <= w) {
        ctx.strokeStyle = palette.entry;
        ctx.setLineDash([3, 4]);
        ctx.beginPath();
        ctx.moveTo(at, 0);
        ctx.lineTo(at, h);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }
    if (this.layers.zones) {
      for (const zone of this.analysis.zones ?? []) {
        const left = Math.max(0, x(zone.start));
        const top = y(zone.high), bottom = y(zone.low);
        if (!Number.isFinite(left) || bottom < 0 || top > h || left >= w) continue;
        const [color, fill, name] =
          zone.kind === "support"
            ? [palette.profit, palette.supportFill, "HỖ TRỢ"]
            : zone.kind === "resistance"
              ? [palette.loss, palette.resistanceFill, "KHÁNG CỰ"]
              : [palette.warning, palette.entryFill, "ĐANG TEST VÙNG"];
        ctx.fillStyle = fill;
        ctx.fillRect(left, top, w - left, Math.max(3, bottom - top));
        ctx.strokeStyle = color;
        ctx.globalAlpha = 0.6;
        ctx.strokeRect(left, top, w - left, Math.max(3, bottom - top));
        ctx.globalAlpha = 1;
        const text = `${name} ${zone.low.toFixed(2)}–${zone.high.toFixed(2)} · ${[...zone.sources, `${zone.touches} lần`].join(" · ")}`;
        const textWidth = ctx.measureText(text).width, middle = (top + bottom) / 2;
        ctx.fillStyle = palette.surface;
        ctx.fillRect(w - textWidth - 12, middle - 7, textWidth + 8, 14);
        ctx.fillStyle = color;
        ctx.fillText(text, w - textWidth - 8, middle);
      }
    }
    if (this.layers.ranges) {
      const range = this.analysis.ranges.at(-1);
      if (range) {
        const left = Math.max(0, x(range.start)),
          right = Math.min(w, x(range.end)),
          top = y(range.high),
          bottom = y(range.low);
        if (right > left) {
          const band =
            Math.sign(bottom - top) * Math.min(7, Math.abs(bottom - top) / 3);
          const levels = [
            {
              y: top,
              depth: band,
              color: palette.loss,
              fill: palette.resistanceFill,
              label: "TR · KHÁNG CỰ",
              labelOffset: -10,
            },
            {
              y: bottom,
              depth: -band,
              color: palette.profit,
              fill: palette.supportFill,
              label: "TR · HỖ TRỢ",
              labelOffset: 12,
            },
          ];
          ctx.lineWidth = 1;
          for (const level of levels) {
            ctx.fillStyle = level.fill;
            ctx.fillRect(left, level.y, right - left, level.depth);
            ctx.strokeStyle = level.color;
            ctx.globalAlpha = 0.65;
            ctx.setLineDash([5, 5]);
            ctx.beginPath();
            ctx.moveTo(left, level.y);
            ctx.lineTo(right, level.y);
            ctx.stroke();
            ctx.setLineDash([]);
            ctx.globalAlpha = 1;
            const labelY = level.y + level.labelOffset;
            if (labelY > 8 && labelY < h - 8) {
              ctx.fillStyle = level.color;
              ctx.fillText(level.label, Math.max(10, left + 8), labelY);
            }
          }
        }
      }
    }
    if (this.layers.swings) {
      ctx.fillStyle = palette.neutral;
      for (const swing of this.analysis.swings) {
        const px = x(swing.time),
          py = y(swing.price);
        if (px < 0 || px > w) continue;
        ctx.beginPath();
        ctx.arc(px, py, 2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    if (this.layers.events) {
      const occupied: { x: number; y: number }[] = [];
      for (const event of [...this.analysis.events].reverse()) {
        const px = x(event.time);
        if (px < 10 || px > w - 25) continue;
        const bull = event.direction === "bullish",
          color = bull ? palette.profit : palette.loss;
        const py = y(event.price);
        if (py < 5 || py > h - 10) continue;
        let labelY = py + (bull ? 25 : -25);
        if (
          occupied.some(
            (p) => Math.abs(p.x - px) < 46 && Math.abs(p.y - labelY) < 19,
          )
        )
          labelY += bull ? 23 : -23;
        if (
          occupied.some(
            (p) => Math.abs(p.x - px) < 32 && Math.abs(p.y - labelY) < 19,
          ) &&
          event.id !== this.selectedEvent
        )
          continue;
        labelY = Math.max(14, Math.min(h - 14, labelY));
        occupied.push({ x: px, y: labelY });
        const text =
            ({ Spring: "SP", Test: "T" } as Record<string, string>)[
              event.kind
            ] ?? event.kind,
          width = ctx.measureText(text).width + 14,
          left = px - width / 2;
        ctx.strokeStyle = color;
        ctx.globalAlpha = 0.9;
        ctx.beginPath();
        ctx.moveTo(px, py + (bull ? 4 : -4));
        ctx.lineTo(px, labelY + (bull ? -9 : 9));
        ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.fillStyle = bull ? palette.bullBg : palette.bearBg;
        ctx.strokeStyle = event.id === this.selectedEvent ? palette.ink : color;
        ctx.lineWidth = event.id === this.selectedEvent ? 1.5 : 0.7;
        ctx.beginPath();
        ctx.roundRect(left, labelY - 9, width, 18, 3);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = color;
        ctx.fillText(text, left + 7, labelY);
        this.hits.push({
          id: event.id,
          x: left,
          y: labelY - 10,
          width,
          height: 20,
        });
      }
    }
    ctx.restore();
  }
  hitTest(x: number, y: number): PrimitiveHit | null {
    const hit = this.hits.find(
      (b) => x >= b.x && x <= b.x + b.width && y >= b.y && y <= b.y + b.height,
    );
    return hit
      ? { externalId: hit.id, zOrder: "normal", distance: 0, cursor: "pointer" }
      : null;
  }
}
