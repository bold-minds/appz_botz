import { getViteConfig } from "astro/config";
import "vitest/config"; // gives getViteConfig's options the `test` key

// The unit tests run the TypeScript and Svelte code as the browser does: Astro's own Vite setup (so the Svelte
// integration compiles the components), jsdom for the document, and the browser resolve condition so Svelte hands
// out its client build. The clock is UTC, so times read the same on every machine. Coverage counts the TypeScript and
// Svelte files of src/; .astro pages hold markup and wiring, which the behavior tests run. The minimum is
// COVERAGE_MIN in the Taskfile, applied by `task coverage`.
export default getViteConfig({
  resolve: { conditions: ["browser"] },
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.ts", "src/**/*.test.ts"],
    env: { TZ: "UTC" },
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,svelte}"],
      exclude: ["src/**/*.test.ts", "src/env.d.ts"],
    },
  },
});
