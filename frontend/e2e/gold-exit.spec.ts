import { test, expect } from "./fixtures";
import { readFileSync } from "node:fs";
const gold = JSON.parse(readFileSync(new URL("../../backend/tests/fixtures/gold-15m-2026-12-09.json", import.meta.url), "utf8")) as {
  bars: {closed: boolean}[]; captured_at: number;
};

test("actual Gold snapshot explains a closed short and warning-only buy", async ({ page, request }) => {
  await page.addInitScript(() => {
    const fillText = CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText = function (text, x, y, maxWidth) {
      if (/^(B|S|TP1|SL|TH)$/.test(text) && this.fillStyle === "#ffffff") {
        this.canvas.dataset.readableTradeMarker = "true";
      }
      if (maxWidth === undefined) fillText.call(this, text, x, y);
      else fillText.call(this, text, x, y, maxWidth);
    };
  });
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
    ...gold, analysis, strategy: "gold-breakout", status: "historical", replay: false, received_at: gold.captured_at,
    volume_type: "unavailable", transport: "Recorded Deriv snapshot", latency_ms: null,
    message: "Recorded real Gold data", error: null, gap_count: 0, last_bar_age: null,
  } }));
  await page.addInitScript(() => localStorage.setItem("wyckoff:preferences", JSON.stringify({symbol:"XAUUSD",timeframe:"15m",panel:true})));
  await page.goto("/");
  const selected = page.locator('[data-testid="signal-row"].selected-row');
  const closed = page.getByTestId("signal-row").filter({hasText:"3,764.98"}).first();
  await expect(closed).toBeVisible();
  await expect(selected).toHaveCount(0);
  await expect(page.getByLabel("Chú giải điểm vào thoát")).toHaveCount(0);
  const panel = page.locator(".bottom-panel");
  const exportButton = panel.locator(".bottom-tabs").getByRole("button", { name: "Xuất CSV" });
  await expect(exportButton).toBeVisible();
  await panel.getByRole("button", { name: "Thu gọn bảng" }).click();
  await expect(exportButton).toHaveCount(0);
  await panel.getByRole("button", { name: "Mở rộng bảng" }).click();
  await expect(exportButton).toBeVisible();
  const initialHeight = (await panel.boundingBox())!.height;
  const handle = (await panel.getByRole("separator", { name: "Đổi chiều cao bảng" }).boundingBox())!;
  await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2);
  await page.mouse.down();
  await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2 - 80, { steps: 6 });
  await page.mouse.up();
  await expect.poll(async () => (await panel.boundingBox())!.height).toBeGreaterThan(initialHeight + 40);
  await expect(panel.getByRole("columnheader", { name: /^Setup/ })).toBeVisible();
  await expect(panel.getByRole("columnheader", { name: "Hướng", exact: true })).toBeVisible();
  await expect(panel.getByRole("button", { name: "Lọc Hướng", exact: true })).toHaveCount(0);
  await panel.getByRole("button", { name: "Lọc Setup", exact: true }).click();
  const setups = panel.getByRole("group", { name: "Lọc theo Setup" });
  const testSetup = setups.getByRole("button", { name: /^Test / });
  const lpsy = setups.getByRole("button", { name: /^LPSY / });
  await testSetup.click();
  await lpsy.click();
  await expect(testSetup).toHaveAttribute("aria-pressed", "true");
  await expect(lpsy).toHaveAttribute("aria-pressed", "true");
  await expect(setups.getByText(/BUY|SHORT/)).toHaveCount(0);
  const visibleRows = panel.getByTestId("signal-row");
  await expect(visibleRows.getByRole("cell", { name: "LPSY", exact: true }).first()).toBeVisible();
  await expect(visibleRows.getByRole("cell", { name: "LPS", exact: true })).toHaveCount(0);
  await setups.getByRole("button", { name: /Tất cả setup/ }).click();
  await page.keyboard.press("Escape");
  await expect(visibleRows.getByRole("cell", { name: "LPS", exact: true }).first()).toBeVisible();
  await panel.getByRole("button", { name: "Lọc Trạng thái", exact: true }).click();
  const dropdown = panel.getByRole("group", { name: "Lọc theo trạng thái" });
  const earlyExit = dropdown.getByRole("button", { name: /Đã thoát sớm · cấu trúc ngược/ });
  const watching = dropdown.getByRole("button", { name: /Chỉ theo dõi/ });
  await earlyExit.click();
  await watching.click();
  await expect(earlyExit).toHaveAttribute("aria-pressed", "true");
  await expect(watching).toHaveAttribute("aria-pressed", "true");
  await expect(panel.locator(".table-status").filter({ hasText: /^Chỉ theo dõi$/ }).first()).toBeVisible();
  await dropdown.getByRole("button", { name: /Tất cả trạng thái/ }).click();
  await expect(watching).toHaveAttribute("aria-pressed", "false");
  await expect(earlyExit).toHaveAttribute("aria-pressed", "false");
  await earlyExit.click();
  await page.keyboard.press("Escape");
  const status = panel.getByTestId("signal-row").first().locator(".table-status");
  await expect(status).toHaveAttribute("data-tone", "warning");
  await expect(status).toHaveCSS("border-radius", "4px");
  await expect(status).toHaveCSS("background-color", "rgb(135, 86, 17)");
  const download = page.waitForEvent("download");
  await exportButton.click();
  const csvPath = await (await download).path();
  expect(readFileSync(csvPath!, "utf8")).toContain(",structure_exit,");
  expect(readFileSync(csvPath!, "utf8")).not.toMatch(/,(target_hit|tracking|watching),/);
  await panel.getByRole("button", { name: "Xóa bộ lọc" }).click();
  await closed.click();
  await expect(page.locator('canvas[data-readable-trade-marker="true"]').first()).toBeAttached();
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã thoát sớm");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("3,782.79");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("11:15");
  await page.screenshot({path:"../docs/screenshots/gold-real-structure-exit.png"});
  await expect(page.getByRole("button", { name: "Bỏ chọn tín hiệu" })).toHaveCount(0);
  await closed.click();
  await expect(selected).toHaveCount(0);
  await expect(page.getByTestId("plan-lifecycle")).toHaveCount(0);
  await closed.click();
  await expect(selected).toHaveCount(1);
  await closed.click();
  await expect(selected).toHaveCount(0);
  await page.getByTestId("signal-row").filter({hasText:"3,783.28"}).first().click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đang mở · cảnh báo cấu trúc");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("UT");
  await expect(page.getByTestId("plan-lifecycle")).toContainText("không có xác nhận volume");
});
