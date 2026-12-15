import { readFileSync } from "node:fs";
import { expect, test } from "./fixtures";

const gold = JSON.parse(
  readFileSync(
    new URL("../../backend/tests/fixtures/gold-15m-2026-12-09.json", import.meta.url),
    "utf8",
  ),
) as {
  bars: { time: number; open: number; high: number; low: number; close: number; closed: boolean }[];
  captured_at: number;
};

test("new live entry plays audio chime, sends desktop notification and shows clickable toast", async ({
  page,
  request,
}) => {
  await page.addInitScript(() => {
    localStorage.setItem(
      "wyckoff:preferences",
      JSON.stringify({ symbol: "XAUUSD", timeframe: "15m", panel: true, entryAlerts: true, soundAlerts: true }),
    );
    (window as unknown as Record<string, unknown>).__playedOscillators = 0;
    (window as unknown as Record<string, unknown>).__notifications = [];

    class MockOscillator {
      type = "triangle";
      frequency = { setValueAtTime() {} };
      connect() {}
      start() {
        (window as unknown as Record<string, number>).__playedOscillators += 1;
      }
      stop() {}
    }
    class MockGain {
      gain = { setValueAtTime() {}, exponentialRampToValueAtTime() {} };
      connect() {}
    }
    class MockAudioContext {
      state: AudioContextState = "running";
      currentTime = 0;
      destination = {};
      resume() {
        return Promise.resolve();
      }
      createOscillator() {
        return new MockOscillator();
      }
      createGain() {
        return new MockGain();
      }
    }
    Object.defineProperty(window, "AudioContext", { value: MockAudioContext, configurable: true });

    class MockNotification {
      static permission: NotificationPermission = "granted";
      static requestPermission() {
        return Promise.resolve("granted" as NotificationPermission);
      }
      onclick: (() => void) | null = null;
      constructor(title: string, options?: NotificationOptions) {
        const list = (window as unknown as Record<string, { title: string; body?: string }[]>).__notifications;
        list.push({ title, body: options?.body });
      }
      close() {}
    }
    Object.defineProperty(window, "Notification", { value: MockNotification, configurable: true });
  });

  const response = await request.post("/api/replay", {
    data: {
      symbol: "XAUUSD",
      timeframe: "15m",
      source: "deriv",
      bars: gold.bars,
      index: gold.bars.filter((b) => b.closed).length,
    },
  });
  expect(response.ok()).toBe(true);
  const analysis = await response.json();
  const basePayload = {
    ...gold,
    analysis,
    strategy: "gold-breakout",
    status: "live",
    replay: false,
    received_at: gold.captured_at,
    server_time: gold.captured_at,
    volume_type: "unavailable",
    transport: "Deriv WebSocket",
    latency_ms: 15,
    message: "Live test snapshot",
    error: null,
    gap_count: 0,
    last_bar_age: 1,
  };

  let pushLiveEntry: (() => void) | undefined;
  await page.route("**/api/chart?**", (route) => route.fulfill({ json: basePayload }));
  await page.routeWebSocket("**/api/stream?**", (ws) => {
    const lastBar = gold.bars[gold.bars.length - 1];
    const nextBar = {
      time: lastBar.time + 900,
      open: lastBar.close,
      high: lastBar.close + 2,
      low: lastBar.close - 1,
      close: lastBar.close + 1.5,
      closed: false,
    };
    const newPlan = {
      id: `gold-breakout:deriv:XAUUSD:15m:${lastBar.time}:confluence:1`,
      event_id: `gold-breakout:deriv:XAUUSD:15m:${lastBar.time}:confluence:1`,
      strategy: "gold-breakout",
      version: "3.0.0",
      symbol: "XAUUSD",
      source: "deriv",
      timeframe: "15m",
      setup: "Phá TL · Nến",
      direction: "BUY",
      time: lastBar.time,
      confirmed_at: nextBar.time,
      expires_at: nextBar.time + 900,
      entry: nextBar.open,
      entry_low: nextBar.open,
      entry_high: nextBar.open,
      stop: nextBar.open - 3,
      targets: [nextBar.open + 9],
      rr: 3,
      net_rr: 2.8,
      score: 80,
      eligible: true,
      gate_failures: [],
      status: "tracking",
      exit_policy: "swing-structure-trail",
      reason: "Test live entry alert",
      evidence: [],
      reference_outcome: {
        outcome: "open",
        r: 0.5,
        entry_time: nextBar.time,
        exit_time: null,
        entry_price: nextBar.open,
        stop_moves: [],
      },
    };
    pushLiveEntry = () => {
      ws.send(
        JSON.stringify({
          ...basePayload,
          bars: [...gold.bars, nextBar],
          analysis: {
            ...analysis,
            plans: [...analysis.plans, newPlan],
          },
        }),
      );
    };
  });

  await page.goto("/");
  await expect(page.getByTestId("signal-row").first()).toBeVisible();
  // Lần nạp đầu chỉ seed lịch sử: chưa kêu chuông hay hiện thông báo entry
  expect(await page.evaluate(() => (window as unknown as Record<string, number>).__playedOscillators)).toBe(0);
  await expect(page.getByTestId("app-toast")).toHaveCount(0);

  // Phát nhịp live khi nến mới vừa vào entry BUY
  expect(pushLiveEntry).toBeDefined();
  pushLiveEntry!();

  const toast = page.getByTestId("app-toast");
  await expect(toast).toBeVisible();
  await expect(toast).toContainText("Vào lệnh BUY XAUUSD (15M)");
  await expect(toast).toContainText("Phá TL · Nến");

  expect(await page.evaluate(() => (window as unknown as Record<string, number>).__playedOscillators)).toBe(3);
  const notices = await page.evaluate(
    () => (window as unknown as Record<string, { title: string; body?: string }[]>).__notifications,
  );
  expect(notices).toHaveLength(1);
  expect(notices[0].title).toContain("Vào lệnh BUY · XAUUSD 15M");

  // Bấm "Xem lệnh" trên toast sẽ chọn đúng lệnh đó
  await toast.getByRole("button", { name: "Xem lệnh" }).click();
  await expect(toast).toHaveCount(0);
  await expect(page.locator('[data-testid="signal-row"].selected-row')).toHaveCount(1);

  // Nút bật/tắt âm thanh trên header hoạt động mượt
  const soundBtn = page.getByTestId("toggle-entry-sound");
  await expect(soundBtn).toHaveAttribute("aria-pressed", "true");
  await soundBtn.click();
  await expect(soundBtn).toHaveAttribute("aria-pressed", "false");
});
