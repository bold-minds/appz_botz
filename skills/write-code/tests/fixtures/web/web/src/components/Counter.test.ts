import { fireEvent, render, screen } from "@testing-library/svelte";
import { mount, flushSync } from "svelte";
import { expect, test } from "vitest";
import Counter from "./Counter.svelte";

test("counter counts clicks, through testing-library", async () => {
  render(Counter);
  await fireEvent.click(screen.getByRole("button"));
  expect(screen.getByRole("button").textContent).toBe("count 1");
});

test("counter counts clicks", () => {
  const target = document.createElement("div");
  document.body.append(target);
  mount(Counter, { target });
  const button = target.querySelector("button");
  button?.click();
  flushSync();
  expect(button?.textContent).toBe("count 1");
});
