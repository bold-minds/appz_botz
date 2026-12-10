// @vitest-environment node
import { within } from "@testing-library/dom";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { JSDOM } from "jsdom";
import { expect, test } from "vitest";
import Greeting from "./Greeting.astro";

async function render(name: string) {
  const container = await AstroContainer.create();
  const html = await container.renderToString(Greeting, { props: { name } });
  return { html, body: within(new JSDOM(html).window.document.body) };
}

test("Greeting renders as it did", async () => {
  const { html } = await render("Ana");
  expect(html).toMatchSnapshot();
});

test("Greeting greets the person by name and offers to sign out", async () => {
  const { body } = await render("Ana");
  expect(body.getByRole("heading", { name: "Hello, Ana" })).toBeTruthy();
  expect(body.getByRole("button", { name: "Sign out" })).toBeTruthy();
});
