import { expect, type APIResponse } from "@playwright/test";
import { createBdd } from "playwright-bdd";

const { Given, When, Then } = createBdd();

let finished: APIResponse;

Given("the task {string} is open", async ({ request }, title: string) => {
  await request.post("/api/tasks", { data: { title } });
});

When("I finish {string}", async ({ request }, title: string) => {
  finished = await request.post("/api/tasks/finish", { data: { title } });
});

Then("the answer says {string} is done", async ({}, title: string) => {
  expect(await finished.text()).toContain(`"title":"${title}","done":true`);
});
