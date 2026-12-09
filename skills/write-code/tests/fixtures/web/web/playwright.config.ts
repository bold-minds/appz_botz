import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  webServer: {
    command: "cd .. && task web-start PORT=4399",
    url: "http://127.0.0.1:4399",
    reuseExistingServer: false,
  },
  use: { baseURL: "http://127.0.0.1:4399" },
});
