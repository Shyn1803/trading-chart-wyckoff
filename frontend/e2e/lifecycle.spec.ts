import { test, expect } from "./fixtures";
import { chartTheme, overlayPalette } from "../src/chart/theme";
import type { Plan, Snapshot } from "../src/lib/types";

declare global {
  interface Window {
    tradePaints: { text: string; x: number; y: number }[];
    planRects: { right: number; centerX: number; centerY: number }[];
    planDetailPaints: number;
    countdownPaints: string[];
    countdownInk: string | null;
  }
}

async function terminal(
  page: import("@playwright/test").Page,
  edgeCases = false,
  updates?: (send: (plans: Plan[]) => void) => void,
  forming = false,
) {
  const rewardFills = (["dark", "light"] as const).map((theme) =>
    overlayPalette(theme).rewardFill.replace(/\s/g, ""),
  );
  await page.addInitScript((fills) => {
    window.tradePaints = [];
    window.planRects = [];
    window.planDetailPaints = 0;
    window.countdownPaints = [];
    window.countdownInk = null;
    const fill = CanvasRenderingContext2D.prototype.fillRect;
    CanvasRenderingContext2D.prototype.fillRect = function (x, y, w, h) {
      if (fills.includes(String(this.fillStyle).replace(/\s/g, ""))) {
        const r = this.canvas.getBoundingClientRect();
        const pt = this.getTransform().transformPoint({ x: x + w, y });
        const middle = this.getTransform().transformPoint({
          x: x + w / 2,
          y: y + h / 2,
        });
        window.planRects.push({
          right: r.x + (pt.x * r.width) / this.canvas.width,
          centerX: r.x + (middle.x * r.width) / this.canvas.width,
          centerY: r.y + (middle.y * r.height) / this.canvas.height,
        });
      }
      fill.call(this, x, y, w, h);
    };
    const original = CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText = function (
      text,
      x,
      y,
      maxWidth,
    ) {
      if (text === "R:R") window.planDetailPaints++;
      if (/^00:03:5[78]$/.test(text)) {
        window.countdownPaints.push(text);
        window.countdownInk = String(this.fillStyle);
      }
      if (
        ["B", "S", "XL", "XS", "W", "TP1", "SL", "?", "?"].includes(text) &&
        this.font.includes("600 11px")
      ) {
        const r = this.canvas.getBoundingClientRect();
        const pt = this.getTransform().transformPoint({ x, y });
        window.tradePaints.push({
          text,
          x: r.x + (pt.x * r.width) / this.canvas.width,
          y: r.y + (pt.y * r.height) / this.canvas.height,
        });
        if (window.tradePaints.length > 500) window.tradePaints.splice(0, 250);
      }
      if (maxWidth === undefined) original.call(this, text, x, y);
      else original.call(this, text, x, y, maxWidth);
    };
  }, rewardFills);
  const start = 1796756400;
  const bars = Array.from({ length: 100 }, (_, i) => ({
    time: start + i * 900,
    open: 100,
    high: 104,
    low: 97,
    close: 101 + Math.sin(i / 3),
    volume: 100,
    closed: !forming || i < 99,
  }));
  const base = {
    symbol: "BTCUSDT",
    source: "binance",
    timeframe: "15m",
    setup: "SOS",
    direction: "BUY",
    entry: 100,
    entry_low: 99,
    entry_high: 101,
    stop: 90,
    targets: [120, 125, 135],
    rr: 2,
    score: 80,
    eligible: true,
    reason: "Fixture",
    evidence: ["Cấu trúc xác nhận"],
    version: "fixture",
  };
  const plans = [
    { name: "tp", i: 30, status: "target_hit", outcome: "tp", exit: 120 },
    { name: "sl", i: 45, status: "invalidated", outcome: "sl", exit: 89 },
    {
      name: "ambiguous",
      i: 60,
      status: "ambiguous",
      outcome: "ambiguous",
      exit: 90,
    },
    { name: "open", i: 80, status: "tracking", outcome: "open", exit: null },
    {
      name: "pending",
      i: 90,
      status: "confirmed",
      outcome: "unfilled",
      exit: null,
    },
    { name: "watch", i: 95, status: "watching", outcome: null, exit: null },
  ].map(({ name, i, status, outcome, exit }) => ({
    ...base,
    id: `plan:${name}`,
    event_id: `event:${name}`,
    time: bars[i].time,
    confirmed_at: bars[i + 1].time,
    expires_at: bars[i + 1].time + 12 * 900,
    status,
    eligible: name !== "watch",
    ...(outcome
      ? {
          reference_outcome: {
            outcome,
            r: 0,
            entry_time: outcome === "unfilled" ? null : bars[i + 2].time,
            exit_time: exit === null ? null : bars[i + 5].time,
            entry_price: 100,
            exit_price: exit,
          },
        }
      : {}),
  })) as Plan[];
  if (edgeCases) {
    plans.push({
      ...plans[0],
      id: "plan:uncertain",
      event_id: "event:uncertain",
      status: "ambiguous_entry",
      reference_outcome: {
        outcome: "ambiguous_entry",
        r: 0,
        entry_time: bars[72].time,
        exit_time: bars[72].time,
        exit_price: null,
      },
    });
    plans.push({
      ...plans[0],
      id: "plan:cancelled",
      event_id: "event:cancelled",
      status: "cancelled",
      reference_outcome: {
        outcome: "cancelled",
        r: 0,
        entry_time: null,
        exit_time: bars[75].time,
      },
    });
    plans.push({
      ...plans[0],
      id: "plan:outside",
      event_id: "event:outside",
      reference_outcome: {
        outcome: "tp",
        r: 2,
        entry_time: bars[0].time - 900,
        exit_time: bars[0].time - 1,
        exit_price: 120,
      },
    });
  }
  const snapshot = {
    symbol: "BTCUSDT",
    source: "binance",
    timeframe: "15m",
    status: "live",
    transport: "WebSocket · fixture",
    received_at: start + 100 * 900,
    latency_ms: 1,
    last_bar_age: 0,
    volume_type: "exchange",
    message: "",
    gap_count: 0,
    error: null,
    replay: false,
    bars,
    analysis: {
      version: "fixture",
      plans,
      events: [],
      ranges: [],
      swings: [],
      summary: {
        bias: "neutral",
        phase: "Fixture",
        volume_available: true,
        atr: 3,
        closed_bars: 100,
        score: 70,
        alternative: "Fixture",
      },
    },
  } as Snapshot;
  await page.route("**/api/chart?**", (r) => r.fulfill({ json: snapshot }));
  await page.route("**/api/signals?**", (r) => r.fulfill({ json: plans }));
  await page.route("**/api/context?**", (r) => r.fulfill({ json: [] }));
  await page.routeWebSocket("**/api/stream?**", (ws) => {
    updates?.((plans) =>
      ws.send(
        JSON.stringify({
          ...snapshot,
          analysis: { ...snapshot.analysis, plans },
        }),
      ),
    );
  });
  await page.goto("/");
  await expect(page.getByTestId("signal-row")).toHaveCount(plans.length);
  return plans;
}

