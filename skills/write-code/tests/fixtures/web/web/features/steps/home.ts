import { expect } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When, Then } = createBdd();

Given("someone opens the home page", async ({ page }) => {
  await page.goto("/");
});

When("they press the counter", async ({ page }) => {
  await page.getByRole("button").click();
});

Then("the counter shows count {int}", async ({ page }, count: number) => {
  await expect(page.getByRole("button")).toHaveText(`count ${String(count)}`);
});
