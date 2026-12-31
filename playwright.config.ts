import { defineConfig, devices } from "@playwright/test";

const reuseExistingServer = !process.env.CI || process.env.E2E_REUSE_SERVER === "1";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  timeout: 60_000,
  expect: {
    timeout: 15_000,
  },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: "http://localhost:3100",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    acceptDownloads: true,
  },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        ...(process.env.CI ? {} : { channel: "chrome" }),
      },
    },
  ],
  webServer: [
    {
      command:
        process.platform === "win32"
          ? ".\\.venv\\Scripts\\python.exe scripts/e2e_api_server.py"
          : "python3 scripts/e2e_api_server.py",
      url: "http://localhost:8100/api/v1/health",
      reuseExistingServer,
      timeout: 90_000,
    },
    {
      command: "pnpm --filter @codemind/web exec next dev -p 3100",
      url: "http://localhost:3100/",
      env: {
        NEXT_PUBLIC_API_BASE_URL: "http://localhost:8100/api/v1",
      },
      reuseExistingServer,
      timeout: 120_000,
    },
  ],
});
