import { defineConfig, devices } from "@playwright/test";

// Use browsers installed inside the ignored node_modules directory.
process.env.PLAYWRIGHT_BROWSERS_PATH ??= "0";

const port = 3199;
const baseURL = `http://127.0.0.1:${port}`;

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  workers: 1,
  timeout: 60_000,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: "list",
  use: {
    baseURL,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `npm run dev -- --hostname 127.0.0.1 --port ${port}`,
    url: `${baseURL}/api/health`,
    timeout: 120_000,
    reuseExistingServer: false,
    env: {
      TEACHBACK_DB_PATH: ".teachback-e2e.sqlite",
      TEACHBACK_NEXT_DIST_DIR: ".next-e2e",
    },
  },
});
