import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
  PrimitiveHit,
} from "openalgo-charts";
import type { Plan } from "../lib/types";
import { isGoldStrategy } from "../lib/types";
import { tradeMarkers, type TradeMarker } from "../lib/planLifecycle";
import { overlayPalette } from "./theme";
import { positionStyle } from "./positionStyle";

type MarkerBox = { x: number; y: number; w: number; h: number };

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
  const name = earlyExit && isGoldStrategy(marker.plan.strategy) ? "TH" : marker.label;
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
    const candle = candles.find(({ x, w }) => Math.abs(x + w / 2 - px) < 0.25);
    const anchor = candle
      ? (above ? Math.min(py, candle.y) : Math.max(py, candle.y + candle.h))
      : py;
    const edge = above ? y + h - 1 : y + 1;
    const tip = edge + (above ? 6 : -6);
    ctx.beginPath();
    ctx.moveTo(centerX - 4, edge);
    ctx.lineTo(centerX + 4, edge);
    ctx.lineTo(centerX, tip);
    ctx.closePath();
    ctx.fill();
    if (Math.abs(anchor - tip) > 9 || Math.abs(centerX - px) > 4) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(centerX, tip);
      ctx.lineTo(px, tip);
      ctx.lineTo(px, anchor);
      ctx.stroke();
    }
  }
  ctx.fillStyle = positionStyle.text;
  ctx.fillText(name, centerX, y + h / 2);
  occupied.push(placement);
  return placement;
}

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
    const halfBar = Math.max(0.5, rc.timeScale.barSpacing / 2);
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
      const below = marker.price === null ||
        (marker.entry === (marker.plan.direction === "BUY"));
      const active = marker.plan.id === this.selected?.id;
      const hit = drawTradePin(ctx, rc, marker, px, py, below ? 1 : -1, candles, occupied, active);
      if (hit) this.hits.unshift({ ...hit, id: marker.plan.id });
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
