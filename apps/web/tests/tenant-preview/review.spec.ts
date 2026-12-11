import { test, expect, type Page } from "@playwright/test";
import {
  installReviewFixture,
  REVIEW_TENANT,
  REVIEW_PERSONAL,
  REVIEW_PLAN,
  REVIEW_PAYMENT,
} from "./review-fixture";

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", {
    data: { today: true, plan: true, modernAvailable: true },
  });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error(
        "Unexpected outbound request in synthetic Review preview",
      );
    }
    await route.continue();
  });
});
test.afterEach(async ({ request }) => {
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});
async function openReview(page: Page) {
  await page.goto("/review");
  await page
    .getByRole("combobox", { name: "Organization", exact: true })
    .selectOption(REVIEW_TENANT);
  await page
    .getByRole("combobox", { name: "Workspace", exact: true })
    .selectOption(REVIEW_PERSONAL);
  await expect(
    page.getByRole("heading", { name: "Transaction relationships" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Review relationship 1" }),
  ).toBeVisible();
}
async function choosePlan(page: Page) {
  await page
    .getByRole("combobox", { name: "Commitment plan", exact: true })
    .selectOption(REVIEW_PLAN);
  await expect(
    page.getByRole("heading", { name: "bill · confirmed" }),
  ).toBeVisible();
}
async function assertReviewBounds(page: Page, label: string) {
  const geometry = await page.evaluate(() => ({
    viewport: innerWidth,
    scrollWidth: document.documentElement.scrollWidth,
    elements: Array.from(document.querySelectorAll("body *"))
      .flatMap((node) => {
        const rect = node.getBoundingClientRect();
        return rect.width > 0 && (rect.right > innerWidth + 1 || rect.left < -1)
          ? [
              {
                tag: node.tagName,
                class: (node.getAttribute("class") ?? "").slice(0, 160),
                left: Math.round(rect.left),
                right: Math.round(rect.right),
                width: Math.round(rect.width),
              },
            ]
          : [];
      })
      .slice(0, 20),
  }));
  if (geometry.scrollWidth > geometry.viewport + 1) {
    await page.screenshot({
      path: `../../artifacts/frontend/review-overflow-${label}.png`,
    });
    await test
      .info()
      .attach(`Review overflow geometry ${label}`, {
        body: JSON.stringify(geometry),
        contentType: "application/json",
      });
  }
  expect(
    geometry.scrollWidth <= geometry.viewport + 1,
    `${label} ${JSON.stringify(geometry)}`,
  ).toBe(true);
}

test("Review shares real decision surfaces across both presentations and remains keyboard accessible at its shipped sizes", async ({
  page,
}) => {
  test.setTimeout(90000); // Ten rendered captures plus both presentation switches.
  await installReviewFixture(page);
  await openReview(page);
  await choosePlan(page);
  await expect(
    page.getByText(/90071992547409.93 USD to 90071992547409.93 USD/),
  ).toBeVisible();
  const relationships = page.getByRole("region", {
    name: "Transaction relationships",
  });
  await relationships.evaluate((node) =>
    node.setAttribute("data-review-proof", "same-tree"),
  );
  for (const mode of ["CLASSIC", "MODERN"] as const) {
    await page.evaluate(() => {
      document.body.style.zoom = "";
    });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page
      .getByRole("combobox", { name: "View", exact: true })
      .selectOption(mode);
    if (mode === "MODERN") {
      await expect(page.locator(".app-frame")).toHaveClass(
        /presentation-modern/,
      );
      await expect(
        page
          .locator(".modern-navigation")
          .getByRole("link", { name: "Review" }),
      ).toBeVisible();
    } else
      await expect(page.locator(".app-frame")).not.toHaveClass(
        /presentation-modern/,
      );
    await expect(relationships).toHaveAttribute(
      "data-review-proof",
      "same-tree",
    );
    for (const width of [320, 390, 768, 1440]) {
      await page.evaluate(() => {
        document.body.style.zoom = "";
      });
      await page.setViewportSize({ width, height: 900 });
      await page.evaluate(() => scrollTo(0, 0));
      await assertReviewBounds(page, `${mode.toLowerCase()}-${width}`);
      if (width <= 390) {
        const table = page.getByRole("region", {
          name: "Transaction review table",
        });
        await table.evaluate((node) => {
          node.scrollLeft = 0;
        });
        await table.focus();
        await expect(table).toBeFocused();
        const overflows = await table.evaluate(
          (node) => node.scrollWidth > node.clientWidth,
        );
        await page.keyboard.press("ArrowRight");
        if (overflows)
          await expect
            .poll(() => table.evaluate((node) => node.scrollLeft))
            .toBeGreaterThan(0);
        await assertReviewBounds(
          page,
          `${mode.toLowerCase()}-${width}-keyboard`,
        );
      }
      const jump = page
        .getByRole("navigation", { name: "Review sections" })
        .getByRole("link", { name: "Commitments" });
      await jump.focus();
      await expect(jump).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(
        page.getByRole("button", { name: "Add commitment" }),
      ).toBeVisible();
      await page.screenshot({
        path: `../../artifacts/frontend/review-${mode.toLowerCase()}-${width}-viewport.png`,
        fullPage: true,
      });
    }
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.evaluate(() => {
      document.body.style.zoom = "2";
    });
    await assertReviewBounds(page, `${mode.toLowerCase()}-200pct`);
    await page.screenshot({
      path: `../../artifacts/frontend/review-${mode.toLowerCase()}-200pct-viewport.png`,
      fullPage: true,
    });
    await page.evaluate(() => {
      document.body.style.zoom = "";
    });
  }
});
test("equal-amount relationship suggestion remains unconfirmed until explicit review and protected rejection persists", async ({
  page,
}) => {
  const fixture = await installReviewFixture(page);
  await openReview(page);
  const section = page.getByRole("region", {
    name: "Transaction relationships",
  });
  await expect(
    section.getByText(/candidate · 90071992547409.93 USD/),
  ).toBeVisible();
  expect(fixture.relationshipWrites).toHaveLength(0);
  await page.getByRole("button", { name: "Review relationship 1" }).click();
  await expect(
    page.getByText("No heuristic match is auto-confirmed.", { exact: false }),
  ).toBeVisible();
  await expect(
    page.getByRole("combobox", { name: "Relationship decision", exact: true }),
  ).toHaveValue("rejected");
  await expect(
    page.getByRole("button", { name: "Save relationship decision" }),
  ).toBeDisabled();
  const confirmation = page.getByRole("checkbox", {
    name: "I reviewed the source facts and confirm this decision.",
  });
  await confirmation.focus();
  await page.keyboard.press("Space");
  await page
    .getByRole("button", { name: "Save relationship decision" })
    .click();
  await expect(
    section.getByText(/rejected · 90071992547409.93 USD/),
  ).toBeVisible();
  expect(fixture.relationshipWrites).toHaveLength(1);
  expect(fixture.relationshipWrites[0]).toMatchObject({
    confirmed: true,
    decision: {
      expected_revision: 1,
      state: "rejected",
      matched_amount_minor: "9007199254740993",
      confirmed: true,
    },
  });
  await page.reload();
  await expect(
    section.getByText(/rejected · 90071992547409.93 USD/),
  ).toBeVisible();
  expect(fixture.relationshipWrites).toHaveLength(1);
  await choosePlan(page);
  await page
    .getByRole("button", { name: "Review relationship 1", exact: true })
    .click();
  await page
    .getByRole("checkbox", {
      name: "I reviewed the source facts and confirm this decision.",
      exact: true,
    })
    .check();
  const relationshipSave = page.getByRole("button", {
    name: "Save relationship decision",
    exact: true,
  });
  await expect(relationshipSave).toBeEnabled();
  await page
    .getByRole("button", { name: "Review Synthetic Café", exact: true })
    .click();
  const details = page.getByRole("region", {
    name: "Transaction details",
    exact: true,
  });
  await expect(
    details.getByRole("combobox", { name: "Internal category", exact: true }),
  ).toBeEnabled();
  const bankFacts = await details.getByText(/^Bank amount:/).textContent();
  const sourceFacts = await details.getByText(/^Source amount:/).textContent();
  const previousReads = { ...fixture.reads };
  await details
    .getByRole("combobox", { name: "Internal category", exact: true })
    .selectOption("expenses.equipment");
  await details
    .getByRole("button", { name: "Save category", exact: true })
    .click();
  await expect.poll(() => fixture.categoryWrites.length).toBe(1);
  await expect(
    page.getByRole("button", {
      name: "Reload current relationship records",
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", {
      name: "Reload current recurring records",
      exact: true,
    }),
  ).toBeVisible();
  await expect(relationshipSave).toBeDisabled();
  await expect
    .poll(() => fixture.reads.calendar)
    .toBeGreaterThan(previousReads.calendar);
  await expect(details.getByText(/^Bank amount:/)).toHaveText(bankFacts!);
  await expect(details.getByText(/^Source amount:/)).toHaveText(sourceFacts!);
  await expect(
    details.getByText(/Effective category: Equipment \(user; confirmed\)/),
  ).toBeVisible();
  await page
    .getByRole("button", {
      name: "Reload current relationship records",
      exact: true,
    })
    .click();
  await page
    .getByRole("button", {
      name: "Reload current recurring records",
      exact: true,
    })
    .click();
  await expect
    .poll(() => fixture.reads.relationships)
    .toBeGreaterThan(previousReads.relationships);
  await expect
    .poll(() => fixture.reads.recurring)
    .toBeGreaterThan(previousReads.recurring);
  expect(fixture.relationshipWrites).toHaveLength(1);
  expect(fixture.categoryWrites[0]).toMatchObject({
    source_revision: 3,
    classification_revision: 0,
    category_revision: 1,
  });
});
test("a manually proposed financing relationship remains a candidate and requires a separate review decision", async ({
  page,
}) => {
  const fixture = await installReviewFixture(page);
  await openReview(page);
  await page.getByRole("button", { name: "Suggest a relationship" }).click();
  await page
    .getByRole("combobox", { name: "Relationship type", exact: true })
    .selectOption("financing");
  await page
    .getByRole("combobox", { name: "Source transaction", exact: true })
    .selectOption(REVIEW_PAYMENT);
  await page
    .getByLabel("Proposed matched amount (USD)", { exact: true })
    .fill("123.45");
  await page
    .getByRole("checkbox", {
      name: "Create a suggestion only. It still needs a separate review decision.",
    })
    .check();
  await page
    .getByRole("button", { name: "Create relationship suggestion" })
    .click();
  await expect(
    page
      .getByRole("region", { name: "Transaction relationships" })
      .getByText("candidate · 123.45 USD · revision 1"),
  ).toBeVisible();
  expect(fixture.proposals).toHaveLength(1);
  expect(fixture.proposals[0]).toMatchObject({
    confirmed: true,
    data: {
      source_id: REVIEW_PAYMENT,
      target_id: null,
      kind: "financing",
      matched_amount_minor: "12345",
    },
  });
  expect(fixture.relationshipWrites).toHaveLength(0);
});

test("captured recurring evidence requires explicit local refresh and confirming an exact override does not create a bill", async ({
  page,
}) => {
  const fixture = await installReviewFixture(page);
  fixture.captured = true;
  await openReview(page);
  await page
    .getByRole("button", { name: "Review pattern Synthetic monthly service" })
    .click();
  await expect(
    page.getByText(
      "The stored evidence needs a local refresh before this pattern can be confirmed. You can still pause, dismiss or end it explicitly.",
    ),
  ).toBeVisible();
  await expect(
    page.getByRole("combobox", { name: "Recurring decision", exact: true }),
  ).toBeEnabled();
  await expect(
    page.getByRole("option", {
      name: "Confirm recurring pattern",
      exact: true,
    }),
  ).toBeDisabled();
  for (const name of ["Pause", "Dismiss suggestion", "Mark ended"]) {
    await expect(page.getByRole("option", { name, exact: true })).toBeEnabled();
  }
  expect(fixture.seriesWrites).toHaveLength(0);
  await page
    .getByRole("button", { name: "Refresh local recurring evidence" })
    .click();
  await expect(
    page.getByText(
      "Local recurring evidence refreshed. Suggestions still require your decision.",
    ),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Review pattern Synthetic monthly service" })
    .click();
  await expect(
    page.getByRole("option", {
      name: "Confirm recurring pattern",
      exact: true,
    }),
  ).toBeEnabled();
  await page
    .getByRole("combobox", { name: "Recurring decision", exact: true })
    .selectOption("confirmed");
  await page
    .getByLabel("Amount override (USD)", { exact: true })
    .fill("90071992547409.93");
  await page
    .getByRole("checkbox", {
      name: "I confirm this recurring decision. It does not create or pay a bill.",
    })
    .check();
  await page.getByRole("button", { name: "Save recurring decision" }).click();
  await expect(
    page
      .getByRole("region", { name: "Recurring patterns" })
      .getByText("confirmed · monthly", { exact: true }),
  ).toBeVisible();
  expect(fixture.seriesWrites).toHaveLength(1);
  expect(fixture.seriesWrites[0]).toMatchObject({
    confirmed: true,
    decision: {
      amount_minor: "9007199254740993",
      state: "confirmed",
      expected_revision: 1,
      confirmed: true,
    },
  });
  expect(fixture.occurrenceWrites).toHaveLength(0);
});
test("commitment edit saves exact values then an explicit payment link remains pending with unverified cash reflection", async ({
  page,
}) => {
  const fixture = await installReviewFixture(page);
  await openReview(page);
  await choosePlan(page);
  await page.getByRole("button", { name: "Edit commitment" }).click();
  await page.getByLabel("Minimum amount (USD)", { exact: true }).fill("100.01");
  await page.getByLabel("Maximum amount (USD)", { exact: true }).fill("100.01");
  await page
    .getByRole("checkbox", {
      name: "I confirm this planning decision for this workspace.",
    })
    .check();
  await page.getByRole("button", { name: "Save commitment" }).click();
  await expect(page.getByText(/100.01 USD to 100.01 USD/)).toBeVisible();
  expect(fixture.occurrenceWrites).toHaveLength(1);
  expect(fixture.occurrenceWrites[0]).toMatchObject({
    confirmed: true,
    data: { amount: { minimum: { amount_minor: "10001" } } },
    decision: { expected_revision: 1 },
  });
  await page.getByRole("button", { name: "Review payment link" }).click();
  await page
    .getByRole("combobox", { name: "Stored payment", exact: true })
    .selectOption(REVIEW_PAYMENT);
  await page
    .getByRole("checkbox", {
      name: "I confirm this payment-link decision for this workspace.",
    })
    .check();
  await page.getByRole("button", { name: "Save payment link" }).click();
  await expect(
    page.getByRole("heading", { name: "bill · matched pending" }),
  ).toBeVisible();
  await expect(
    page.getByText(/Payment pending; cash reflection unverified/),
  ).toBeVisible();
  expect(fixture.settlementWrites).toHaveLength(1);
  expect(fixture.settlementWrites[0]).toMatchObject({
    confirmed: true,
    decision: {
      transaction_id: REVIEW_PAYMENT,
      source_revision: 3,
      expected_revision: 2,
    },
  });
});
test("conflicted commitment draft is retained and cannot be replayed from presentation switching", async ({
  page,
}) => {
  const fixture = await installReviewFixture(page);
  fixture.conflict = true;
  await openReview(page);
  await choosePlan(page);
  await page.getByRole("button", { name: "Edit commitment" }).click();
  await page.getByLabel("Minimum amount (USD)", { exact: true }).fill("100.01");
  await page
    .getByRole("checkbox", {
      name: "I confirm this planning decision for this workspace.",
    })
    .check();
  await page.getByRole("button", { name: "Save commitment" }).click();
  await expect(page.getByText(/The save result is unconfirmed/)).toBeVisible();
  await expect(
    page.getByLabel("Minimum amount (USD)", { exact: true }),
  ).toHaveValue("100.01");
  await expect(
    page.getByRole("button", { name: "Save commitment" }),
  ).toBeDisabled();
  expect(fixture.occurrenceWrites).toHaveLength(1);
  await page
    .getByRole("combobox", { name: "View", exact: true })
    .selectOption("MODERN");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByRole("button", { name: "Cancel switching" }).click();
  await expect(
    page.getByLabel("Minimum amount (USD)", { exact: true }),
  ).toHaveValue("100.01");
  expect(fixture.occurrenceWrites).toHaveLength(1);
});
test("missing server calendar remains explicitly unavailable and a denied source clears every prior review consumer", async ({
  page,
}) => {
  const fixture = await installReviewFixture(page);
  await page.route("**/api/v1/analytics/owner/plans/calendar", (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await openReview(page);
  await page
    .getByRole("combobox", { name: "Commitment plan", exact: true })
    .selectOption(REVIEW_PLAN);
  await expect(
    page.getByText(/Calendar unavailable. The server could not establish/),
  ).toBeVisible();
  await expect(page.getByText(/No recorded commitments/)).toHaveCount(0);
  await page
    .getByRole("button", { name: "Review Synthetic Café", exact: true })
    .click();
  await expect(
    page
      .getByRole("region", { name: "Transaction details", exact: true })
      .getByRole("heading", { name: "Synthetic Café", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("region", { name: "Transaction review table", exact: true }),
  ).toBeVisible();
  fixture.denied = true;
  await page
    .getByRole("button", { name: "Refresh local recurring evidence" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Review access unavailable" }),
  ).toBeVisible();
  await expect(page.getByText(/candidate · 90071992547409.93 USD/)).toHaveCount(
    0,
  );
  await expect(
    page.getByRole("combobox", { name: "Commitment plan", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("region", { name: "Transaction review table", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("region", { name: "Transaction details", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Review Synthetic Café", exact: true }),
  ).toHaveCount(0);
  await expect(page.getByText(/^Bank amount:/)).toHaveCount(0);
});
