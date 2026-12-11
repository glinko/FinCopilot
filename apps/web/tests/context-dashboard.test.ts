import { afterEach, expect, it, vi } from "vitest";
import {
  buildOwnerDashboardContext,
  defaultOwnerDashboardQuery,
  readOwnerDashboard,
  readRecipientDashboard,
  type RecipientDashboardData,
} from "@/lib/context-dashboard";
import type { OwnerMetrics } from "@/lib/owner-metrics";
import type { Workspace, WorkspaceScope } from "@/lib/workspaces";
import type { TenantScope } from "@/lib/tenant-controller";
import type { components } from "@fincopilot/api-client";

const T = "11111111-1111-4111-8111-111111111111",
  U = "22222222-2222-4222-8222-222222222222";
const A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const P = "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
  H = "dddddddd-dddd-4ddd-8ddd-dddddddddddd";
const ACCOUNT = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
  OTHER = "ffffffff-ffff-4fff-8fff-ffffffffffff";
const R1 = "12345678-1234-4234-8234-123456789abc",
  R2 = "12345678-1234-4234-8234-123456789abd",
  R3 = "12345678-1234-4234-8234-123456789abe";
const proof = "a".repeat(64),
  instant = "2026-12-10T12:00:00Z";
const tenant: TenantScope = {
  actor: U,
  tenant: T,
  sessionGeneration: proof,
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic",
};
const workspace = (
  identity: string,
  type: Workspace["type"] = "business",
): Workspace => ({
  id: identity,
  tenant_id: T,
  name: identity,
  type,
  role: "Owner",
  version: 1,
  created_at: instant,
  business: null,
});
const scope = (
  ids = [A],
  mode: WorkspaceScope["mode"] = "workspace",
): WorkspaceScope => ({ tenant_id: T, mode, workspace_ids: ids });
type Query = components["schemas"]["AnalyticsQuery"];
const query: Query = {
  view: "business",
  workspace_ids: [A],
  account_ids: null,
  start: "2026-12-01",
  end_exclusive: "2026-12-11",
  basis: "account_activity",
  currency: null,
  include_pending: false,
};
const money = (amount_minor = "9007199254740993") => ({
  amount_minor,
  currency: "USD" as const,
  currency_exponent: 2 as const,
});
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
afterEach(() => vi.useRealTimers());

