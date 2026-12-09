import { test, expect } from "./fixtures";

test("Archived V2 strategy remains addressable through the reference API", async ({ request }) => {
  const chart = await request.get("/api/chart?symbol=XAUUSD&timeframe=15m&strategy=retest-v2");
  expect(chart.ok()).toBe(true);
  const snapshot = await chart.json();
  expect(snapshot.strategy).toBe("retest-v2");
  expect(snapshot.analysis.version).toContain("wyckoff-retest/2.");
  const history = await request.get("/api/signals?symbol=XAUUSD&strategy=retest-v2");
  expect((await history.json()).every((plan: { strategy: string }) => plan.strategy === "retest-v2")).toBe(true);
});
