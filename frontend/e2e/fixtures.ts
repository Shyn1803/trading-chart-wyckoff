import { test as base, expect } from "@playwright/test";

export const test = base.extend<{ runtimeGuard: void; startOnGold: boolean }>({
  startOnGold: [false, { option: true }],
  runtimeGuard: [
    async ({ page, startOnGold }, use) => {
      if (!startOnGold) {
        await page.addInitScript(() => {
          if (!localStorage.getItem("wyckoff:preferences")) {
            localStorage.setItem("wyckoff:preferences", JSON.stringify({ symbol: "BTCUSDT" }));
          }
        });
      }
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      await use();
      expect(
        errors,
        "No uncaught browser errors during the complete interaction",
      ).toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };
