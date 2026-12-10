import { test, expect } from "@playwright/test";

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", { data: { today: true } });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error("Unexpected outbound request in synthetic preview");
    }
    await route.continue();
  });
});
test.afterEach(async ({ request }) => {
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});

test("Personal and Household observations preserve exact money, scope and responsive refresh state", async ({
  page,
}) => {
  await page.goto("/today");
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  await expect(
    page.getByRole("heading", { name: "Your account snapshot." }),
  ).toBeVisible();
  await expect(
    page.getByText("90071992547409.93 USD", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Balance unavailable", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Freshness unverified", { exact: true }),
  ).toHaveCount(2);
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
      String(width),
    ).toBe(true);
    await page
      .getByRole("heading", { name: "Safe to Spend", exact: true })
      .scrollIntoViewIfNeeded();
    const y = await page.evaluate(() => scrollY);
    const refreshed = page.waitForResponse((reply) => new URL(reply.url()).pathname === "/api/v1/workspaces/scope" && reply.status() === 200);
    await page.getByRole("link", { name: "Synthetic personal account", exact: true }).evaluate((node) => node.setAttribute("data-refresh-proof", "retained"));
    await page.evaluate(() => {
      window.dispatchEvent(new Event("focus"));
      window.dispatchEvent(new Event("fincopilot-session-verified"));
    });
    await refreshed;
    await page.waitForLoadState("networkidle");
    await expect.poll(() => page.evaluate(() => scrollY)).toBe(y);
    await expect(
      page.getByRole("link", {
        name: "Synthetic personal account",
        exact: true,
      }),
    ).toHaveAttribute("data-refresh-proof", "retained");
    if (width === 390 || width === 1440) {
      await page.evaluate(() => scrollTo(0, 0));
      await page.screenshot({
        path: `../../artifacts/frontend/today-${width}.png`,
        fullPage: true,
      });
    }
  }
  const sourceLink = page.getByRole("link", { name: "Synthetic personal account", exact: true });
  await sourceLink.focus();
  await expect(sourceLink).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "View transactions", exact: true })).toBeFocused();
  await page.evaluate(() => { document.body.style.zoom = "2"; });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await page.evaluate(() => { document.body.style.zoom = ""; });
  await page
    .getByLabel("Workspace", { exact: true })
    .selectOption("ffffffff-ffff-4fff-8fff-ffffffffffff");
  await expect(
    page.getByRole("heading", { name: "Your household, in view." }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", {
      name: "Synthetic household account",
      exact: true,
    }),
  ).toBeVisible();
  await expect(page.getByText(/Family membership does not open/)).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Synthetic personal account", exact: true }),
  ).toHaveCount(0);
  await expect(page.getByText("Joint ownership", { exact: true })).toHaveCount(
    3,
  );
  expect(
    await page.evaluate(() => [localStorage.length, sessionStorage.length]),
  ).toEqual([0, 0]);
});

for (const failure of ["foreign", "denied"])
  test(`Today ${failure} response exposes no source figures`, async ({
    page,
    request,
  }) => {
    await request.post("/api/v1/_fixture", { data: { today: failure } });
    await page.goto("/today");
    await page
      .getByLabel("Organization", { exact: true })
      .selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
    await expect(page.getByRole("alert").filter({ hasText: "Snapshot unavailable" })).toBeVisible();
    await expect(
      page.getByText("90071992547409.93 USD", { exact: true }),
    ).toHaveCount(0);
    await expect(
      page.getByText("Synthetic personal account", { exact: true }),
    ).toHaveCount(0);
  });

