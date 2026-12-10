import { defineConfig } from "@playwright/test";
import { defineBddConfig } from "playwright-bdd";

const testDir = defineBddConfig({ features: "features/*.feature", steps: "features/steps/*.ts" });

export default defineConfig({
  testDir,
  webServer: {
    command: "npm run dev",
    url: "http://localhost:4321",
    env: { DATA_DIR: ".test-data" },
  },
  use: { baseURL: "http://localhost:4321" },
});
