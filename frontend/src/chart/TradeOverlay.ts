import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
  PrimitiveHit,
} from "openalgo-charts";
import type { Plan } from "../lib/types";
import { tradeMarkers } from "../lib/planLifecycle";
import { overlayPalette } from "./theme";

/** Reference entries/exits use the same time and price transforms as candles. */
export class TradeOverlay implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private hits: { id: string; x: number; y: number; w: number; h: number }[] =
    [];
  private plans: Plan[] = [];
  private selected: Plan | null = null;
  private theme: "dark" | "light" = "dark";
  private firstTime = Infinity;
  private lastTime = -Infinity;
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
        (m.label !== "W" || m.plan.id === this.selected?.id),
    );
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.beginPath();
    ctx.rect(0, 0, rc.plotWidth, rc.plotHeight);
    ctx.clip();
    ctx.font = '600 11px "IBM Plex Mono", monospace';
    ctx.textBaseline = "middle";
    const selected = markers.filter(
      (m) => m.plan.id === this.selected?.id && m.price !== null,
    );
    if (
      selected.length === 2 &&
      selected[0].price !== null &&
      selected[1].price !== null
    ) {
      ctx.strokeStyle = palette[selected[1].tone];
      ctx.lineWidth = 2;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      ctx.moveTo(x(selected[0].time), y(selected[0].price));
      ctx.lineTo(x(selected[1].time), y(selected[1].price));
      ctx.stroke();
      ctx.setLineDash([]);
    }
    // Selected actions have priority; less important overlapping badges collapse to dots.
    const occupied: { x: number; y: number; w: number }[] = [];
    for (const m of [...markers].sort(
      (a, b) =>
        Number(b.plan.id === this.selected?.id) -
        Number(a.plan.id === this.selected?.id),
    )) {
      const px = x(m.time),
        py = m.price === null ? (m.label === "W" ? 56 : 28) : y(m.price);
      if (
        !Number.isFinite(px + py) ||
        px < 0 ||
        px > rc.plotWidth ||
        py < 0 ||
        py > rc.plotHeight
      )
        continue;
      const active = m.plan.id === this.selected?.id;
      const color = palette[m.tone];
      ctx.fillStyle = color;
      ctx.strokeStyle = palette.surface;
      ctx.lineWidth = 2;
      ctx.beginPath();
      if (m.entry) {
        const sign = m.plan.direction === "BUY" ? 1 : -1;
        ctx.moveTo(px, py);
        ctx.lineTo(px - 6, py + 11 * sign);
        ctx.lineTo(px + 6, py + 11 * sign);
      } else {
        ctx.moveTo(px, py - 6);
        ctx.lineTo(px + 6, py);
        ctx.lineTo(px, py + 6);
        ctx.lineTo(px - 6, py);
      }
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      const width = ctx.measureText(m.label).width + 16;
      const left = Math.max(
        2,
        Math.min(rc.plotWidth - width - 2, px - width / 2),
      );
      let ly = py + (m.entry && m.plan.direction === "BUY" ? 27 : -26);
      for (
        let lane = 0;
        lane < 3 &&
        occupied.some(
          (o) =>
            Math.abs(o.y - ly) < 24 &&
            left < o.x + o.w + 5 &&
            left + width > o.x - 5,
        );
        lane++
      )
        ly += m.entry ? 25 : -25;
      ly = Math.max(13, Math.min(rc.plotHeight - 13, ly));
      if (
        !active &&
        occupied.some(
          (o) =>
            Math.abs(o.y - ly) < 24 &&
            left < o.x + o.w + 5 &&
            left + width > o.x - 5,
        )
      ) {
        this.hits.push({ id: m.plan.id, x: px - 8, y: py - 8, w: 16, h: 16 });
        continue;
      }
      occupied.push({ x: left, y: ly, w: width });
      ctx.strokeStyle = color;
      ctx.lineWidth = active ? 2 : 1;
      ctx.beginPath();
      ctx.moveTo(px, py);
      ctx.lineTo(px, ly);
      ctx.stroke();
      ctx.fillStyle = palette.surface;
      ctx.beginPath();
      ctx.roundRect(left, ly - 11, width, 22, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = color;
      ctx.fillText(m.label, left + 8, ly);
      this.hits.push({ id: m.plan.id, x: left, y: ly - 11, w: width, h: 22 });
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
