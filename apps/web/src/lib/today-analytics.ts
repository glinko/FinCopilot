import type { components } from "@fincopilot/api-client";
import { csrfHeaders, workspaceApi, WorkspaceError } from "./workspaces";
import type { TenantScope } from "./tenant-controller";
import type { PresentationView } from "./presentation";

type S = components["schemas"];
export type TodayQuery = S["AnalyticsQuery"];
export type TodayAnalyticsData = {
  balances: S["BalanceResponse"];
  spending: S["SpendingResponse"];
  cashflow: S["CashflowResponse"];
  insights: S["InsightPageResponse"];
  plans: S["PlanView"][];
};
export type Liquidity = S["LiquidityResponse"];
export type Money = S["MoneyValue"];
export function todayPresentationView(
  data: TodayAnalyticsData,
  query: TodayQuery,
  tenant: TenantScope,
  href: string,
): PresentationView<TodayAnalyticsData> {
  return {
    authorityKey: [
      tenant.actor,
      tenant.tenant,
      tenant.sessionGeneration,
      tenant.generation,
      data.balances.authority_revision,
      data.balances.scope_key,
      JSON.stringify(query),
    ].join(":"),
    dataRevision: [
      data.balances.revision,
      data.spending.revision,
      data.cashflow.revision,
      ...data.plans.map(
        (p) => `${p.id}:${p.revision}:${p.current_evidence_revision}`,
      ),
      ...data.insights.items.map(
        (p) => `${p.id}:${p.revision}:${p.current_evidence_revision}`,
      ),
    ].join(":"),
    href,
    data,
  };
}
const revision = /^[a-f0-9]{64}$/;
export const dateOnly = (v: string) =>
  /^\d{4}-\d{2}-\d{2}$/.test(v) &&
  Number.isFinite(Date.parse(v + "T00:00:00Z")) &&
  new Date(v + "T00:00:00Z").toISOString().slice(0, 10) === v;

/** Checks transport representation, never computes a financial value. */
export function validateAnalyticsWire(value: unknown, depth = 0): void {
  if (depth > 30 || value === undefined) throw new WorkspaceError(503);
  if (value === null || typeof value !== "object") return;
  if (Array.isArray(value)) {
    for (const item of value) validateAnalyticsWire(item, depth + 1);
    return;
  }
  const row = value as Record<string, unknown>;
  if (
    "amount_minor" in row &&
    (typeof row.amount_minor !== "string" ||
      !/^(?:0|-?[1-9][0-9]{0,63})$/.test(row.amount_minor) ||
      !["USD", "EUR"].includes(String(row.currency)) ||
      row.currency_exponent !== 2)
  )
    throw new WorkspaceError(503);
  for (const [key, item] of Object.entries(row)) {
    if (
      ["numerator", "numerator_minor", "denominator"].includes(key) &&
      (typeof item !== "string" || !/^-?[0-9]+$/.test(item))
    )
      throw new WorkspaceError(503);
    validateAnalyticsWire(item, depth + 1);
  }
}

export function validateTodayAnalytics(
  data: TodayAnalyticsData,
  query: TodayQuery,
  tenant: TenantScope,
): TodayAnalyticsData {
  validateAnalyticsWire(data);
  const envelopes = [data.balances, data.spending, data.cashflow];
  for (const envelope of envelopes) {
    if (
      !revision.test(envelope.scope_key) ||
      !revision.test(envelope.revision) ||
      !revision.test(envelope.authority_revision) ||
      !Number.isFinite(Date.parse(envelope.evaluated_at))
    )
      throw new WorkspaceError(503);
    if (
      envelope.scope_key !== data.balances.scope_key ||
      envelope.authority_revision !== data.balances.authority_revision
    )
      throw new WorkspaceError(409);
  }
  const allowed = (workspace: string, account?: string) =>
    query.workspace_ids.includes(workspace) &&
    (!account || !query.account_ids || query.account_ids.includes(account));
  if (
    query.currency &&
    [
      ...data.balances.report.groups,
      ...data.balances.report.workspace_groups,
      ...data.balances.report.accounts,
      ...data.spending.report.groups,
      ...data.cashflow.income.groups,
      ...data.cashflow.cash.groups,
    ].some((row) => row.currency !== query.currency)
  )
    throw new WorkspaceError(409);
  for (const account of data.balances.report.accounts)
    if (!allowed(account.workspace_id, account.account_id))
      throw new WorkspaceError(404);
  if (data.plans.length > 25 || data.insights.items.length > 25)
    throw new WorkspaceError(503);
  for (const plan of data.plans)
    if (
      plan.tenant_id !== tenant.tenant ||
      plan.owner_id !== tenant.actor ||
      !allowed(plan.workspace_id) ||
      plan.account_ids.some((id) => !allowed(plan.workspace_id, id))
    )
      throw new WorkspaceError(404);
  for (const item of data.insights.items)
    if (
      item.tenant_id !== tenant.tenant ||
      item.workspace_ids.length !== query.workspace_ids.length ||
      item.workspace_ids.some((id) => !allowed(id)) ||
      (query.account_ids &&
        item.account_ids.some((id) => !query.account_ids!.includes(id)))
    )
      throw new WorkspaceError(404);
  for (const report of [data.spending.report, data.cashflow.income])
    if (
      report.request.start !== query.start ||
      report.request.end_exclusive !== query.end_exclusive ||
      report.request.basis !== query.basis
    )
      throw new WorkspaceError(409);
  return data;
}

