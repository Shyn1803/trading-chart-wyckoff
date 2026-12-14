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
  private all = false;
  private hover: { x: number; y: number } | null = null;
  setHover(point: { x: number; y: number } | null) {
    this.hover = point;
    this.host?.requestUpdate();
  }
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
  update(patterns: Plan[], selected: string | null, theme: "dark" | "light", all = false) {
    this.all = all;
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
    // Mặc định chỉ đánh dấu mô hình đang chọn hoặc hỏng tối đa hai điều kiện.
    const strong = (p: Plan) =>
      p.id === this.selected || (p.checks?.filter((c) => c.status === "fail").length ?? 9) <= 2;
    const full = (p: Plan) => p.context === "Đủ điều kiện" || p.context === "Chờ nến xác nhận";
    let tip: { text: string; x: number; y: number; color: string; distance: number } | null = null;
    for (const p of this.patterns) {
      if (!this.all && !strong(p)) continue;
      const px = x(p.time);
      if (px < 4 || px > rc.plotWidth - 4) continue;
      const bull = p.direction === "BUY";
      // SL nằm ngay ngoài cực trị mô hình nên dùng làm chỗ neo.
      const py = rc.priceScale.priceToY(p.stop) + (bull ? 6 : -6);
      if (py < 6 || py > rc.plotHeight - 6) continue;
      const color = bull ? palette.profit : palette.loss;
      const size = p.id === this.selected || full(p) ? 5 : 3;
      ctx.fillStyle = color;
      ctx.globalAlpha = p.id === this.selected || full(p) ? 1 : strong(p) ? 0.75 : 0.4;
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
      ctx.globalAlpha = 1;
      this.hits.push({ id: p.id, x: px - 7, y: py - 7, width: 14, height: 14 });
      const distance = this.hover ? Math.hypot(this.hover.x - px, this.hover.y - py) : Infinity;
      // Chữ chỉ hiện cho mục đang chọn hoặc khi rê chuột vào dấu.
      if ((distance <= 9 || p.id === this.selected) && (!tip || distance < tip.distance))
        tip = { text: `${p.setup} · ${p.context}`, x: px, y: py + (bull ? 16 : -16), color, distance };
    }
    if (tip) {
      const width = ctx.measureText(tip.text).width + 12;
      const left = Math.max(4, Math.min(tip.x - width / 2, rc.plotWidth - width - 4));
      ctx.fillStyle = palette.surface;
      ctx.strokeStyle = tip.color;
      ctx.beginPath();
      ctx.roundRect(left, tip.y - 9, width, 18, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = tip.color;
      ctx.textAlign = "left";
      ctx.fillText(tip.text, left + 6, tip.y);
    }
    ctx.restore();
  }
  hitTest(x: number, y: number): PrimitiveHit | null {
    const hit = this.hits.find((b) => x >= b.x && x <= b.x + b.width && y >= b.y && y <= b.y + b.height);
    return hit ? { externalId: hit.id, zOrder: "normal", distance: 0, cursor: "pointer" } : null;
  }
}
