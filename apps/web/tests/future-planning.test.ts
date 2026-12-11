import { beforeEach, expect, it, vi } from "vitest";
import {
  futureQuery,
  validateFutureInput,
  validateFuturePlan,
  validateFutureResult,
  readFutureInventory,
  readFutureResult,
  writeFuturePlan,
} from "@/lib/future-planning";
import { WorkspaceError } from "@/lib/workspaces";
import {
  A,
  P,
  W,
  O,
  HASH,
  tenant,
  workspace,
  account,
  inputs,
  plan,
  result,
} from "./future-fixtures";
const calls = vi.hoisted(() => ({
  post: vi.fn(),
  get: vi.fn(),
  headers: vi.fn(),
}));
vi.mock("@/lib/workspaces", async (original) => ({
  ...(await original<object>()),
  workspaceApi: () => ({ POST: calls.post, GET: calls.get }),
  csrfHeaders: calls.headers,
}));
const signal = () => new AbortController().signal;
const ok = (data: unknown) => ({
  data,
  response: new Response(null, { status: 200 }),
});
beforeEach(() => {
  vi.clearAllMocks();
  calls.headers.mockResolvedValue({ "X-CSRF-Token": "test-only" });
});
it("uses one exact workspace, cash basis and selected horizon without Unified pooling", () => {
  expect(futureQuery(workspace, inputs())).toMatchObject({
    view: "personal",
    workspace_ids: [W],
    basis: "cash_movement",
    start: "2026-12-10",
    end_exclusive: "2026-12-21",
  });
  expect(futureQuery({ ...workspace, type: "business" }, inputs()).view).toBe(
    "business",
  );
});
it.each([0, 31])("rejects invalid %i-day horizons", (days) => {
  const value = inputs();
  value.end_exclusive = new Date(
    Date.parse(value.start + "T00:00:00Z") + days * 86400000,
  )
    .toISOString()
    .slice(0, 10);
  expect(() => validateFutureInput(value, workspace)).toThrow();
});
it("preserves unknown reserve and incomplete coverage rather than attesting readiness", () => {
  const input = inputs();
  input.reserves = null;
  input.coverage = {
    accounts: null,
    obligations: false,
    essential_spending: null,
  };
  expect(validateFutureInput(input, workspace)).toBe(input);
});
it.each(["owner", "tenant", "workspace", "accounts", "money"])(
  "rejects substituted %s plan data",
  (kind) => {
    const value = plan();
    if (kind === "owner") value.owner_id = O;
    if (kind === "tenant") value.tenant_id = O;
    if (kind === "workspace") value.workspace_id = O;
    if (kind === "accounts") value.account_ids = [O];
    if (kind === "money")
      value.inputs.reserves![0].amount.amount_minor = "1.23";
    expect(() => validateFuturePlan(value, tenant, workspace)).toThrow();
  },
);
it("keeps primary zero, shortfall and separate conditional dated income exact", () => {
  const value = result();
  expect(validateFutureResult(value, tenant, workspace, true)).toBe(value);
  expect(value.liquidity.report.primary?.estimate.amount_minor).toBe("0");
  expect(value.liquidity.report.primary?.reserve_shortfall.amount_minor).toBe(
    "20000",
  );
  expect(value.liquidity.report.conditional?.estimate.amount_minor).toBe(
    "40000",
  );
});
it.each([
  "foreign-input",
  "business",
  "primary-income",
  "unrequested-income",
  "current-only",
  "calendar-revision",
  "foreign-occurrence",
  "currency",
])("withholds inconsistent %s evidence", (kind) => {
  const value = result();
  value.liquidity.report.inputs = structuredClone(value.plan.inputs);
  if (kind === "foreign-input") value.liquidity.report.inputs.workspace_id = O;
  if (kind === "business")
    value.liquidity.report.metric_id = "business_unallocated_cash";
  if (kind === "primary-income")
    value.liquidity.report.primary!.income_assumptions = [
      [
        O,
        "2026-12-11",
        { amount_minor: "10", currency: "USD", currency_exponent: 2 },
      ],
    ];
  if (kind === "current-only") {
    value.liquidity.report.readiness = "not_ready";
  }
  if (kind === "calendar-revision") value.calendar!.plan_revision = 2;
  if (kind === "foreign-occurrence")
    value.calendar!.prepared.calendar = [
      {
        occurrence: {
          id: O,
          account_id: A,
          amount: null,
          due: null,
          kind: "bill",
          origin: "manual",
          series_id: null,
          state: "confirmed",
        },
        presentation: "confirmed_upcoming",
      },
    ];
  if (kind === "currency")
    value.liquidity.report.primary!.estimate.currency = "EUR";
  expect(() =>
    validateFutureResult(
      value,
      tenant,
      workspace,
      kind !== "unrequested-income",
    ),
  ).toThrow();
});
it("accepts a truthful current-only unavailable result without substituting zero", () => {
  const value = result();
  value.liquidity.report.primary = null;
  value.liquidity.report.conditional = null;
  value.liquidity.report.readiness = "not_ready";
  value.liquidity.report.starting_cash = null;
  value.liquidity.metric_readiness.status = "not_ready";
  expect(
    validateFutureResult(value, tenant, workspace, false).liquidity.report
      .primary,
  ).toBeNull();
});
it("loads bounded current plans and accounts sequentially and rejects foreign account metadata", async () => {
  calls.post.mockResolvedValue(ok([plan()]));
  calls.get.mockResolvedValue(ok([account]));
  expect(await readFutureInventory(tenant, workspace, signal())).toMatchObject({
    plans: [plan()],
    accountsLimited: false,
  });
  expect(calls.post.mock.invocationCallOrder[0]).toBeLessThan(
    calls.get.mock.invocationCallOrder[0],
  );
  calls.get.mockResolvedValue(ok([{ ...account, source_workspace_id: O }]));
  await expect(
    readFutureInventory(tenant, workspace, signal()),
  ).rejects.toMatchObject({ status: 404 });
});
it("separates missing server calendar from a successful liquidity read, never an empty calendar", async () => {
  const value = result();
  value.liquidity.report.conditional = null;
  calls.post.mockImplementation(async (path: string) =>
    path.endsWith("plans/read")
      ? ok(value.plan)
      : path.endsWith("liquidity")
        ? ok(value.liquidity)
        : { response: new Response(null, { status: 503 }) },
  );
  const data = await readFutureResult(
    tenant,
    workspace,
    plan(),
    false,
    signal(),
  );
  expect(data.calendar).toBeNull();
  expect(data.calendarUnavailable).toBe(true);
  expect(data.liquidity.report.primary?.estimate.amount_minor).toBe("0");
});
it("propagates revoked calendar access instead of keeping previously read figures", async () => {
  const value = result();
  value.liquidity.report.conditional = null;
  calls.post.mockImplementation(async (path: string) =>
    path.endsWith("plans/read")
      ? ok(value.plan)
      : path.endsWith("liquidity")
        ? ok(value.liquidity)
        : { response: new Response(null, { status: 404 }) },
  );
  await expect(
    readFutureResult(tenant, workspace, plan(), false, signal()),
  ).rejects.toMatchObject({ status: 404 });
});
it("rejects plan CAS change before reading cash", async () => {
  calls.post.mockResolvedValue(ok({ ...plan(), revision: 2 }));
  await expect(
    readFutureResult(tenant, workspace, plan(), false, signal()),
  ).rejects.toMatchObject({ status: 409 });
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("prepares fresh evidence then writes explicit confirmation, request identity and CAS once", async () => {
  const value = { ...plan(), revision: 2 };
  // Object property order is irrelevant; source values remain exact.
  value.inputs = Object.fromEntries(
    Object.entries(value.inputs).reverse(),
  ) as typeof value.inputs;
  calls.post.mockImplementation(async (path: string) =>
    ok(path.endsWith("prepare") ? { evidence_revision: HASH } : value),
  );
  const returned = await writeFuturePlan(
    tenant,
    workspace,
    inputs(),
    plan(),
    P,
    O,
    signal(),
    () => true,
  );
  expect(returned.revision).toBe(2);
  expect(calls.post.mock.calls[1][1].body).toMatchObject({
    confirmed: true,
    decision: {
      id: P,
      request_id: O,
      expected_revision: 1,
      evidence_revision: HASH,
      confirmed: true,
    },
  });
});
it("never submits a write after rights change during preparation", async () => {
  let current = true;
  calls.post.mockImplementation(async () => {
    current = false;
    return ok({ evidence_revision: HASH });
  });
  await expect(
    writeFuturePlan(
      tenant,
      workspace,
      inputs(),
      plan(),
      P,
      O,
      signal(),
      () => current,
    ),
  ).rejects.toBeInstanceOf(WorkspaceError);
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("rejects a liquidity result from a different planning proof", () => {
  const value = result();
  value.liquidity.planning_revision = "b".repeat(64);
  expect(() => validateFutureResult(value, tenant, workspace, true)).toThrow();
});
it("binds prepared calendar amounts and states to the identical occurrence data", () => {
  const value = result();
  const occurrence = {
    id: O,
    account_id: A,
    amount: {
      minimum: {
        amount_minor: "60000",
        currency: "USD" as const,
        currency_exponent: 2 as const,
      },
      maximum: {
        amount_minor: "60000",
        currency: "USD" as const,
        currency_exponent: 2 as const,
      },
    },
    due: { start: "2026-12-13", end: "2026-12-13" },
    kind: "bill" as const,
    origin: "manual" as const,
    series_id: null,
    state: "confirmed" as const,
  };
  value.calendar!.items = [
    {
      ...occurrence,
      tenant_id: tenant.tenant,
      workspace_id: W,
      plan_id: P,
      created_at: "2026-12-10T10:00:00Z",
      updated_at: "2026-12-10T10:00:00Z",
      current_evidence_revision: HASH,
      effective_state: "confirmed",
      revision: 1,
      reason: null,
      series_revision: null,
      settlement: null,
      settlement_id: null,
    },
  ];
  value.calendar!.prepared.calendar = [
    {
      occurrence: structuredClone(occurrence),
      presentation: "confirmed_upcoming",
    },
  ];
  expect(validateFutureResult(value, tenant, workspace, true)).toBe(value);
  value.calendar!.prepared.calendar[0].occurrence.amount!.maximum.amount_minor =
    "70000";
  expect(() => validateFutureResult(value, tenant, workspace, true)).toThrow();
});
