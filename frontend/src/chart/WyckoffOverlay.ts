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
    _plan: Plan | null,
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
    _plan: Plan | null,
    event: string | null,
    theme: "dark" | "light",
  ) {
    this.analysis = analysis;
    this.layers = layers;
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
    if (this.layers.ranges) {
      const range = this.analysis.ranges.at(-1);
      if (range) {
        const left = Math.max(0, x(range.start)),
          right = Math.min(w, x(range.end)),
          top = y(range.high),
          bottom = y(range.low);
        ctx.fillStyle = palette.rangeFill;
        ctx.fillRect(left, top, right - left, bottom - top);
        ctx.strokeStyle = palette.warning;
        ctx.lineWidth = 1;
        ctx.setLineDash([5, 5]);
        for (const level of [top, bottom]) {
          ctx.beginPath();
          ctx.moveTo(left, level);
          ctx.lineTo(right, level);
          ctx.stroke();
        }
        ctx.setLineDash([]);
        ctx.fillStyle = palette.warning;
        if (top > 12 && top < h - 16)
          ctx.fillText("TR · KHÁNG CỰ", Math.max(10, left + 8), top - 10);
        if (bottom > 12 && bottom < h - 16)
          ctx.fillText("TR · HỖ TRỢ", Math.max(10, left + 8), bottom + 12);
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
