import node from "@astrojs/node";
import svelte from "@astrojs/svelte";
import { defineConfig } from "astro/config";

// The page is its own program: Astro renders on demand and the Node adapter's standalone mode starts its own server
// (`node dist/server/entry.mjs`), so nothing else, a Go program included, serves or embeds it. Svelte is for the
// interactive parts; plain .astro files for the rest.
// PER-REPO, optional: `server: { port }` for the dev server, `site`, and the route the page's calls to the API go
// through.
export default defineConfig({
  output: "server",
  adapter: node({ mode: "standalone" }),
  integrations: [svelte()],
});
