import { test, expect, type Page } from "@playwright/test";
import {
  understandFixtures,
  understandReport,
  UNDERSTAND_BUSINESS,
  UNDERSTAND_OTHER_BUSINESS,
  UNDERSTAND_SOURCE,
  UNDERSTAND_PRIOR_SOURCE,
  UNDERSTAND_TENANT,
} from "./understand-fixtures";

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", {
    data: { contextDashboards: true, modernAvailable: true },
  });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error(
        "Unexpected outbound request in synthetic Understand preview",
      );
    }
    await route.continue();
  });
});

test.afterEach(async ({ request }) => {
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});

async function openUnderstand(page: Page, workspace = UNDERSTAND_BUSINESS) {
  await page.goto("/understand");
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption(UNDERSTAND_TENANT);
  await expect(page.getByLabel("Workspace", { exact: true })).toBeEnabled();
  await page.getByLabel("Workspace", { exact: true }).selectOption(workspace);
  await expect(page.getByLabel("Workspace", { exact: true })).toHaveValue(
    workspace,
  );
}

const chart = (page: Page) =>
  page.getByRole("group", {
    name: "Observed category spending · USD",
    exact: true,
  });
const exactTable = (page: Page) =>
  page.getByRole("table", {
    name: "Exact category spending values · USD",
    exact: true,
  });

test("chart, accessible table and keyboard drill-down keep the same exact source proof at all supported sizes", async ({
  page,
}) => {
  const fixture = await understandFixtures(page);
  await openUnderstand(page);
  await expect(
    page.getByRole("heading", {
      name: "Income, spending & cash flow",
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    chart(page).getByText("100.00 USD", { exact: true }),
  ).toBeVisible();
  await expect(
    exactTable(page).getByRole("row", { name: /Synthetic category/ }),
  ).toContainText("100.00 USD");
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
      String(width),
    ).toBe(true);
    if (width === 320 || width === 390) {
      const amounts = await page
        .locator(".understand-table-wrap td")
        .evaluateAll((cells) =>
          cells
            .filter((cell) =>
              /^[−-]?\d+(?:\.\d+)? (?:USD|EUR)$/.test(
                cell.textContent?.trim() ?? "",
              ),
            )
            .map((cell) => {
              const range = document.createRange();
              range.selectNodeContents(cell);
              return {
                whiteSpace: getComputedStyle(cell).whiteSpace,
                lines: range.getClientRects().length,
              };
            }),
        );
      expect(amounts.length).toBeGreaterThan(0);
      expect(
        amounts.every(
          (amount) => amount.whiteSpace === "nowrap" && amount.lines === 1,
        ),
        String(width),
      ).toBe(true);
      const scroll = page.getByRole("region", {
        name: "Cash movement table · USD",
        exact: true,
      });
      expect(
        await scroll.evaluate(
          (element) => element.scrollWidth > element.clientWidth,
        ),
      ).toBe(true);
      await scroll.focus();
      await page.keyboard.press("ArrowRight");
      await expect
        .poll(() => scroll.evaluate((element) => element.scrollLeft))
        .toBeGreaterThan(0);
      await scroll.evaluate((element) => {
        element.scrollLeft = 0;
        (element as HTMLElement).blur();
      });
    }
    await page.screenshot({
      path: `../../artifacts/frontend/understand-${width}.png`,
      fullPage: true,
    });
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
    path: "../../artifacts/frontend/understand-200pct.png",
    fullPage: true,
  });
  await page.evaluate(() => {
    document.body.style.zoom = "";
  });
  const trigger = chart(page).getByRole("button", {
    name: "Synthetic category",
    exact: true,
  });
  await trigger.focus();
  await page.keyboard.press("Enter");
  const heading = page.getByRole("heading", {
    name: "Synthetic category · Contribution evidence",
    exact: true,
  });
  await expect(heading).toBeFocused();
  const evidence = page.getByRole("region", {
    name: "Synthetic category · Contribution evidence",
    exact: true,
  });
  await expect(
    evidence.getByText("Suggestion or unknown · provider", { exact: false }),
  ).toBeVisible();
  await expect(
    evidence.getByText("Bank/source facts", { exact: true }),
  ).toBeVisible();
  await expect(
    evidence.getByText("Interpretation & provenance", { exact: true }),
  ).toBeVisible();
  await expect(
    evidence.getByText(/They are not summed again here/),
  ).toBeVisible();
  expect(fixture.evidence.at(-1)).toMatchObject({
    source_revision: UNDERSTAND_SOURCE,
    transaction_ids: ["71717171-7171-4171-8171-717171717171"],
  });
  expect(fixture.evidence.at(-1)?.query).toEqual(fixture.reports.at(-1));
  await evidence
    .getByRole("button", { name: "Close evidence", exact: true })
    .click();
  await expect(trigger).toBeFocused();
});

