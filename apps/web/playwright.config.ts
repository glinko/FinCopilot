import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/browser",
  workers: 1,
  fullyParallel: false,
  reporter: "list",
  outputDir: "../../artifacts/frontend",
  use: {
    baseURL: "http://localhost:13000",
    headless: true,
    trace: "off",
    screenshot: "off",
    storageState: process.env.FINCOPILOT_BROWSER_COOKIE
      ? {
          cookies: [
            {
              name: "fc_session",
              value: process.env.FINCOPILOT_BROWSER_COOKIE,
              domain: "localhost",
              path: "/",
              expires: -1,
              httpOnly: true,
              secure: false,
              sameSite: "Lax",
            },
          ],
          origins: [],
        }
      : undefined,
  },
});
