import { expect, type Page } from "@playwright/test";
import type { components } from "@fincopilot/api-client";

type Query = components["schemas"]["AnalyticsQuery"];
type RecordView = components["schemas"]["FinancialRecord"];
export const UNDERSTAND_TENANT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
export const UNDERSTAND_BUSINESS = "20202020-2020-4020-8020-202020202020";
export const UNDERSTAND_OTHER_BUSINESS = "30303030-3030-4030-8030-303030303030";
export const UNDERSTAND_SOURCE = "c".repeat(64);
export const UNDERSTAND_PRIOR_SOURCE = "d".repeat(64);
export const UNDERSTAND_PRIOR_SCOPE = "b".repeat(64);
const expense = "71717171-7171-4171-8171-717171717171";
const income = "72727272-7272-4272-8272-727272727272";
const priorExpense = "73737373-7373-4373-8373-737373737373";
const account = "42424242-4242-4242-8242-424242424242";
const money = (amount_minor: string, currency = "USD") => ({
  amount_minor,
  currency,
  currency_exponent: 2,
});

// These are explicit UI contract fixtures, not an independent implementation of
// financial calculations or proof of API/RLS/provider behavior. Real PostgreSQL
// tests exercise source-revision replay separately.
export function understandReport(query: Query) {
  const currency = query.currency ?? "USD";
  const metric = (id: string, amount: string, ids: string[]) => ({
    metric_id: id,
    basis: query.basis,
    observed: money(amount, currency),
    complete: null,
    status: "not_ready",
    missing_requirements: ["complete_selected_period"],
    warnings: [],
    transaction_ids: ids,
    comparison_eligible: false,
  });
  const amounts = {
    gross: money("10000", currency),
    refunds: money("0", currency),
    net: money("10000", currency),
    transaction_count: 1,
    allocation_count: 0,
    purchase_count: 1,
    refund_count: 0,
    typical_gross: null,
    transaction_ids: [expense],
  };
  const flowRequest = {
    start: query.start,
    end_exclusive: query.end_exclusive,
    basis: query.basis,
    period: "month",
    purpose_workspaces: null,
    purposes: null,
  };
  const spending = {
    currency,
    currency_exponent: 2,
    status: "not_ready",
    observed: amounts,
    complete: null,
    buckets: (["category", "merchant", "period"] as const).map((dimension) => ({
      dimension,
      key:
        dimension === "category"
          ? "Synthetic category"
          : dimension === "merchant"
            ? "Synthetic evidence merchant"
            : query.start,
      amounts,
      unresolved: null,
      workspace_id: null,
      purpose: null,
      start: null,
      end_exclusive: null,
    })),
    unresolved: null,
    pending: null,
    warnings: [],
    missing_requirements: ["complete_selected_period"],
    comparison_eligible: false,
    coverage: "observed_subset",
  };
  return {
    scope_key: UNDERSTAND_SOURCE,
    authority_revision: UNDERSTAND_SOURCE,
    source_revision: UNDERSTAND_SOURCE,
    revision: "a".repeat(64),
    evaluated_at: "2026-12-10T10:00:00Z",
    rule_version: "ui-contract-only-v1",
    income: {
      request: flowRequest,
      rule_version: "ui-contract-only-v1",
      groups: [
        {
          currency,
          currency_exponent: 2,
          income: metric("economic_income", "200000", [income]),
          economic_surplus: metric("economic_surplus", "190000", [
            income,
            expense,
          ]),
          spending,
          sources: [
            {
              key: "synthetic-salary",
              workspace_id: query.workspace_ids[0],
              account_id: query.account_ids?.[0] ?? account,
              merchant: "Synthetic salary",
              kind: "salary",
              category_code: "income.salary",
              amount: money("200000", currency),
              transaction_count: 1,
              allocation_count: 0,
              observed_dates: [query.start],
              interval_days: [],
              minimum: money("200000", currency),
              maximum: money("200000", currency),
              mean: {
                numerator: "200000",
                denominator: "1",
                unit: "minor",
                currency,
                currency_exponent: 2,
              },
              variance: {
                numerator: "0",
                denominator: "1",
                unit: "minor_squared",
                currency,
                currency_exponent: 2,
              },
              amount_varies: false,
              interval_varies: false,
              transaction_ids: [income],
            },
          ],
          unresolved: null,
          pending: null,
          warnings: [],
          missing_requirements: ["complete_selected_period"],
        },
      ],
    },
    cash: {
      request: {
        start: query.start,
        end_exclusive: query.end_exclusive,
        period: "month",
      },
      rule_version: "ui-contract-only-v1",
      groups: [
        {
          currency,
          currency_exponent: 2,
          inflows: metric("cash_inflows", "200000", [income]),
          outflows: metric("cash_outflows", "10000", [expense]),
          net: metric("net_cash_movement", "190000", [income, expense]),
          financing_inflows: metric("financing_inflows", "0", []),
          financing_outflows: metric("financing_outflows", "0", []),
          cross_context_transfers: metric("cross_context_transfers", "0", []),
          transfer_activity: null,
          unresolved: null,
          pending: null,
          accounts: [],
          workspaces: [],
          cross_context_legs: [],
          warnings: [],
          missing_requirements: ["complete_selected_period"],
          periods: [
            {
              key: query.start,
              account_id: null,
              workspace_id: null,
              start: query.start,
              end_exclusive: query.end_exclusive,
              inflows: money("200000", currency),
              outflows: money("10000", currency),
              net: money("190000", currency),
              financing_inflows: money("0", currency),
              financing_outflows: money("0", currency),
              transaction_count: 2,
              transaction_ids: [income, expense],
            },
          ],
        },
      ],
    },
  };
}

