import { test, expect } from "./fixtures";
import type { Page } from "@playwright/test";

const waitForChart = async (page: Page) => {
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  await expect(
    page.getByTestId("primary-chart").locator("canvas").first(),
  ).toBeVisible();
  await expect(page.locator(".chart-loading")).toHaveCount(0);
};

test("real BTC chart, overlays, indicators, plan selection and screenshot", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByTestId("symbol-picker")).toContainText("BTCUSDT");
  await waitForChart(page);
  await expect(page.locator(".connection-button")).toContainText("LIVE");
  await expect(page.locator(".analysis-panel")).toBeVisible();
  await expect(page.getByTestId("signal-row").first()).toBeVisible();
  await page.getByTestId("signal-row").first().click();
  await expect(page.getByTestId("plan-entry")).toBeVisible();
  await expect(page.getByTestId("plan-stop")).toBeVisible();
  const layers = page.locator(".layers-menu");
  await layers.locator("summary").click();
  await page.getByLabel("Swing đã xác nhận").check();
  await page.getByLabel("Sự kiện Wyckoff").uncheck();
  await page.getByLabel("Sự kiện Wyckoff").check();
  await expect(layers).toHaveAttribute("open", "");
  await page.getByTestId("last-price").click();
  await expect(layers).not.toHaveAttribute("open");
  await page.getByTitle("Thêm indicator").click();
  await expect(page.getByPlaceholder("Search indicators")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.screenshot({
    path: "../docs/screenshots/desktop-btc.png",
    fullPage: true,
  });
  expect(errors).toEqual([]);
});

test("real Gold feed and missing volume disclosure", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("symbol-picker").click();
  await page.getByTestId("symbol-XAUUSD").click();
  await waitForChart(page);
  await expect(page.locator(".source-chip")).toContainText("Deriv");
  await expect(page.locator(".source-section")).toContainText(
    /Volume tham khảo|Không có volume giao dịch/,
  );
  await expect(page.getByTestId("symbol-picker")).toContainText("XAUUSD");
  await page.screenshot({
    path: "../docs/screenshots/desktop-gold.png",
    fullPage: true,
  });
});

test("timeframe and workspace preferences survive reload", async ({ page }) => {
  await page.goto("/");
  await waitForChart(page);
  await page.getByTestId("timeframe-1h").click();
  await waitForChart(page);
  await expect(page.getByTestId("timeframe-1h")).toHaveClass("active");
  await page
    .getByRole("button", { name: "Đổi giao diện", exact: true })
    .click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.reload();
  await waitForChart(page);
  await expect(page.getByTestId("timeframe-1h")).toHaveClass("active");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.screenshot({
    path: "../docs/screenshots/desktop-light.png",
    fullPage: true,
  });
});

test("replay freezes bars, steps forward and returns live", async ({
  page,
}) => {
  await page.goto("/");
  await waitForChart(page);
  await page.getByTestId("toggle-replay").click();
  await expect(page.locator(".replay-bar")).toBeVisible();
  await expect(page.locator(".analysis-panel")).toContainText(
    "tạm ẩn bối cảnh live",
  );
  const slider = page.getByRole("slider", { name: "Vị trí replay" });
  const before = Number(await slider.inputValue());
  await page
    .getByRole("button", { name: "Nến tiếp theo", exact: true })
    .click();
  await expect(slider).toHaveValue(String(before + 1));
  await page.screenshot({
    path: "../docs/screenshots/replay.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Về live", exact: true }).click();
  await expect(page.locator(".replay-bar")).toHaveCount(0);
  await expect(page.locator(".connection-button")).toContainText("LIVE");
});

test("backtest uses real market data and shows assumptions", async ({
  page,
}) => {
  await page.goto("/");
  await waitForChart(page);
  await page.getByRole("button", { name: "Strategy Lab", exact: true }).click();
  await page
    .getByRole("button", { name: "Chạy backtest", exact: true })
    .click();
  await expect(page.locator(".metric-grid")).toBeVisible({ timeout: 30000 });
  await expect(page.locator(".research-scope")).toContainText("binance");
  await page
    .getByText("Giả định và giới hạn mô phỏng", { exact: true })
    .click();
  await expect(page.locator(".assumptions")).toContainText("SL và TP cùng nến");
  await page.screenshot({
    path: "../docs/screenshots/backtest.png",
    fullPage: true,
  });
});

test("persistent price alerts can be created and removed", async ({ page }) => {
  await page.goto("/");
  await waitForChart(page);
  await page.getByTestId("alerts-tab").click();
  await page
    .getByRole("spinbutton", { name: "Giá cảnh báo", exact: true })
    .fill("999999");
  await page.getByRole("button", { name: "Tạo cảnh báo", exact: true }).click();
  await expect(
    page.locator(".alert-item").filter({ hasText: "999,999.00" }),
  ).toBeVisible();
  await page.reload();
  await waitForChart(page);
  await page.getByTestId("alerts-tab").click();
  const item = page.locator(".alert-item").filter({ hasText: "999,999.00" });
  await expect(item).toBeVisible();
  await item.getByRole("button", { name: /Xóa cảnh báo/ }).click();
  await expect(item).toHaveCount(0);
});

test("two charts render and chart screenshot downloads", async ({ page }) => {
  await page.goto("/");
  await waitForChart(page);
  await page
    .getByRole("button", { name: "Bố cục hai chart", exact: true })
    .click();
  await expect(
    page.getByTestId("secondary-chart").locator("canvas").first(),
  ).toBeVisible();
  await expect(
    page.locator(".secondary-chart-wrap .chart-loading"),
  ).toHaveCount(0, { timeout: 60000 });
  await page.screenshot({
    path: "../docs/screenshots/multi-chart.png",
    fullPage: true,
  });
  const download = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Lưu ảnh chart", exact: true })
    .click();
  expect((await download).suggestedFilename()).toMatch(
    /wyckoff-BTCUSDT-15m.png/,
  );
});

test("mobile terminal has usable chart without horizontal overflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await waitForChart(page);
  const tools = page.getByRole("button", { name: "Mở công cụ biểu đồ" });
  if (await page.locator(".analysis-panel").isVisible()) {
    await tools.click();
    await page
      .getByRole("button", { name: "Ẩn hiện phân tích", exact: true })
      .click();
  }
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await expect(
    page.getByTestId("primary-chart").locator("canvas").first(),
  ).toBeVisible();
  await page.screenshot({
    path: "../docs/screenshots/mobile.png",
    fullPage: true,
  });
  await tools.click();
  await page
    .getByRole("button", { name: "Ẩn hiện phân tích", exact: true })
    .click();
  await expect(page.locator(".analysis-panel")).toBeVisible();
  await page
    .getByRole("button", { name: "Đóng panel phân tích", exact: true })
    .click();
  await expect(page.locator(".analysis-panel")).toHaveCount(0);
});
