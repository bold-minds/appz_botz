# Site

## Contents
- Islands
- Components
- Data
- Settings
- Motion
- Styling
- Component tests
- API data
- Errors
- Tests
- Screens and integration tests

## Islands

- Render a list in the page and hydrate one island for the whole list; never put a `client:*` directive inside a loop over items.
Good:
```astro
<ItemList items={items} client:visible />
```
Bad:
```astro
<ul>
  {items.map((item) => <ItemRow item={item} client:visible />)}
</ul>
```

## Components

- Derive a value that can be computed, and never set it by an effect, and never let a component write to its props.

## Data

- Give a fetched list an empty view with guidance and a link to the next step, and a failure view with a retry link or button.
Good:
```astro
{!result.ok ? (
  <div><p>We could not load your invoices.</p><a href="/invoices">Try again</a></div>
) : result.value.length === 0 ? (
  <div><p>No invoices yet.</p><a href="/billing">Set up billing</a></div>
) : (
  <InvoiceList invoices={result.value} />
)}
```
Bad:
```astro
{!result.ok ? <p>Something went wrong.</p> : result.value.length === 0 ? <p>No data.</p> : (
  <InvoiceList invoices={result.value} />
)}
```

## Settings

- Declare each setting the site reads from the environment once, in `env.schema` of the site config (`envField`), and import it from `astro:env/server` or `astro:env/client`; never read `process.env` or `import.meta.env` in a module.
Good:
```ts
// astro.config.mjs: env: { schema: { CATALOG_URL: envField.string({ context: "server", access: "secret" }) } }
// src/lib/catalog.ts
import { CATALOG_URL } from "astro:env/server";

export const loadCatalog = () => fetch(`${CATALOG_URL}/items`, { signal: AbortSignal.timeout(10_000) });
```
Bad:
```ts
// src/lib/catalog.ts
const CATALOG_URL = process.env.CATALOG_URL ?? "http://localhost:8080";

export const loadCatalog = () => fetch(`${CATALOG_URL}/items`, { signal: AbortSignal.timeout(10_000) });
```

## Motion

- Wrap each animation in `@media (prefers-reduced-motion: no-preference)`, so the base state has no motion.
Good:
```css
@media (prefers-reduced-motion: no-preference) {
  .banner {
    animation: slide-in 250ms ease-out;
  }
}
```
Bad:
```css
.banner {
  animation: slide-in 250ms ease-out;
}
```

## Styling

- Set each design token (a brand colour, a font) once in `@theme` in `src/styles/global.css` and use it by its utility class (`text-brand`, `font-display`); never a raw value (a hex colour, a font name) in a `style` attribute or an arbitrary-value class.
Good:
```astro
<!-- src/styles/global.css: @theme { --color-brand: #17785b; --font-display: "Fraunces", serif; } -->
<h1 class="font-display text-4xl text-brand">Welcome</h1>
```
Bad:
```astro
<!-- src/styles/global.css: @theme { --color-brand: #17785b; --font-display: "Fraunces", serif; } -->
<h1 class="text-4xl" style="color: #17785b; font-family: Fraunces, serif">Welcome</h1>
```

## Component tests

- Test a component by a Vitest snapshot of what it renders (`toMatchSnapshot()` or `toMatchFileSnapshot()`) and, for what a person reads or does, role queries (`getByRole`, `within`); never a regex on its HTML.
Good:
```ts
// @vitest-environment node
import { within } from "@testing-library/dom";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { JSDOM } from "jsdom";
import { describe, expect, test } from "vitest";
import Banner from "./Banner.astro";

describe("Banner", () => {
  test("succeeds: its title as a heading", async () => {
    // Arrange
    const container = await AstroContainer.create();

    // Act
    const html = await container.renderToString(Banner, { props: { title: "Spring sale" } });

    // Assert
    expect(html).toMatchSnapshot();
    const { document } = new JSDOM(html).window;
    expect(within(document.body).getByRole("heading", { name: "Spring sale" })).toBeTruthy();
  });
});
```
Bad:
```ts
// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import { describe, expect, test } from "vitest";
import Banner from "./Banner.astro";

describe("Banner", () => {
  test("succeeds: its title as a heading", async () => {
    // Arrange
    const container = await AstroContainer.create();

    // Act
    const html = await container.renderToString(Banner, { props: { title: "Spring sale" } });

    // Assert
    expect(html).toMatch(/<h2[^>]*>\s*Spring sale\s*<\/h2>/);
  });
});
```