test("the plan zone shows its metrics only while hovered", async ({ page }) => {
  await terminal(page);
  await page.getByTestId("signal-row").nth(4).click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã cắt SL");
  await expect
    .poll(() => page.evaluate(() => window.planRects.length))
    .toBeGreaterThan(0);
  const point = await page.evaluate(() => window.planRects.at(-1)!);
  expect(await page.evaluate(() => window.planDetailPaints)).toBe(0);
  await page.mouse.move(point.centerX, point.centerY);
  await expect
    .poll(() => page.evaluate(() => window.planDetailPaints))
    .toBeGreaterThan(0);
  await page.getByRole("navigation", { name: "Công cụ biểu đồ" }).hover();
  await page.evaluate(() => {
    window.planDetailPaints = 0;
  });
  await page.setViewportSize({ width: 1580, height: 1000 });
  await page.evaluate(
    () =>
      new Promise<void>((done) =>
        requestAnimationFrame(() => requestAnimationFrame(() => done())),
      ),
  );
  expect(await page.evaluate(() => window.planDetailPaints)).toBe(0);
});

test("forming candle countdown is drawn and the workspace setting persists", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date((1796756400 + 99 * 900 + 662) * 1000));
  await terminal(page, false, undefined, true);
  await expect
    .poll(() => page.evaluate(() => window.countdownPaints))
    .toContain("00:03:58");
  expect(await page.evaluate(() => window.countdownInk)).toBe(
    chartTheme("dark").lastPriceText,
  );
  await page.clock.setFixedTime(new Date((1796756400 + 99 * 900 + 663) * 1000));
  await expect
    .poll(() => page.evaluate(() => window.countdownPaints))
    .toContain("00:03:57");
  const trigger = page.getByRole("button", { name: "Cài đặt workspace" });
  await trigger.click();
  const settings = page.getByRole("dialog", { name: "Cài đặt workspace" });
  const countdown = settings.getByRole("checkbox", {
    name: "Đếm ngược đóng nến cạnh giá",
  });
  await expect(countdown).toBeChecked();
  await countdown.uncheck();
  await settings.getByRole("button", { name: "Lưu cài đặt" }).click();
  await page.reload();
  await expect(page.getByTestId("signal-row").first()).toBeVisible();
  await trigger.click();
  await expect(countdown).not.toBeChecked();
  expect(await page.evaluate(() => window.countdownPaints)).toHaveLength(0);
});

