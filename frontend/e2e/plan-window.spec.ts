import { test, expect } from "./fixtures";
import { PlanWindow } from "../src/chart/PlanWindow";
import { positionStyle } from "../src/chart/positionStyle";
import type { Chart, PrimitiveRenderContext } from "openalgo-charts";
import type { Plan } from "../src/lib/types";

const plan = {
  confirmed_at: 30,
  expires_at: 90,
  status: "invalidated",
  entry: 100,
  stop: 90,
  targets: [120, 125, 135],
  entry_low: 99,
  entry_high: 101,
  reference_outcome: { exit_time: 35 },
} as Plan;

function window(activePlan = plan) {
  const visible = { from: 25, to: 32 };
  const chart = {
    timeScale: { getVisibleLogicalRange: () => visible },
    dataLayer: { timeToIndexFloat: (t: number) => t },
  } as unknown as Chart;
  const bracket = new PlanWindow(chart);
  bracket.update(activePlan, "dark", 0, 100);
  return { bracket, visible };
}

test("historical bracket stops contributing to auto-fit outside the visible interval", () => {
  const { bracket, visible } = window();
  expect(bracket.autoscaleInfo()).toEqual({ min: 90, max: 135 });
  visible.from = 60;
  visible.to = 100;
  expect(bracket.autoscaleInfo()).toBeNull();
});

test("Gold retest auto-fit uses the executable target", () => {
  const { bracket } = window({ ...plan, strategy: "gold-retest" });
  expect(bracket.autoscaleInfo()).toEqual({ min: 90, max: 120 });
});

test("Gold algorithm zones use the position tool badge colors only on hover", () => {
  const { bracket } = window({ ...plan, strategy: "gold-retest", net_rr: 2.4 });
  const colors: unknown[] = [];
  const labels: string[] = [];
  const surface = { fillStyle: "" };
  const ctx = new Proxy(surface, {
    get(target, key) {
      if (key === "fill") return () => colors.push(target.fillStyle);
      if (key === "fillText") return (label: string) => labels.push(label);
      if (key === "measureText") return (label: string) => ({ width: 6 * label.length });
      if (key in target) return target[key as keyof typeof target];
      return () => {};
    },
  }) as unknown as CanvasRenderingContext2D;
  const context = {
    timeScale: { indexToX: (i: number) => i * 10 },
    dataLayer: { timeToIndexFloat: (t: number) => t },
    priceScale: { priceToY: (p: number) => 450 - p * 3 },
    plotWidth: 400,
    plotHeight: 400,
    priceAxisWidth: 62,
    dpr: 1,
  } as unknown as PrimitiveRenderContext;
  bracket.draw(ctx, context);
  expect(colors).toEqual([]);
  expect(labels).not.toContain("R:R sau spread");
  bracket.setHover({ x: 320, y: 150 });
  bracket.draw(ctx, context);
  expect(colors).toContain(positionStyle.target.badge);
  expect(colors).toContain(positionStyle.stop.badge);
  expect(labels).toContain("R:R sau spread");
});

test("an offscreen exit does not fabricate a vertical boundary at the viewport edge", () => {
  const { bracket } = window();
  const strokes: { width: number; points: number[][] }[] = [];
  let points: number[][] = [];
  const ctx = new Proxy(
    { lineWidth: 1 },
    {
      get(target, key) {
        if (key === "beginPath") return () => (points = []);
        if (key === "moveTo" || key === "lineTo")
          return (x: number, y: number) => points.push([x, y]);
        if (key === "stroke")
          return () =>
            strokes.push({ width: target.lineWidth, points: [...points] });
        if (key === "measureText") return () => ({ width: 500 });
        if (key in target) return target[key as keyof typeof target];
        return () => {};
      },
    },
  ) as unknown as CanvasRenderingContext2D;
  bracket.draw(ctx, {
    timeScale: { indexToX: (i: number) => i * 10 },
    dataLayer: { timeToIndexFloat: (t: number) => t },
    priceScale: { priceToY: (p: number) => 400 - p * 2 },
    plotWidth: 320,
    plotHeight: 400,
    dpr: 1,
  } as unknown as PrimitiveRenderContext);
  expect(strokes.filter((s) => s.width === 2)).toHaveLength(0);
});