- Style an element by Tailwind utility classes in its markup; use a scoped `<style>` only for what no utility class says, such as a `@keyframes`.
Good:
```astro
<button class="rounded-md bg-brand px-4 py-2 text-white">Subscribe</button>
<span class="spinner size-4 rounded-full border-2 border-brand border-t-transparent"></span>
<style>
  @keyframes turn { to { rotate: 1turn; } }
  @media (prefers-reduced-motion: no-preference) { .spinner { animation: turn 1s linear infinite; } }
</style>
```
Bad:
```astro
<button class="subscribe">Subscribe</button>
<style>
  .subscribe { border-radius: 0.375rem; background: var(--color-brand); padding: 0.5rem 1rem; color: white; }
</style>
```

## API data

- Write each field of an API response as the API files name it, snake_case, and never rename it to camelCase, because the Go lint checks a struct's JSON tags and nothing checks a page's own.
Good:
```ts
export interface Order {
  order_id: string;
  placed_at: string;
}
```
Bad:
```ts
export interface Order {
  orderId: string;
  placedAt: string;
}
```

- Give every `fetch` a time limit with `signal: AbortSignal.timeout(ms)`.
Good:
```ts
const res = await fetch("/api/orders", { signal: AbortSignal.timeout(10_000) });
```
Bad:
```ts
const res = await fetch("/api/orders");
```

## Errors

- Return a result (`{ ok: true, value }` or `{ ok: false }` with its reason) for a failure the caller expects, such as a missing record; throw only for a defect.
Good:
```ts
type Found = { ok: true; value: Order } | { ok: false; error: "not_found" };

async function findOrder(id: string): Promise<Found> {
  const res = await fetch(`/api/orders/${id}`, { signal: AbortSignal.timeout(10_000) });
  if (res.status === 404) return { ok: false, error: "not_found" };
  return { ok: true, value: (await res.json()) as Order };
}
```
Bad:
```ts
async function findOrder(id: string): Promise<Order> {
  const res = await fetch(`/api/orders/${id}`, { signal: AbortSignal.timeout(10_000) });
  if (res.status === 404) throw new Error("not found");
  return (await res.json()) as Order;
}
```

## Tests

- Test each function in a `describe("<Type>.<function>")` (`describe("<function>")` for one of a module's own) by one `test.for` table of the ways it succeeds, titled `"succeeds: $name"`, and one of the ways it fails, `"fails: $name"` (`"with <arrangement>, succeeds: $name"` when the Arrange differs), each case marking `// Arrange`, `// Act` and `// Assert`; never an `if` on the case.
Good:
```ts
import { describe, expect, test } from "vitest";
import { Subscriptions } from "./subscriptions";

describe("Subscriptions.add", () => {
  test.for([
    { name: "a new feed", url: "https://a.example/feed" },
    { name: "a feed with spaces around it", url: " https://a.example/feed " },
  ])("succeeds: $name", ({ url }) => {
    // Arrange
    const subs = new Subscriptions();

    // Act
    const got = subs.add(url);

    // Assert
    expect(got).toEqual({ ok: true, value: ["https://a.example/feed"] });
  });

  test.for([{ name: "not a web address", url: "feed" }])("fails: $name", ({ url }) => {
    // Arrange
    const subs = new Subscriptions();

    // Act
    const got = subs.add(url);

    // Assert
    expect(got).toEqual({ ok: false, error: "not_a_url" });
  });
});
```
Bad:
```ts
import { expect, test } from "vitest";
import { Subscriptions } from "./subscriptions";

test("add works", () => {
  const subs = new Subscriptions();
  for (const url of ["https://a.example/feed", "feed"]) {
    const got = subs.add(url);
    if (url === "feed") expect(got.ok).toBe(false);
    else expect(got.ok).toBe(true);
  }
});
```

## Screens and integration tests

- Leave out a control on a screen that no scenario of this milestone or an earlier one uses; it comes with the task that has its scenario.
- Send a field the API requires even when no scenario uses it, with the value that means it isn't used.
- Put the site's integration tests in `site/integration/`, and have them serve what `astro build` made.
