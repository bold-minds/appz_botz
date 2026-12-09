import { expect, test } from "@playwright/test";

test("home greets and counts", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading")).toHaveText("Hello, web");
  await page.getByRole("button").click();
  await expect(page.getByRole("button")).toHaveText("count 1");
});
