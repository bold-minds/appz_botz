import { expect } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When, Then } = createBdd();

Given("I open the settings", async ({ page }) => {
  await page.goto("/settings");
});

When("I pick the {string} theme", async ({ page }, theme: string) => {
  if (theme === "dark") {
    await page.getByLabel("Night mode").check();
  } else {
    await page.getByLabel("Day mode").check();
  }
});

Then("the page turns {word}", async ({ page }, look: string) => {
  await expect(page.locator("html")).toHaveAttribute("data-look", look === "dark" ? "night" : "day");
});
