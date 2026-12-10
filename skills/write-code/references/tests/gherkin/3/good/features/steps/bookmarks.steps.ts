import { expect } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When, Then } = createBdd();

Given("a bookmark {string} is saved", async ({ request }, title: string) => {
  await request.post("/api/bookmarks", { data: { title } });
});

When("I open my bookmarks", async ({ page }) => {
  await page.goto("/bookmarks");
});

Then("I see {string}", async ({ page }, title: string) => {
  await expect(page.getByRole("listitem").filter({ hasText: title })).toBeVisible();
});
