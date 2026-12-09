import { test, expect } from "./fixtures";
import { readFileSync } from "node:fs";
const gold = JSON.parse(readFileSync(new URL("../../backend/tests/fixtures/gold-15m-2026-12-09.json", import.meta.url), "utf8")) as {
  bars: {closed: boolean}[]; captured_at: number;
};

test("actual Gold snapshot explains a closed short and warning-only buy", async ({ page, request }) => {
  const response = await request.post("/api/replay", { data: {
    symbol: "XAUUSD", timeframe: "15m", source: "deriv", bars: gold.bars,
    index: gold.bars.filter(b => b.closed).length,
  } });
  expect(response.ok()).toBe(true);
  const analysis = await response.json();
  const short = analysis.plans.find((p: {confirmed_at: number}) => p.confirmed_at === 1796761800);
  expect(short.status).toBe("structure_exit");
  await page.routeWebSocket("**/api/stream?**", () => {});
  await page.route("**/api/chart?**", route => route.fulfill({ json: {
    ...gold, analysis, status: "historical", replay: false, received_at: gold.captured_at,
    volume_type: "unavailable", transport: "Recorded Deriv snapshot", latency_ms: null,
    message: "Recorded real Gold data", error: null, gap_count: 0, last_bar_age: null,
  } }));
  await page.addInitScript(() => localStorage.setItem("wyckoff:preferences", JSON.stringify({symbol:"XAUUSD",timeframe:"15m",panel:true})));
  await page.goto("/");
  await page.getByTestId("signal-row").filter({hasText:"3,764.98"}).first().click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã thoát sớm");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("3,782.79");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("11:15");
  await page.screenshot({path:"../docs/screenshots/gold-real-structure-exit.png"});
  await page.getByTestId("signal-row").filter({hasText:"3,783.28"}).first().click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đang mở · cảnh báo cấu trúc");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("UT");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("không có xác nhận volume");
});
