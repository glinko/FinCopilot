import { test, expect, type Page } from "@playwright/test";

const tenant = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const personal = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee";

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", {
    data: { today: true, plan: true, modernAvailable: true },
  });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error(
        "Unexpected outbound request in synthetic Future preview",
      );
    }
    await route.continue();
  });
});
test.afterEach(async ({ request }) => {
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});
async function openFuture(page: Page) {
  await page.goto("/future");
  await page.getByLabel("Organization", { exact: true }).selectOption(tenant);
  await page.getByLabel("Workspace", { exact: true }).selectOption(personal);
  await expect(
    page.getByRole("heading", { name: "Safe to Spend · baseline estimate" }),
  ).toBeVisible();
}
function primary(page: Page) {
  return page.getByRole("region", {
    name: "Safe to Spend · baseline estimate",
    exact: true,
  });
}

test("Future keeps primary zero and early shortfall separate from confirmed future income in both modes", async ({
  page,
}) => {
  await openFuture(page);
  await expect(
    primary(page).getByText("0.00 USD", { exact: true }).first(),
  ).toBeVisible();
  await expect(
    primary(page).getByText("200.00 USD", { exact: true }),
  ).toBeVisible();
  await expect(
    primary(page).getByText("Primary estimate · excludes every future inflow"),
  ).toBeVisible();
  await expect(page.getByText("400.00 USD", { exact: true })).toHaveCount(0);
  const conditional = page.getByRole("checkbox", {
    name: "Request a separate result using confirmed future income",
  });
  await conditional.focus();
  await page.keyboard.press("Space");
  const income = page.getByRole("region", {
    name: "Separate conditional result",
  });
  await expect(income.getByText("400.00 USD", { exact: true })).toBeVisible();
  await expect(income.getByText("900.00 USD", { exact: true })).toBeVisible();
  await expect(income.getByText(/2026-12-11 · 1000.00 USD/)).toBeVisible();
  await primary(page).evaluate((node) =>
    node.setAttribute("data-plan-proof", "same-tree"),
  );
  await page.getByLabel("View", { exact: true }).selectOption("MODERN");
  await expect(page.locator(".app-frame")).toHaveClass(/presentation-modern/);
  await expect(primary(page)).toHaveAttribute("data-plan-proof", "same-tree");
  await expect(
    primary(page).getByText("0.00 USD", { exact: true }).first(),
  ).toBeVisible();
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.evaluate(() => scrollTo(0, 0));
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
      String(width),
    ).toBe(true);
    await page.screenshot({
      path: `../../artifacts/frontend/future-${width}-viewport.png`,
    });
    if (width <= 768) {
      await page.evaluate(() =>
        scrollTo(0, document.documentElement.scrollHeight),
      );
      const footer = page.locator(".main-footer a");
      const footerBox = await footer.boundingBox();
      const navigationBox = await page
        .locator(".modern-navigation")
        .boundingBox();
      expect(footerBox).not.toBeNull();
      expect(navigationBox).not.toBeNull();
      expect(footerBox!.y + footerBox!.height).toBeLessThanOrEqual(
        navigationBox!.y,
      );
      await footer.focus();
      await expect(footer).toBeFocused();
    }
  }
  await page.evaluate(() => {
    document.body.style.zoom = "2";
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await page.screenshot({
    path: "../../artifacts/frontend/future-200pct-viewport.png",
  });
  await page.evaluate(() => {
    document.body.style.zoom = "";
  });
  await page.setViewportSize({ width: 390, height: 900 });
  await primary(page).scrollIntoViewIfNeeded();
  await page.screenshot({
    path: "../../artifacts/frontend/future-estimate-390.png",
  });
});

test("Future renders server Example A without recalculating its estimate or daily average", async ({
  page,
}) => {
  await page.route("**/api/v1/analytics/owner/liquidity", async (route) => {
    const response = await route.fetch();
    const value = await response.json();
    const money = (amount_minor: string) => ({
      amount_minor,
      currency: "USD",
      currency_exponent: 2,
    });
    value.report.primary = {
      ...value.report.primary,
      estimate: money("74200"),
      daily_allowance: money("6745"),
      reserve_shortfall: money("0"),
      nominal_cash_shortfall: money("0"),
      minimum_headroom: money("74200"),
      minimum_cash: money("124200"),
      ending_cash: money("124200"),
    };
    await route.fulfill({ response, json: value });
  });
  await openFuture(page);
  await expect(
    primary(page).getByText("742.00 USD", { exact: true }).first(),
  ).toBeVisible();
  await expect(
    primary(page).getByText("67.45 USD", { exact: true }),
  ).toBeVisible();
});

test("unknown available cash withholds the estimate while a missing calendar stays explicitly unavailable", async ({
  page,
}) => {
  await page.route("**/api/v1/analytics/owner/plans/calendar", (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await page.route("**/api/v1/analytics/owner/liquidity", async (route) => {
    const response = await route.fetch();
    const value = await response.json();
    value.report.primary = null;
    value.report.conditional = null;
    value.report.starting_cash = null;
    value.report.readiness = "not_ready";
    value.report.missing_requirements = ["available_balance_unknown"];
    value.metric_readiness.status = "not_ready";
    await route.fulfill({ response, json: value });
  });
  await openFuture(page);
  await expect(
    primary(page).getByRole("heading", { name: "Estimate unavailable" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Calendar unavailable" }),
  ).toBeVisible();
  await expect(
    primary(page).getByText("0.00 USD", { exact: true }),
  ).toHaveCount(0);
  await expect(primary(page).getByText("Unknown", { exact: true })).toHaveCount(
    1,
  );
});

test("a denied current planning read clears the saved plan and prior cash assumptions", async ({
  page,
}) => {
  await openFuture(page);
  await expect(
    primary(page).getByText("500.00 USD", { exact: true }),
  ).toBeVisible();
  await page.route("**/api/v1/analytics/owner/plans/read", (route) =>
    route.fulfill({ status: 404, json: {} }),
  );
  await page.getByRole("button", { name: "Recheck current estimate" }).click();
  await expect(
    page.getByRole("heading", { name: "Planning access unavailable" }),
  ).toBeVisible();
  await expect(
    page.getByRole("combobox", { name: "Saved plan", exact: true }),
  ).toHaveCount(0);
  await expect(page.getByText("500.00 USD", { exact: true })).toHaveCount(0);
  await expect(
    page.getByText("Primary estimate · excludes every future inflow"),
  ).toHaveCount(0);
});
