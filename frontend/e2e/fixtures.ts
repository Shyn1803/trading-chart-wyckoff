import { test as base, expect } from "@playwright/test";

export const test = base.extend<{ runtimeGuard: void }>({
  runtimeGuard: [
    async ({ page }, use) => {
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
