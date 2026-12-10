// @vitest-environment node
import { within } from "@testing-library/dom";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { JSDOM } from "jsdom";
import { expect, test } from "vitest";
import Banner from "./Banner.astro";

test("banner shows its text as a heading", async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(Banner, {
    props: { text: "Welcome" },
  });
  expect(html).toMatchSnapshot();
  const page = within(new JSDOM(html).window.document.body);
  expect(page.getByRole("heading", { name: "Welcome" })).toBeTruthy();
});
