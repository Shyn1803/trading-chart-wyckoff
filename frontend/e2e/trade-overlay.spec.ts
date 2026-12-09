import { expect, test } from "@playwright/test";
import type { PrimitiveRenderContext } from "openalgo-charts";
import { TradeOverlay } from "../src/chart/TradeOverlay";
import type { Plan } from "../src/lib/types";

test("trade pins clear the full candle and neighboring wicks", () => {
  const overlay = new TradeOverlay();
  overlay.update([
    {
      id: "sell",
      eligible: true,
      status: "tracking",
      direction: "SHORT",
      entry: 100,
      reference_outcome: { entry_time: 5 },
    } as Plan,
    {
      id: "buy",
      eligible: true,
      status: "tracking",
      direction: "BUY",
      entry: 100,
      reference_outcome: { entry_time: 6 },
    } as Plan,
  ], null, "dark", 0, 10);
  const bars = [
    { time: 5, high: 112, low: 80 },
    { time: 6, high: 130, low: 59 },
    { time: 7, high: 122, low: 70 },
  ];
  const context = {
    timeScale: { barSpacing: 12, indexToX: (i: number) => i * 12 },
    dataLayer: { timeToIndexFloat: (t: number) => t },
    priceScale: { priceToY: (p: number) => 200 - p },
    plotWidth: 240,
    plotHeight: 220,
    dpr: 1,
    bars: () => bars,
  } as unknown as PrimitiveRenderContext;
  const boxes: { x: number; y: number; w: number; h: number }[] = [];
  const ctx = new Proxy({}, {
    get(target, key) {
      if (key === "roundRect") {
        return (x: number, y: number, w: number, h: number) => boxes.push({ x, y, w, h });
      }
      if (key === "measureText") return () => ({ width: 7 });
      return Reflect.get(target, key) ?? (() => {});
    },
  }) as CanvasRenderingContext2D;
  overlay.draw(ctx, context);

  expect(boxes).toHaveLength(2);
  const [sell, buy] = boxes;
  expect(sell.y + sell.h).toBeLessThan(200 - 130);
  expect(buy.y).toBeGreaterThan(200 - 59);
  expect(overlay.hitTest(sell.x + sell.w / 2, sell.y + sell.h / 2)?.externalId).toBe("trade:sell");
  expect(overlay.hitTest(buy.x + buy.w / 2, buy.y + buy.h / 2)?.externalId).toBe("trade:buy");
});