function record(query: Query, identity = expense): RecordView {
  const amount = {
    amount_minor:
      identity === income
        ? "200000"
        : identity === priorExpense
          ? "-6000"
          : "-10000",
    currency: query.currency ?? "USD",
    currency_exponent: 2 as const,
  };
  return {
    transaction: {
      tenant_id: UNDERSTAND_TENANT,
      id: identity,
      account_id: query.account_ids?.[0] ?? account,
      source_workspace_id: query.workspace_ids[0],
      source_revision: 7,
      allocation_revision: 0,
      classification_revision: 0,
      allocation_state: "unresolved",
      amount,
      source_amount: amount,
      source_sign: "debit_negative",
      transaction_date: query.start,
      status: "posted",
      merchant_name:
        identity === income
          ? "Synthetic salary"
          : "Synthetic evidence merchant",
      provider_category: "Source category",
      classification: null,
      active_allocations: null,
    },
    category: {
      code: "expenses.equipment",
      label: "Synthetic category",
      state: "mapped",
      source: "provider",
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
      input_token: UNDERSTAND_SOURCE,
    },
    enrichment_access: "available",
    enrichment_status: "partial",
  };
}

export async function understandFixtures(page: Page) {
  const state = {
    reportStatus: 200,
    evidenceStatus: 200,
    financialStatus: 200,
    reports: [] as Query[],
    evidence: [] as {
      query: Query;
      source_revision: string;
      transaction_ids: string[];
    }[],
    comparisons: [] as components["schemas"]["TrendsRequest"][],
    history: [] as string[],
  };
  let current: Query = {
    view: "business",
    workspace_ids: [UNDERSTAND_BUSINESS],
    start: "2026-12-01",
    end_exclusive: "2026-12-11",
    basis: "account_activity",
    currency: null,
    include_pending: false,
  };
  await page.route("**/api/v1/analytics/owner/cashflow", async (route) => {
    expect(route.request().headers()["x-tenant-id"]).toBe(UNDERSTAND_TENANT);
    expect(route.request().headers()["x-csrf-token"]).toMatch(/^[a-f0-9]{64}$/);
    current = route.request().postDataJSON().query;
    state.reports.push(current);
    await route.fulfill({
      status: state.reportStatus,
      json: state.reportStatus === 200 ? understandReport(current) : {},
    });
  });
  await page.route(
    "**/api/v1/analytics/owner/evidence/metric",
    async (route) => {
      const request = route.request().postDataJSON();
      state.evidence.push(request);
      expect([UNDERSTAND_SOURCE, UNDERSTAND_PRIOR_SOURCE]).toContain(
        request.source_revision,
      );
      const scopeKey =
        request.source_revision === UNDERSTAND_PRIOR_SOURCE
          ? UNDERSTAND_PRIOR_SCOPE
          : UNDERSTAND_SOURCE;
      expect(request.transaction_ids.length).toBeGreaterThan(0);
      expect(request.transaction_ids.length).toBeLessThanOrEqual(25);
      expect(
        request.transaction_ids.every((id: string) =>
          [expense, income, priorExpense].includes(id),
        ),
      ).toBe(true);
      await route.fulfill({
        status: state.evidenceStatus,
        json:
          state.evidenceStatus !== 200
            ? {}
            : {
                items: request.transaction_ids.map((id: string) =>
                  record(request.query, id),
                ),
                evidence: request.transaction_ids.map((id: string) => ({
                  kind: "owner",
                  object_id: id,
                  scope_key: scopeKey,
                  revision: "e".repeat(64),
                })),
                scope_key: scopeKey,
                authority_revision: UNDERSTAND_SOURCE,
                source_revision: request.source_revision,
                truncated: false,
                coverage: "bounded_local_window",
              },
      });
    },
  );
  await page.route("**/api/v1/analytics/owner/trends", async (route) => {
    const request = route.request().postDataJSON();
    state.comparisons.push(request);
    const currency = request.query.currency ?? "USD";
    const comparison = (partial: boolean) => ({
      metric_id: partial ? "economic_income" : "net_spending",
      basis: request.query.basis,
      current_observed: money(partial ? "200000" : "10000", currency),
      previous_observed: partial ? null : money("0", currency),
      observed_change: partial ? null : money("10000", currency),
      absolute_change: partial ? null : money("10000", currency),
      relative_change: null,
      comparable: !partial,
      warnings: [partial ? "incomplete_history" : "zero_baseline"],
      current_ids: [partial ? income : expense],
      previous_ids: [],
      observed_count_change: partial ? null : 1,
    });
    await route.fulfill({
      json: {
        scope_key: UNDERSTAND_SOURCE,
        authority_revision: UNDERSTAND_SOURCE,
        revision: "f".repeat(64),
        current_revision: "a".repeat(64),
        previous_revision: "b".repeat(64),
        current_source_revision: UNDERSTAND_SOURCE,
        previous_source_revision: UNDERSTAND_PRIOR_SOURCE,
        previous_scope_key: UNDERSTAND_PRIOR_SCOPE,
        previous_query: {
          ...request.query,
          start: request.previous_start,
          end_exclusive: request.previous_end_exclusive,
          account_ids: [account],
        },
        evaluated_at: "2026-12-10T10:00:00Z",
        rule_version: "ui-contract-only-v1",
        report: {
          periods: {
            current: {
              start: request.query.start,
              end_exclusive: request.query.end_exclusive,
            },
            previous: {
              start: request.previous_start,
              end_exclusive: request.previous_end_exclusive,
            },
            mode: request.mode,
            warnings: [],
            requested_as_of: null,
          },
          groups: [
            {
              currency,
              currency_exponent: 2,
              metrics: [comparison(false), comparison(true)],
              contributors: [
                {
                  dimension: "category",
                  key: "Synthetic category",
                  change: {
                    ...comparison(false),
                    previous_observed: money("6000", currency),
                    observed_change: money("4000", currency),
                    absolute_change: money("4000", currency),
                    relative_change: { numerator: "2", denominator: "3" },
                    previous_ids: [priorExpense],
                    warnings: [],
                    observed_count_change: 0,
                  },
                },
              ],
              warnings: [],
            },
          ],
          warnings: [],
          rule_version: "ui-contract-only-v1",
        },
      },
    });
  });
  await page.route("**/api/v1/financial/**", async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith("/categories")) {
      await route.fulfill({
        json: {
          version: 1,
          categories: [
            {
              code: "expenses.equipment",
              parent: "expenses",
              label: "Synthetic category",
            },
          ],
        },
      });
      return;
    }
    if (state.financialStatus !== 200) {
      await route.fulfill({ status: state.financialStatus, json: {} });
      return;
    }
    if (url.pathname.endsWith("/transactions")) {
      state.history.push(url.search);
      const cursor = url.searchParams.get("cursor"),
        search = url.searchParams.get("search");
      await route.fulfill({
        json: {
          tenant_id: UNDERSTAND_TENANT,
          items:
            search === "not found"
              ? []
              : [record(current, cursor ? income : expense)],
          next_cursor: cursor || search ? null : expense,
          scanned: 1,
          coverage: "bounded_local_window",
          provider_calls: 0,
        },
      });
    } else if (url.pathname.endsWith("/history")) {
      await route.fulfill({
        json: {
          tenant_id: UNDERSTAND_TENANT,
          items: [],
          offset: 0,
          has_more: false,
        },
      });
    } else if (url.pathname.includes("/transactions/")) {
      await route.fulfill({
        json: record(current, url.pathname.split("/").at(-1)),
      });
    } else {
      await route.abort();
      throw new Error("Unexpected Understand UI fixture request");
    }
  });
  return state;
}
