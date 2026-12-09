import type { PrimitiveRenderContext } from "openalgo-charts";
import type { DrawingText } from "openalgo-charts/draw";

export const positionStyle = {
  target: { fill: "#089981", badge: "#087d6c" },
  entry: { fill: "#9598a1", badge: "#626b79" },
  stop: { fill: "#f23645", badge: "#ce2940" },
  text: "#ffffff",
};

export type PositionLevel = "target" | "entry" | "stop";

export type ReadoutRow = { label: string; value: string; level?: "target" | "stop" };

export function drawPositionReadout(
  ctx: CanvasRenderingContext2D,
  rc: PrimitiveRenderContext,
  geometry: { start: number; end: number; entryY: number; targetY: number; stopY: number },
  rows: ReadoutRow[],
  font?: DrawingText,
) {
  const { dpr, plotWidth, plotHeight } = rc;
  const { start, end, entryY, targetY, stopY } = geometry;
  if (rows.length === 0 || plotWidth < 150) return;
  const size = font?.fontSize ?? 11;
  const lineHeight = size + 6;
  const midRows = rows.filter((row) => !row.level);
  const fullHeight = rows.length * lineHeight + 24;
  if (fullHeight > plotHeight - 12) return;
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.font = `${font?.italic ? "italic " : ""}${font?.bold === false ? "400" : "600"} ${size}px ${font?.fontFamily ?? '"Be Vietnam Pro", sans-serif'}`;
  const height = midRows.length * lineHeight + 8;
  const top = Math.max(lineHeight + 12, Math.min(plotHeight - height - lineHeight - 12, entryY - height - 8));
  ctx.globalAlpha = 1;
  ctx.textBaseline = "middle";
  ctx.lineWidth = 1;
  const box = (content: ReadoutRow[], y: number, h: number, summary = false) => {
    const labelWidth = Math.max(...content.map((row) => ctx.measureText(row.label).width));
    const valueWidth = Math.max(...content.map((row) => ctx.measureText(row.value).width));
    const width = Math.min(plotWidth - 12, Math.ceil(labelWidth + valueWidth) + 22);
    const left = Math.max(6, Math.min(plotWidth - width - 6, (start + end - width) / 2));
    const color = content[0].level ?? "target";
    ctx.fillStyle = positionStyle[color].badge;
    ctx.beginPath();
    ctx.roundRect(left, y, width, h, 4);
    ctx.fill();
    if (summary) {
      ctx.strokeStyle = "#ffffffa6";
      ctx.stroke();
    }
    ctx.fillStyle = font?.color ?? positionStyle.text;
    const labelSpace = Math.ceil((width - 22) * labelWidth / (labelWidth + valueWidth));
    content.forEach(({ label, value }, index) => {
      const baseline = y + (h - content.length * lineHeight) / 2 + (index + 0.5) * lineHeight;
      ctx.textAlign = "left";
      ctx.fillText(label, left + 7, baseline, labelSpace);
      ctx.textAlign = "right";
      ctx.fillText(value, left + width - 7, baseline, width - 22 - labelSpace);
    });
  };
  if (midRows.length) box(midRows, top, height, true);
  const topLevelY = Math.min(targetY, stopY);
  const bottomLevelY = Math.max(targetY, stopY);
  for (const row of rows.filter((candidate) => candidate.level)) {
    const above = row.level === "target" ? targetY <= stopY : stopY < targetY;
    const y = above
      ? Math.max(4, Math.min(top - lineHeight - 5, topLevelY - lineHeight - 6))
      : Math.min(plotHeight - lineHeight - 4, Math.max(top + height + 5, bottomLevelY + 6));
    box([row], y, lineHeight);
  }
  ctx.restore();
}
