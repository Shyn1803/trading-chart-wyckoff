import { test, expect } from "./fixtures";

test("replay hides live journal/research and never exposes pending rewind data", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  const data = await (
    await page.request.get("/api/chart?symbol=BTCUSDT&timeframe=15m")
  ).json();
  await page.getByTestId("toggle-replay").click();
  await expect(
    page.getByRole("slider", { name: "Vị trí replay" }),
  ).toHaveAttribute(
    "max",
    String(data.bars.filter((b: { closed: boolean }) => b.closed).length),
  );
  await expect(
    page.getByRole("button", { name: "Strategy Lab", exact: true }),
  ).toBeDisabled();
  await expect(
    page.getByRole("button", { name: "Nhật ký", exact: true }),
  ).toBeDisabled();
  let release!: () => void;
  const gate = new Promise<void>((r) => (release = r));
  await page.route("**/api/replay", async (route) => {
    await gate;
    await route.continue();
  });
  const slider = page.getByRole("slider", { name: "Vị trí replay" });
  await slider.fill("100");
  await expect(page.getByTestId("last-price")).toHaveText("—");
  await expect(page.getByTestId("replay-position")).toContainText(
    "Đang tải dữ liệu",
  );
  await expect(page.getByTestId("current-plan-state")).toHaveCount(0);
  await expect(page.getByText("Chưa có tín hiệu", { exact: false })).toHaveCount(0);
  release();
  await expect(page.getByTestId("last-price")).not.toHaveText("—");
});

test("instrument transition clears old quote while new source is loading", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  let release!: () => void;
  const gate = new Promise<void>((r) => (release = r));
  await page.route("**/api/chart?symbol=XAUUSD*", async (route) => {
    await gate;
    await route.continue();
  });
  await page.routeWebSocket("**/api/stream?symbol=XAUUSD*", () => {});
  await page.keyboard.press("Control+k");
  const search = page.getByRole("textbox", { name: "Tìm mã giao dịch" });
  await expect(search).toBeFocused();
  await page.getByTestId("symbol-XAUUSD").focus();
  await page.keyboard.press("r");
  await expect(page.getByRole("slider", { name: "Vị trí replay" })).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("symbol-picker")).toBeFocused();
  await page.keyboard.press("Control+k");
  await search.fill("vang");
  await expect(page.getByTestId("symbol-XAUUSD")).toBeVisible();
  await expect(page.getByTestId("symbol-BTCUSDT")).toHaveCount(0);
  await search.press("Enter");
  await expect(page.getByTestId("symbol-picker")).toBeFocused();
  await expect(page.getByTestId("symbol-picker")).toContainText("XAUUSD");
  await expect(page.getByTestId("last-price")).toHaveText("—");
  await expect(
    page.getByTestId("primary-chart").locator(".oac-widget"),
  ).toBeVisible();
  release();
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
});

test("manual plan is explicitly a scenario, never inherits original outcome", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("signal-row").first()).toBeVisible({ timeout: 60000 });
  const response = await page.request.get(
    "/api/chart?symbol=BTCUSDT&timeframe=15m",
  );
  const data = await response.json();
  const p =
    [...data.analysis.plans]
      .reverse()
      .find((p: { status: string }) =>
        ["confirmed", "tracking"].includes(p.status),
      ) ?? data.analysis.plans.at(-1);
  await page.routeWebSocket("**/api/stream?**", () => {});
  await page.route("**/api/chart?**", (route) =>
    route.fulfill({
      json: { ...data, analysis: { ...data.analysis, plans: [p] } },
    }),
  );
  await page.evaluate((plan) => {
    const draft = { ...plan, manual: true, rr: 0.5 };
    localStorage.setItem(
      "wyckoff:drafts",
      JSON.stringify({ [plan.id]: draft }),
    );
  }, p);
  await page.reload();
  await page.getByTestId("signal-row").first().click();
  await expect(page.locator(".manual-tag")).toBeVisible();
  await expect(page.getByTestId("plan-lifecycle")).toContainText(
    "Kịch bản chỉnh tay",
  );
  await expect(page.locator(".plan-reason")).toHaveCount(0);
});

test("journal selection preserves its exact plan across timeframe and score filters", async ({
  page,
}) => {
  const snapshot = await (
    await page.request.get("/api/chart?symbol=BTCUSDT&timeframe=1h")
  ).json();
  const plan = { ...snapshot.analysis.plans.at(-1), score: 10 };
  await page.route("**/api/signals?symbol=BTCUSDT", (route) =>
    route.fulfill({ json: [plan] }),
  );
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  await page.getByRole("button", { name: "Nhật ký", exact: true }).click();
  await expect(page.getByTestId("signal-row")).toHaveCount(1);
  await page.getByTestId("signal-row").click();
  await expect(page.getByTestId("timeframe-1h")).toHaveClass("active");
  const expected = new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(plan.entry);
  await expect(page.getByTestId("plan-entry")).toHaveText(expected);
});
