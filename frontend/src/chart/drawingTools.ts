import {
  DATE_RANGE,
  FORECAST,
  LONG_POSITION,
  PRICE_RANGE,
  SHORT_POSITION,
  registerDrawingTool,
  type DrawContext,
  type DrawingTool,
} from "openalgo-charts/draw";
import { drawPositionReadout, positionStyle, type ReadoutRow } from "./positionStyle";

function showReadout({ drawing, rc, selected, style }: DrawContext) {
  return style.showLabels !== false && (selected || rc.hoverId?.split("#")[0] === `draw:${drawing.id}`);
}

function drawPosition(tool: DrawingTool, context: DrawContext) {
  const { ctx, rc, drawing, pts, style, formatPrice } = context;
  const props = drawing.props ?? {};
  tool.draw({
    ...context,
    drawing: {
      ...drawing,
      props: {
        profitColor: positionStyle.target.fill,
        lossColor: positionStyle.stop.fill,
        ...props,
      },
    },
    style: { ...style, showLabels: false },
  });

  const [entry, target, stop] = drawing.points;
  if (!entry || !target || !stop || pts.length < 3) return;
  const { dpr } = rc;
  ctx.save();
  ctx.strokeStyle = positionStyle.entry.fill;
  ctx.globalAlpha = 0.7;
  ctx.lineWidth = dpr;
  ctx.setLineDash([4 * dpr, 5 * dpr]);
  ctx.beginPath();
  ctx.moveTo(pts[0].x, pts[0].y);
  ctx.lineTo(pts[1].x, pts[1].y);
  ctx.stroke();
  ctx.restore();

  const showPrices = props.showPrices !== false;
  if (!showReadout(context)) return;
  const gain = Math.abs(target.price - entry.price);
  const risk = Math.abs(entry.price - stop.price);
  const percentage = (move: number) => entry.price === 0 ? "—" : `${(move / Math.abs(entry.price) * 100).toFixed(2)}%`;
  const levelValue = (move: number, sign: string) =>
    `${sign}${formatPrice(move)} (${percentage(move)})`;
  const rows: ReadoutRow[] = [];
  if (props.showHeader !== false) {
    rows.push({
      label: target.price >= entry.price ? "Vị thế mua" : "Vị thế bán",
      value: risk > 0 ? `R:R 1:${(gain / risk).toFixed(2)}` : "R:R —",
    });
  }
  if (showPrices) rows.push({ label: "Giá vào", value: formatPrice(entry.price) });
  if (props.showTargetLabel !== false) {
    rows.push({ label: "Mục tiêu", value: levelValue(gain, "+"), level: "target" });
  }
  if (props.showStopLabel !== false) {
    rows.push({ label: "Dừng lỗ", value: levelValue(risk, "−"), level: "stop" });
  }
  const budget = (style.accountSize ?? 0) * (style.risk ?? 0) / 100;
  if (props.showLossSize !== false && budget > 0 && risk > 0) {
    const size = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 4 }).format(budget / risk);
    rows.push({ label: "Rủi ro · Khối lượng", value: `${formatPrice(budget)} · ${size}` });
  }
  drawPositionReadout(ctx, rc, {
    start: Math.min(...pts.map((point) => point.x)) / dpr,
    end: Math.max(...pts.map((point) => point.x)) / dpr,
    entryY: pts[0].y / dpr,
    targetY: pts[1].y / dpr,
    stopY: pts[2].y / dpr,
  }, rows, drawing.text);
}

// Keep OpenAlgo's placement, handles, hit testing and stored drawing IDs.
for (const tool of [LONG_POSITION, SHORT_POSITION]) {
  registerDrawingTool({
    ...tool,
    defaultStyle: { ...tool.defaultStyle, accountSize: 0, fillOpacity: 0.2, lineWidth: 1 },
    settings: {
      ...tool.settings,
      fields: (tool.settings?.fields ?? []).map((field) =>
        field.path === "props.showPrices" ? { ...field, defaultValue: true } : field
      ),
    },
    draw: (context) => drawPosition(tool, context),
  });
}

for (const tool of [PRICE_RANGE, DATE_RANGE, FORECAST]) {
  registerDrawingTool({
    ...tool,
    draw: (context) => tool.draw({
      ...context,
      style: { ...context.style, showLabels: showReadout(context) },
    }),
  });
}