function ownerData(q = query): OwnerMetrics {
  const envelope = {
    scope_key: proof,
    authority_revision: proof,
    revision: proof,
    evaluated_at: instant,
    rule_version: "synthetic-test",
  };
  const metric = {
    metric_id: "cash_current",
    observed: money(),
    complete: null,
    status: "not_ready" as const,
    known_accounts: 1,
    eligible_accounts: 1,
    missing_account_ids: [],
    observation_ids: [],
    warnings: [],
    missing_requirements: ["metric_policy_required"],
  };
  const group = {
    currency: "USD" as const,
    currency_exponent: 2 as const,
    workspace_id: A,
    account_ids: [ACCOUNT],
    cash_current: metric,
    cash_available: { ...metric, observed: null },
    liabilities: { ...metric, observed: null },
    net_position: { ...metric, observed: null },
    debt_overpayment: null,
    warnings: [],
  };
  const request = {
    start: q.start,
    end_exclusive: q.end_exclusive,
    basis: q.basis as "account_activity" | "economic_purpose",
    period: "month" as const,
    purpose_workspaces: null,
    purposes: null,
  };
  return {
    balances: {
      ...envelope,
      accounts_truncated: false,
      reconciliation: [],
      report: {
        request: {
          evaluated_at: instant,
          history_start: null,
          history_end_exclusive: null,
        },
        groups: [{ ...group, workspace_id: null }],
        workspace_groups: [group],
        accounts: [
          {
            account_id: ACCOUNT,
            workspace_id: A,
            account_type: "checking",
            currency: "USD",
            currency_exponent: 2,
            latest: null,
            history: [],
            opening: null,
            closing: null,
            observed_delta: null,
            history_truncated: false,
            warnings: [],
          },
        ],
        rule_version: "balance-v1",
      },
    },
    spending: {
      ...envelope,
      source_revision: proof,
      report: { request, groups: [], rule_version: "spending-v1" },
    },
    cashflow: {
      ...envelope,
      source_revision: proof,
      income: { request, groups: [], rule_version: "income-v1" },
      cash: {
        request: {
          start: q.start,
          end_exclusive: q.end_exclusive,
          period: "month",
        },
        groups: [],
        rule_version: "cash-v1",
      },
    },
  };
}
function mixedOwnerData(): OwnerMetrics {
  const selection: Query = { ...query, view: "unified", workspace_ids: [A, B] };
  const value = ownerData(selection);
  value.balances.report.groups = [];
  value.balances.report.workspace_groups = [];
  const accountTemplate = value.balances.report.accounts[0];
  value.balances.report.accounts = [];
  for (const [currency, workspaceId, accountId, incomeId, expenseId] of [
    ["USD", A, ACCOUNT, R1, R2],
    ["EUR", B, OTHER, R3, "12345678-1234-4234-8234-123456789abf"],
  ] as const) {
    const amount = (amount_minor: string) => ({
      amount_minor,
      currency,
      currency_exponent: 2 as const,
    });
    const balanceMetric = {
      ...ownerData().balances.report.groups[0].cash_current,
      observed: amount(currency === "USD" ? "120000" : "45000"),
    };
    const balanceGroup = {
      ...ownerData().balances.report.groups[0],
      currency,
      workspace_id: workspaceId,
      account_ids: [accountId],
      cash_current: balanceMetric,
      cash_available: { ...balanceMetric, observed: null },
      liabilities: { ...balanceMetric, observed: null },
      net_position: { ...balanceMetric, observed: null },
    };
    value.balances.report.groups.push({ ...balanceGroup, workspace_id: null });
    value.balances.report.workspace_groups.push(balanceGroup);
    value.balances.report.accounts.push({
      ...accountTemplate,
      account_id: accountId,
      workspace_id: workspaceId,
      currency,
    });
    const spendingAmounts = {
      gross: amount("7000"),
      refunds: amount("0"),
      net: amount("7000"),
      transaction_count: 1,
      allocation_count: 0,
      purchase_count: 1,
      refund_count: 0,
      typical_gross: {
        numerator_minor: "7000",
        denominator: "1" as const,
        currency,
        currency_exponent: 2 as const,
      },
      transaction_ids: [expenseId],
    };
    const spending = {
      currency,
      currency_exponent: 2 as const,
      status: "not_ready" as const,
      observed: spendingAmounts,
      complete: null,
      buckets: [
        {
          dimension: "source_workspace" as const,
          key: workspaceId,
          workspace_id: workspaceId,
          purpose: null,
          start: null,
          end_exclusive: null,
          unresolved: null,
          amounts: spendingAmounts,
        },
      ],
      unresolved: null,
      pending: null,
      warnings: [],
      missing_requirements: ["metric_policy_required"],
      comparison_eligible: false,
      coverage: "observed_subset" as const,
    };
    value.spending.report.groups.push(spending);
    const metric = (
      metric_id: string,
      observed: string | null,
      transaction_ids: string[] = [incomeId],
    ) => ({
      metric_id,
      basis: "account_activity",
      observed: observed === null ? null : amount(observed),
      complete: null,
      status: "not_ready" as const,
      missing_requirements: ["metric_policy_required"],
      warnings: [],
      transaction_ids,
      comparison_eligible: false,
    });
    value.cashflow.income.groups.push({
      currency,
      currency_exponent: 2,
      income: metric("economic_income", "10000"),
      economic_surplus: metric("economic_surplus", null),
      spending,
      sources: [
        {
          key: `${workspaceId}:${accountId}:salary`,
          workspace_id: workspaceId,
          account_id: accountId,
          merchant: "Synthetic employer",
          kind: "salary",
          category_code: "income.salary",
          amount: amount("10000"),
          transaction_count: 1,
          allocation_count: 0,
          observed_dates: ["2026-12-09"],
          interval_days: [],
          minimum: amount("10000"),
          maximum: amount("10000"),
          mean: {
            numerator: "10000",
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
          transaction_ids: [incomeId],
        },
      ],
      unresolved: null,
      pending: null,
      warnings: [],
      missing_requirements: ["metric_policy_required"],
    });
    const cashBucket = {
      key: "all",
      account_id: null,
      workspace_id: null,
      start: null,
      end_exclusive: null,
      inflows: amount("10000"),
      outflows: amount("7000"),
      net: amount("3000"),
      financing_inflows: amount("0"),
      financing_outflows: amount("0"),
      transaction_count: 2,
      transaction_ids: [incomeId, expenseId],
    };
    value.cashflow.cash.groups.push({
      currency,
      currency_exponent: 2,
      inflows: metric("cash_inflows", "10000"),
      outflows: metric("cash_outflows", "7000", [expenseId]),
      net: metric("net_cash_movement", "3000", [incomeId, expenseId]),
      financing_inflows: metric("financing_inflows", "0", []),
      financing_outflows: metric("financing_outflows", "0", []),
      cross_context_transfers: metric("cross_context_transfers", "0", []),
      transfer_activity: null,
      unresolved: null,
      pending: null,
      accounts: [
        {
          ...cashBucket,
          key: accountId,
          account_id: accountId,
          workspace_id: workspaceId,
        },
      ],
      workspaces: [
        { ...cashBucket, key: workspaceId, workspace_id: workspaceId },
      ],
      periods: [
        {
          ...cashBucket,
          key: "2026-12",
          start: selection.start,
          end_exclusive: selection.end_exclusive,
        },
      ],
      cross_context_legs: [],
      warnings: [],
      missing_requirements: ["metric_policy_required"],
    });
  }
  return value;
}
function recipientData(): RecipientDashboardData {
  const items = [
    {
      id: R1,
      business_id: A,
      amount_minor: "-12000",
      currency: "USD" as const,
      currency_exponent: 2 as const,
      date: "2026-12-09",
      merchant: "Synthetic merchant",
      purpose: "business" as const,
    },
    {
      id: R2,
      business_id: A,
      amount_minor: "-3000",
      currency: "USD" as const,
      currency_exponent: 2 as const,
      date: "2026-12-09",
      merchant: "Synthetic merchant",
      purpose: "business" as const,
    },
  ];
  return {
    data: {
      status: "ready",
      reason: null,
      metric: "granted_business_expenses_v1",
      coverage: "selected_grants_only",
      items,
      totals: [
        {
          business_id: A,
          amount_minor: "15000",
          currency: "USD",
          currency_exponent: 2,
          count: 2,
        },
      ],
      groups: [
        {
          business_id: A,
          amount_minor: "15000",
          currency: "USD",
          currency_exponent: 2,
          count: 2,
          date: "2026-12-09",
          merchant: "Synthetic merchant",
        },
      ],
      revision: proof,
    },
    evidence: items.map((item) => ({
      kind: "recipient",
      object_id: item.id,
      scope_key: proof,
      revision: proof,
    })),
    scope_key: proof,
    cache_key: proof,
  };
}
function transport(
  data = ownerData(),
  recipient = recipientData(),
  failure?: { path: string; status: number },
) {
  const posts: { path: string; body: unknown }[] = [];
  const fetcher = vi.fn(async (request: Request) => {
    const path = new URL(request.url).pathname;
    expect(request.headers.get("X-Tenant-Id")).toBe(T);
    expect(request.headers.get("X-Session-Generation")).toBe(proof);
    if (path === "/api/auth/session")
      return json({
        user: { id: U },
        csrf_token: "ephemeral",
        session_generation: proof,
        active_tenant: {
          tenant_id: T,
          tenant_version: 1,
          membership_version: 1,
        },
      });
    expect(request.method).toBe("POST");
    expect(request.headers.get("X-CSRF-Token")).toBe("ephemeral");
    posts.push({ path, body: await request.json() });
    if (failure?.path === path) return json({}, failure.status);
    if (path.endsWith("/balances")) return json(data.balances);
    if (path.endsWith("/spending")) return json(data.spending);
    if (path.endsWith("/cashflow")) return json(data.cashflow);
    if (path === "/api/v1/analytics/recipient/summary") return json(recipient);
    throw new Error("Unexpected synthetic test route");
  });
  vi.stubGlobal("fetch", fetcher);
  return { posts, fetcher };
}

it("selects only one verified Business or explicit Owner Unified context; keeps Personal/Household on their existing adapter", () => {
  const items = [
    workspace(A),
    workspace(B),
    workspace(P, "personal"),
    workspace(H, "household"),
  ];
  const business = buildOwnerDashboardContext(items, scope(), T)!;
  expect(business).toMatchObject({
    kind: "owner",
    view: "business",
    tenantId: T,
    workspaceIds: [A],
  });
  expect(business.workspaces).toEqual([items[0]]);
  expect(buildOwnerDashboardContext(items, scope([P]), T)).toBeNull();
  expect(buildOwnerDashboardContext(items, scope([H]), T)).toBeNull();
  expect(
    buildOwnerDashboardContext(items, scope([A, B, P], "unified"), T),
  ).toMatchObject({ view: "unified", workspaceIds: [A, B, P] });
  expect(buildOwnerDashboardContext([], scope([], "unified"), T)).toBeNull();
  expect(buildOwnerDashboardContext(items, null, T)).toBeNull();
});
it.each([
  "foreign tenant",
  "missing selected metadata",
  "recipient role",
  "duplicate selection",
  "two Business IDs",
])("rejects %s before claiming an Owner context", (kind) => {
  const row = workspace(A),
    selected = scope();
  let items = [row];
  if (kind === "foreign tenant") row.tenant_id = B;
  if (kind === "missing selected metadata") items = [];
  if (kind === "recipient role") Object.assign(row, { role: "Accountant" });
  if (kind === "duplicate selection") selected.workspace_ids = [A, A];
  if (kind === "two Business IDs") selected.workspace_ids = [A, B];
  expect(() => buildOwnerDashboardContext(items, selected, T)).toThrow();
});
it("builds the same month-to-date UTC/default account basis without inferring business purpose", () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-31T23:00:00Z"));
  expect(
    defaultOwnerDashboardQuery(
      buildOwnerDashboardContext([workspace(A)], scope(), T)!,
    ),
  ).toEqual({ ...query, start: "2026-12-01", end_exclusive: "2027-01-01" });
});
it("reads two current Owner DTOs and reuses canonical nested spending without another calculation or loss of large Money", async () => {
  const wire = ownerData(),
    { posts } = transport(wire);
  const actual = await readOwnerDashboard(
    tenant,
    query,
    new AbortController().signal,
  );
  expect(actual).toEqual({ balances: wire.balances, cashflow: wire.cashflow });
  expect(
    actual.balances.report.groups[0].cash_current.observed?.amount_minor,
  ).toBe("9007199254740993");
  expect(actual.balances.report.groups[0].cash_available.observed).toBeNull();
  expect(posts.map((row) => row.path.split("/").at(-1))).toEqual([
    "balances",
    "cashflow",
  ]);
  expect(posts.map((row) => row.body)).toEqual([
    { query },
    { query, period: "month" },
  ]);
});
it("preserves actual-shaped mixed-currency Unified source and nested metric DTOs", async () => {
  const selected: Query = { ...query, view: "unified", workspace_ids: [A, B] };
  const wire = mixedOwnerData();
  transport(wire);
  const result = await readOwnerDashboard(
    tenant,
    selected,
    new AbortController().signal,
  );
  expect(result).toEqual({ balances: wire.balances, cashflow: wire.cashflow });
  expect(
    result.balances.report.workspace_groups.map((row) => [
      row.workspace_id,
      row.currency,
      row.cash_current.observed?.amount_minor,
    ]),
  ).toEqual([
    [A, "USD", "120000"],
    [B, "EUR", "45000"],
  ]);
  expect(
    result.cashflow.income.groups.map((row) => row.sources[0].mean),
  ).toEqual([
    {
      numerator: "10000",
      denominator: "1",
      unit: "minor",
      currency: "USD",
      currency_exponent: 2,
    },
    {
      numerator: "10000",
      denominator: "1",
      unit: "minor",
      currency: "EUR",
      currency_exponent: 2,
    },
  ]);
  expect(result.cashflow.cash.groups.map((row) => row.net.complete)).toEqual([
    null,
    null,
  ]);
});
it("rejects a cross-currency Money nested inside an otherwise lawful mixed Unified report", async () => {
  const selected: Query = { ...query, view: "unified", workspace_ids: [A, B] };
  const wire = mixedOwnerData();
  wire.cashflow.income.groups[1].sources[0].variance.currency = "USD";
  transport(wire);
  await expect(
    readOwnerDashboard(tenant, selected, new AbortController().signal),
  ).rejects.toMatchObject({ status: 409 });
});
it.each([403, 409, 503])(
  "stops after an Owner status%s without retrying a read POST or sending later metrics",
  async (status) => {
    const { posts } = transport(ownerData(), recipientData(), {
      path: "/api/v1/analytics/owner/cashflow",
      status,
    });
    await expect(
      readOwnerDashboard(tenant, query, new AbortController().signal),
    ).rejects.toMatchObject({ status });
    expect(posts.map((row) => row.path.split("/").at(-1))).toEqual([
      "balances",
      "cashflow",
    ]);
  },
);
it.each([
  "foreign workspace",
  "foreign account",
  "scope revision",
  "currency",
  "non-exact Money",
  "period",
  "cash dates",
  "invalid group currency",
  "invalid group exponent",
  "source revision",
])("rejects Owner %s", async (kind) => {
  const wire = ownerData();
  if (kind === "foreign workspace")
    wire.balances.report.workspace_groups[0].workspace_id = B;
  if (kind === "foreign account")
    wire.balances.report.groups[0].account_ids.push(OTHER);
  if (kind === "scope revision") wire.cashflow.scope_key = "b".repeat(64);
  if (kind === "currency")
    wire.balances.report.groups[0].cash_current.observed!.currency = "EUR";
  if (kind === "non-exact Money")
    Object.assign(wire.balances.report.groups[0].cash_current.observed!, {
      amount_minor: 1.5,
    });
  if (kind === "period")
    wire.cashflow.income.request.end_exclusive = "2026-12-12";
  if (kind === "cash dates") wire.cashflow.cash.request.start = "2026-11-01";
  if (kind === "invalid group currency")
    Object.assign(wire.balances.report.groups[0], { currency: "GBP" });
  if (kind === "invalid group exponent")
    Object.assign(wire.balances.report.groups[0], { currency_exponent: 3 });
  if (kind === "source revision") wire.cashflow.source_revision = "invalid";
  transport(wire);
  await expect(
    readOwnerDashboard(tenant, query, new AbortController().signal),
  ).rejects.toThrow();
});
it.each([false, true])(
  "bounds source accounts when balance inventory truncated=%s",
  async (truncated) => {
    const wire = ownerData();
    wire.balances.accounts_truncated = truncated;
    const first = wire.balances.report.accounts[0];
    wire.balances.report.accounts = Array.from({ length: 25 }, (_, index) => ({
      ...first,
      account_id: `00000000-0000-4000-8000-${String(index).padStart(12, "0")}`,
    }));
    // Flow reports may cover all100 authorized accounts while balances enumerate25.
    wire.balances.report.groups[0].account_ids = [OTHER];
    wire.balances.report.workspace_groups[0].account_ids = [OTHER];
    transport(wire);
    const response = readOwnerDashboard(
      tenant,
      query,
      new AbortController().signal,
    );
    if (truncated)
      expect(await response).toEqual({
        balances: wire.balances,
        cashflow: wire.cashflow,
      });
    else await expect(response).rejects.toMatchObject({ status: 404 });
  },
);
it("does not bypass an explicit account filter for truncated balances", async () => {
  const selected = { ...query, account_ids: [ACCOUNT] };
  const wire = ownerData(selected);
  wire.balances.accounts_truncated = true;
  wire.balances.report.groups[0].account_ids.push(OTHER);
  transport(wire);
  await expect(
    readOwnerDashboard(tenant, selected, new AbortController().signal),
  ).rejects.toMatchObject({ status: 404 });
});
it("does not turn an attribution target into source authority", async () => {
  const wire = ownerData();
  const spending: NonNullable<
    OwnerMetrics["cashflow"]["income"]["groups"][number]["spending"]
  > = {
    currency: "USD",
    currency_exponent: 2,
    status: "not_ready",
    observed: null,
    complete: null,
    buckets: [
      {
        dimension: "purpose",
        key: B + ":business",
        workspace_id: B,
        purpose: "business",
        start: null,
        end_exclusive: null,
        unresolved: null,
        amounts: {
          gross: money("7000"),
          refunds: money("0"),
          net: money("7000"),
          transaction_count: 1,
          allocation_count: 1,
          purchase_count: 1,
          refund_count: 0,
          typical_gross: null,
          transaction_ids: [R1],
        },
      },
    ],
    unresolved: null,
    pending: null,
    warnings: [],
    missing_requirements: ["coverage_required"],
    comparison_eligible: false,
    coverage: "observed_subset",
  };
  wire.cashflow.income.groups.push({
    ...mixedOwnerData().cashflow.income.groups[0],
    spending,
  });
  transport(wire);
  const result = await readOwnerDashboard(
    tenant,
    query,
    new AbortController().signal,
  );
  expect(
    result.cashflow.income.groups[0].spending!.buckets[0].workspace_id,
  ).toBe(B);
  expect(
    result.balances.report.accounts.map((row) => row.workspace_id),
  ).toEqual([A]);
});
it("rejects an invalid query and already-aborted read before any transport", async () => {
  const { fetcher } = transport();
  await expect(
    readOwnerDashboard(
      tenant,
      { ...query, view: "business", workspace_ids: [A, B] },
      new AbortController().signal,
    ),
  ).rejects.toMatchObject({ status: 422 });
  const abort = new AbortController();
  abort.abort();
  await expect(
    readOwnerDashboard(tenant, query, abort.signal),
  ).rejects.toMatchObject({ name: "AbortError" });
  expect(fetcher).not.toHaveBeenCalled();
});
it("keeps the actual recipient's authoritative selected-grant summary and proven delivery dedup intact", async () => {
  const wire = recipientData(),
    { posts } = transport(ownerData(), wire);
  const result = await readRecipientDashboard(
    tenant,
    A,
    [R1, R2, R3],
    new AbortController().signal,
  );
  expect(result).toEqual(wire);
  expect(result.data.items).toHaveLength(2);
  expect(result.data.totals[0].amount_minor).toBe("15000");
  expect(posts).toEqual([
    {
      path: "/api/v1/analytics/recipient/summary",
      body: { business_id: A, projection_ids: [R1, R2, R3] },
    },
  ]);
});
it("preserves withheld overlap and never invents a zero/complete recipient total", async () => {
  const wire = recipientData();
  wire.data.status = "withheld";
  wire.data.reason = "unproven_overlap";
  wire.data.totals = [];
  wire.data.groups = [];
  transport(ownerData(), wire);
  expect(
    await readRecipientDashboard(
      tenant,
      A,
      [R1, R2],
      new AbortController().signal,
    ),
  ).toEqual(wire);
});
it.each(["account_id", "category", "original_amount", "balance"])(
  "rejects forbidden recipient item field %s",
  async (field) => {
    const wire = recipientData();
    Object.assign(wire.data.items[0], { [field]: "hidden" });
    transport(ownerData(), wire);
    await expect(
      readRecipientDashboard(tenant, A, [R1, R2], new AbortController().signal),
    ).rejects.toThrow();
  },
);
it.each([
  "business",
  "selected ID",
  "evidence",
  "numeric Money",
  "withheld total",
  "duplicate item",
])("rejects recipient %s", async (kind) => {
  const wire = recipientData();
  if (kind === "business") wire.data.items[0].business_id = B;
  if (kind === "selected ID") wire.data.items[0].id = R3;
  if (kind === "evidence") wire.evidence[0].kind = "owner";
  if (kind === "numeric Money")
    Object.assign(wire.data.totals[0], { amount_minor: 15000 });
  if (kind === "withheld total") {
    wire.data.status = "withheld";
    wire.data.reason = "unproven_overlap";
  }
  if (kind === "duplicate item") wire.data.items[1] = wire.data.items[0];
  transport(ownerData(), wire);
  await expect(
    readRecipientDashboard(tenant, A, [R1, R2], new AbortController().signal),
  ).rejects.toThrow();
});
it("never retries recipient unavailable POST or enters an Owner endpoint", async () => {
  const { posts } = transport(ownerData(), recipientData(), {
    path: "/api/v1/analytics/recipient/summary",
    status: 503,
  });
  await expect(
    readRecipientDashboard(tenant, A, [R1, R2], new AbortController().signal),
  ).rejects.toMatchObject({ status: 503 });
  expect(posts).toHaveLength(1);
});

