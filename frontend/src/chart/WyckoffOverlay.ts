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

function segmentDistance(p: { x: number; y: number }, x1: number, y1: number, x2: number, y2: number) {
  const dx = x2 - x1, dy = y2 - y1;
  const k = Math.max(0, Math.min(1, ((p.x - x1) * dx + (p.y - y1) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(p.x - x1 - k * dx, p.y - y1 - k * dy);
}

/** All geometry uses the chart's time/price scales, including zoom, pan and DPR. */
export class WyckoffOverlay implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private hits: HitBox[] = [];
  private hover: { x: number; y: number } | null = null;
  private theme: "dark" | "light" = "dark";
  private markerPlans: Plan[] = [];
  constructor(
    private analysis: Analysis | null,
    private layers: Layers,
    private plan: Plan | null,
    private selectedEvent: string | null,
  ) {}
  zOrder() {
    return "normal" as const;
  }
  setHover(point: { x: number; y: number } | null) {
    this.hover = point;
    this.host?.requestUpdate();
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
    markerPlans: Plan[] = [],
  ) {
    this.analysis = analysis;
    this.layers = layers;
    this.plan = plan;
    this.selectedEvent = event;
    this.theme = theme;
    this.markerPlans = markerPlans;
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
    let zoneTip: { text: string; color: string } | null = null;
    let lineTip: { text: string; color: string; distance: number } | null = null;
    if (this.layers.zones) {
      // Đang chọn một mô hình nến hoặc lệnh 3 trụ cột thì hiện đúng các vùng S/R của thời điểm đó.
      const then = this.plan?.zones?.length ? this.plan.zones : undefined;
      const isEntryFactors = Boolean(this.plan?.entry_factors);
      const right = then && this.plan
        ? Math.min(w, x(this.plan.reference_outcome?.exit_time ?? this.plan.time) + (isEntryFactors ? 80 : 40))
        : w;
      // Mô hình nến đơn lẻ dựa vào một vùng thì chỉ vẽ vùng đó; lệnh 3 trụ cột vẽ cả vùng đỡ lẫn vùng cản phía trước.
      const matched = isEntryFactors ? then : then?.filter((zone) => zone.hit);
      for (const zone of (matched?.length ? matched : then) ?? this.analysis.zones ?? []) {
        const left = Math.max(0, x(zone.start));
        const top = y(zone.high), bottom = y(zone.low);
        if (!Number.isFinite(left) || bottom < 0 || top > h || left >= right) continue;
        const [color, fill, name] =
          zone.kind === "support"
            ? [palette.profit, palette.supportFill, "HỖ TRỢ"]
            : zone.kind === "resistance"
              ? [palette.loss, palette.resistanceFill, "KHÁNG CỰ"]
              : [palette.warning, palette.entryFill, "ĐANG TEST VÙNG"];
        ctx.fillStyle = fill;
        ctx.fillRect(left, top, right - left, Math.max(3, bottom - top));
        ctx.strokeStyle = color;
        ctx.globalAlpha = zone.hit ? 1 : 0.35;
        ctx.lineWidth = zone.hit ? 1.5 : 1;
        ctx.strokeRect(left, top, right - left, Math.max(3, bottom - top));
        ctx.globalAlpha = 1;
        ctx.lineWidth = 1;
        if (this.hover && this.hover.x >= left && this.hover.x <= right && this.hover.y >= top - 3 && this.hover.y <= Math.max(bottom, top + 3) + 3)
          zoneTip = {
            text: `${name} ${zone.low.toFixed(2)}–${zone.high.toFixed(2)} · ${[...zone.sources, `${zone.touches} lần`, ...(zone.hit ? ["vùng mô hình đang xét"] : [])].join(" · ")}`,
            color,
          };
      }
    }
    if (this.layers.trendlines) {
      const barW = Math.max(1, Math.abs(rc.timeScale.indexToX(1) - rc.timeScale.indexToX(0)));
      const lastBarX = rc.timeScale.indexToX(rc.dataLayer.baseIndex);
      const goldLines = this.layers.plans
        ? [...this.markerPlans, ...(this.analysis.plans ?? []), ...(this.plan ? [this.plan] : [])]
            .map((p) => p.entry_factors?.trendline)
            .filter((tl): tl is NonNullable<typeof tl> => Boolean(tl))
        : [];
      for (const line of this.analysis.trendlines ?? []) {
        if (
          goldLines.some(
            (tl) => tl.side === line.side && tl.start === line.start && tl.end === line.end,
          )
        ) {
          continue;
        }
        const x1 = x(line.start), x2 = x(line.end);
        if (x2 <= x1 || x1 > w || (!line.active && x2 < 0)) continue;
        const y1 = y(line.start_price), y2 = y(line.end_price);
        // Đường đã phá hoặc bị bỏ xa dừng tại đó; đường còn hiệu lực chỉ kéo thêm 12 nến (10–15 nến) sau nến cuối.
        const activeEnd = Number.isFinite(lastBarX) ? Math.max(x2, lastBarX) + 12 * barW : w;
        const reach = line.active ? Math.min(w, activeEnd) : x2;
        if (reach <= x1) continue;
        const endY = y1 + ((y2 - y1) * (reach - x1)) / (x2 - x1);
        const color = palette.ink;
        const near = this.hover ? segmentDistance(this.hover, x1, y1, reach, endY) : Infinity;
        const at = this.plan?.time;
        const atSignal = at !== undefined && line.formed <= at && (line.active || line.end >= at);
        ctx.strokeStyle = color;
        ctx.globalAlpha = near <= 6 || atSignal || line.active ? 1 : 0.35;
        ctx.lineWidth = near <= 6 || atSignal ? 2.2 : 1.2;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(reach, endY);
        ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.lineWidth = 1;
        if (near <= 6 && (!lineTip || near < lineTip.distance))
          lineTip = {
            text: `Trendline ${line.side === "support" ? "hỗ trợ" : "kháng cự"} · ${line.touches} chạm · ${line.broken ? "đã phá" : line.active ? "còn hiệu lực" : "đã cũ, giá đi xa"}`,
            color,
            distance: near,
          };
      }
      const shape = this.analysis.shape;
      if (shape) {
        for (const edge of [shape.upper, shape.lower]) {
          const x1 = x(edge.start), x2 = x(edge.end);
          if (x2 <= x1 || x1 > w || x2 < 0) continue;
          const y1 = y(edge.start_price), y2 = y(edge.end_price);
          const near = this.hover ? segmentDistance(this.hover, x1, y1, x2, y2) : Infinity;
          ctx.strokeStyle = palette.ink;
          ctx.lineWidth = near <= 6 ? 2 : 1;
          ctx.setLineDash([2, 4]);
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.lineWidth = 1;
          if (near <= 6 && (!lineTip || near <= lineTip.distance))
            lineTip = { text: `Mô hình hiện tại: ${shape.name}`, color: palette.ink, distance: near };
        }
      }
    }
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
    // Một ô chú thích duy nhất: đường được ưu tiên hơn vùng.
    const tip: { text: string; color: string } | null = lineTip ?? zoneTip;
    if (tip && this.hover) {
      const width = ctx.measureText(tip.text).width + 14;
      const left = Math.max(4, Math.min(this.hover.x + 12, w - width - 4));
      const top = Math.max(4, this.hover.y - 28);
      ctx.fillStyle = palette.surface;
      ctx.strokeStyle = tip.color;
      ctx.beginPath();
      ctx.roundRect(left, top, width, 20, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = tip.color;
      ctx.fillText(tip.text, left + 7, top + 10);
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
