# Astro

Read when: writing or changing the Astro site: its pages, layouts, and the Svelte components that run in the browser, their styles and their component tests.

## Contents
- Islands
- Data
- Settings
- Motion
- Styling
- Component tests

## Islands

**R2. Render a list in the page and hydrate one island for the whole list; never put a `client:*` directive inside a loop over items.**
Source: astro.md, "Render list statically, hydrate a single controller island"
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

## Data

**R4. Give a fetched list an empty view with guidance and a link to the next step, and a failure view with a retry link or button.**
Source: standards.md, "Define behavior for invalid input, missing data, and failures upfront."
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

**R10. Declare each setting the site reads from the environment once, in `env.schema` of the site config (`envField`), and import it from `astro:env/server` or `astro:env/client`; never read `process.env` or `import.meta.env` in a module.**
Source: code.md, "Astro's `astro:env` typed settings, declared once in the site config, not environment variables read deep in a module"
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

**R5. Wrap each animation in `@media (prefers-reduced-motion: no-preference)`, so the base state has no motion.**
Source: css.md, "Wrap animations in `@media (prefers-reduced-motion: no-preference) { ... }`"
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

**R6. Set each design token (a brand colour, a font) once in `@theme` in `src/styles/global.css` and use it by its utility class (`text-brand`, `font-display`); never a raw value (a hex colour, a font name) in a `style` attribute or an arbitrary-value class.**
Source: owner-rulings.md, "Styling: Tailwind v4 (CSS-first, `@import "tailwindcss"`, design tokens such as the brand colour in `@theme`)"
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

**R7. Wire Tailwind by its Vite plugin (`@tailwindcss/vite` in the site config's `vite.plugins`) and a `src/styles/global.css` the layout loads in its frontmatter; never the `@astrojs/tailwind` integration.**
Source: owner-rulings.md, "wired the way Astro's current docs say; no legacy @astrojs/tailwind"
Good:
```js
// astro.config.mjs
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({ vite: { plugins: [tailwindcss()] } });

// src/styles/global.css: @import "tailwindcss";
// src/layouts/Base.astro, in its frontmatter: import "../styles/global.css";
```
Bad:
```js
// astro.config.mjs
import tailwind from "@astrojs/tailwind";
export default defineConfig({ integrations: [tailwind()] });

// src/styles/global.css: @import "tailwindcss";
// src/layouts/Base.astro, in its frontmatter: import "../styles/global.css";
```

## Component tests

**R8. Test a component by a Vitest snapshot of what it renders (`toMatchSnapshot()` or `toMatchFileSnapshot()`) and, for what a person reads or does, role queries (`getByRole`, `within`); never a regex on its HTML.**
Source: owner-rulings.md, "Vitest snapshots (toMatchSnapshot/toMatchFileSnapshot) plus role-based assertions where behaviour matters; no hand-written regex on HTML."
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

**R9. Style an element by Tailwind utility classes in its markup; use a scoped `<style>` only for what no utility class says, such as a `@keyframes`.**
Source: decisions.md Q1, the owner, December 9th, 2026, "yes, go with your recommendation on the tailwind and style tag" (the pick: utility classes in the markup; a scoped `<style>` only for what no utility class says)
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
