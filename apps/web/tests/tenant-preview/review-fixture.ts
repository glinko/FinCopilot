import { expect, type Page } from "@playwright/test";
import { series, relationship } from "../review-fixtures";
import { occurrence, payment } from "../review-commitment-fixtures";

export const REVIEW_TENANT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
export const REVIEW_PERSONAL = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee";
export const REVIEW_ACCOUNT = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
export const REVIEW_PLAN = "dddddddd-dddd-4ddd-8ddd-dddddddddddd";
export const REVIEW_OCCURRENCE = "77777777-7777-4777-8777-777777777777";
export const REVIEW_PAYMENT = "88888888-8888-4888-8888-888888888888";
const proof = "a".repeat(64);

// Explicit UI contract fixtures only. They do not establish financial matching,
// authorization/RLS, current-source race correctness or hosted provider support.
// Separate actual API/PostgreSQL tests exercise those accepted contracts.
export async function installReviewFixture(page: Page) {
  const initial = occurrence();
  initial.id = REVIEW_OCCURRENCE;
  initial.tenant_id = REVIEW_TENANT;
  initial.workspace_id = REVIEW_PERSONAL;
  initial.plan_id = REVIEW_PLAN;
  initial.account_id = REVIEW_ACCOUNT;
  const state = {
    relationship: relationship(),
    series: series(),
    occurrences: [initial],
    relationshipWrites: [] as Record<string, unknown>[],
    seriesWrites: [] as Record<string, unknown>[],
    occurrenceWrites: [] as Record<string, unknown>[],
    settlementWrites: [] as Record<string, unknown>[],
    proposals: [] as Record<string, unknown>[],
    categoryWrites: [] as Record<string, unknown>[],
    category: payment().category,
    categoryRevision: payment().category_revision,
    reads: { relationships: 0, recurring: 0, calendar: 0 },
    captured: true,
    denied: false,
    conflict: false,
  };
  const row = (workspace: string) => ({
    ...state.relationship,
    tenant_id: REVIEW_TENANT,
    workspace_id: workspace,
    target_workspace_id: workspace,
    source_id: state.proposals.length
      ? state.relationship.source_id
      : REVIEW_PAYMENT,
    target_id: state.proposals.length
      ? state.relationship.target_id
      : REVIEW_ACCOUNT,
  });
  const recurring = (workspace: string) => {
    const value = structuredClone(state.series);
    value.tenant_id = REVIEW_TENANT;
    value.workspace_id = workspace;
    value.account_id = REVIEW_ACCOUNT;
    if ("merchant" in value.candidate) {
      value.candidate.workspace_id = workspace;
      value.candidate.account_id = REVIEW_ACCOUNT;
      value.candidate.delivery = state.captured
        ? "captured_requires_refresh"
        : null;
    }
    return value;
  };
  const stored = (workspace: string) => {
    const value = payment();
    value.transaction.id = REVIEW_PAYMENT;
    value.transaction.tenant_id = REVIEW_TENANT;
    value.transaction.source_workspace_id = workspace;
    value.transaction.account_id = REVIEW_ACCOUNT;
    value.category = structuredClone(state.category);
    value.category_revision = state.categoryRevision;
    return value;
  };
  await page.route("**/api/v1/financial/**", async (route) => {
    const request = route.request(),
      url = new URL(request.url()),
      workspace = url.searchParams.getAll("workspace_id")[0] ?? REVIEW_PERSONAL;
    expect(request.headers()["x-tenant-id"]).toBe(REVIEW_TENANT);
    if (url.pathname === "/api/v1/financial/categories") {
      await route.fulfill({
        json: {
          version: 1,
          categories: [
            {
              code: "uncategorized",
              parent: "activity",
              label: "Uncategorized",
            },
            { code: "food", parent: "expenses", label: "Food" },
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
    if (
      url.pathname === `/api/v1/financial/transactions/${REVIEW_PAYMENT}` &&
      request.method() === "GET"
    ) {
      await route.fulfill({ json: stored(workspace) });
      return;
    }
    if (
      url.pathname ===
        `/api/v1/financial/transactions/${REVIEW_PAYMENT}/history` &&
      request.method() === "GET"
    ) {
      await route.fulfill({
        json: {
          tenant_id: REVIEW_TENANT,
          items: [],
          offset: 0,
          has_more: false,
        },
      });
      return;
    }
    if (
      url.pathname ===
        `/api/v1/financial/transactions/${REVIEW_PAYMENT}/category` &&
      request.method() === "POST"
    ) {
      const body = request.postDataJSON();
      expect(request.headers()["x-csrf-token"]).toMatch(/^[a-f0-9]{64}$/);
      expect(body).toMatchObject({
        source_revision: 3,
        classification_revision: 0,
        category_revision: state.categoryRevision,
        category_code: "expenses.equipment",
      });
      expect(Object.keys(body).sort()).toEqual([
        "category_code",
        "category_revision",
        "classification_revision",
        "request_id",
        "source_revision",
      ]);
      state.categoryWrites.push(body);
      state.categoryRevision = (state.categoryRevision ?? 0) + 1;
      state.category = {
        ...state.category,
        code: "expenses.equipment",
        label: "Equipment",
        confirmed: true,
        needs_review: false,
        source: "user",
        state: "confirmed",
      };
      await route.fulfill({ json: stored(workspace) });
      return;
    }
    if (
      url.pathname !== "/api/v1/financial/transactions" ||
      request.method() !== "GET"
    ) {
      await route.fallback();
      return;
    }
    await route.fulfill({
      status: 200,
      json: {
        tenant_id: REVIEW_TENANT,
        items: [stored(workspace)],
        scanned: 1,
        provider_calls: 0,
        next_cursor: null,
        coverage: "bounded_local_window",
      },
    });
  });
  await page.route("**/api/v1/analytics/owner/**", async (route) => {
    const path = new URL(route.request().url()).pathname,
      suffix = path.split("/owner/")[1];
    if (
      !suffix.startsWith("relationships/") &&
      !suffix.startsWith("recurring/") &&
      !suffix.startsWith("occurrences/") &&
      suffix !== "plans/calendar"
    ) {
      await route.fallback();
      return;
    }
    const request = route.request(),
      body = request.postDataJSON(),
      workspace = body.query.workspace_ids[0];
    expect(request.method()).toBe("POST");
    expect(request.headers()["x-tenant-id"]).toBe(REVIEW_TENANT);
    expect(request.headers()["x-csrf-token"]).toMatch(/^[a-f0-9]{64}$/);
    if (state.denied) {
      await route.fulfill({ status: 404, json: {} });
      return;
    }
    const envelope = { scope_key: proof, authority_revision: proof };
    if (suffix.startsWith("recurring/"))
      expect(body.query.basis).toBe("account_activity");
    if (suffix === "relationships/prepare") {
      await route.fulfill({
        json: {
          source_id: body.source_id,
          target_id: body.target_id,
          evidence_revision: proof,
          ...envelope,
        },
      });
      return;
    }
    if (suffix === "relationships/propose") {
      state.proposals.push(body);
      state.relationship = {
        ...state.relationship,
        ...body.data,
        id: "62626262-6262-4262-8262-626262626262",
        state: "candidate",
        revision: 1,
      };
      await route.fulfill({
        json: {
          relationship: {
            ...row(workspace),
            source_id: body.data.source_id,
            target_id: body.data.target_id,
            target_workspace_id: body.data.target_id ? workspace : null,
          },
          ...envelope,
        },
      });
      return;
    }
    if (suffix === "relationships/page") {
      state.reads.relationships++;
      await route.fulfill({
        json: {
          items: [row(workspace)],
          next_cursor: null,
          coverage: "bounded_local_window",
          ...envelope,
        },
      });
      return;
    }
    if (suffix === "relationships/read") {
      await route.fulfill({
        json: { relationship: row(workspace), ...envelope },
      });
      return;
    }
    if (suffix === "relationships/review") {
      state.relationshipWrites.push(body);
      if (state.conflict) {
        await route.fulfill({ status: 409, json: {} });
        return;
      }
      state.relationship = {
        ...state.relationship,
        state: body.decision.state,
        revision: state.relationship.revision + 1,
        matched_amount_minor: body.decision.matched_amount_minor,
      };
      await route.fulfill({
        json: { relationship: row(workspace), ...envelope },
      });
      return;
    }
    if (suffix === "recurring/page") {
      state.reads.recurring++;
      await route.fulfill({
        json: { items: [recurring(workspace)], next_cursor: null },
      });
      return;
    }
    if (suffix === "recurring/read") {
      await route.fulfill({ json: recurring(workspace) });
      return;
    }
    if (suffix === "recurring/history") {
      await route.fulfill({
        json: {
          items: [],
          next_revision: null,
          coverage: state.captured
            ? "captured_requires_refresh"
            : "current_authorized",
        },
      });
      return;
    }
    if (suffix === "recurring/refresh") {
      const fresh = recurring(workspace);
      // SQL recurring_read retains this delivery label even in the detector's
      // response. Freshness comes from the explicit refresh action and its
      // matching IDs/revisions/evidence, never from dropping the label.
      if ("merchant" in fresh.candidate)
        expect(fresh.candidate.delivery).toBe("captured_requires_refresh");
      await route.fulfill({
        json: {
          items: [fresh],
          ...envelope,
          revision: proof,
          evaluated_at: "2026-12-11T10:00:00Z",
          truncated: false,
          ignored_transaction_ids: [],
          warnings: [],
          method_version: "explicit-ui-test-only",
        },
      });
      return;
    }
    if (suffix === "recurring/review") {
      state.seriesWrites.push(body);
      if (state.conflict) {
        await route.fulfill({ status: 409, json: {} });
        return;
      }
      state.series = {
        ...state.series,
        state: body.decision.state,
        effective_state: body.decision.state,
        revision: state.series.revision + 1,
        override: {
          cadence: body.decision.cadence,
          amount_minor: body.decision.amount_minor,
          expected_start: body.decision.expected_start,
          expected_end: body.decision.expected_end,
        },
      };
      await route.fulfill({ json: recurring(workspace) });
      return;
    }
    if (suffix === "plans/calendar") {
      state.reads.calendar++;
      const response = await route.fetch(),
        value = await response.json();
      value.items = state.occurrences.map((item) => ({
        ...item,
        workspace_id: workspace,
      }));
      value.prepared.calendar = value.items.map((item: typeof initial) => ({
        occurrence: {
          id: item.id,
          account_id: item.account_id,
          kind: item.kind,
          amount: item.amount,
          due: item.due,
          state: item.effective_state,
          origin: item.origin,
          series_id: item.series_id ?? null,
        },
        presentation:
          item.effective_state === "matched_pending"
            ? "matched_pending"
            : item.effective_state === "settled"
              ? "settled"
              : "confirmed_upcoming",
      }));
      await route.fulfill({ response, json: value });
      return;
    }
    if (suffix === "occurrences/read") {
      const value = state.occurrences.find((item) => item.id === body.id);
      await route.fulfill({
        status: value ? 200 : 404,
        json: value ? { ...value, workspace_id: workspace } : {},
      });
      return;
    }
    if (suffix === "occurrences/write") {
      state.occurrenceWrites.push(body);
      if (state.conflict) {
        await route.fulfill({ status: 409, json: {} });
        return;
      }
      const old = state.occurrences.find((item) => item.id === body.data.id),
        value = {
          ...initial,
          ...body.data,
          workspace_id: workspace,
          revision: (old?.revision ?? 0) + 1,
          effective_state: body.data.state,
          settlement: null,
          settlement_id: null,
        };
      state.occurrences = state.occurrences.filter(
        (item) => item.id !== value.id,
      );
      state.occurrences.push(value);
      await route.fulfill({ json: value });
      return;
    }
    if (suffix === "occurrences/settle") {
      state.settlementWrites.push(body);
      if (state.conflict) {
        await route.fulfill({ status: 409, json: {} });
        return;
      }
      const old = state.occurrences.find((item) => item.id === body.id)!;
      const value = {
        ...old,
        workspace_id: workspace,
        revision: old.revision + 1,
        effective_state: "matched_pending" as const,
        settlement_id: body.decision.transaction_id,
        settlement: {
          transaction_id: body.decision.transaction_id,
          source_revision: body.decision.source_revision,
          status: "pending" as const,
          cash_reflection: "unverified" as const,
        },
      };
      state.occurrences = state.occurrences.map((item) =>
        item.id === old.id ? value : item,
      );
      await route.fulfill({ json: value });
      return;
    }
    throw new Error("Unexpected new Review fixture operation: " + suffix);
  });
  return state;
}
