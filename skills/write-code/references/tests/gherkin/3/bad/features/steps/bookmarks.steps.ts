import { mkdirSync, writeFileSync } from "node:fs";
import { expect } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When, Then } = createBdd();

Given("a bookmark {string} is saved", async ({}, title: string) => {
  mkdirSync(".test-data", { recursive: true });
  writeFileSync(".test-data/bookmarks.json", JSON.stringify([{ title }]));
});

When("I open my bookmarks", async ({ page }) => {
  await page.goto("/bookmarks");
});

Then("I see {string}", async ({ page }, title: string) => {
  await expect(page.getByRole("listitem").filter({ hasText: title })).toBeVisible();
});
