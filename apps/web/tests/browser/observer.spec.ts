// Browser/UI evidence with synthetic transport. Not hosted OIDC, provider or
// server-side authorization evidence; those existing boundaries are reused.
import { test, expect, type Page } from "@playwright/test";

const task = (id: string, status = "pending", accepted = false) => ({
  id,
  title: `Synthetic function ${id}`,
  description: `Synthetic evidence ${id}`,
  status,
  acceptance: accepted
    ? { accepted: true, evidence: "synthetic-ui-only" }
    : null,
  dependencies: [],
  tests: [],
  limitations: [],
  blockers: [],
  changes: [],
  report_summary: "",
  last_updated: null,
});
async function transport(page: Page) {
  const requests: string[] = [];
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    requests.push(path);
    const json =
      path === "/api/auth/session"
        ? {
            user: { id: "11111111-1111-4111-8111-111111111111" },
            session_generation: "a".repeat(64),
            csrf_token: "synthetic-ui-only",
            active_tenant: null,
          }
        : path === "/api/v1/portal/projects"
          ? [{ id: "synthetic", name: "Financial Copilot" }]
          : path === "/api/v1/portal/projects/synthetic/progress"
            ? {
                role: "reviewer",
                actor_id: "synthetic",
                stale: false,
                release: {
                  release_id: "synthetic-older-runtime",
                  source_commit: "b".repeat(40),
                  released_at: "2026-12-08T00:00:00Z",
                },
                snapshot: {
                  project: "Financial Copilot",
                  current_phase: 2,
                  checkpoint: "P2-05",
                  source_commit: "a".repeat(40),
                  source_content_digest: "c".repeat(64),
                  generated_at: "2026-12-09T00:00:00Z",
                  changes: [],
                  changelog: [],
                  phases: [
                    {
                      id: 2,
                      title: "Analytics",
                      description: "Synthetic financial analytics",
                      outcome: "Qualified metrics",
                      documentation: "pack",
                      status: "in_progress",
                      dependencies: [],
                      accepted: 1,
                      mandatory: null,
                      progress: null,
                      last_updated: null,
                      tasks: [
                        task("P2-25"),
                        task("P2-16", "completed", true),
                        task("P2-17", "in_progress"),
                        task("P2-27"),
                        task("P2-99"),
                      ],
                    },
                    {
                      id: 4,
                      title: "Forecasts",
                      description: "Future predictive intelligence",
                      outcome: "Scenarios",
                      documentation: "concept",
                      status: "not_started",
                      dependencies: [2],
                      accepted: 0,
                      mandatory: null,
                      progress: null,
                      last_updated: null,
                      tasks: [],
                    },
                  ],
                },
              }
            : null;
    expect(json, `Unexpected API request ${path}`).not.toBeNull();
    await route.fulfill({ json });
  });
  return requests;
}
for (const width of [320, 390, 768, 1440, 1920]) {
  test(`responsive map and step alternative at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const requests = await transport(page);
    await page.goto("/observer");
    await expect(
      page.getByText("Validated roadmap snapshot", { exact: true }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.getByRole("button", { name: "All steps", exact: true }).click();
    await expect(
      page.getByRole("button", { name: /P2-99 Synthetic/ }),
    ).toBeVisible();
    await page
      .getByRole("textbox", { name: "Search components and steps" })
      .fill("P2-25");
    await expect(page.locator(".ob-step-row")).toHaveCount(1);
    await page.getByRole("button", { name: /P2-25 Synthetic/ }).click();
    await expect(
      page
        .getByRole("complementary")
        .getByRole("heading", { name: "Plaid Sandbox" }),
    ).toBeVisible();
    await page
      .getByRole("textbox", { name: "Search components and steps" })
      .fill("");
    await page
      .getByRole("combobox", { name: "Filter by status" })
      .selectOption("completed");
    await expect(page.locator(".ob-step-row")).toHaveCount(1);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    expect(errors).toEqual([]);
    expect(
      requests.every(
        (x) =>
          x.startsWith("/api/auth/session") || x.startsWith("/api/v1/portal/"),
      ),
    ).toBe(true);
  });
}
test("zoom, new-step fallback, keyboard controls and access-loss clearing", async ({
  page,
}) => {
  await transport(page);
  await page.goto("/observer");
  await expect(
    page.getByText("Validated roadmap snapshot", { exact: true }),
  ).toBeVisible();
  await expect(page.locator('[data-node="additional-2"]')).toBeVisible();
  await page.getByRole("button", { name: "Zoom in", exact: true }).click();
  await expect(page.locator(".ob-zoom output")).toHaveText("90%");
  await page.getByRole("button", { name: "All steps", exact: true }).focus();
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("button", { name: "All steps", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await page.evaluate(() =>
    window.dispatchEvent(new Event("portal-access-invalid")),
  );
  await expect(
    page.getByRole("alert").filter({ hasText: "Project access changed" }),
  ).toBeVisible();
  await expect(page.locator(".ob-step-row")).toHaveCount(0);
  await expect(page.getByText("Awaiting verified snapshot")).toBeVisible();
});

test("unauthenticated entry does not request project or financial data", async ({
  page,
}) => {
  const requests: string[] = [];
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    requests.push(path);
    if (path === "/api/auth/session")
      await route.fulfill({
        status: 401,
        json: { detail: "Not authenticated" },
      });
    else if (path === "/api/auth/login")
      await route.fulfill({
        contentType: "text/html",
        body: "<h1>Synthetic sign-in destination</h1>",
      });
    else throw Error(`Unexpected unauthenticated request ${path}`);
  });
  await page.goto("/observer");
  await expect(
    page.getByRole("heading", { name: "Synthetic sign-in destination" }),
  ).toBeVisible();
  expect(
    requests.every((p) => p === "/api/auth/session" || p === "/api/auth/login"),
  ).toBe(true);
  expect(requests).toContain("/api/auth/session");
});
