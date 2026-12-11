import { test, expect, type Page } from "@playwright/test";
import type { FinancialRecord } from "@/lib/financial";

const tenant = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const source = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee";
const identity = "71717171-7171-4171-8171-717171717171";
const amount = {
  amount_minor: "-9007199254740993",
  currency: "USD" as const,
  currency_exponent: 2 as const,
};

// Test-local, bounded UI contracts only. Real API/RLS/financial guarantees are
// verified separately; this fixture never claims a bank/provider write succeeded.
async function history(page: Page, failSave = false) {
  const writes: unknown[] = [];
  let record: FinancialRecord = {
    transaction: {
      tenant_id: tenant,
      id: identity,
      account_id: identity,
      source_workspace_id: source,
      source_revision: 7,
      allocation_revision: 0,
      classification_revision: 0,
      allocation_state: "unresolved",
      amount,
      source_amount: amount,
      source_sign: "debit_negative",
      transaction_date: "2026-12-07",
      status: "posted",
      merchant_name: "Synthetic modern store",
      provider_category: null,
      classification: null,
      active_allocations: null,
    },
    category: {
      code: "uncategorized",
      label: "Uncategorized",
      state: "unknown",
      source: "unknown",
      confirmed: false,
      needs_review: true,
      reason: null,
      source_alignment: "unknown",
    },
    category_revision: 0,
    purpose: {
      purpose: "unknown",
      confirmed: false,
      needs_review: true,
      review_state: "candidate",
      reasons: [],
      review_revision: 0,
      input_token: "a".repeat(64),
    },
    enrichment_access: "available",
    enrichment_status: "unknown",
  };
  await page.route("**/api/v1/financial/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    expect(request.headers()["x-tenant-id"]).toBe(tenant);
    if (request.method() === "GET" && path.endsWith("/categories")) {
      await route.fulfill({
        json: {
          version: 1,
          categories: [
            {
              code: "uncategorized",
              parent: "activity",
              label: "Uncategorized",
            },
            {
              code: "expenses.equipment",
              parent: "expenses",
              label: "Equipment",
            },
          ],
        },
      });
      return;
    }
    expect(url.searchParams.get("mode")).toBe("workspace");
    expect(url.searchParams.getAll("workspace_id")).toEqual([source]);
    if (request.method() === "GET" && path.endsWith("/transactions")) {
      await route.fulfill({
        json: {
          tenant_id: tenant,
          items: [record],
          next_cursor: null,
          scanned: 1,
          coverage: "bounded_local_window",
          provider_calls: 0,
        },
      });
    } else if (
      request.method() === "GET" &&
      path === `/api/v1/financial/transactions/${identity}`
    ) {
      await route.fulfill({ json: record });
    } else if (
      request.method() === "GET" &&
      path === `/api/v1/financial/transactions/${identity}/history`
    ) {
      await route.fulfill({
        json: {
          tenant_id: tenant,
          items: [],
          limit: 25,
          offset: 0,
          has_more: false,
        },
      });
    } else if (
      request.method() === "POST" &&
      path === `/api/v1/financial/transactions/${identity}/category`
    ) {
      const body = request.postDataJSON();
      expect(body).toMatchObject({
        source_revision: 7,
        classification_revision: 0,
        category_revision: record.category_revision,
        category_code: "expenses.equipment",
      });
      expect(request.headers()["x-csrf-token"]).toMatch(/^[a-f0-9]{64}$/);
      writes.push(body);
      if (failSave) await route.fulfill({ status: 409, json: {} });
      else {
        record = {
          ...record,
          category_revision: (record.category_revision ?? 0) + 1,
          category: {
            ...record.category,
            code: "expenses.equipment",
            label: "Equipment",
            state: "confirmed",
            source: "user",
            confirmed: true,
            needs_review: false,
          },
        };
        await route.fulfill({ json: record });
      }
    } else {
      await route.abort();
      throw new Error("Unexpected UI financial fixture request");
    }
  });
  return { writes, current: () => record };
}

async function choose(page: Page, path = "/today") {
  await page.goto(path);
  await page.getByLabel("Organization", { exact: true }).selectOption(tenant);
  await expect(page.getByLabel("Workspace", { exact: true })).toHaveValue(
    source,
  );
  await expect(page.getByLabel("View", { exact: true })).toBeEnabled();
  await page.waitForLoadState("networkidle");
}
async function switchTo(page: Page, mode: "CLASSIC" | "MODERN") {
  const view = page.getByLabel("View", { exact: true });
  await view.focus();
  await view.selectOption(mode);
}
async function noOverflow(page: Page) {
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
}

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", {
    data: { today: true, modernAvailable: true },
  });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error(
        "Unexpected outbound request in synthetic Modern preview",
      );
    }
    await route.continue();
  });
});
test.afterEach(async ({ request }) => {
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});

