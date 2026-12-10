import { expect } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When, Then } = createBdd();

Given("I open the settings", async ({ page }) => {
  await page.goto("/settings");
});

When('I pick the "dark" theme', async ({ page }) => {
  await page.getByLabel("Night mode").check();
});

When('I pick the "light" theme', async ({ page }) => {
  await page.getByLabel("Day mode").check();
});

Then("the page turns dark", async ({ page }) => {
  await expect(page.locator("html")).toHaveAttribute("data-look", "night");
});

Then("the page turns light", async ({ page }) => {
  await expect(page.locator("html")).toHaveAttribute("data-look", "day");
});
