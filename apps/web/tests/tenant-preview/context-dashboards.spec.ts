import { test, expect, type Page } from "@playwright/test";

const TENANT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const OTHER_TENANT = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const BUSINESS_A = "20202020-2020-4020-8020-202020202020";
const BUSINESS_B = "30303030-3030-4030-8030-303030303030";
const GRANT_A = "51515151-5151-4151-8151-515151515151";
const GRANT_B = "52525252-5252-4252-8252-525252525252";
const DUPLICATE = "53535353-5353-4353-8353-535353535353";

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", { data: { contextDashboards: true } });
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

async function openContext(page: Page, workspace: string) {
  await page.goto("/today");
  await page.getByLabel("Organization", { exact: true }).selectOption(TENANT);
  const choice = page.getByLabel("Workspace", { exact: true });
  await expect(choice).toBeEnabled();
  await choice.selectOption(workspace);
  await expect(choice).toHaveValue(workspace);
}

test("Business A and B use independent server figures with responsive and keyboard context navigation", async ({ page, request }) => {
  await openContext(page, BUSINESS_A);
  const dashboard = page.getByRole("region", { name: "Business cash & activity", exact: true });
  await expect(dashboard).toBeVisible();
  await expect(dashboard.getByText("12345.00 USD", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("100.00 USD", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("555.55 USD", { exact: true })).toHaveCount(0);
  await expect(dashboard.getByText("999.99 EUR", { exact: true })).toHaveCount(0);
  await expect(dashboard.getByText(/This report covers the selected source accounts/)).toBeVisible();
  await expect(dashboard.getByText(/Personal-source allocations are not included automatically/)).toBeVisible();
  await expect(dashboard.getByRole("heading", { name: /^(profit|taxable income)$/i })).toHaveCount(0);
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), String(width)).toBe(true);
    if (width === 390) await page.screenshot({ path: "../../artifacts/frontend/context-business-390.png", fullPage: true });
  }
  await page.evaluate(() => { document.body.style.zoom = "2"; });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await page.evaluate(() => { document.body.style.zoom = ""; });
  const choice = page.getByLabel("Workspace", { exact: true });
  await choice.focus();
  await expect(choice).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(choice).toHaveValue(BUSINESS_B);
  await expect(dashboard.getByText("555.55 USD", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("999.99 EUR", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("12345.00 USD", { exact: true })).toHaveCount(0);
  const fixture = await (await request.get("/api/v1/_fixture")).json();
  const businessQueries = fixture.contextQueries.filter((value: { view: string }) => value.view === "business");
  expect(businessQueries.some((value: { workspace_ids: string[] }) => value.workspace_ids[0] === BUSINESS_A)).toBe(true);
  expect(businessQueries.some((value: { workspace_ids: string[] }) => value.workspace_ids[0] === BUSINESS_B)).toBe(true);
  expect(businessQueries.every((value: { workspace_ids: string[] }) => value.workspace_ids.length === 1)).toBe(true);
});

test("Unified keeps per-context balances and separate currencies, and sends explicit report filters", async ({ page, request }) => {
  await openContext(page, "unified");
  const dashboard = page.getByRole("region", { name: "Unified financial overview", exact: true });
  await expect(dashboard).toBeVisible();
  await expect(dashboard.getByText("12345.00 USD", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("555.55 USD", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("999.99 EUR", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("160.00 USD", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("45.00 EUR", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByRole("heading", { name: /combined spendable|total spendable|free business cash/i })).toHaveCount(0);
  await expect(dashboard.getByText(/Business funds remain separate from personal spending money/)).toBeVisible();
  await dashboard.getByRole("combobox", { name: "Reporting currency", exact: true }).selectOption("EUR");
  await dashboard.getByRole("combobox", { name: "Reporting basis", exact: true }).selectOption("economic_purpose");
  await dashboard.getByRole("button", { name: "Apply report selection", exact: true }).click();
  await expect(dashboard.getByText("45.00 EUR", { exact: true }).first()).toBeVisible();
  await expect(dashboard.getByText("160.00 USD", { exact: true })).toHaveCount(0);
  const fixture = await (await request.get("/api/v1/_fixture")).json();
  expect(fixture.contextQueries.some((value: { view: string; currency: string; basis: string; workspace_ids: string[] }) =>
    value.view === "unified" && value.currency === "EUR" && value.basis === "economic_purpose" && value.workspace_ids.length === 3)).toBe(true);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.screenshot({ path: "../../artifacts/frontend/context-unified-1440.png", fullPage: true });
});

test("a denied Owner dashboard clears prior financial facts instead of replacing unknowns with zero", async ({ page }) => {
  await openContext(page, BUSINESS_A);
  const dashboard = page.getByRole("region", { name: "Business cash & activity", exact: true });
  await expect(dashboard.getByText("12345.00 USD", { exact: true }).first()).toBeVisible();
  await page.route("**/api/v1/analytics/owner/**", (route) => route.fulfill({ status: 404, contentType: "application/json", body: "{}" }));
  await dashboard.getByRole("button", { name: "Reload current dashboard", exact: true }).click();
  await expect(page.getByText("12345.00 USD", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Business A checking", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("alert").first()).toBeVisible();
});

test("changing tenant cannot retain another tenant's business figures", async ({ page }) => {
  await openContext(page, BUSINESS_A);
  await expect(page.getByRole("region", { name: "Business cash & activity", exact: true })).toBeVisible();
  await page.getByLabel("Organization", { exact: true }).selectOption(OTHER_TENANT);
  await expect(page.getByRole("region", { name: "Business cash & activity", exact: true })).toHaveCount(0);
  await expect(page.getByText("12345.00 USD", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Business A checking", { exact: true })).toHaveCount(0);
});

test("late cancelled Business A data cannot restore its figures after selecting Business B", async ({ page }) => {
  const held: { current?: { release: () => Promise<void> } } = {};
  await page.route("**/api/v1/analytics/owner/balances", async (route) => {
    if (!held.current && route.request().postDataJSON().query.workspace_ids[0] === BUSINESS_A) {
      const response = await route.fetch();
      held.current = { release: async () => {
        try { await route.fulfill({ response }); }
        catch (error) { if (!/abort|cancel/i.test(route.request().failure()?.errorText ?? "")) throw error; }
      } };
    } else await route.continue();
  });
  await openContext(page, BUSINESS_A);
  await expect.poll(() => !!held.current).toBe(true);
  await page.getByLabel("Workspace", { exact: true }).selectOption(BUSINESS_B);
  const dashboard = page.getByRole("region", { name: "Business cash & activity", exact: true });
  await expect(dashboard.getByText("555.55 USD", { exact: true }).first()).toBeVisible();
  await held.current!.release();
  await expect(dashboard.getByText("555.55 USD", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("12345.00 USD", { exact: true })).toHaveCount(0);
});

for (const mode of ["normal", "duplicate", "withheld"])
  test(`recipient ${mode} uses only selected granted portions and protected server totals`, async ({ page, request }) => {
    await request.post("/api/v1/_fixture", { data: { contextDashboards: true, recipientOnly: true, recipientMode: mode } });
    await page.goto("/business-shares?business=" + BUSINESS_A);
    await page.getByLabel("Organization", { exact: true }).selectOption(TENANT);
    const dashboard = page.getByRole("region", { name: "Granted business activity", exact: true });
    await expect(dashboard).toBeVisible();
    await expect(dashboard.getByText("Selected granted portions on this page. This is a partial view.", { exact: true })).toBeVisible();
    if (mode === "withheld") {
      await expect(dashboard.getByText(/withheld|overlap/i).first()).toBeVisible();
      await expect(dashboard.getByText("150.00 USD", { exact: true })).toHaveCount(0);
    } else {
      await expect(dashboard.getByText("150.00 USD", { exact: true }).first()).toBeVisible();
      await expect(dashboard.getByText("270.00 USD", { exact: true })).toHaveCount(0);
    }
    await expect(page.locator('a[href^="/accounts/"]')).toHaveCount(0);
    await expect(page.locator('a[href^="/financial/transactions/"]')).toHaveCount(0);
    await expect(dashboard.getByRole("columnheader", { name: /category|source account|original amount|balance/i })).toHaveCount(0);
    const fixture = await (await request.get("/api/v1/_fixture")).json();
    expect(fixture.contextQueries).toEqual([]);
    const query = fixture.recipientQueries.find((value: { suffix: string }) => value.suffix === "summary");
    expect(query.business_id).toBe(BUSINESS_A);
    expect([...query.projection_ids].sort()).toEqual((mode === "duplicate" ? [GRANT_A, GRANT_B, DUPLICATE] : [GRANT_A, GRANT_B]).sort());
    for (const width of [320, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), String(width)).toBe(true);
    }
  });

test("revocation removes the recipient total, details and late cached figures", async ({ page, request }) => {
  await request.post("/api/v1/_fixture", { data: { contextDashboards: true, recipientOnly: true } });
  await page.goto("/business-shares?business=" + BUSINESS_A);
  await page.getByLabel("Organization", { exact: true }).selectOption(TENANT);
  const dashboard = page.getByRole("region", { name: "Granted business activity", exact: true });
  await expect(dashboard.getByText("150.00 USD", { exact: true }).first()).toBeVisible();
  await page.route("**/api/v1/business-projections?*", (route) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], next_offset: null }) }));
  await page.route("**/api/v1/analytics/recipient/**", (route) => route.fulfill({ status: 404, contentType: "application/json", body: "{}" }));
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(page.getByText("150.00 USD", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("article", { name: "Shared business portion", exact: true })).toHaveCount(0);
  await expect(page.locator('a[href^="/accounts/"]')).toHaveCount(0);
});
