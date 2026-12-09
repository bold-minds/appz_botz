// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { expect, test } from "vitest";
import Banner from "./Banner.astro";

test("banner shows its text", async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(Banner, {
    props: { text: "Welcome" },
  });
  expect(html).toContain("Welcome");
});
