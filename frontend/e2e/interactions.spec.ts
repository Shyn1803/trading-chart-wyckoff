import { test, expect } from "./fixtures";
import { overlayPalette } from "../src/chart/theme";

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
  await expect(page.getByTestId("symbol-picker")).toContainText("XAUUSD");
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
  await page.getByTestId("signal-row").first().click({ timeout: 60000 });
  await expect(page.getByTestId("plan-entry")).toBeVisible({ timeout: 60000 });
  const original = await page.getByTestId("plan-entry").textContent();
  const entryColor = overlayPalette("dark").entry;
  const location = await page
    .getByTestId("primary-chart")
    .evaluate((root, color) => {
      const red = Number.parseInt(color.slice(1, 3), 16);
      const green = Number.parseInt(color.slice(3, 5), 16);
      const blue = Number.parseInt(color.slice(5, 7), 16);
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
              Math.abs(image.data[index] - red) < 4 &&
              Math.abs(image.data[index + 1] - green) < 4 &&
              Math.abs(image.data[index + 2] - blue) < 4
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
    }, entryColor);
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
  await page.getByTestId("signal-row").first().click();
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
  await page.getByRole("button", { name: "Đường xu hướng", exact: true }).click();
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

test("manual position shows its readout during hover and selection", async ({ page }) => {
  await page.addInitScript(() => {
    const original = CanvasRenderingContext2D.prototype.fillText;
    const roundRect = CanvasRenderingContext2D.prototype.roundRect;
    CanvasRenderingContext2D.prototype.roundRect = function (...args: Parameters<typeof roundRect>) {
      if (this.fillStyle === "#087d6c" || this.fillStyle === "#ce2940") {
        this.canvas.dataset.positionBadge = "true";
      }
      return roundRect.apply(this, args);
    };
    CanvasRenderingContext2D.prototype.fillText = function (text, x, y, maxWidth) {
      if (text === "Giá vào") this.canvas.dataset.positionReadout = "true";
      original.call(this, text, x, y, maxWidth);
    };
  });
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—");
  const chart = page.getByTestId("primary-chart");
  const plot = await chart.boundingBox();
  const x = plot!.x + plot!.width * 0.4;
  const y = plot!.y + plot!.height * 0.48;
  const awayX = plot!.x + plot!.width * 0.15;
  const awayY = plot!.y + plot!.height * 0.2;
  const drawn = chart.locator('canvas[data-position-readout="true"]');
  const toolbar = page.getByRole("navigation", { name: "Công cụ biểu đồ" });
  await expect(toolbar.getByText("Vị thế", { exact: true })).toHaveCount(0);
  const rail = chart.locator(".oac-rail");
  await rail.locator('button[data-tools="long-position"]').click();
  await page.mouse.click(x, y);
  await page.mouse.click(x + 110, y - 70);
  await page.mouse.move(x + 24, y - 15);
  await expect(drawn.first()).toBeAttached();
  await expect(chart.locator('canvas[data-position-badge="true"]').first()).toBeAttached();
  await rail.locator('button[data-tools="short-position"]').click();
  await page.mouse.click(x - 90, y - 90);
  await page.mouse.click(x - 35, y - 35);
  await expect.poll(() => page.evaluate(() =>
    Object.entries(localStorage).some(([key, value]) =>
      key.endsWith(":state") && value.includes('"tool":"short-position"'),
    ),
  )).toBe(true);
  await page.mouse.click(awayX, awayY);
  await chart.locator("canvas").evaluateAll((canvases) => {
    for (const canvas of canvases) delete (canvas as HTMLCanvasElement).dataset.positionReadout;
  });
  await page.mouse.move(awayX + 8, awayY);
  await expect(drawn).toHaveCount(0);
  await page.mouse.move(x + 24, y - 15);
  await expect(drawn.first()).toBeAttached();
});

test("chart menu opens localized settings and prefills a server alert", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("last-price")).not.toHaveText("—");
  const plot = await page.getByTestId("primary-chart").boundingBox();
  const openMenu = () => page.mouse.click(
    plot!.x + plot!.width * 0.4, plot!.y + plot!.height * 0.45, { button: "right" },
  );
  await openMenu();
  await page.getByRole("menuitem", { name: "Cài đặt biểu đồ…" }).click();
  const settings = page.locator(".oac-settings");
  await settings.getByRole("tab", { name: "Canvas" }).click();
  const grid = settings.getByText("Lưới dọc", { exact: true });
  await expect(grid).toBeVisible();
  const check = grid.locator("..").getByRole("checkbox");
  const wasChecked = await check.isChecked();
  expect(wasChecked).toBe(false);
  await expect(settings.getByRole("checkbox", { name: "Lưới ngang" })).not.toBeChecked();
  const background = settings.getByRole("combobox", { name: "Nền biểu đồ" });
  await background.selectOption("blue");
  await check.click();
  await expect(check).toBeChecked({ checked: !wasChecked });
  await settings.getByRole("button", { name: "Hủy", exact: true }).click();
  await expect(settings).toHaveCount(0);
  await openMenu();
  await page.getByRole("menuitem", { name: "Cài đặt biểu đồ…" }).click();
  await settings.getByRole("tab", { name: "Canvas" }).click();
  await expect(check).toBeChecked({ checked: wasChecked });
  await expect(background).toHaveValue("default");
  await background.selectOption("custom");
  const color = settings.getByLabel("Màu nền tùy chỉnh");
  await color.fill("#152238");
  await check.click();
  await settings.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(settings).toHaveCount(0);
  await openMenu();
  await page.getByRole("menuitem", { name: "Cài đặt biểu đồ…" }).click();
  await settings.getByRole("tab", { name: "Canvas" }).click();
  await expect(background).toHaveValue("custom");
  await expect(color).toHaveValue("#152238");
  await settings.getByRole("button", { name: "Khôi phục mục này" }).click();
  await expect(check).not.toBeChecked();
  await expect(background).toHaveValue("default");
  await settings.getByRole("button", { name: "Lưu", exact: true }).click();
  await openMenu();
  await page.getByRole("menuitem", { name: /^Theo dõi giá .* qua máy chủ$/ }).click();
  const field = page.getByRole("spinbutton", { name: "Giá cảnh báo" });
  await expect(field).toBeFocused();
  expect(Number(await field.inputValue())).toBeGreaterThan(0);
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