test("structure warnings and compact XL/XS exits retain evidence and bounded windows", async ({
  page,
}) => {
  let send!: (plans: Plan[]) => void;
  const plans = await terminal(page, false, (update) => (send = update));
  await page.getByTestId("signal-row").nth(2).click();
  const open = plans[3];
  const warning = {
    event_id: "ut",
    kind: "UTAD",
    time: open.confirmed_at + 1800,
    confirmed_at: open.confirmed_at + 2700,
    action: "warn" as const,
    reason: "UTAD ngược hướng; chưa đủ cặp xác nhận để thoát",
    confirming_ids: ["ut"],
  };
  const warned = {
    ...open,
    exit_policy: "structure-v1",
    reference_outcome: {
      ...open.reference_outcome!,
      warning_signal: warning,
    },
  };
  send(plans.map((p) => (p.id === open.id ? warned : p)));
  await expect(page.getByTestId("plan-lifecycle")).toContainText(
    "Đang mở · cảnh báo cấu trúc",
  );
  await expect
    .poll(() =>
      page.evaluate(() => window.tradePaints.some((p) => p.text === "W")),
    )
    .toBe(true);
  const exit = {
    ...warning,
    action: "exit" as const,
    kind: "SOW",
    event_id: "sow",
    time: open.confirmed_at + 3600,
    confirmed_at: open.confirmed_at + 4500,
    reason: "UTAD → SOW ngược hướng, xác nhận trên nến đóng",
    confirming_ids: ["ut", "sow"],
  };
  const closed: Plan = {
    ...warned,
    status: "structure_exit",
    reference_outcome: {
      ...warned.reference_outcome!,
      outcome: "structure_exit",
      exit_time: exit.confirmed_at,
      exit_price: 101,
      warning_signal: exit,
      exit_signal: exit,
    },
  };
  send(plans.map((p) => (p.id === open.id ? closed : p)));
  await expect(page.getByTestId("plan-lifecycle")).toContainText(
    "Đã thoát sớm · cấu trúc ngược",
  );
  await expect(page.getByTestId("plan-lifecycle")).toContainText("UTAD → SOW");
  await expect
    .poll(() =>
      page.evaluate(() => window.tradePaints.some((p) => p.text === "XL")),
    )
    .toBe(true);
  await page.screenshot({ path: "../docs/screenshots/structure-exit.png" });
  send(
    plans.map((p) =>
      p.id === open.id ? { ...closed, direction: "SHORT" } : p,
    ),
  );
  await expect
    .poll(() =>
      page.evaluate(() => window.tradePaints.some((p) => p.text === "XS")),
    )
    .toBe(true);
});

test("vertical plot dragging moves prices and closed risk zones end at the exit candle", async ({
  page,
}) => {
  await terminal(page);
  await page.getByTestId("signal-row").nth(4).click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã cắt SL");
  const sl = await page.evaluate(
    () =>
      window.tradePaints
        .filter((p) => p.text === "SL")
        .slice(-2)
        .sort((a, b) => b.x - a.x)[0],
  );
  await expect
    .poll(() => page.evaluate(() => window.planRects.at(-1)?.right))
    .toBeLessThan(sl.x + 100);
  const before = sl;
  const plot = await page.getByTestId("primary-chart").boundingBox();
  await page.mouse.move(
    plot!.x + plot!.width * 0.35,
    plot!.y + plot!.height * 0.25,
  );
  await page.mouse.down();
  await page.mouse.move(
    plot!.x + plot!.width * 0.35,
    plot!.y + plot!.height * 0.25 + 65,
    { steps: 8 },
  );
  await page.mouse.up();
  await expect
    .poll(() =>
      page.evaluate((old) => {
        const p = window.tradePaints
          .filter((p) => p.text === "SL" && Math.abs(p.x - old.x) < 80)
          .at(-1)!;
        return Math.abs(p.y - old.y);
      }, before),
    )
    .toBeGreaterThan(30);
  await page.getByRole("button", { name: "Về vùng giá mới nhất" }).click();
});

