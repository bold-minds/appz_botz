import type { APIResponse } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When } = createBdd();

let finished: APIResponse;

Given("the task {string} is open", async ({ request }, title: string) => {
  await request.post("/api/tasks", { data: { title } });
});

When("I finish {string}", async ({ request }, title: string) => {
  finished = await request.post("/api/tasks/finish", { data: { title } });
});
