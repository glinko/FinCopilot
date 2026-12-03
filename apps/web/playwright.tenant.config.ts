import { defineConfig } from "@playwright/test";
const target = new URL(
  process.env.FINCOPILOT_TENANT_PREVIEW_URL ?? "http://invalid",
);
if (
  target.hostname !== "127.0.0.1" ||
  target.protocol !== "http:" ||
  !target.port ||
  ["13000", "18000", "18080"].includes(target.port) ||
  target.pathname !== "/"
)
  throw new Error("Owned isolated loopback preview URL required");
export default defineConfig({
  testDir: "./tests/tenant-preview",
  workers: 1,
  fullyParallel: false,
  reporter: "list",
  outputDir: "../../artifacts/frontend/tenant-results",
  use: {
    baseURL: target.origin,
    headless: true,
    trace: "off",
    screenshot: "off",
    video: "off",
    storageState: {
      cookies: [
        {
          name: "fc_session",
          value: "a".repeat(64),
          domain: "127.0.0.1",
          path: "/",
          expires: -1,
          httpOnly: true,
          secure: false,
          sameSite: "Lax",
        },
      ],
      origins: [],
    },
  },
});
