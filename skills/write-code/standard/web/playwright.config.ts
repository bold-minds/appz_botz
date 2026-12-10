import { defineConfig } from "@playwright/test";
import { defineBddConfig } from "playwright-bdd";

// Behavior tests: features/*.feature, each scenario's Given/When/Then as its story words it, their steps in
// features/steps/ (playwright-bdd). E2E tests: e2e/*.spec.ts. Both run headless on what webServer starts: the site,
// built and started as its own program, and, when the app has one, the program the site calls, each on a port of
// its own and the program on a throwaway data folder.
const site = process.env.SITE_PORT ?? "4399";

export default defineConfig({
  reporter: "list",
  workers: 1,
  use: { baseURL: `http://127.0.0.1:${site}`, headless: true },
  projects: [
    {
      name: "behavior",
      testDir: defineBddConfig({
        features: "features/*.feature",
        steps: "features/steps/*.ts",
      }),
    },
    { name: "e2e", testDir: "e2e" },
  ],
  webServer: [
    {
      command: `npx astro build && HOST=127.0.0.1 PORT=${site} node dist/server/entry.mjs`,
      url: `http://127.0.0.1:${site}`,
      timeout: 120_000,
    },
    // The program, when the app has one, for example (`port` waits for it to listen):
    // { command: `go run ../cmd/<app> -addr 127.0.0.1:${program} -data "$(mktemp -d)"`, port: Number(program) },
  ],
});
