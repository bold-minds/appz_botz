import { expect, test } from "vitest";
import { greeting } from "./greeting";

test("greeting names who it greets", () => {
  expect(greeting("you")).toBe("Hello, you");
});
