import { expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { createBdd } from "playwright-bdd";

const { Before, Given, When, Then } = createBdd();
const compose = (...args: string[]) =>
  execFileSync("docker", ["compose", ...args]);

// Each scenario starts from the program restarted on empty data (Docker Compose, see ../../../compose.yaml).
Before(() => {
  compose("restart", "--timeout", "1", "site");
  compose("up", "--wait", "--no-build", "--no-recreate", "site");
});

Given("someone opens the home page", async ({ page }) => {
  await page.goto("/");
});

When("they press the counter", async ({ page }) => {
  await page.getByRole("button").click();
});

Then("the counter shows count {int}", async ({ page }, count: number) => {
  await expect(page.getByRole("button")).toHaveText(`count ${String(count)}`);
});
