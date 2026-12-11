import type { Workspace } from "@/lib/workspaces";
import type { TenantScope } from "@/lib/tenant-controller";
import type {
  FutureInput,
  FuturePlan,
  FutureResult,
  FutureAccount,
} from "@/lib/future-planning";
export const T = "11111111-1111-4111-8111-111111111111",
  W = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  A = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  P = "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
  O = "dddddddd-dddd-4ddd-8ddd-dddddddddddd";
export const HASH = "a".repeat(64),
  INSTANT = "2026-12-10T10:00:00Z";
export const tenant: TenantScope = {
  actor: T,
  tenant: T,
  sessionGeneration: HASH,
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "future-synthetic-test",
};
export const workspace: Workspace = {
  id: W,
  tenant_id: T,
  name: "Personal test",
  type: "personal",
  role: "Owner",
  version: 1,
  created_at: INSTANT,
  business: null,
};
export const account: FutureAccount = {
  id: A,
  tenant_id: T,
  source_workspace_id: W,
  name: "Selected synthetic checking",
  provider: "mock",
  account_type: "checking",
  connection_id: O,
  currency: "USD",
  currency_exponent: 2,
  ownership: "individual",
  usage: "personal",
};
export const usd = (amount_minor: string) => ({
  amount_minor,
  currency: "USD" as const,
  currency_exponent: 2 as const,
});
export function inputs(): FutureInput {
  return {
    workspace_id: W,
    account_ids: [A],
    currency: "USD",
    currency_exponent: 2,
    start: "2026-12-10",
    end_exclusive: "2026-12-21",
    reserves: [
      {
        id: O,
        amount: usd("10000"),
        mode: "minimum_floor",
        covers: [],
        purpose: "emergency",
      },
    ],
    coverage: { accounts: true, obligations: true, essential_spending: true },
  };
}
export function plan(): FuturePlan {
  return {
    id: P,
    tenant_id: T,
    owner_id: T,
    workspace_id: W,
    account_ids: [A],
    currency: "USD",
    inputs: inputs(),
    revision: 1,
    effective_state: "confirmed",
    current_evidence_revision: HASH,
    created_at: INSTANT,
    updated_at: INSTANT,
  };
}
export function result(): FutureResult {
  const source = plan(),
    cashPath = {
      estimate: usd("0"),
      reserve_shortfall: usd("20000"),
      nominal_cash_shortfall: usd("10000"),
      minimum_cash: usd("-10000"),
      minimum_headroom: usd("-20000"),
      minimum_headroom_date: "2026-12-13",
      ending_cash: usd("-10000"),
      daily_allowance: usd("0"),
      income_assumptions: [],
    };
  return {
    plan: source,
    calendarUnavailable: false,
    liquidity: {
      plan_id: P,
      scope_key: HASH,
      authority_revision: HASH,
      revision: HASH,
      evaluated_at: INSTANT,
      balance_revision: HASH,
      planning_revision: HASH,
      balance_observed_at: [[A, INSTANT]],
      warnings: [],
      metric_readiness: {
        metric_id: "safe_to_spend_estimate",
        definition_version: "synthetic-test",
        basis: "cash_movement",
        currency: "USD",
        exponent: 2,
        status: "ready",
        missing_requirements: [],
        warnings: [],
        value: null,
        observed_subset_available: true,
        comparison_eligible: false,
        profile_id: "explicit-test-only",
        profile_version: "1",
        profile_revision: HASH,
        rule_version: "synthetic-test",
      },
      report: {
        inputs: source.inputs,
        metric_id: "safe_to_spend_estimate",
        readiness: "ready",
        primary: cashPath,
        conditional: {
          ...cashPath,
          estimate: usd("40000"),
          ending_cash: usd("90000"),
          income_assumptions: [[O, "2026-12-11", usd("100000")]],
        },
        starting_cash: usd("50000"),
        reserve: usd("10000"),
        missing_requirements: [],
        conditional_missing: [],
        observation_ids: [A],
        included_commitments: [O],
        excluded_accounts: [],
        pending_policy: "synthetic-test",
        rule_version: "synthetic-test",
      },
    },
    calendar: {
      inputs: source.inputs,
      items: [],
      prepared: {
        calendar: [],
        conditional_income: [],
        conditional_missing: [],
        estimate: null,
        incremental_reserve: usd("0"),
        missing_requirements: [],
        outflows: [],
        readiness: "ready",
        reserve_floor: usd("10000"),
      },
      plan_revision: 1,
      evidence_revision: HASH,
      truncated: false,
    },
  };
}
