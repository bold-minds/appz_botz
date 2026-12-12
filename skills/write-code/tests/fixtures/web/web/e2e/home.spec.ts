import { expect } from "@playwright/test";
import { test } from "../programs";

// Each test runs on its worker's copy of the programs, restarted on empty data (../programs.ts).
test("home greets in the brand colour and counts", async ({ page }) => {
  await page.goto("/");
  const greeting = page.getByRole("heading", { name: "Hello, web" });
  await expect(greeting).toHaveCSS("color", "rgb(23, 120, 91)");
  await page.getByRole("button").click();
  await expect(page.getByRole("button")).toHaveText("count 1");
});

test("home counts each press once", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button").click();
  await page.getByRole("button").click();
  await expect(page.getByRole("button")).toHaveText("count 2");
});
