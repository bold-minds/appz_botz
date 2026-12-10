import { expect, test } from "@playwright/test";

test("home greets in the brand colour and counts", async ({ page }) => {
  await page.goto("/");
  const greeting = page.getByRole("heading", { name: "Hello, web" });
  await expect(greeting).toHaveCSS("color", "rgb(23, 120, 91)");
  await page.getByRole("button").click();
  await expect(page.getByRole("button")).toHaveText("count 1");
});