test("equal elapsed comparisons preserve undefined zero-baseline percentage and incomplete-history qualification", async ({
  page,
}) => {
  const fixture = await understandFixtures(page);
  await openUnderstand(page);
  await expect(chart(page)).toBeVisible();
  await page
    .getByRole("button", { name: "Compare periods", exact: true })
    .click();
  const comparison = page.getByRole("region", {
    name: "Compare observed periods",
    exact: true,
  });
  const table = comparison.getByRole("table", {
    name: "Period changes · USD",
    exact: true,
  });
  const zero = table.getByRole("row", { name: /net spending/ });
  await expect(zero).toContainText("100.00 USD");
  await expect(zero).toContainText("Undefined");
  await expect(zero).toContainText("Comparable");
  const partial = table.getByRole("row", { name: /economic income/ });
  await expect(partial).toContainText("Not comparable");
  await expect(partial).toContainText("Unknown");
  await comparison
    .getByRole("combobox", { name: "Comparison", exact: true })
    .selectOption("month_to_date");
  await comparison
    .getByRole("button", { name: "Compare periods", exact: true })
    .click();
  await expect.poll(() => fixture.comparisons.length).toBeGreaterThan(1);
  await expect
    .poll(() => fixture.comparisons.at(-1)?.previous_start.slice(-2))
    .toBe("01");
  const selected = fixture.comparisons.at(-1)!;
  expect(selected.query.start.endsWith("-01")).toBe(true);
  expect(selected.mode).toBe("equal_elapsed");
  expect(
    Date.parse(selected.query.end_exclusive) - Date.parse(selected.query.start),
  ).toBe(
    Date.parse(selected.previous_end_exclusive) -
      Date.parse(selected.previous_start),
  );
  await expect(
    comparison.getByText(/Uses the common elapsed calendar days/),
  ).toBeVisible();
});

test("comparison contributors replay distinct current and previous source windows and invalidate stale previous evidence", async ({
  page,
}) => {
  const fixture = await understandFixtures(page);
  await openUnderstand(page);
  await expect(chart(page)).toBeVisible();
  await page
    .getByRole("button", { name: "Compare periods", exact: true })
    .click();
  const comparison = page.getByRole("region", {
    name: "Compare observed periods",
    exact: true,
  });
  await comparison
    .getByText("Merchant and category contributions to changes", {
      exact: true,
    })
    .click();
  const currentButton = comparison.getByRole("button", {
    name: "View current category Synthetic category evidence",
    exact: true,
  });
  const previousButton = comparison.getByRole("button", {
    name: "View previous category Synthetic category evidence",
    exact: true,
  });
  await currentButton.click();
  const currentEvidence = comparison.getByRole("region", {
    name: "Current category Synthetic category · Contribution evidence",
    exact: true,
  });
  await expect(
    currentEvidence.getByText("Bank/source facts", { exact: true }),
  ).toBeVisible();
  expect(fixture.evidence.at(-1)?.source_revision).toBe(UNDERSTAND_SOURCE);
  expect(fixture.evidence.at(-1)?.query).toEqual(
    fixture.comparisons.at(-1)?.query,
  );
  await currentEvidence
    .getByRole("button", { name: "Close evidence", exact: true })
    .click();
  await previousButton.click();
  const previousEvidence = comparison.getByRole("region", {
    name: "Previous category Synthetic category · Contribution evidence",
    exact: true,
  });
  await expect(
    previousEvidence.getByText("−60.00 USD", { exact: true }).first(),
  ).toBeVisible();
  const previous = fixture.evidence.at(-1)!;
  const compared = fixture.comparisons.at(-1)!;
  expect(previous.source_revision).toBe(UNDERSTAND_PRIOR_SOURCE);
  expect(previous.query.start).toBe(compared.previous_start);
  expect(previous.query.end_exclusive).toBe(compared.previous_end_exclusive);
  expect(previous.query.account_ids).toEqual([
    "42424242-4242-4242-8242-424242424242",
  ]);
  expect(compared.query.account_ids).toBeNull();
  await previousEvidence
    .getByRole("button", { name: "Close evidence", exact: true })
    .click();
  fixture.evidenceStatus = 409;
  await previousButton.click();
  await expect(
    comparison.getByRole("button", { name: "Retry comparison", exact: true }),
  ).toBeVisible();
  await expect(
    comparison.getByRole("table", {
      name: "Period changes · USD",
      exact: true,
    }),
  ).toHaveCount(0);
  await expect(previousEvidence).toHaveCount(0);
});

