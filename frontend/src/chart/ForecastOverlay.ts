import type {
  IPrimitive,
  PrimitiveHost,
  PrimitiveRenderContext,
} from "openalgo-charts";
import { getInstrument, type SmcForecast } from "../lib/types";
import { price as fmtPrice } from "../lib/format";
import { overlayPalette } from "./theme";

function segmentDistance(p: { x: number; y: number }, x1: number, y1: number, x2: number, y2: number) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const k = Math.max(0, Math.min(1, ((p.x - x1) * dx + (p.y - y1) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(p.x - x1 - k * dx, p.y - y1 - k * dy);
}

function drawTargetStrip(
  ctx: CanvasRenderingContext2D,
  left: number,
  width: number,
  centerY: number,
  label: string,
  dark: boolean,
  compact = false,
) {
  const h = compact ? 15 : 18;
  const top = centerY - h / 2;
  ctx.fillStyle = dark ? "rgba(6, 78, 59, 0.88)" : "rgba(209, 250, 229, 0.94)";
  ctx.strokeStyle = dark ? "rgba(52, 211, 153, 0.78)" : "rgba(5, 150, 105, 0.85)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(left, top, width, h, 3);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = dark ? "#ecfdf5" : "#064e3b";
  ctx.font = `600 ${compact ? 9.5 : 10}px "IBM Plex Mono", monospace`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(label, left + width / 2, centerY);
}

function wrapLines(ctx: CanvasRenderingContext2D, text: string, maxWidth: number): string[] {
  const words = text.split(" ");
  const lines: string[] = [];
  let current = "";
  for (const word of words) {
    const cand = current ? `${current} ${word}` : word;
    if (ctx.measureText(cand).width <= maxWidth) {
      current = cand;
    } else {
      if (current) lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  return lines;
}

/** Vẽ kịch bản dự phóng gọn gàng (S/D·Kênh + FVG + hộp TP1/TP2 + đường mũi tên dự đoán). */
export class ForecastOverlay implements IPrimitive {
  private host: PrimitiveHost | null = null;
  private forecasts: SmcForecast[] = [];
  private hover: { x: number; y: number } | null = null;
  private theme: "dark" | "light" = "dark";
  private lastTime = -Infinity;

  zOrder() {
    return "normal" as const;
  }

  attached(host: PrimitiveHost) {
    this.host = host;
  }

  detached() {
    this.host = null;
  }

  setHover(point: { x: number; y: number } | null) {
    this.hover = point;
    if (this.forecasts.length) this.host?.requestUpdate();
  }

  update(forecasts: SmcForecast[], theme: "dark" | "light", lastTime: number) {
    this.forecasts = forecasts;
    this.theme = theme;
    this.lastTime = lastTime;
    this.host?.requestUpdate();
  }

  draw(ctx: CanvasRenderingContext2D, rc: PrimitiveRenderContext) {
    if (!this.forecasts.length) return;
    const x = (time: number) => rc.timeScale.indexToX(rc.dataLayer.timeToIndexFloat(time));
    const y = (p: number) => rc.priceScale.priceToY(p);
    const barW = Math.max(2, Math.abs(rc.timeScale.indexToX(1) - rc.timeScale.indexToX(0)));
    const lastIdx = rc.dataLayer.timeToIndexFloat(this.lastTime);
    const lastX = Number.isFinite(lastIdx)
      ? rc.timeScale.indexToX(lastIdx)
      : rc.timeScale.indexToX(rc.dataLayer.baseIndex);
    if (!Number.isFinite(lastX)) return;

    const dark = this.theme === "dark";
    const palette = overlayPalette(this.theme);
    const horizonBars = 21;
    const rawSpan = horizonBars * barW;
    const avail = rc.plotWidth - 8 - lastX;
    if (rc.plotWidth < 120 || lastX < 0) return;
    const scaleX = avail >= 80 && rawSpan > avail ? avail / rawSpan : Math.max(1, Math.min(1.5, 130 / Math.max(20, rawSpan)));
    const projEndX =
      avail >= 80
        ? Math.max(lastX + 76, Math.min(rc.plotWidth - 8, lastX + horizonBars * barW * scaleX))
        : rc.plotWidth - 8;
    const projStartX =
      avail >= 80
        ? Math.max(lastX + 6, Math.min(projEndX - 68, lastX + 1.4 * barW * scaleX))
        : Math.max(24, projEndX - Math.min(115, Math.max(76, rc.plotWidth * 0.24)));
    const boxW = Math.max(60, projEndX - projStartX);
    const fx = (offset: number) =>
      offset <= 0
        ? Math.min(rc.plotWidth - 10, lastX)
        : Math.min(rc.plotWidth - 6, projStartX + (offset / horizonBars) * boxW);

    ctx.save();
    ctx.scale(rc.dpr, rc.dpr);
    ctx.beginPath();
    ctx.rect(0, 0, rc.plotWidth, rc.plotHeight);
    ctx.clip();

    for (const f of this.forecasts) {
      const dec = getInstrument(f.symbol).decimals;
      const isShort = f.direction === "SHORT";
      const zStart = x(f.zone_start);
      const zx0 = Math.max(4, (Number.isFinite(zStart) ? zStart : lastX - 14 * barW) - barW * 0.4);
      const zyTop = y(f.zone_high);
      const zyBot = y(f.zone_low);
      const yEntry = y(f.entry);
      const yStop = y(f.stop);
      const yTp1 = y(f.tp1);
      const yTp2 = y(f.tp2);
      if (!Number.isFinite(zyTop + zyBot + yEntry + yStop + yTp1 + yTp2)) continue;

      const pts = f.path
        .map((pt) => ({ px: fx(pt.bar_offset), py: y(pt.price) }))
        .filter((pt) => Number.isFinite(pt.px + pt.py));
      // Đảm bảo đầu mũi tên nhô rõ ra ngoài dải TP2 chứ không bị che khuất
      if (pts.length >= 2) {
        const lastPt = pts[pts.length - 1];
        if (Math.abs(lastPt.py - yTp2) < 16) {
          lastPt.py = Math.max(10, Math.min(rc.plotHeight - 10, yTp2 + (isShort ? 16 : -16)));
        }
      }

      const boxTop = Math.min(yStop, yTp2, yEntry);
      const boxBot = Math.max(yStop, yTp2, yEntry);
      const inZoneBox = Boolean(
        this.hover &&
          this.hover.x >= zx0 &&
          this.hover.x <= projEndX &&
          this.hover.y >= Math.min(zyTop, zyBot) - 4 &&
          this.hover.y <= Math.max(zyTop, zyBot) + 4,
      );
      const inSetupBox = Boolean(
        this.hover &&
          this.hover.x >= projStartX &&
          this.hover.x <= projEndX &&
          this.hover.y >= boxTop &&
          this.hover.y <= boxBot,
      );
      const nearPath = Boolean(
        this.hover &&
          pts.some((pt, idx) =>
            idx > 0 && segmentDistance(this.hover!, pts[idx - 1].px, pts[idx - 1].py, pt.px, pt.py) <= 9,
          ),
      );
      const hovered = inZoneBox || inSetupBox || nearPath;

      // 1. Một lớp vùng hợp lưu gọn nhẹ (nền dịu, viền mỏng — không chồng 3 khung lên nến)
      const zH = Math.max(10, Math.abs(zyBot - zyTop));
      const zY = Math.min(zyTop, zyBot);
      const zW = Math.max(24, projStartX - zx0);
      const zBorder = isShort
        ? (dark ? "rgba(251, 113, 133, 0.42)" : "rgba(225, 29, 72, 0.40)")
        : (dark ? "rgba(56, 189, 248, 0.42)" : "rgba(2, 132, 199, 0.40)");
      ctx.fillStyle = isShort
        ? (dark ? "rgba(244, 63, 94, 0.08)" : "rgba(244, 63, 94, 0.07)")
        : (dark ? "rgba(14, 165, 233, 0.09)" : "rgba(14, 165, 233, 0.08)");
      ctx.fillRect(zx0, zY, zW, zH);
      ctx.strokeStyle = hovered ? (isShort ? "rgba(251, 113, 133, 0.85)" : "rgba(56, 189, 248, 0.85)") : zBorder;
      ctx.lineWidth = hovered ? 1.3 : 0.8;
      ctx.strokeRect(zx0, zY, zW, zH);

      // FVG tô nền mờ nhẹ (chỉ hiện nhãn FVG khi hover hoặc đủ rộng không đè nến)
      if (f.fvg) {
        const fvgTop = y(f.fvg.high);
        const fvgBot = y(f.fvg.low);
        const fvgStart = x(f.fvg.start);
        const fvgX0 = Math.max(zx0, Number.isFinite(fvgStart) ? fvgStart : lastX - 10 * barW);
        const fvgX1 = Math.max(fvgX0 + 6, projStartX);
        if (Number.isFinite(fvgTop + fvgBot) && fvgX1 > fvgX0) {
          ctx.fillStyle = dark ? "rgba(56, 189, 248, 0.11)" : "rgba(2, 132, 199, 0.10)";
          ctx.fillRect(fvgX0, Math.min(fvgTop, fvgBot), fvgX1 - fvgX0, Math.max(4, Math.abs(fvgBot - fvgTop)));
          if (hovered) {
            ctx.strokeStyle = dark ? "rgba(56, 189, 248, 0.7)" : "rgba(2, 132, 199, 0.65)";
            ctx.lineWidth = 1;
            ctx.strokeRect(fvgX0, Math.min(fvgTop, fvgBot), fvgX1 - fvgX0, Math.max(4, Math.abs(fvgBot - fvgTop)));
          }
        }
      }

      // Chỉ vẽ viền OTE khi hover để giữ mặt nến thông thoáng
      if (hovered) {
        const oteTop = y(f.ote.high);
        const oteBot = y(f.ote.low);
        const impEndX = x(f.impulse_end);
        const oteX0 = Math.max(zx0, Number.isFinite(impEndX) ? impEndX - barW : lastX - 10 * barW);
        const oteX1 = Math.max(oteX0 + 8, projStartX);
        if (Number.isFinite(oteTop + oteBot) && oteX1 > oteX0) {
          ctx.strokeStyle = dark ? "rgba(110, 231, 183, 0.55)" : "rgba(5, 150, 105, 0.55)";
          ctx.setLineDash([3, 3]);
          ctx.lineWidth = 1;
          ctx.strokeRect(oteX0, Math.min(oteTop, oteBot), oteX1 - oteX0, Math.abs(oteBot - oteTop));
          ctx.setLineDash([]);
        }
      }

      // 2. Nền Hộp lệnh dự kiến (mềm mại, không gắt mắt)
      ctx.fillStyle = dark ? "rgba(244, 63, 94, 0.13)" : "rgba(244, 63, 94, 0.11)";
      ctx.fillRect(projStartX, Math.min(yEntry, yStop), boxW, Math.max(4, Math.abs(yStop - yEntry)));

      ctx.fillStyle = dark ? "rgba(16, 185, 129, 0.10)" : "rgba(16, 185, 129, 0.10)";
      ctx.fillRect(projStartX, Math.min(yEntry, yTp2), boxW, Math.max(8, Math.abs(yTp2 - yEntry)));

      ctx.strokeStyle = dark ? "rgba(226, 232, 240, 0.52)" : "rgba(51, 65, 85, 0.52)";
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(projStartX, yEntry);
      ctx.lineTo(projEndX, yEntry);
      ctx.stroke();
      ctx.strokeStyle = dark ? "rgba(244, 63, 94, 0.65)" : "rgba(225, 29, 72, 0.65)";
      ctx.beginPath();
      ctx.moveTo(projStartX, yStop);
      ctx.lineTo(projEndX, yStop);
      ctx.stroke();
      ctx.setLineDash([]);

      // 3. Đường mũi tên dự phóng (vẽ DƯỚI dải chữ TP1/TP2, đầu mũi tên nhô rõ nét)
      if (pts.length >= 2) {
        const arrowColor = dark ? "#fb7185" : "#ef4444";
        ctx.lineJoin = "round";
        ctx.lineCap = "round";
        ctx.strokeStyle = dark ? "rgba(15, 23, 42, 0.65)" : "rgba(255, 255, 255, 0.78)";
        ctx.lineWidth = hovered ? 4.4 : 3.8;
        ctx.beginPath();
        pts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt.px, pt.py) : ctx.lineTo(pt.px, pt.py)));
        ctx.stroke();

        ctx.strokeStyle = arrowColor;
        ctx.lineWidth = hovered ? 2.6 : 2.1;
        ctx.beginPath();
        pts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt.px, pt.py) : ctx.lineTo(pt.px, pt.py)));
        ctx.stroke();

        const tail = pts[pts.length - 2];
        const head = pts[pts.length - 1];
        const ang = Math.atan2(head.py - tail.py, head.px - tail.px);
        const headLen = 9;
        ctx.beginPath();
        ctx.moveTo(head.px, head.py);
        ctx.lineTo(head.px - headLen * Math.cos(ang - Math.PI / 6), head.py - headLen * Math.sin(ang - Math.PI / 6));
        ctx.moveTo(head.px, head.py);
        ctx.lineTo(head.px - headLen * Math.cos(ang + Math.PI / 6), head.py - headLen * Math.sin(ang + Math.PI / 6));
        ctx.stroke();
      }

      // 4. Nhãn tối giản (bỏ khung pill đen đè lên nến, chữ gọn trực tiếp bên trong hộp khi đủ rộng)
      const shortTag = f.zone_label.replace(/\s+(?:XAU|XAG|\d).*$/, "");
      ctx.font = '600 9.5px "Be Vietnam Pro", sans-serif';
      if (zW >= ctx.measureText(shortTag).width + 12) {
        ctx.fillStyle = isShort ? (dark ? "rgba(254, 205, 211, 0.78)" : "rgba(190, 18, 60, 0.85)") : (dark ? "rgba(186, 230, 253, 0.78)" : "rgba(3, 105, 161, 0.85)");
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(shortTag, zx0 + 5, zY + zH / 2);
      }

      ctx.font = '600 9.5px "IBM Plex Mono", monospace';
      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      ctx.fillStyle = dark ? "rgba(253, 164, 175, 0.9)" : "#be123c";
      ctx.fillText(`SL ${fmtPrice(f.stop, dec)}`, projEndX - 5, isShort ? yStop - 8 : yStop + 10);
      if (Math.abs(yTp1 - yEntry) >= 18) {
        ctx.fillStyle = dark ? "rgba(226, 232, 240, 0.9)" : "#1e293b";
        ctx.fillText(`LIMIT ${fmtPrice(f.entry, dec)}`, projEndX - 5, isShort ? yEntry - 8 : yEntry + 9);
      }

      const tpCompact = Math.abs(yTp2 - yTp1) < 24 || boxW < 145;
      const tp1Txt = boxW < 135 ? `TP1 ${fmtPrice(f.tp1, dec)}` : `TP1 ${fmtPrice(f.tp1, dec)} (+${f.rr_tp1.toFixed(1)}R)`;
      const tp2Txt = boxW < 135 ? `TP2 ${fmtPrice(f.tp2, dec)}` : `TP2 ${fmtPrice(f.tp2, dec)} (+${f.rr_tp2.toFixed(1)}R)`;
      if (boxW >= 68) {
        if (Math.abs(yTp2 - yTp1) >= 20) {
          drawTargetStrip(ctx, projStartX + 4, boxW - 8, yTp1, tp1Txt, dark, tpCompact);
        }
        drawTargetStrip(ctx, projStartX + 4, boxW - 8, yTp2, tp2Txt, dark, tpCompact);
      }

      // 5. Thẻ thông tin GỌN (nhiều dòng max 245px thay vì vạch ngang dài 800px) khi hover
      if (hovered && this.hover) {
        const confTxt = f.confluence.length ? f.confluence.join(" · ") : "Cấu trúc SMC";
        ctx.font = '500 10.5px "Be Vietnam Pro", sans-serif';
        const cardW = Math.min(250, Math.max(180, rc.plotWidth - 20));
        const innerW = cardW - 20;
        const wrappedConf = wrapLines(ctx, confTxt, innerW);
        const lineH = 15;
        const cardH = 14 + lineH * (2 + wrappedConf.length);
        const anchorX = projStartX - cardW - 12 >= 8 ? projStartX - cardW - 12 : Math.max(8, Math.min(rc.plotWidth - cardW - 8, this.hover.x - cardW / 2));
        const anchorY = Math.max(10, Math.min(rc.plotHeight - cardH - 10, this.hover.y - cardH - 12));

        ctx.fillStyle = palette.surface;
        ctx.strokeStyle = isShort ? "rgba(251, 113, 133, 0.7)" : "rgba(56, 189, 248, 0.7)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(anchorX, anchorY, cardW, cardH, 6);
        ctx.fill();
        ctx.stroke();

        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.font = '700 11px "Be Vietnam Pro", sans-serif';
        ctx.fillStyle = isShort ? "#fb7185" : "#38bdf8";
        ctx.fillText(`Dự báo ${f.direction} · ${f.score}đ`, anchorX + 10, anchorY + 13);

        ctx.font = '600 10.5px "IBM Plex Mono", monospace';
        ctx.fillStyle = palette.ink;
        ctx.fillText(`${f.zone_label}`, anchorX + 10, anchorY + 13 + lineH);

        ctx.font = '500 10px "Be Vietnam Pro", sans-serif';
        ctx.fillStyle = palette.neutral;
        wrappedConf.forEach((ln, idx) => {
          ctx.fillText(ln, anchorX + 10, anchorY + 13 + lineH * (2 + idx));
        });
      }
    }

    ctx.restore();
  }
}
