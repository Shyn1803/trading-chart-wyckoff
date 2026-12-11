import type { IPrimitive, PrimitiveHost, PrimitiveRenderContext, PrimitiveHit } from "openalgo-charts";
import type { Plan } from "../lib/types";
import { overlayPalette } from "./theme";

type HitBox = { id: string; x: number; y: number; width: number; height: number };

/** Đánh dấu nến có mô hình: tam giác dưới (báo tăng) hoặc trên (báo giảm); có chỗ thì ghi tên. */
export class CandleOverlay implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private hits: HitBox[] = [];
  private patterns: Plan[] = [];
  private selected: string | null = null;
  private theme: "dark" | "light" = "dark";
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
  update(patterns: Plan[], selected: string | null, theme: "dark" | "light") {
    this.patterns = patterns;
    this.selected = selected;
    this.theme = theme;
    this.host?.requestUpdate();
  }
  draw(ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) {
    this.hits = [];
    if (!this.patterns.length) return;
    const x = (time: number) => rc.timeScale.indexToX(rc.dataLayer.timeToIndexFloat(time));
    const palette = overlayPalette(this.theme);
    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.font = '10px "IBM Plex Mono", monospace';
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    const labels: { x: number; y: number; width: number }[] = [];
    // Mục đang chọn và mô hình đủ bối cảnh được ưu tiên chỗ ghi tên.
    const rank = (p: Plan) => (p.id === this.selected ? 0 : p.context === "Đủ bối cảnh" ? 1 : 2);
    for (const p of [...this.patterns].sort((a, b) => rank(a) - rank(b) || b.time - a.time)) {
      const px = x(p.time);
      if (px < 4 || px > rc.plotWidth - 4) continue;
      const bull = p.direction === "BUY";
      // SL nằm ngay ngoài cực trị mô hình nên dùng làm chỗ neo.
      const py = rc.priceScale.priceToY(p.stop) + (bull ? 6 : -6);
      if (py < 6 || py > rc.plotHeight - 6) continue;
      const color = bull ? palette.profit : palette.loss;
      const strong = rank(p) < 2;
      const size = strong ? 5 : 3;
      ctx.fillStyle = color;
      ctx.globalAlpha = strong ? 1 : 0.65;
      ctx.beginPath();
      ctx.moveTo(px, py + (bull ? -size : size));
      ctx.lineTo(px - size, py + (bull ? size : -size));
      ctx.lineTo(px + size, py + (bull ? size : -size));
      ctx.fill();
      if (p.id === this.selected) {
        ctx.strokeStyle = palette.ink;
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }
      let box = { id: p.id, x: px - 7, y: py - 7, width: 14, height: 14 };
      const width = ctx.measureText(p.setup).width + 8;
      const labelY = py + (bull ? 14 : -14);
      if (
        labelY > 8 && labelY < rc.plotHeight - 8 &&
        !labels.some((o) => Math.abs(o.x - px) < (o.width + width) / 2 && Math.abs(o.y - labelY) < 14)
      ) {
        labels.push({ x: px, y: labelY, width });
        ctx.globalAlpha = 1;
        if (strong) {
          ctx.fillStyle = bull ? palette.bullBg : palette.bearBg;
          ctx.beginPath();
          ctx.roundRect(px - width / 2, labelY - 7, width, 14, 3);
          ctx.fill();
        }
        ctx.fillStyle = color;
        ctx.globalAlpha = strong ? 1 : 0.75;
        ctx.fillText(p.setup, px, labelY);
        box = { id: p.id, x: px - width / 2, y: Math.min(py, labelY) - 7, width, height: 28 };
      }
      ctx.globalAlpha = 1;
      this.hits.push(box);
    }
    ctx.restore();
  }
  hitTest(x: number, y: number): PrimitiveHit | null {
    const hit = this.hits.find((b) => x >= b.x && x <= b.x + b.width && y >= b.y && y <= b.y + b.height);
    return hit ? { externalId: hit.id, zOrder: "normal", distance: 0, cursor: "pointer" } : null;
  }
}