test("a source-revision conflict removes both the stale report and its contribution drawer until explicit reload", async ({
  page,
}) => {
  const fixture = await understandFixtures(page);
  await openUnderstand(page);
  await expect(chart(page)).toBeVisible();
  fixture.evidenceStatus = 409;
  await chart(page)
    .getByRole("button", { name: "Synthetic category", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Reload report", exact: true }),
  ).toBeVisible();
  await expect(chart(page)).toHaveCount(0);
  await expect(exactTable(page)).toHaveCount(0);
  await expect(
    page.getByRole("region", {
      name: "Synthetic category · Contribution evidence",
      exact: true,
    }),
  ).toHaveCount(0);
  fixture.evidenceStatus = 200;
  await page
    .getByRole("button", { name: "Reload report", exact: true })
    .click();
  await expect(chart(page)).toBeVisible();
});

test("a late response from Business A cannot replace the current Business B report", async ({
  page,
}) => {
  await understandFixtures(page);
  const held: { release?: () => Promise<void> } = {};
  await page.route("**/api/v1/analytics/owner/cashflow", async (route) => {
    const query = route.request().postDataJSON().query;
    if (!held.release && query.workspace_ids[0] === UNDERSTAND_BUSINESS) {
      const old = understandReport(query);
      old.income.groups[0].spending.buckets.forEach((bucket) => {
        bucket.key = "Prior-scope category";
      });
      held.release = async () => {
        try {
          await route.fulfill({ json: old });
        } catch (error) {
          if (!/abort|cancel/i.test(route.request().failure()?.errorText ?? ""))
            throw error;
        }
      };
    } else await route.fallback();
  });
  await openUnderstand(page);
  await expect.poll(() => !!held.release).toBe(true);
  await page
    .getByLabel("Workspace", { exact: true })
    .selectOption(UNDERSTAND_OTHER_BUSINESS);
  await expect(chart(page)).toBeVisible();
  await held.release!();
  await expect(
    page.getByText("Prior-scope category", { exact: true }),
  ).toHaveCount(0);
  await expect(page.getByLabel("Workspace", { exact: true })).toHaveValue(
    UNDERSTAND_OTHER_BUSINESS,
  );
  await expect(
    chart(page).getByRole("button", {
      name: "Synthetic category",
      exact: true,
    }),
  ).toBeVisible();
});

test("server history search, cursor paging and details preserve source versus interpretation and clear on denial", async ({
  page,
}) => {
  const fixture = await understandFixtures(page);
  await openUnderstand(page);
  await expect(chart(page)).toBeVisible();
  await page
    .getByRole("button", { name: "Search stored history", exact: true })
    .click();
  const history = page.getByRole("region", {
    name: "Stored transactions",
    exact: true,
  });
  await expect(
    history.getByRole("button", { name: "Next window", exact: true }),
  ).toBeEnabled();
  await history
    .getByRole("button", { name: "Next window", exact: true })
    .click();
  await expect
    .poll(() =>
      fixture.history.some((query) => new URLSearchParams(query).has("cursor")),
    )
    .toBe(true);
  await history
    .getByRole("button", { name: "First window", exact: true })
    .click();
  await history
    .getByLabel("Merchant search", { exact: true })
    .fill("not found");
  await history
    .getByRole("button", { name: "Apply filters", exact: true })
    .click();
  await expect(
    history.getByText("No matching transactions in this window.", {
      exact: true,
    }),
  ).toBeVisible();
  expect(new URLSearchParams(fixture.history.at(-1)).get("search")).toBe(
    "not found",
  );
  await history
    .getByLabel("Merchant search", { exact: true })
    .fill("Synthetic evidence merchant");
  await history
    .getByRole("button", { name: "Apply filters", exact: true })
    .click();
  await history
    .getByRole("button", {
      name: "Review Synthetic evidence merchant",
      exact: true,
    })
    .click();
  const details = page.getByRole("region", {
    name: "Transaction details",
    exact: true,
  });
  await expect(
    details.getByText(/Original bank category: Source category/),
  ).toBeVisible();
  await expect(details.getByText(/Bank facts are read-only/)).toBeVisible();
  await expect(
    details.getByText(/Purpose: unknown · unconfirmed/),
  ).toBeVisible();
  fixture.financialStatus = 404;
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(
    history.getByText(/History unavailable|unavailable.*permissions/i),
  ).toBeVisible();
  await expect(
    page.getByText(/Original bank category: Source category/),
  ).toHaveCount(0);
});

test("Modern and Classic retain the same mounted financial table, exact amounts and canonical route", async ({
  page,
}) => {
  await understandFixtures(page);
  await openUnderstand(page, "unified");
  await expect(chart(page)).toBeVisible();
  await exactTable(page).evaluate((node) =>
    node.setAttribute("data-parity-proof", "same-node"),
  );
  const before = await exactTable(page).innerText();
  await page.getByLabel("View", { exact: true }).selectOption("MODERN");
  await expect(page.locator(".app-frame")).toHaveClass(/presentation-modern/);
  await expect(exactTable(page)).toHaveAttribute(
    "data-parity-proof",
    "same-node",
  );
  expect(await exactTable(page).innerText()).toBe(before);
  expect(new URL(page.url()).pathname).toBe("/understand");
  await page.getByLabel("View", { exact: true }).selectOption("CLASSIC");
  await expect(page.locator(".app-frame")).not.toHaveClass(
    /presentation-modern/,
  );
  await expect(exactTable(page)).toHaveAttribute(
    "data-parity-proof",
    "same-node",
  );
});

test("recipient chart evidence remains within deduplicated permitted portions and disappears on revocation", async ({
  page,
  request,
}) => {
  await request.post("/api/v1/_fixture", {
    data: {
      contextDashboards: true,
      recipientOnly: true,
      recipientMode: "duplicate",
      modernAvailable: true,
    },
  });
  await page.goto("/business-shares?business=" + UNDERSTAND_BUSINESS);
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption(UNDERSTAND_TENANT);
  const activity = page.getByRole("region", {
    name: "Granted business activity",
    exact: true,
  });
  await expect(
    activity.getByText("150.00 USD", { exact: true }).first(),
  ).toBeVisible();
  const portions = activity.getByRole("group", {
    name: "Granted portions chart · USD",
    exact: true,
  });
  await portions
    .getByRole("button", { name: "2026-12-03 · Granted client A", exact: true })
    .click();
  const evidence = activity.getByRole("region", {
    name: "Selected granted contribution evidence",
    exact: true,
  });
  await expect(evidence).toBeVisible();
  await expect(
    evidence.getByText(
      /Bank accounts, original amounts, personal remainders and categories are outside/,
    ),
  ).toBeVisible();
  await expect(evidence.getByRole("link")).toHaveCount(1);
  await expect(
    activity.getByRole("columnheader", {
      name: /category|source account|original amount|balance/i,
    }),
  ).toHaveCount(0);
  // The fixture's PATCH control supports delay only. Model the actual revoked
  // read results without resetting the selected session/tenant fixture.
  await page.route("**/api/v1/business-projections?*", (route) =>
    route.fulfill({ json: { items: [], next_offset: null } }),
  );
  await page.route("**/api/v1/analytics/recipient/**", (route) =>
    route.fulfill({ status: 404, json: {} }),
  );
  const refreshed = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/business-projections" &&
      response.status() === 200,
  );
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await refreshed;
  await expect(activity.getByText("150.00 USD", { exact: true })).toHaveCount(
    0,
  );
  await expect(
    page.getByRole("region", {
      name: "Selected granted contribution evidence",
      exact: true,
    }),
  ).toHaveCount(0);
});
