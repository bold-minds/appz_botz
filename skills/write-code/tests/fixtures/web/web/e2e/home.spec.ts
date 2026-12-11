import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";

const compose = (...args: string[]) =>
  execFileSync("docker", ["compose", ...args]);

// Each test starts from the program restarted on empty data (Docker Compose, see ../../compose.yaml).
test.beforeEach(() => {
  compose("restart", "--timeout", "1", "site");
  compose("up", "--wait", "--no-build", "--no-recreate", "site");
});

test("home greets in the brand colour and counts", async ({ page }) => {
  await page.goto("/");
  const greeting = page.getByRole("heading", { name: "Hello, web" });
  await expect(greeting).toHaveCSS("color", "rgb(23, 120, 91)");
  await page.getByRole("button").click();
  await expect(page.getByRole("button")).toHaveText("count 1");
});
