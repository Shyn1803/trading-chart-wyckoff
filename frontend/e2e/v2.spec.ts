import { test, expect } from "./fixtures";

test("V2 uses its strategy for real Gold chart, history, replay and backtest", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByTestId("symbol-XAUUSD").click();
  const choice = page.getByRole("combobox", {
    name: "Thuật toán",
    exact: true,
  });
  const chart = page.waitForResponse(
    (r) =>
      r.url().includes("/api/chart?") && r.url().includes("strategy=retest-v2"),
  );
  const history = page.waitForResponse(
    (r) =>
      r.url().includes("/api/signals?") &&
      r.url().includes("strategy=retest-v2"),
  );
  await choice.selectOption("retest-v2");
  const snapshot = await (await chart).json();
  expect(snapshot.strategy).toBe("retest-v2");
  expect(snapshot.analysis.version).toContain("wyckoff-retest/2.");
  expect(snapshot.source).toBe("deriv");
  expect(
    (await (await history).json()).every(
      (p: { strategy: string }) => p.strategy === "retest-v2",
    ),
  ).toBe(true);
  await expect(page.getByTestId("v2-notice")).toBeVisible();
  await expect(page.locator(".chart-loading")).toHaveCount(0);
  await expect(
    page.getByTestId("primary-chart").locator("canvas").first(),
  ).toBeVisible();
  await page.screenshot({
    path: "../docs/screenshots/v2-gold.png",
    fullPage: true,
  });
  await page.reload();
  await expect(choice).toHaveValue("retest-v2");
  await expect(page.locator(".chart-loading")).toHaveCount(0);
  const replay = page.waitForResponse((r) => r.url().endsWith("/api/replay"));
  await page.getByTestId("toggle-replay").click();
  const replayResponse = await replay;
  expect(replayResponse.request().postDataJSON().strategy).toBe("retest-v2");
  expect((await replayResponse.json()).version).toContain("wyckoff-retest/2.");
  await expect(choice).toBeDisabled();
  await page.getByTestId("toggle-replay").click();
  await page.getByRole("button", { name: "Strategy Lab", exact: true }).click();
  const backtest = page.waitForResponse((r) =>
    r.url().endsWith("/api/backtest"),
  );
  await page.getByRole("button", { name: /Chạy backtest/ }).click();
  const result = await backtest;
  expect(result.request().postDataJSON().strategy).toBe("retest-v2");
  expect((await result.json()).engine).toContain("wyckoff-retest/2.");
  await choice.selectOption("legacy");
  await expect(page.getByTestId("v2-notice")).toHaveCount(0);
});
