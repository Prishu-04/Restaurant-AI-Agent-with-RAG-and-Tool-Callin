import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  workers: 1,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:3138",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
  webServer: [
    {
      command: "node ./e2e/mock-staff-backend.mjs",
      url: "http://127.0.0.1:3140/healthz",
      reuseExistingServer: !process.env.CI,
      timeout: 10_000,
    },
    {
      command: "corepack pnpm dev --hostname 127.0.0.1 --port 3138",
      url: "http://127.0.0.1:3138",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        BACKEND_API_BASE_URL: "http://127.0.0.1:3140",
        DEMO_API_TOKEN: "phase6-demo-token-for-local-tests-0123456789",
        DEMO_SESSION_ID: "50000000-0000-4000-8000-000000000001",
      },
    },
  ],
});
