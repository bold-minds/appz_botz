# Astro

Read when: writing or changing the Astro site: its pages, layouts, and the Svelte components that run in the browser.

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
