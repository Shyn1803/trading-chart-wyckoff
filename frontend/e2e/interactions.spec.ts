import { test, expect } from "./fixtures";

test("corrupted persisted preferences recover to supported defaults", async ({
  page,
}) => {
  await page.addInitScript(() =>
    localStorage.setItem(
      "wyckoff:preferences",
      JSON.stringify({
        symbol: "INVALID",
        timeframe: "bad",
        layers: null,
        capital: -1,
        riskPercent: 99,
      }),
    ),
  );
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  await expect(page.getByTestId("symbol-BTCUSDT")).toHaveClass(/active/);
  await expect(page.getByTestId("timeframe-15m")).toHaveClass("active");
});

test("price alert produces an in-app notification outside the alerts tab", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  const response = await request.post("/api/alerts", {
    data: {
      symbol: "BTCUSDT",
      price: 1,
      condition: "above",
      note: "e2e-trigger",
    },
  });
  const alert = await response.json();
  try {
    await expect(
      page.getByRole("status").filter({ hasText: "Cảnh báo BTCUSDT" }),
    ).toBeVisible({ timeout: 25000 });
  } finally {
    await request.delete("/api/alerts/" + alert.id);
  }
});

test("drag Entry creates a separate draft, persists and restores original", async ({
  page,
}) => {
  await page.routeWebSocket("**/api/stream?**", () => {});
  await page.route("**/api/chart?**", async (route) => {
    const data = await (await route.fetch()).json();
    const p = data.analysis.plans.at(-1);
    p.eligible = true;
    p.status = "confirmed";
    p.reference_outcome = {
      outcome: "unfilled",
      r: 0,
      entry_time: null,
      exit_time: null,
    };
    data.analysis.plans = [p];
    await route.fulfill({ json: data });
  });
  await page.goto("/");
  await expect(page.getByTestId("plan-entry")).toBeVisible({ timeout: 60000 });
  const original = await page.getByTestId("plan-entry").textContent();
  const location = await page.getByTestId("primary-chart").evaluate((root) => {
    for (const canvas of root.querySelectorAll("canvas")) {
      const rect = canvas.getBoundingClientRect();
      if (rect.width < 100 || rect.height < 100) continue;
      const ctx = canvas.getContext("2d");
      if (!ctx) continue;
      const image = ctx.getImageData(0, 0, canvas.width, canvas.height);
      let best = 0,
        bestY = 0;
      for (let y = 15; y < canvas.height - 15; y++) {
        let count = 0;
        for (
          let x = Math.floor(canvas.width * 0.65);
          x < canvas.width * 0.93;
          x++
        ) {
          const index = (y * canvas.width + x) * 4;
          if (
            Math.abs(image.data[index] - 163) < 4 &&
            Math.abs(image.data[index + 1] - 204) < 4 &&
            Math.abs(image.data[index + 2] - 255) < 4
          )
            count++;
        }
        if (count > best) {
          best = count;
          bestY = y;
        }
      }
      if (best > 30)
        return {
          x: rect.x + rect.width * 0.85,
          y: rect.y + (bestY * rect.height) / canvas.height,
        };
    }
    return null;
  });
  expect(
    location,
    "Entry line should be painted in the actual canvas",
  ).not.toBeNull();
  await page.mouse.move(location!.x, location!.y);
  await page.mouse.down();
  await page.mouse.move(location!.x, location!.y - 12, { steps: 8 });
  await page.mouse.up();
  await expect(page.locator(".manual-tag")).toBeVisible();
  await expect(page.getByTestId("plan-entry")).not.toHaveText(original!);
  const edited = await page.getByTestId("plan-entry").textContent();
  await page.reload();
  await expect(page.getByTestId("plan-entry")).toHaveText(edited!);
  await page.getByRole("button", { name: "Khôi phục gợi ý gốc" }).click();
  await expect(page.getByTestId("plan-entry")).toHaveText(original!);
  await expect(page.locator(".manual-tag")).toHaveCount(0);
});

test("native drawing can be placed and survives workspace reload", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  await page.getByRole("button", { name: "Trend Line", exact: true }).click();
  const plot = await page.getByTestId("primary-chart").boundingBox();
  await page.mouse.click(
    plot!.x + plot!.width * 0.3,
    plot!.y + plot!.height * 0.4,
  );
  await page.mouse.click(
    plot!.x + plot!.width * 0.5,
    plot!.y + plot!.height * 0.3,
  );
  await expect
    .poll(() =>
      page.evaluate(() => {
        const keys = Object.keys(localStorage).filter((k) =>
          k.includes("wyckoff:binance:BTCUSDT:15m:primary"),
        );
        return keys.map((k) => localStorage.getItem(k)).join(" ");
      }),
    )
    .toContain("trend-line");
  await page.reload();
  await expect(page.getByTestId("last-price")).not.toHaveText("—");
  const data = await page.evaluate(() =>
    Object.keys(localStorage)
      .filter((k) => k.includes("wyckoff:binance:BTCUSDT:15m:primary"))
      .map((k) => localStorage.getItem(k))
      .join(" "),
  );
  expect(data).toContain("trend-line");
});

test("walk-forward and holdout panels show independent sample results", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—", {
    timeout: 60000,
  });
  await page.getByRole("button", { name: "Strategy Lab", exact: true }).click();
  await page
    .getByRole("button", { name: "Chạy backtest", exact: true })
    .click();
  await expect(page.getByTestId("research-validation")).toBeVisible();
  await expect(page.getByTestId("research-validation")).toContainText(
    "Test · 30%",
  );
  await page.getByRole("button", { name: "Walk-forward", exact: true }).click();
  await expect(
    page.getByTestId("research-validation").locator("tbody tr"),
  ).toHaveCount(3);
  await page
    .getByRole("button", { name: "Độ nhạy ngưỡng điểm", exact: true })
    .click();
  await expect(
    page.getByTestId("research-validation").locator("tbody tr"),
  ).toHaveCount(4);
});
