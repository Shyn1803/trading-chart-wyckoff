import {
  intervalToSeconds,
  resolveScaleStyle,
  utcSecondsToZonedParts,
  type Chart,
  type TickMarkType,
} from "openalgo-charts";

export const timeAxisHeight = 25;
const defaultZone = "Asia/Ho_Chi_Minh";
const pad = (value: number) => String(value).padStart(2, "0");

export function axisTimeLabel(time: number, kind: TickMarkType | undefined, zone: string) {
  const { year, month, day, hour, minute, second } = utcSecondsToZonedParts(time, zone);
  const clock = `${pad(hour)}:${pad(minute)}`;
  switch (kind) {
    case "year": return String(year);
    case "month": return `Thg ${month}`;
    case "day": return String(day);
    case "timeWithSeconds": return `${clock}:${pad(second)}`;
    case "time": return clock;
    default: return `${pad(day)}/${pad(month)}/${year}  ${clock}`;
  }
}

export function attachTimeAxis(root: HTMLElement, chart: Chart, timeframe: string) {
  const stage = root.querySelector(".oac-chart");
  const strip = root.ownerDocument.createElement("canvas");
  const ctx = strip.getContext("2d");
  chart.setTimeFormatter((time, kind) =>
    stage && ctx && kind ? "" : axisTimeLabel(time, kind, chart.timezone() || defaultZone),
  );
  if (!stage || !ctx) return () => {};
  const interval = intervalToSeconds(timeframe);
  strip.className = "chart-time-axis";
  strip.setAttribute("aria-hidden", "true");
  strip.style.height = `${timeAxisHeight}px`;
  stage.append(strip);
  let frame = 0;
  let crosshairX: number | null = null;
  const render = () => {
    frame = 0;
    const width = stage.clientWidth;
    const dpr = window.devicePixelRatio || 1;
    const bitmapWidth = Math.round(width * dpr);
    const bitmapHeight = Math.round(timeAxisHeight * dpr);
    if (strip.width !== bitmapWidth) strip.width = bitmapWidth;
    if (strip.height !== bitmapHeight) strip.height = bitmapHeight;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, timeAxisHeight);
    const plot = chart.plotRect(chart.primaryPaneIndex());
    const last = chart.primaryBars().at(-1);
    const scale = chart.timeScale;
    if (!plot || !last || scale.barSpacing <= 0) return;
    const range = scale.getVisibleLogicalRange();
    const base = chart.dataLayer.baseIndex;
    const end = Math.floor(interval > 0 && interval < 86400 ? range.to : Math.min(base, range.to));
    const zone = chart.timezone();
    const style = resolveScaleStyle(chart.theme(), chart.canvasOptions().scales);
    ctx.fillStyle = style.textColor;
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    const first = Math.max(0, Math.floor(range.from));
    const step = Math.max(1, Math.round(76 / scale.barSpacing));
    const labels: { x: number; text: string; half: number; boundary: boolean }[] = [];
    const timeAt = (index: number) => index <= base ? chart.dataLayer.indexToTime(index) : last.time + (index - base) * interval;
    let previous = timeAt(first - 1);
    for (let i = first; i <= end; i++) {
      const time = timeAt(i);
      if (time === undefined) continue;
      const local = utcSecondsToZonedParts(time, zone);
      const before = previous === undefined ? local : utcSecondsToZonedParts(previous, zone);
      previous = time;
      const kind = before.year !== local.year ? "year"
        : before.month !== local.month ? "month"
        : before.day !== local.day ? "day"
        : null;
      if (!kind && (i - first) % step !== 0) continue;
      const text = axisTimeLabel(time, kind ?? (interval >= 86400 ? "day" : interval < 60 ? "timeWithSeconds" : "time"), zone);
      ctx.font = kind ? `600 ${style.font}` : style.font;
      const half = ctx.measureText(text).width / 2;
      const x = plot.left + scale.indexToX(i);
      if (x - half < plot.left + 4 || x + half > plot.left + plot.width - 4) continue;
      labels.push({ x, text, half, boundary: kind !== null });
    }
    const accepted: typeof labels = [];
    for (const label of [...labels.filter((label) => label.boundary), ...labels.filter((label) => !label.boundary)]) {
      if (accepted.some((other) => Math.abs(label.x - other.x) < label.half + other.half + 8)) continue;
      accepted.push(label);
      if (crosshairX !== null && Math.abs(label.x - crosshairX) < label.half + 74) continue;
      ctx.font = label.boundary ? `600 ${style.font}` : style.font;
      ctx.fillText(label.text, label.x, timeAxisHeight / 2);
    }
  };
  const schedule = () => { if (!frame) frame = requestAnimationFrame(render); };
  const cleanups = [
    chart.on("pan", schedule),
    chart.on("zoom", schedule),
    chart.on("resize", schedule),
    chart.on("data:update", schedule),
    chart.on("timezone:changed", schedule),
    chart.on("layout:change", schedule),
    chart.on("crosshair:move", (event) => {
      crosshairX = event.point?.x ?? null;
      schedule();
    }),
  ];
  schedule();
  return () => {
    cleanups.forEach((off) => off());
    cancelAnimationFrame(frame);
    strip.remove();
  };
}
