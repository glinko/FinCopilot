import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import {
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
  type Workspace,
} from "./workspaces";
import {
  dateOnly,
  readTodayLiquidity,
  validateAnalyticsWire,
  type Liquidity,
  type TodayQuery,
} from "./today-analytics";

type S = components["schemas"];
export type FuturePlan = S["PlanView"];
export type FutureInput = S["PlanInput"];
export type FutureAccount = S["AccountView"];
export type FutureCalendar = S["PlanningCalendarResponse"];
export type FutureInventory = {
  plans: FuturePlan[];
  accounts: FutureAccount[];
  accountsLimited: boolean;
};
export type FutureResult = {
  plan: FuturePlan;
  liquidity: Liquidity;
  calendar: FutureCalendar | null;
  calendarUnavailable: boolean;
};
const hash = /^[a-f0-9]{64}$/;
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
function same(left: unknown, right: unknown): boolean {
  const canonical = (value: unknown): unknown =>
    Array.isArray(value)
      ? value.map(canonical)
      : value !== null && typeof value === "object"
        ? Object.fromEntries(
            Object.entries(value)
              .sort(([a], [b]) => a.localeCompare(b))
              .map(([key, child]) => [key, canonical(child)]),
          )
        : value;
  return JSON.stringify(canonical(left)) === JSON.stringify(canonical(right));
}
function reply<T>(value: { data?: T; response: Response }): T {
  if (!value.data) throw new WorkspaceError(value.response.status);
  return value.data;
}
export function futureQuery(
  workspace: Workspace,
  input?: FutureInput,
): TodayQuery {
  const start = new Date().toISOString().slice(0, 10);
  return {
    view: workspace.type,
    workspace_ids: [workspace.id],
    account_ids: null,
    start: input?.start ?? start,
    end_exclusive:
      input?.end_exclusive ??
      new Date(Date.parse(start + "T00:00:00Z") + 86400000)
        .toISOString()
        .slice(0, 10),
    currency: input?.currency ?? null,
    basis: "cash_movement",
    include_pending: false,
  };
}
export function validateFutureInput(
  input: FutureInput,
  workspace: Workspace,
): FutureInput {
  const days =
    (Date.parse(input.end_exclusive + "T00:00:00Z") -
      Date.parse(input.start + "T00:00:00Z")) /
    86400000;
  if (
    input.workspace_id !== workspace.id ||
    !["USD", "EUR"].includes(input.currency) ||
    input.currency_exponent !== 2 ||
    !dateOnly(input.start) ||
    !dateOnly(input.end_exclusive) ||
    !Number.isInteger(days) ||
    days < 1 ||
    days > 30 ||
    !input.account_ids.length ||
    input.account_ids.length > 25 ||
    input.account_ids.some((id) => !uuid.test(id)) ||
    new Set(input.account_ids).size !== input.account_ids.length
  )
    throw new WorkspaceError(422);
  validateAnalyticsWire(input);
  if (
    input.reserves &&
    (input.reserves.length > 25 ||
      input.reserves.some(
        (reserve) =>
          reserve.amount.currency !== input.currency ||
          reserve.amount.currency_exponent !== 2 ||
          !/^(0|[1-9][0-9]{0,18})$/.test(reserve.amount.amount_minor),
      ))
  )
    throw new WorkspaceError(422);
  return input;
}
export function validateFuturePlan(
  plan: FuturePlan,
  tenant: TenantScope,
  workspace: Workspace,
): FuturePlan {
  validateAnalyticsWire(plan);
  if (
    plan.tenant_id !== tenant.tenant ||
    plan.owner_id !== tenant.actor ||
    plan.workspace_id !== workspace.id ||
    !uuid.test(plan.id)
  )
    throw new WorkspaceError(404);
  validateFutureInput(plan.inputs, workspace);
  if (
    !hash.test(plan.current_evidence_revision) ||
    !Number.isSafeInteger(plan.revision) ||
    plan.revision < 1 ||
    plan.currency !== plan.inputs.currency ||
    JSON.stringify([...plan.account_ids].sort()) !==
      JSON.stringify([...plan.inputs.account_ids].sort())
  )
    throw new WorkspaceError(503);
  return plan;
}
export async function readFutureInventory(
  tenant: TenantScope,
  workspace: Workspace,
  signal: AbortSignal,
): Promise<FutureInventory> {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const plans = reply(
    await api.POST("/api/v1/analytics/owner/plans/list", {
      body: { query: futureQuery(workspace) },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  if (
    plans.length > 25 ||
    new Set(plans.map((row) => row.id)).size !== plans.length
  )
    throw new WorkspaceError(503);
  plans.forEach((plan) => validateFuturePlan(plan, tenant, workspace));
  signal.throwIfAborted();
  const accounts = reply(
    await api.GET("/api/v1/accounts", {
      params: {
        query: {
          mode: "workspace",
          workspace_id: [workspace.id],
          limit: 100,
          offset: 0,
        },
      },
      signal,
      cache: "no-store",
    }),
  );
  if (
    accounts.length > 100 ||
    accounts.some(
      (row) =>
        row.tenant_id !== tenant.tenant ||
        row.source_workspace_id !== workspace.id,
    ) ||
    new Set(accounts.map((row) => row.id)).size !== accounts.length
  )
    throw new WorkspaceError(404);
  return { plans, accounts, accountsLimited: accounts.length === 100 };
}
export function validateFutureResult(
  value: FutureResult,
  tenant: TenantScope,
  workspace: Workspace,
  conditional: boolean,
): FutureResult {
  const plan = validateFuturePlan(value.plan, tenant, workspace),
    report = value.liquidity.report;
  validateAnalyticsWire(value.liquidity);
  if (
    value.liquidity.plan_id !== plan.id ||
    value.liquidity.planning_revision !== plan.current_evidence_revision ||
    !same(report.inputs, plan.inputs)
  )
    throw new WorkspaceError(409);
  if (
    ![
      value.liquidity.revision,
      value.liquidity.planning_revision,
      value.liquidity.balance_revision,
      value.liquidity.scope_key,
      value.liquidity.authority_revision,
    ].every((row) => hash.test(row))
  )
    throw new WorkspaceError(503);
  if (
    (report.metric_id === "business_unallocated_cash") !==
      (workspace.type === "business") ||
    (!conditional && report.conditional !== null) ||
    (report.readiness !== "ready" &&
      (report.primary !== null || report.conditional !== null)) ||
    (report.readiness === "ready" &&
      (plan.effective_state !== "confirmed" ||
        !report.primary ||
        !report.starting_cash ||
        !report.reserve ||
        !["ready", "ready_with_warnings"].includes(
          value.liquidity.metric_readiness.status,
        )))
  )
    throw new WorkspaceError(503);
  if (report.primary?.income_assumptions.length) throw new WorkspaceError(503);
  const checkMoney = (amount: S["MoneyValue"] | null) => {
    if (
      amount &&
      (amount.currency !== plan.currency || amount.currency_exponent !== 2)
    )
      throw new WorkspaceError(503);
  };
  checkMoney(report.starting_cash);
  checkMoney(report.reserve);
  for (const path of [report.primary, report.conditional])
    if (path) {
      for (const amount of [
        path.estimate,
        path.daily_allowance,
        path.ending_cash,
        path.minimum_cash,
        path.minimum_headroom,
        path.reserve_shortfall,
        path.nominal_cash_shortfall,
      ])
        checkMoney(amount);
      if (
        !dateOnly(path.minimum_headroom_date) ||
        path.minimum_headroom_date < plan.inputs.start ||
        path.minimum_headroom_date >= plan.inputs.end_exclusive
      )
        throw new WorkspaceError(503);
      for (const [id, date, amount] of path.income_assumptions) {
        if (
          !uuid.test(id) ||
          !dateOnly(date) ||
          date < plan.inputs.start ||
          date >= plan.inputs.end_exclusive
        )
          throw new WorkspaceError(503);
        checkMoney(amount);
      }
    }
  const calendar = value.calendar;
  if (calendar) {
    validateAnalyticsWire(calendar);
    if (
      !same(calendar.inputs, plan.inputs) ||
      calendar.plan_revision !== plan.revision ||
      calendar.evidence_revision !== plan.current_evidence_revision
    )
      throw new WorkspaceError(409);
    if (
      calendar.items.length > 100 ||
      new Set(calendar.items.map((row) => row.id)).size !==
        calendar.items.length ||
      calendar.items.some(
        (row) =>
          row.tenant_id !== tenant.tenant ||
          row.workspace_id !== workspace.id ||
          row.plan_id !== plan.id ||
          !plan.account_ids.includes(row.account_id),
      )
    )
      throw new WorkspaceError(404);
    const items = new Map(calendar.items.map((row) => [row.id, row]));
    for (const item of calendar.items) {
      if (item.amount) {
        checkMoney(item.amount.minimum);
        checkMoney(item.amount.maximum);
      }
    }
    if (
      calendar.prepared.calendar.length > calendar.items.length ||
      new Set(calendar.prepared.calendar.map(({ occurrence }) => occurrence.id))
        .size !== calendar.prepared.calendar.length ||
      calendar.prepared.calendar.some(({ occurrence }) => {
        const original = items.get(occurrence.id);
        return (
          !original ||
          !same(occurrence, {
            id: original.id,
            account_id: original.account_id,
            amount: original.amount,
            due: original.due,
            kind: original.kind,
            origin: original.origin,
            series_id: original.series_id ?? null,
            state: original.effective_state,
          })
        );
      })
    )
      throw new WorkspaceError(503);
  }
  return value;
}
export async function readFutureResult(
  tenant: TenantScope,
  workspace: Workspace,
  selected: FuturePlan,
  conditional: boolean,
  signal: AbortSignal,
): Promise<FutureResult> {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant),
    query = futureQuery(workspace, selected.inputs);
  const options = {
    body: { query, id: selected.id },
    headers,
    signal,
    cache: "no-store" as const,
  };
  const plan = validateFuturePlan(
    reply(await api.POST("/api/v1/analytics/owner/plans/read", options)),
    tenant,
    workspace,
  );
  if (
    plan.revision !== selected.revision ||
    plan.current_evidence_revision !== selected.current_evidence_revision
  )
    throw new WorkspaceError(409);
  signal.throwIfAborted();
  const liquidity = await readTodayLiquidity(
    tenant,
    query,
    plan.id,
    conditional,
    signal,
  );
  signal.throwIfAborted();
  const response = await api.POST(
    "/api/v1/analytics/owner/plans/calendar",
    options,
  );
  // A missing trusted server calendar is not an empty calendar or a zero plan.
  const raw = response.data ?? null;
  if (!raw && response.response.status !== 503)
    throw new WorkspaceError(response.response.status);
  // openapi-fetch omits required null-only properties from its inferred response.
  // Verify actual wire presence before restoring the generated DTO type.
  if (
    raw &&
    (!Object.hasOwn(raw.prepared, "estimate") ||
      (raw.prepared as Record<string, unknown>).estimate !== null)
  )
    throw new WorkspaceError(503);
  const calendar = raw as FutureCalendar | null;
  return validateFutureResult(
    { plan, liquidity, calendar, calendarUnavailable: !calendar },
    tenant,
    workspace,
    conditional,
  );
}
export async function writeFuturePlan(
  tenant: TenantScope,
  workspace: Workspace,
  input: FutureInput,
  previous: FuturePlan | null,
  id: string,
  requestId: string,
  signal: AbortSignal,
  current: () => boolean,
): Promise<FuturePlan> {
  validateFutureInput(input, workspace);
  if (!current()) throw new WorkspaceError(409);
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant),
    query = futureQuery(workspace, input);
  const prepared = reply(
    await api.POST("/api/v1/analytics/owner/plans/prepare", {
      body: { query, data: input },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  signal.throwIfAborted();
  if (!current() || !hash.test(prepared.evidence_revision))
    throw new WorkspaceError(409);
  const plan = reply(
    await api.POST("/api/v1/analytics/owner/plans/write", {
      body: {
        query,
        data: input,
        confirmed: true,
        decision: {
          id,
          request_id: requestId,
          expected_revision: previous?.revision ?? 0,
          evidence_revision: prepared.evidence_revision,
          confirmed: true,
        },
      },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  signal.throwIfAborted();
  if (!current()) throw new WorkspaceError(409);
  validateFuturePlan(plan, tenant, workspace);
  if (
    plan.id !== id ||
    plan.revision !== (previous?.revision ?? 0) + 1 ||
    !same(plan.inputs, input)
  )
    throw new WorkspaceError(409);
  return plan;
}
