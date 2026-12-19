# Site

The starter's ESLint, Prettier and `astro check` already check much of how the site is written. These rules cover what they don't check, and SKILL.md's steps 25 to 27 still apply to every test and every common need of the site.

## Screens

- Leave out a control on a screen that no scenario of this milestone or an earlier one uses, because it comes with the task that has its scenario.
- Send a field the API requires even when no scenario uses it, with the value that means it isn't used.
- Render a list in the page, and hydrate one island for the whole list. Never put a `client:*` directive on a component inside a loop over the items.
- Never write to a component's props. A component that needs to change a value keeps its own state, or tells its parent through a callback prop.

## Settings

- Declare each setting the site reads from the environment once, with `envField` in `env.schema` of `astro.config.mjs`, and import it from `astro:env/server` or `astro:env/client`. Never read `process.env` or `import.meta.env` in a module.

## API answers

- Read an API's answer with `astro/zod` into a type whose fields are camelCase. The API's JSON fields are snake_case, and the lint accepts a snake_case name only where the code reads a field, as in `answer.due_on`, not in a type or an object it declares.
Good:
```ts
import { z } from "astro/zod";

const bill = z.object({ name: z.string(), dueOn: z.string() });

export type Bill = z.infer<typeof bill>;

// Reads the API's answer, whose fields are snake_case, into the site's own names.
export const readBill = async (res: Response): Promise<Bill> => {
  const answer = z.record(z.string(), z.unknown()).parse(await res.json());
  return bill.parse({ name: answer.name, dueOn: answer.due_on });
};
```
Bad:
```ts
export interface Bill {
  name: string;
  due_on: string;
}
```

## Calling the API

- Give every `fetch` a time limit with `signal: AbortSignal.timeout(ms)`.
- Return a result, `{ ok: true, value }` or `{ ok: false, error }` with its reason, for a failure the caller expects, such as a record that isn't there. Throw only for a bug.

## Styling

- Keep Tailwind v4 wired the way the starter wires it, through `@tailwindcss/vite` and `src/styles/global.css`, and never add the `@astrojs/tailwind` integration.
- Use each colour and font by the name `@theme` gives it, as in `text-brand` or `font-body`. Never write a raw value, such as a hex colour or a font's name, in a `style` attribute or in a class such as `text-[#17785b]`.
- Style an element with Tailwind's classes in its markup. Use a scoped `<style>` only for what no class can say, such as a `@keyframes`.
- Wrap each animation in `@media (prefers-reduced-motion: no-preference)`, so that the page doesn't move for a person who asked for less motion.

## Unit tests

- Put the tests of each function in `describe("<Type>.<function>")`, or `describe("<function>")` for a module's own function. Write the ways it succeeds as one `test.for` table titled `"succeeds: $name"`, and the ways it fails as another titled `"fails: $name"`. When the Arrange code differs, the title is `"with <arrangement>, succeeds: $name"`.
Good:
```ts
import { describe, expect, test } from "vitest";
import { addItem } from "./list";

describe("addItem", () => {
  test.for([
    { name: "a new item", item: "eggs", want: ["milk", "eggs"] },
    { name: "a name with spaces", item: " eggs ", want: ["milk", "eggs"] },
  ])("succeeds: $name", ({ item, want }) => {
    // Arrange
    const list = ["milk"];

    // Act
    const got = addItem(list, item);

    // Assert
    expect(got).toStrictEqual({ ok: true, value: want });
  });

  test.for([
    { name: "an empty name", item: "  ", want: "no_name" },
    { name: "an item already there", item: "milk", want: "already_there" },
  ])("fails: $name", ({ item, want }) => {
    // Arrange
    const list = ["milk"];

    // Act
    const got = addItem(list, item);

    // Assert
    expect(got).toStrictEqual({ ok: false, error: want });
  });
});
```
- Test a component with a Vitest snapshot of what it renders, `toMatchSnapshot()`, and check what a person reads or does with role queries, `getByRole` and `within`, as the starter's `src/pages/_index.test.ts` does. Never match its HTML with a regular expression.

## Integration tests

- Put the site's integration tests in `site/integration/`, and have them serve what `astro build` made.
