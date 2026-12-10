// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { expect, test } from "vitest";
import Greeting from "./Greeting.astro";

async function render(name: string) {
  const container = await AstroContainer.create();
  return container.renderToString(Greeting, { props: { name } });
}

test("Greeting greets the person by name and offers to sign out", async () => {
  const html = await render("Ana");
  expect(html).toMatch(/<h2[^>]*>\s*Hello, Ana\s*<\/h2>/);
  expect(html).toMatch(/<button[^>]*type="submit"[^>]*>\s*Sign out\s*<\/button>/);
});
