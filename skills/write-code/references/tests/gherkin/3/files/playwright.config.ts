import { defineConfig } from "@playwright/test";
import { defineBddConfig } from "playwright-bdd";

const testDir = defineBddConfig({ features: "features/*.feature", steps: "features/steps/*.ts" });

export default defineConfig({
  testDir,
  // The site runs under Docker Compose (compose.yaml); the tests start nothing.
  use: { baseURL: "http://127.0.0.1:4399" },
});
