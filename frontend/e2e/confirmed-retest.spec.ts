import { expect, test } from "./fixtures";

test.use({ startOnGold: true });

test("Gold Entry preview is opt-in and scoped to its five timeframes", async ({ page }) => {
  const chart = (timeframe: string, strategy: string) => page.waitForResponse((response) => {
    const url = new URL(response.url());
    return response.ok() && url.pathname === "/api/chart" && url.searchParams.get("timeframe") === timeframe &&
      url.searchParams.get("strategy") === strategy;
  });
  const baseline = chart("15m", "gold-retest");
  await page.goto("/");
  await baseline;
  await page.getByRole("button", { name: "Cài đặt workspace" }).click();
  await page.getByRole("checkbox", { name: /Gold Entry thử nghiệm/ }).check();
  const preview = chart("15m", "gold-entry");
  await page.getByRole("dialog", { name: "Cài đặt workspace" }).locator('button[type="submit"]').click();
  expect((await (await preview).json()).analysis.version).toBe("gold-entry/1.0.0-preview");

  const fourHours = chart("4h", "gold-entry");
  await page.getByTestId("timeframe-4h").click();
  await fourHours;
  const thirtyMinutes = chart("30m", "gold-retest");
  await page.getByTestId("timeframe-30m").click();
  await thirtyMinutes;
});

test("Gold opens directly in the single retest strategy across chart, replay and Strategy Lab", async ({
  page,
}) => {
  const chart = page.waitForResponse(
    (r) =>
      r.url().includes("/api/chart?") &&
      r.url().includes("strategy=gold-retest"),
  );
  await page.goto("/");
  const snap = await (await chart).json();
  expect(snap.bars.length).toBeGreaterThan(200);
  expect(snap.analysis.version).toContain("gold-retest/");
  expect(snap.analysis.plans.length).toBeGreaterThan(0);
  expect(
    snap.analysis.plans.every(
      (plan: { strategy: string; entry_mode: string; min_net_rr: number }) =>
        plan.strategy === "gold-retest" &&
        plan.entry_mode === "next_open" &&
        plan.min_net_rr === 2,
    ),
  ).toBe(true);
  await expect(page.getByTestId("gold-retest-notice")).toHaveCount(0);
  await expect(
    page.getByRole("columnheader", { name: "Thị trường" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("combobox", { name: "Thuật toán", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("columnheader", { name: "Bằng chứng" }),
  ).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Lọc Trạng thái", exact: true })).toBeVisible();
  await page.getByTestId("signal-row").first().click();
  await expect(page.getByTestId("gold-lot-sizing")).toContainText("lot");
  await expect(page.getByTestId("gold-price-evidence")).toContainText(
    "cấu trúc giá",
  );
  await expect(page.getByText("TP2 · Mở rộng", { exact: true })).toHaveCount(0);
  await expect(
    page.getByTestId("primary-chart").locator("canvas").first(),
  ).toBeVisible();
  const header = page.locator(".workspace-header");
  await expect(
    header.getByRole("navigation", { name: "Công cụ biểu đồ" }),
  ).toBeVisible();
  await expect(page.getByLabel("Nến mới nhất")).toHaveCount(0);
  await expect(page.getByLabel("Chú giải điểm vào thoát")).toHaveCount(0);

  for (const timeframe of ["30m", "1h"]) {
    const chart = page.waitForResponse(
      (r) =>
        r.url().includes("/api/chart?") &&
        new URL(r.url()).searchParams.get("timeframe") === timeframe,
    );
    await page.getByTestId(`timeframe-${timeframe}`).click();
    const snap = await (await chart).json();
    expect(snap.timeframe).toBe(timeframe);
    expect(snap.analysis.plans.length).toBeGreaterThan(0);
    expect(
      snap.analysis.plans.every(
        (p: { timeframe: string; min_net_rr: number }) =>
          p.timeframe === timeframe && p.min_net_rr === 2,
      ),
    ).toBe(true);
    await expect(
      page.getByRole("button", { name: /^Tín hiệu \d+$/ }),
    ).toBeVisible();
    await expect(page.getByTestId("signal-row").first()).toBeVisible();
    await page.getByTestId("signal-row").first().click();
    await expect(page.getByTestId(`timeframe-${timeframe}`)).toHaveClass(
      "active",
    );
  }

  const replay = page.waitForResponse((r) => r.url().endsWith("/api/replay"));
  await page.getByTestId("toggle-replay").click();
  expect((await replay).request().postDataJSON()).toMatchObject({
    strategy: "gold-retest",
    timeframe: "1h",
  });
  await page.getByTestId("toggle-replay").click();
  await page.getByRole("button", { name: "Strategy Lab", exact: true }).click();
  await expect(page.getByRole("button", { name: "Xuất CSV" })).toHaveCount(0);
  const backtest = page.waitForResponse((r) =>
    r.url().endsWith("/api/backtest"),
  );
  await page.getByRole("button", { name: "Chạy backtest" }).click();
  const run = await backtest;
  expect(run.request().postDataJSON()).toMatchObject({
    strategy: "gold-retest",
    timeframe: "1h",
  });
  expect((await run.json()).engine).toContain("gold-retest/");
  await expect(page.getByTestId("research-panel")).toContainText("Net return");
  await expect(
    page.getByRole("button", { name: "Độ nhạy ngưỡng điểm" }),
  ).toHaveCount(0);
  if (process.env.GOLD_REPORT_SCREENSHOT) {
    await page.screenshot({
      path: process.env.GOLD_REPORT_SCREENSHOT,
      fullPage: true,
    });
  }
});

test("Gold at mobile width keeps the chart controls and symbol picker on screen", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto("/");
  const tools = page.getByRole("button", { name: "Mở công cụ biểu đồ" });
  await expect(tools).toBeVisible();
  await expect(tools).toHaveText("15m");
  await expect(page.getByTestId("last-price")).not.toHaveText("—");
  await expect(page.getByLabel("Nến mới nhất")).toHaveCount(0);
  await expect(
    page.getByTestId("primary-chart").locator("canvas").first(),
  ).toBeVisible();
  await expect(page.getByLabel("Chú giải điểm vào thoát")).toBeHidden();
  const signalToolbar = page.locator(".bottom-tabs");
  await expect(signalToolbar.getByRole("button", { name: "Xuất CSV" })).toBeVisible();
  expect(await signalToolbar.evaluate((bar) => bar.scrollWidth <= bar.clientWidth)).toBe(true);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.getByTestId("symbol-picker").click();
  const dialog = page.getByRole("dialog", { name: "Chọn mã giao dịch" });
  await expect(dialog).toBeVisible();
  const bounds = await dialog.boundingBox();
  expect(bounds!.x).toBeGreaterThanOrEqual(0);
  expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(360);
  await page.keyboard.press("Escape");
  await tools.click();
  await expect(page.getByTestId("timeframe-15m")).toBeVisible();
  await page.getByTestId("toggle-replay").click();
  await expect(page.getByTestId("toggle-replay")).toBeHidden();
  await expect(page.getByTestId("replay-position")).toBeVisible();
  await expect(page.getByTestId("replay-position")).not.toContainText(
    "Đang tải dữ liệu replay",
  );
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
});