test("Modern Present reuses the same facts and mounted DOM with responsive canonical navigation", async ({
  page,
}) => {
  await history(page);
  await choose(page);
  const sourceLink = page.getByRole("link", {
    name: "Synthetic personal account",
    exact: true,
  });
  await expect(sourceLink).toBeVisible();
  await expect(
    page.getByText("90071992547409.93 USD", { exact: true }),
  ).toBeVisible();
  const href = await sourceLink.getAttribute("href");
  await sourceLink.evaluate((node) =>
    node.setAttribute("data-mode-proof", "same-financial-dom"),
  );
  const originalUrl = page.url();
  await switchTo(page, "MODERN");
  await expect(page.locator(".app-frame")).toHaveClass(/presentation-modern/);
  expect(page.url()).toBe(originalUrl);
  await expect(sourceLink).toHaveAttribute(
    "data-mode-proof",
    "same-financial-dom",
  );
  await expect(sourceLink).toHaveAttribute("href", href!);
  await expect(
    page.getByText("90071992547409.93 USD", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Balance unavailable", { exact: true }),
  ).toBeVisible();
  const nav = page.getByRole("navigation", { name: "Modern perspectives" });
  await expect(nav.getByRole("link", { name: "Future" })).toHaveAttribute(
    "href",
    "/future",
  );
  await expect(nav.getByRole("link", { name: "Understand" })).toHaveAttribute(
    "href",
    "/understand",
  );
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.evaluate(() => scrollTo(0, 0));
    await noOverflow(page);
    await expect(
      page.getByLabel("Organization", { exact: true }),
    ).toBeVisible();
    await expect(page.getByLabel("Workspace", { exact: true })).toBeVisible();
    await expect(
      nav.getByRole("link", { name: "Present", exact: true }),
    ).toHaveAttribute("aria-current", "page");
    await page.screenshot({
      path: `../../artifacts/frontend/modern-present-${width}-viewport.png`,
      fullPage: false,
    });
    await page.screenshot({
      path: `../../artifacts/frontend/modern-present-${width}.png`,
      fullPage: true,
    });
  }
  await nav.getByRole("link", { name: "Past", exact: true }).focus();
  await expect(
    nav.getByRole("link", { name: "Past", exact: true }),
  ).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(
    nav.getByRole("link", { name: "Present", exact: true }),
  ).toBeFocused();
  await page.evaluate(() => {
    document.body.style.zoom = "2";
    scrollTo(0, 0);
  });
  await noOverflow(page);
  await page.screenshot({
    path: "../../artifacts/frontend/modern-present-200pct-viewport.png",
    fullPage: false,
  });
  await page.screenshot({
    path: "../../artifacts/frontend/modern-present-200pct.png",
    fullPage: true,
  });
  await page.evaluate(() => {
    document.body.style.zoom = "";
  });
  await nav.getByRole("link", { name: "Past", exact: true }).click();
  await expect(page).toHaveURL(/\/transactions$/);
  await expect(
    page.getByRole("cell", { name: "−90071992547409.93 USD", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Details", exact: true }),
  ).toHaveAttribute("href", `/transactions/${identity}`);
});

test("Modern and Classic retain canonical transaction facts and explicit category draft decisions", async ({
  page,
}) => {
  const fixture = await history(page);
  await choose(page, `/transactions/${identity}?currency=USD#evidence`);
  const category = page.getByRole("combobox", {
    name: "Internal category",
    exact: true,
  });
  await expect(category).toBeEnabled();
  await category.evaluate((node) =>
    node.setAttribute("data-mode-proof", "same-editor"),
  );
  const originalUrl = page.url();
  await category.selectOption("expenses.equipment");
  await switchTo(page, "MODERN");
  await page
    .getByRole("button", { name: "Cancel switching", exact: true })
    .click();
  await expect(category).toHaveValue("expenses.equipment");
  await expect(page.getByLabel("View", { exact: true })).toHaveValue("CLASSIC");
  await expect(page.getByLabel("View", { exact: true })).toBeFocused();
  expect(fixture.writes).toHaveLength(0);
  await switchTo(page, "MODERN");
  await page
    .getByRole("button", { name: "Discard edits and switch", exact: true })
    .click();
  await expect(page.locator(".app-frame")).toHaveClass(/presentation-modern/);
  await expect(category).toHaveValue("uncategorized");
  await expect(category).toHaveAttribute("data-mode-proof", "same-editor");
  expect(page.url()).toBe(originalUrl);
  await expect(page.getByText(/source revision 7/)).toBeVisible();
  await expect(
    page.getByText(/Source amount: −90071992547409.93 USD/),
  ).toBeVisible();
  await expect(page.getByText(/Purpose: unknown · unconfirmed/)).toBeVisible();
  await category.selectOption("expenses.equipment");
  await switchTo(page, "CLASSIC");
  await page
    .getByRole("button", { name: "Save edits first", exact: true })
    .click();
  await expect(
    page
      .getByRole("alert")
      .filter({ hasText: "A saved edit changed the evidence" }),
  ).toBeVisible();
  await expect(category).toHaveValue("expenses.equipment");
  await expect(page.getByLabel("View", { exact: true })).toHaveValue("MODERN");
  expect(fixture.writes).toHaveLength(1);
  expect(fixture.current().transaction).toMatchObject({
    id: identity,
    source_revision: 7,
    amount,
    allocation_revision: 0,
  });
  await switchTo(page, "CLASSIC");
  await expect(page.locator(".app-frame")).not.toHaveClass(
    /presentation-modern/,
  );
  expect(page.url()).toBe(originalUrl);
  expect(fixture.writes).toHaveLength(1);
});

test("a conflicted category save keeps the confirmed layout and dirty editor", async ({
  page,
}) => {
  const fixture = await history(page, true);
  await choose(page, `/transactions/${identity}`);
  const category = page.getByRole("combobox", {
    name: "Internal category",
    exact: true,
  });
  await category.selectOption("expenses.equipment");
  await switchTo(page, "MODERN");
  await page
    .getByRole("button", { name: "Save edits first", exact: true })
    .click();
  await expect(
    page
      .getByRole("alert")
      .filter({ hasText: "Some edits could not be saved" }),
  ).toBeVisible();
  await expect(category).toHaveValue("expenses.equipment");
  await expect(page.getByLabel("View", { exact: true })).toHaveValue("CLASSIC");
  expect(fixture.writes).toHaveLength(1);
});

test("saved Modern preference falls back to Classic without overwriting the choice", async ({
  page,
  request,
}) => {
  await request.post("/api/v1/_fixture", {
    data: {
      today: true,
      modernAvailable: false,
      presentation: {
        choice: "MODERN",
        revision: 4,
        updated_at: "2026-12-10T20:00:00Z",
      },
    },
  });
  await choose(page);
  await expect(page.getByLabel("View", { exact: true })).toHaveValue("CLASSIC");
  await expect(page.locator(".app-frame")).not.toHaveClass(
    /presentation-modern/,
  );
  await expect(
    page.getByText(
      "Modern is unavailable. Classic is shown; your saved choice is retained.",
      { exact: true },
    ),
  ).toBeVisible();
  const saved = await (
    await request.get("/api/v1/users/me/presentation")
  ).json();
  expect(saved).toMatchObject({
    choice: "MODERN",
    revision: 4,
    effective_mode: "CLASSIC",
    fallback_reason: "modern_unavailable",
  });
});

test("an unconfirmed presentation write is not replayed and retains Classic facts", async ({
  page,
}) => {
  await choose(page);
  let writes = 0;
  await page.route("**/api/v1/users/me/presentation", async (route) => {
    if (route.request().method() === "PATCH") {
      writes++;
      await route.fulfill({ status: 503, json: {} });
    } else await route.continue();
  });
  await switchTo(page, "MODERN");
  await expect(
    page
      .getByRole("alert")
      .filter({ hasText: "Presentation save is unconfirmed" }),
  ).toBeVisible();
  await expect(page.getByLabel("View", { exact: true })).toBeDisabled();
  await expect(
    page.getByText("90071992547409.93 USD", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Reload presentation", exact: true })
    .click();
  await expect(page.getByLabel("View", { exact: true })).toBeEnabled();
  await expect(page.getByLabel("View", { exact: true })).toHaveValue("CLASSIC");
  expect(writes).toBe(1);
});

test("Modern server default keeps source denial explicit without fabricated balances", async ({
  page,
  request,
}) => {
  await request.post("/api/v1/_fixture", {
    data: { today: "denied", modernAvailable: true, modernDefault: true },
  });
  await choose(page);
  await expect(page.locator(".app-frame")).toHaveClass(/presentation-modern/);
  await expect(
    page.getByRole("alert").filter({ hasText: "Snapshot unavailable" }),
  ).toBeVisible();
  await expect(
    page.getByText("90071992547409.93 USD", { exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("link", { name: "Synthetic personal account", exact: true }),
  ).toHaveCount(0);
});