test("analytics filters retain explicit drafts and healthy focus DOM; denial clears source facts", async ({ page }) => {
  await page.goto("/today");
  await page.getByLabel("Organization", { exact: true }).selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  const cards = page.getByRole("heading", { name: "Cash, debt & coverage", exact: true });
  await expect(cards).toBeVisible();
  await expect(page.getByText("Complete value not established", { exact: false })).toHaveCount(4);
  await page.getByRole("combobox", { name: "Reporting currency", exact: true }).selectOption("EUR");
  await cards.evaluate((node) => node.setAttribute("data-live-proof", "retained"));
  const refreshed = page.waitForResponse((r) => new URL(r.url()).pathname.endsWith("/analytics/owner/balances"));
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await refreshed; await page.waitForLoadState("networkidle");
  await expect(cards).toHaveAttribute("data-live-proof", "retained");
  await expect(page.getByRole("combobox", { name: "Reporting currency", exact: true })).toHaveValue("EUR");
  const selected = page.waitForRequest((r) => new URL(r.url()).pathname.endsWith("/analytics/owner/balances") && r.postDataJSON().query.currency === "EUR");
  await page.getByRole("button", { name: "Apply report selection", exact: true }).click(); await selected;
  await expect(page.getByText("123.45 EUR", { exact: true })).toBeVisible();
  await page.route("**/api/v1/analytics/owner/**", (route) => route.fulfill({ status: 404, contentType: "application/json", body: "{}" }));
  await page.getByRole("button", { name: "Reload current analytics", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Snapshot unavailable", exact: true })).toBeVisible();
  await expect(page.getByText("123.45 EUR", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Synthetic personal account", exact: true })).toHaveCount(0);
});

for (const code of [409, 503]) test(`analytics ${code} remains explicit without fabricated totals`, async ({ page, request }) => {
  await request.post("/api/v1/_fixture", { data: { today: true, analyticsMode: code } });
  await page.goto("/today");
  await page.getByLabel("Organization", { exact: true }).selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  await expect(page.getByRole("alert").filter({ hasText: code === 409 ? "The source or selection changed" : "Analytics are unavailable" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Cash, debt & coverage", exact: true })).toHaveCount(0);
});

test("refresh removes liquidity when the selected saved plan is no longer returned", async ({ page, request }) => {
  await request.post("/api/v1/_fixture", { data: { today: true, plan: true } });
  await page.goto("/today");
  await page.getByLabel("Organization", { exact: true }).selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  await page.getByRole("combobox", { name: "Saved plan", exact: true }).selectOption("dddddddd-dddd-4ddd-8ddd-dddddddddddd");
  const planning = page.getByRole("region", { name: "Safe to Spend", exact: true });
  await expect(planning.getByText("200.00 USD", { exact: true })).toBeVisible();
  await page.route("**/api/v1/analytics/owner/plans/list", (route) => route.fulfill({
    status: 200, contentType: "application/json", body: "[]",
  }));
  await page.getByRole("button", { name: "Reload current analytics", exact: true }).click();
  await expect(planning.getByText(/No authorized plan matches/)).toBeVisible();
  await expect(planning.getByText("200.00 USD", { exact: true })).toHaveCount(0);
  await expect(planning.getByText("0.00 USD", { exact: true })).toHaveCount(0);
});

test("saved plan selection renders primary zero separately from opt-in future income and survives focus", async ({ page, request }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await request.post("/api/v1/_fixture", { data: { today: true, plan: true } });
  await page.goto("/today");
  await page.getByLabel("Organization", { exact: true }).selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  await page.getByRole("combobox", { name: "Saved plan", exact: true }).selectOption("dddddddd-dddd-4ddd-8ddd-dddddddddddd");
  const planning = page.getByRole("region", { name: "Safe to Spend", exact: true });
  await expect(planning.getByText("0.00 USD", { exact: true })).toBeVisible();
  await expect(planning.getByText("200.00 USD", { exact: true })).toBeVisible();
  await expect(planning.getByText(/excludes all future income/)).toBeVisible();
  await expect(planning.getByText("400.00 USD", { exact: true })).toHaveCount(0);
  await page.getByRole("checkbox", { name: "Also request the separate confirmed-income scenario", exact: true }).check();
  await planning.getByText("Conditional scenario — includes confirmed future income", { exact: true }).click();
  await expect(planning.getByText("400.00 USD", { exact: true })).toBeVisible();
  await expect(planning.getByText(/Conditional ending cash: 900.00 USD/)).toBeVisible();
  await expect(planning.getByText(/2026-12-11: 1000.00 USD/)).toBeVisible();
  await planning.evaluate((node) => node.setAttribute("data-plan-live", "retained"));
  const scroll = await page.evaluate(() => scrollY);
  const reloaded = page.waitForResponse((r) => new URL(r.url()).pathname.endsWith("/analytics/owner/liquidity"));
  await page.evaluate(() => window.dispatchEvent(new Event("focus"))); await reloaded; await page.waitForLoadState("networkidle");
  await expect(planning).toHaveAttribute("data-plan-live", "retained");
  await expect.poll(() => page.evaluate(() => scrollY)).toBe(scroll);
  await expect(planning.getByText("400.00 USD", { exact: true })).toBeVisible();
  await expect(planning.getByText("0.00 USD", { exact: true })).toBeVisible();
});
