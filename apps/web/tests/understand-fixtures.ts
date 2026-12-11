import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "@/lib/tenant-controller";
import type { Workspace, WorkspaceScope } from "@/lib/workspaces";
import type {
  UnderstandReport,
  UnderstandQuery,
  UnderstandEvidenceData,
  UnderstandTrends,
} from "@/lib/understand";
type S = components["schemas"];
export const TENANT = "11111111-1111-4111-8111-111111111111",
  ACTOR = "22222222-2222-4222-8222-222222222222",
  WORKSPACE = "33333333-3333-4333-8333-333333333333",
  ACCOUNT = "44444444-4444-4444-8444-444444444444",
  PURCHASE = "55555555-5555-4555-8555-555555555555",
  REFUND = "66666666-6666-4666-8666-666666666666";
export const PROOF = "a".repeat(64),
  SOURCE = "b".repeat(64),
  INSTANT = "2026-12-10T12:00:00Z";
export const tenant: TenantScope = {
  actor: ACTOR,
  tenant: TENANT,
  sessionGeneration: PROOF,
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "understand-synthetic",
};
export const workspace: Workspace = {
  id: WORKSPACE,
  tenant_id: TENANT,
  name: "Synthetic personal",
  role: "Owner",
  type: "personal",
  version: 1,
  created_at: INSTANT,
  business: null,
};
export const scope: WorkspaceScope = {
  tenant_id: TENANT,
  mode: "workspace",
  workspace_ids: [WORKSPACE],
};
export const query: UnderstandQuery = {
  view: "personal",
  workspace_ids: [WORKSPACE],
  account_ids: null,
  start: "2026-12-01",
  end_exclusive: "2026-12-11",
  basis: "account_activity",
  include_pending: false,
  currency: null,
};
export const money = (
  amount_minor: string,
  currency: "USD" | "EUR" = "USD",
): S["MoneyValue"] => ({ amount_minor, currency, currency_exponent: 2 });
export const metric = (
  name: string,
  amount: string,
  ids = [PURCHASE, REFUND],
): S["MetricValueView"] => ({
  metric_id: name,
  basis: "account_activity",
  observed: money(amount),
  complete: null,
  status: "not_ready",
  missing_requirements: ["metric_policy_required"],
  warnings: [],
  comparison_eligible: false,
  transaction_ids: ids,
});
export function report(q = query): UnderstandReport {
  const amounts = {
    gross: money("15000"),
    refunds: money("3000"),
    net: money("12000"),
    purchase_count: 1,
    refund_count: 1,
    transaction_count: 2,
    allocation_count: 0,
    transaction_ids: [PURCHASE, REFUND],
    typical_gross: null,
  };
  const request = {
    start: q.start,
    end_exclusive: q.end_exclusive,
    basis: q.basis as "account_activity" | "economic_purpose",
    period: "month" as const,
    purposes: null,
    purpose_workspaces: null,
  };
  const cashBucket = {
    key: "2026-12",
    start: q.start,
    end_exclusive: q.end_exclusive,
    inflows: money("103000"),
    outflows: money("15000"),
    net: money("88000"),
    financing_inflows: money("0"),
    financing_outflows: money("0"),
    transaction_count: 2,
    transaction_ids: [PURCHASE, REFUND],
    workspace_id: null,
    account_id: null,
  };
  return {
    scope_key: PROOF,
    authority_revision: PROOF,
    revision: PROOF,
    source_revision: SOURCE,
    evaluated_at: INSTANT,
    rule_version: "income-cashflow-v1",
    income: {
      request,
      rule_version: "income-v1",
      groups: [
        {
          currency: "USD",
          currency_exponent: 2,
          income: metric("income", "100000", []),
          economic_surplus: metric("economic_surplus", "88000"),
          sources: [],
          missing_requirements: [],
          warnings: [],
          pending: null,
          unresolved: null,
          spending: {
            currency: "USD",
            currency_exponent: 2,
            observed: amounts,
            complete: null,
            coverage: "observed_subset",
            comparison_eligible: false,
            status: "not_ready",
            missing_requirements: ["history_coverage_unknown"],
            warnings: [],
            pending: null,
            unresolved: null,
            buckets: [
              {
                dimension: "category",
                key: "food",
                start: null,
                end_exclusive: null,
                purpose: null,
                workspace_id: null,
                amounts,
                unresolved: null,
              },
              {
                dimension: "merchant",
                key: "Synthetic Café",
                start: null,
                end_exclusive: null,
                purpose: null,
                workspace_id: null,
                amounts,
                unresolved: null,
              },
              {
                dimension: "period",
                key: "2026-12",
                start: q.start,
                end_exclusive: q.end_exclusive,
                purpose: null,
                workspace_id: null,
                amounts,
                unresolved: null,
              },
            ],
          },
        },
      ],
    },
    cash: {
      request: {
        start: q.start,
        end_exclusive: q.end_exclusive,
        period: "month",
      },
      rule_version: "cash-v1",
      groups: [
        {
          currency: "USD",
          currency_exponent: 2,
          inflows: metric("cash_inflows", "103000"),
          outflows: metric("cash_outflows", "15000"),
          net: metric("net_cash_movement", "88000"),
          financing_inflows: metric("financing_inflows", "0", []),
          financing_outflows: metric("financing_outflows", "0", []),
          cross_context_transfers: metric("cross_context_transfers", "0", []),
          periods: [cashBucket],
          accounts: [],
          workspaces: [],
          pending: null,
          unresolved: null,
          transfer_activity: null,
          cross_context_legs: [],
          missing_requirements: [],
          warnings: [],
        },
      ],
    },
  };
}
export function record(identity = PURCHASE): S["FinancialRecord"] {
  return {
    transaction: {
      id: identity,
      tenant_id: TENANT,
      source_workspace_id: WORKSPACE,
      account_id: ACCOUNT,
      amount: money(identity === REFUND ? "3000" : "-50000"),
      source_amount: money(identity === REFUND ? "3000" : "-50000"),
      source_sign: "debit_negative",
      transaction_date: "2026-12-03",
      status: "posted",
      source_revision: 1,
      classification_revision: 0,
      allocation_revision: 0,
      allocation_state: "unresolved",
      merchant_name: "Synthetic Café",
      provider_category: "raw-source-category",
      classification: null,
      active_allocations: null,
    },
    category: {
      code: "food",
      label: "Food",
      confirmed: true,
      needs_review: false,
      reason: null,
      source: "user",
      source_alignment: "current",
      state: "confirmed",
    },
    category_revision: 1,
    purpose: {
      purpose: "personal",
      confirmed: true,
      needs_review: false,
      reasons: [],
      review_state: "confirmed",
      review_revision: 1,
      input_token: PROOF,
    },
    enrichment_access: "available",
    enrichment_status: "complete",
  };
}
export function evidence(ids = [PURCHASE, REFUND]): UnderstandEvidenceData {
  return {
    items: ids.map(record),
    evidence: ids.map((id) => ({
      kind: "owner",
      object_id: id,
      scope_key: PROOF,
      revision: PROOF,
    })),
    scope_key: PROOF,
    authority_revision: PROOF,
    source_revision: SOURCE,
    truncated: false,
    coverage: "bounded_local_window",
  };
}
export function trends(): UnderstandTrends {
  return {
    scope_key: PROOF,
    authority_revision: PROOF,
    revision: PROOF,
    current_revision: SOURCE,
    previous_revision: PROOF,
    current_source_revision: SOURCE,
    previous_source_revision: "c".repeat(64),
    previous_scope_key: "d".repeat(64),
    previous_query: {
      ...query,
      start: "2026-11-21",
      end_exclusive: query.start,
      account_ids: [ACCOUNT],
    },
    evaluated_at: INSTANT,
    rule_version: "period-trends-v1",
    report: {
      periods: {
        current: { start: query.start, end_exclusive: query.end_exclusive },
        previous: { start: "2026-11-21", end_exclusive: query.start },
        mode: "equal_elapsed",
        warnings: [],
        requested_as_of: null,
      },
      groups: [
        {
          currency: "USD",
          currency_exponent: 2,
          warnings: [],
          contributors: [],
          metrics: [
            {
              metric_id: "net_spending",
              current_observed: money("12000"),
              previous_observed: money("0"),
              observed_change: money("12000"),
              absolute_change: money("12000"),
              relative_change: null,
              comparable: true,
              warnings: ["zero_baseline"],
              current_ids: [PURCHASE, REFUND],
              previous_ids: [],
              observed_count_change: 2,
              basis: "account_activity",
            },
          ],
        },
      ],
      warnings: [],
      rule_version: "period-trends-v1",
    },
  };
}
