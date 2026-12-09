import { test, expect } from "./fixtures";
import { PlanWindow } from "../src/chart/PlanWindow";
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

function window() {
  const visible = { from: 25, to: 32 };
  const chart = {
    timeScale: { getVisibleLogicalRange: () => visible },
    dataLayer: { timeToIndexFloat: (t: number) => t },
  } as unknown as Chart;
  const bracket = new PlanWindow(chart);
  bracket.update(plan, "dark", 0, 100);
  return { bracket, visible };
}

test("historical bracket stops contributing to auto-fit outside the visible interval", () => {
  const { bracket, visible } = window();
  expect(bracket.autoscaleInfo()).toEqual({ min: 90, max: 135 });
  visible.from = 60;
  visible.to = 100;
  expect(bracket.autoscaleInfo()).toBeNull();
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