test("streamed early SL terminates an already displayed open plan before expiry", async ({
  page,
}) => {
  let send!: (plans: Plan[]) => void;
  const plans = await terminal(page, false, (update) => (send = update));
  await page.getByTestId("signal-row").nth(2).click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText(
    "Đang mở theo giá tham chiếu",
  );
  const updated = plans.map((p) =>
    p.id !== "plan:open"
      ? p
      : {
          ...p,
          status: "invalidated",
          reference_outcome: {
            outcome: "sl" as const,
            r: -1,
            entry_time: p.reference_outcome!.entry_time,
            exit_time: p.confirmed_at + 1800,
            exit_price: p.stop,
          },
        },
  );
  await page.evaluate(() => {
    window.tradePaints = [];
    window.planRects = [];
  });
  send(updated);
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã cắt SL");
  // Autoscale can move both primitives after React updates the lifecycle text.
  // Compare newly painted coordinates together, not a captured pre-resize marker.
  await expect
    .poll(() =>
      page.evaluate(() => {
        const sl = window.tradePaints
          .filter((p) => p.text === "SL")
          .sort((a, b) => b.x - a.x)[0];
        const right = window.planRects.at(-1)?.right;
        return sl && right !== undefined ? right - sl.x : Infinity;
      }),
    )
    .toBeLessThan(100);
});