function result<T>(reply: { data?: T; response: Response }): T {
  if (!reply.data) throw new WorkspaceError(reply.response.status);
  return reply.data;
}
export async function readTodayAnalytics(
  tenant: TenantScope,
  query: TodayQuery,
  signal: AbortSignal,
): Promise<TodayAnalyticsData> {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const options = {
    body: { query },
    headers,
    signal,
    cache: "no-store" as const,
  };
  // Each read holds the same browser-session authority transaction. Fan-out
  // would occupy the small shared SQL pool with waiters on that one lock,
  // starving session/tenant verification instead of running calculations faster.
  const balances = result(
    await api.POST("/api/v1/analytics/owner/balances", options),
  );
  signal.throwIfAborted();
  const spending = result(
    await api.POST("/api/v1/analytics/owner/spending", {
      ...options,
      body: { query, period: "month" },
    }),
  );
  signal.throwIfAborted();
  const cashflow = result(
    await api.POST("/api/v1/analytics/owner/cashflow", {
      ...options,
      body: { query, period: "month" },
    }),
  );
  signal.throwIfAborted();
  const insights = result(
    await api.POST("/api/v1/analytics/owner/insights/page", {
      ...options,
      body: { query, limit: 25 },
    }),
  );
  signal.throwIfAborted();
  const plans = result(
    await api.POST("/api/v1/analytics/owner/plans/list", options),
  );
  return validateTodayAnalytics(
    {
      balances,
      spending,
      cashflow,
      insights,
      plans,
    },
    query,
    tenant,
  );
}
export async function readTodayLiquidity(
  tenant: TenantScope,
  query: TodayQuery,
  id: string,
  conditional: boolean,
  signal: AbortSignal,
): Promise<Liquidity> {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const raw = result(
    await api.POST("/api/v1/analytics/owner/liquidity", {
      body: { query, id, include_confirmed_income: conditional },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  validateAnalyticsWire(raw);
  if (
    !raw.balance_observed_at.every(
      (row) =>
        row.length === 2 &&
        typeof row[0] === "string" &&
        (row[1] === null || typeof row[1] === "string"),
    )
  )
    throw new WorkspaceError(503);
  // openapi-fetch widens JSON tuple arrays; validate tuple cardinality before
  // restoring the generated DTO type, without copying/recalculating values.
  for (const path of [raw.report.primary, raw.report.conditional])
    if (
      path &&
      !path.income_assumptions.every(
        (row) =>
          row.length === 3 &&
          typeof row[0] === "string" &&
          typeof row[1] === "string" &&
          typeof row[2] === "object",
      )
    )
      throw new WorkspaceError(503);
  const value = raw as Liquidity;
  if (
    value.plan_id !== id ||
    value.report.inputs.workspace_id !== query.workspace_ids[0] ||
    !revision.test(value.scope_key) ||
    !revision.test(value.authority_revision) ||
    !revision.test(value.revision)
  )
    throw new WorkspaceError(404);
  if (
    value.report.readiness !== "ready" &&
    (value.report.primary !== null || value.report.conditional !== null)
  )
    throw new WorkspaceError(503);
  return value;
}

export function qualityReason(reason: string): string {
  if (/stale|too_old/.test(reason))
    return "Source observations are out of date.";
  if (/calendar/.test(reason))
    return "A trusted reporting calendar is required.";
  if (/policy|profile/.test(reason))
    return "A verified metric policy is required.";
  if (/available/.test(reason))
    return "Available cash has not been established.";
  if (/coverage|complete/.test(reason))
    return "Coverage has not been established as complete.";
  if (/consent|authority|permission|scope/.test(reason))
    return "Current source authorization or selection needs verification.";
  if (/reserve/.test(reason)) return "Reserve assumptions need confirmation.";
  if (/pending|reflection/.test(reason))
    return "Pending activity or its cash reflection needs verification.";
  return "Additional source or planning verification is required.";
}
export function analyticsError(value: unknown): string {
  const status = value instanceof WorkspaceError ? value.status : 503;
  return status === 401
    ? "Your session needs renewal. Sign in again."
    : status === 403 || status === 404
      ? "Access could not be verified. Previous figures have been removed."
      : status === 409
        ? "The source or selection changed. Reload current analytics."
        : status === 422
          ? "The selected dates, accounts or reporting basis are not supported."
          : "Analytics are unavailable. Previous figures have been removed; retry when the source is available.";
}
