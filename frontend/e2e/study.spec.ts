import { test, expect } from "./fixtures";

test("Strategy Lab reports the measured multi-data limitation and keeps experimental status", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Strategy Lab", exact: true }).click();
  const validation = page.getByTestId("algorithm-validation");
  await expect(validation).toContainText("chưa có lợi thế được kiểm chứng");
  await validation.locator("summary").click();
  await expect(validation).toContainText("-26.34R");
  await expect(validation).toContainText("không phải lợi nhuận danh mục thực");
  await expect(validation.getByRole("link")).toHaveAttribute(
    "href",
    /multi-data-study.md/,
  );
  await page.screenshot({
    path: "../docs/screenshots/multi-data-validation.png",
  });
});