test("uncertain entry and cancellation never fabricate a priced trade exit", async ({
  page,
}) => {
  await terminal(page, true);
  const rows = page.getByTestId("signal-row");
  await rows.nth(2).click();
  const life = page.getByTestId("plan-lifecycle");
  await expect(life).toContainText("Không rõ thứ tự Entry / thoát");
  await expect(life.getByRole("button", { name: "Xem nến thoát" })).toHaveCount(
    0,
  );
  await expect(life.getByRole("button", { name: "Xem nến vào" })).toHaveCount(
    0,
  );
  await expect(
    life.getByRole("button", { name: "Xem nến chưa rõ" }),
  ).toBeVisible();
  await expect
    .poll(() =>
      page.evaluate(() => window.tradePaints.some((p) => p.text === "?")),
    )
    .toBe(true);
  await rows.nth(1).click();
  await expect(life).toContainText("Hủy trước Entry");
  await expect(life).toContainText("Thời điểm hủy");
  await expect(life.getByRole("button", { name: "Xem nến thoát" })).toHaveCount(
    0,
  );
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Xuất CSV" }).click();
  const file = await (await download).createReadStream();
  let csv = "";
  for await (const chunk of file!) csv += chunk.toString();
  const headers = csv.split("\n")[0].split(",");
  const cancelled = csv.split("\n").at(-2)!.split(",");
  expect(cancelled[headers.indexOf("reference_exit_at")]).toBe("");
  expect(cancelled[headers.indexOf("cancelled_at")]).not.toBe("");
  await rows.nth(0).click();
  await life.getByRole("button", { name: "Xem nến thoát" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Nến này chưa có" }),
  ).toContainText("Nến này chưa có trong cửa sổ dữ liệu đã tải");
});

test("current state counts all evaluated plans when the score filter hides rows", async ({
  page,
}) => {
  await terminal(page);
  await page.evaluate(() =>
    localStorage.setItem(
      "wyckoff:preferences",
      JSON.stringify({
        ...JSON.parse(localStorage.getItem("wyckoff:preferences")!),
        minScore: 100,
      }),
    ),
  );
  await page.reload();
  await expect(page.getByTestId("signal-row")).toHaveCount(0);
  await expect(page.getByTestId("current-plan-state")).toContainText(
    "1 đang mở",
  );
  await expect(page.getByTestId("current-plan-state")).toHaveAccessibleName(
    /1 đang mở.*Xem kế hoạch hiện tại/,
  );
  await page.getByRole("button", { name: "Xem kế hoạch hiện tại" }).click();
  await expect(page.getByTestId("plan-lifecycle")).toContainText(
    "Đang mở theo giá tham chiếu",
  );
});

test("past exits and present actions have distinct lifecycle, times and policy", async ({
  page,
}) => {
  await terminal(page);
  const rows = page.getByTestId("signal-row");
  await rows.nth(5).click(); // oldest: TP
  const life = page.getByTestId("plan-lifecycle");
  await expect(life).toContainText("Đã chốt TP1");
  await expect(life.getByText("Xác nhận setup", { exact: true })).toHaveCount(
    1,
  );
  await expect(
    life.getByRole("listitem").filter({ hasText: "Vào tham chiếu" }),
  ).toHaveText(/^Vào tham chiếu\d{2}:\d{2}$/);
  await expect(life).toContainText("120.00");
  await expect(life).toContainText("UTC+7");
  await expect(
    life.getByRole("button", { name: "Xem nến thoát" }),
  ).toBeVisible();
  await expect(page.getByTestId("current-plan-state")).toContainText(
    "1 đang mở",
  );
  await expect(page.getByTestId("current-plan-state")).toContainText(
    "1 chờ vào",
  );
  await rows.nth(4).click();
  await expect(life).toContainText("Đã cắt SL");
  await expect(life).toContainText("89.00");
  await rows.nth(3).click();
  await expect(life).toContainText("Không rõ thứ tự SL / TP");
  await rows.nth(2).click();
  await expect(life).toContainText("Đang mở theo giá tham chiếu");
  await expect(life).toContainText("Chốt toàn bộ tại TP1");
  await rows.nth(1).click();
  await expect(life).toContainText("Chờ giá chạm Entry");
  await rows.nth(0).click();
  await expect(life).toContainText("Chỉ theo dõi");
  await expect(life).toContainText("Chưa có tín hiệu vào lệnh");
  await expect(life.getByRole("button", { name: "Xem nến vào" })).toHaveCount(
    0,
  );
});

test("dark and light text contrast, chart action markers and mobile remain readable", async ({
  page,
}) => {
  await terminal(page);
  await page.getByTestId("signal-row").nth(5).click();
  for (const theme of ["dark", "light"]) {
    if (theme === "light")
      await page.getByRole("button", { name: "Đổi giao diện" }).click();
    const contrast = await page.evaluate(
      (palette) => {
        const s = getComputedStyle(document.documentElement);
        const lum = (hex: string) => {
          const rgb = hex
            .trim()
            .replace("#", "")
            .match(/../g)!
            .map((x) => parseInt(x, 16) / 255)
            .map((v) =>
              v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4,
            );
          return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
        };
        const bg = lum(s.getPropertyValue("--surface"));
        const readings = [
          "--text",
          "--muted",
          "--faint",
          "--mint",
          "--red",
          "--amber",
          "--blue",
        ].map((k) => {
          const l = lum(s.getPropertyValue(k));
          return {
            k,
            ratio: (Math.max(l, bg) + 0.05) / (Math.min(l, bg) + 0.05),
          };
        });
        const primary = lum(s.getPropertyValue("--mint"));
        const primaryText = lum(s.getPropertyValue("--on-mint"));
        const ratio = (a: number, b: number) =>
          (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        readings.push({
          k: "primary button text",
          ratio: ratio(primary, primaryText),
        });
        for (const [name, foreground, background] of [
          ["chart axis", palette.axisText, palette.background],
          ["rising last-price tag", palette.lastPriceText, palette.lastPriceUp],
          [
            "falling last-price tag",
            palette.lastPriceText,
            palette.lastPriceDown,
          ],
          [
            "selected timeframe",
            s.getPropertyValue("--text"),
            s.getPropertyValue("--control-active"),
          ],
        ])
          readings.push({
            k: name,
            ratio: ratio(lum(foreground), lum(background)),
          });
        return readings;
      },
      chartTheme(theme as "dark" | "light"),
    );
    for (const color of contrast)
      expect(color.ratio, `${theme} ${color.k}`).toBeGreaterThanOrEqual(4.5);
    await page.screenshot({
      path: `../docs/screenshots/lifecycle-${theme}.png`,
    });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByTestId("plan-lifecycle")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({ path: "../docs/screenshots/lifecycle-mobile.png" });
});

test("canvas exit markers select their historical plan and manual drafts do not inherit exits", async ({
  page,
}) => {
  const plans = await terminal(page);
  await page.getByTestId("signal-row").nth(4).click(); // SL selected
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã cắt SL");
  await expect
    .poll(() =>
      page.evaluate(() =>
        window.tradePaints.some((p) => p.text === "TP1" && p.x < 740),
      ),
    )
    .toBe(true);
  const marker = await page.evaluate(() =>
    window.tradePaints.filter((p) => p.text === "TP1" && p.x < 740).at(-1)!,
  );
  await page.mouse.click(marker.x, marker.y);
  await expect(page.getByTestId("plan-lifecycle")).toContainText("Đã chốt TP1");
  await page.evaluate(
    (p) =>
      localStorage.setItem(
        "wyckoff:drafts",
        JSON.stringify({ [p.id]: { ...p, manual: true } }),
      ),
    plans[3],
  );
  await page.reload();
  await page.getByTestId("signal-row").nth(2).click();
  const life = page.getByTestId("plan-lifecycle");
  await expect(life).toContainText("Kịch bản chỉnh tay");
  await expect(life.getByRole("button", { name: "Xem nến vào" })).toHaveCount(
    0,
  );
  await page.getByRole("button", { name: "Khôi phục gợi ý gốc" }).click();
  await expect(life).toContainText("Đang mở theo giá tham chiếu");
});