it("keeps a recipient amount above the Number safe range exact without re-totaling it", async () => {
  const wire = recipientData();
  wire.data.items = [
    { ...wire.data.items[0], amount_minor: "-9007199254740993" },
  ];
  wire.evidence = [wire.evidence[0]];
  wire.data.totals[0] = {
    ...wire.data.totals[0],
    amount_minor: "9007199254740993",
    count: 1,
  };
  wire.data.groups[0] = {
    ...wire.data.groups[0],
    amount_minor: "9007199254740993",
    count: 1,
  };
  transport(ownerData(), wire);
  expect(
    (
      await readRecipientDashboard(
        tenant,
        A,
        [R1],
        new AbortController().signal,
      )
    ).data.totals[0].amount_minor,
  ).toBe("9007199254740993");
});

it.each(["empty", "duplicate", "over page limit"])(
  "rejects %s recipient selection before transport",
  async (kind) => {
    const { fetcher } = transport();
    const ids =
      kind === "empty"
        ? []
        : kind === "duplicate"
          ? [R1, R1]
          : Array.from(
              { length: 26 },
              (_, index) =>
                "00000000-0000-4000-8000-" +
                String(index + 1).padStart(12, "0"),
            );
    await expect(
      readRecipientDashboard(tenant, A, ids, new AbortController().signal),
    ).rejects.toMatchObject({ status: 422 });
    expect(fetcher).not.toHaveBeenCalled();
  },
);

it("stops an abandoned Owner read before dispatching subsequent metrics", async () => {
  const control = new AbortController();
  const { posts, fetcher } = transport();
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (request) => {
    const response = await original(request);
    if (new URL(request.url).pathname.endsWith("/balances")) control.abort();
    return response;
  });
  await expect(
    readOwnerDashboard(tenant, query, control.signal),
  ).rejects.toMatchObject({ name: "AbortError" });
  expect(posts.map((row) => row.path.split("/").at(-1))).toEqual(["balances"]);
});
