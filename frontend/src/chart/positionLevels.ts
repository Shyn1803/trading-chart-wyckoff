import type { PrimitiveRenderContext } from "openalgo-charts";
import { drawingShownOnInterval, type DrawingController } from "openalgo-charts/draw";
import { price } from "../lib/format";
import { positionStyle, type PositionLevel } from "./positionStyle";

export function manualPositionLevels(draw: DrawingController, interval: string) {
  return {
    zOrder: () => "top" as const,
    draw: (ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) => {
      const range = rc.timeScale.getVisibleLogicalRange();
      const levels = draw.drawings().flatMap((drawing) => {
        if (
          (drawing.tool !== "long-position" && drawing.tool !== "short-position") ||
          drawing.paneIndex !== 0 || drawing.visible === false ||
          drawing.props?.showPrices === false ||
          !drawingShownOnInterval(drawing, interval)
        ) return [];
        const [entry, target, stop] = drawing.points;
        if (!entry || !target || !stop) return [];
        const start = rc.dataLayer.timeToIndexFloat(entry.time);
        const end = rc.dataLayer.timeToIndexFloat(target.time);
        if (Math.max(start, end) < range.from || Math.min(start, end) > range.to) return [];
        const scale = rc.readoutPriceScale ?? rc.priceScale;
        return [
          { point: entry, level: "entry" as const },
          { point: target, level: "target" as const },
          { point: stop, level: "stop" as const },
        ].map(({ point, level }) => ({ y: scale.priceToY(point.price), label: price(point.price), level }));
      });
      drawPositionLevels(ctx, rc, levels);
    },
  };
}

export function drawPositionLevels(
  ctx: CanvasRenderingContext2D,
  rc: PrimitiveRenderContext,
  levels: { y: number; label: string; level: PositionLevel }[],
) {
  const { priceAxisWidth: width, priceAxisSide: side, plotWidth, plotHeight } = rc;
  if (!(width >= 20) || side === "hidden") return;
  const left = side === "left";
  const edge = rc.priceAxisOffset ?? (left ? 0 : plotWidth);
  const height = 16;
  const last = rc.bars?.().at(-1);
  const lastY = last ? (rc.readoutPriceScale ?? rc.priceScale).priceToY(last.close) : -Infinity;
  let previous = -Infinity;
  ctx.save();
  ctx.scale(rc.dpr, rc.dpr);
  ctx.font = '600 11px "IBM Plex Mono", monospace';
  ctx.textBaseline = "middle";
  ctx.textAlign = left ? "right" : "left";
  for (const { y, label, level } of levels.sort((a, b) => a.y - b.y)) {
    if (!Number.isFinite(y) || y < 0 || y > plotHeight) continue;
    let top = Math.max(0, y - height / 2, previous + 1);
    if (lastY >= 0 && lastY <= plotHeight && top < lastY + 24 && top + height > lastY - 11) {
      const above = lastY - 12 - height;
      top = y <= lastY && above >= Math.max(0, previous + 1) ? above : lastY + 24;
    }
    if (top + height > plotHeight) continue;
    const size = Math.min(width, Math.ceil(ctx.measureText(label).width) + 10);
    ctx.fillStyle = positionStyle[level].badge;
    ctx.fillRect(left ? edge - size : edge, top, size, height);
    ctx.fillStyle = positionStyle.text;
    ctx.fillText(label, edge + (left ? -5 : 5), top + height / 2, size - 10);
    previous = top + height;
  }
  ctx.restore();
}
