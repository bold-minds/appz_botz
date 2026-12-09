import { mount, flushSync } from "svelte";
import { expect, test } from "vitest";
import Counter from "./Counter.svelte";

test("counter counts clicks", () => {
  const target = document.createElement("div");
  document.body.append(target);
  mount(Counter, { target });
  const button = target.querySelector("button");
  button?.click();
  flushSync();
  expect(button?.textContent).toBe("count 1");
});
