import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import {
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
  type Workspace,
  type WorkspaceScope,
} from "./workspaces";
import {
  validateAnalyticsWire,
  validateOwnerMetrics,
  type OwnerCashMetrics,
} from "./owner-metrics";

type S = components["schemas"];
export type OwnerDashboardData = OwnerCashMetrics;
export type OwnerDashboardContext = Readonly<{
  kind: "owner";
  view: "business" | "unified";
  tenantId: string;
  workspaceIds: readonly string[];
  workspaces: readonly Workspace[];
}>;
export type RecipientDashboardData = S["RecipientSummaryResponse"];
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const revision = /^[a-f0-9]{64}$/;
const object = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === "object" && !Array.isArray(value);
const id = (value: unknown): value is string =>
  typeof value === "string" && uuid.test(value);
const dateOnly = (value: unknown): value is string =>
  typeof value === "string" &&
  /^\d{4}-\d{2}-\d{2}$/.test(value) &&
  Number.isFinite(Date.parse(value + "T00:00:00Z")) &&
  new Date(value + "T00:00:00Z").toISOString().slice(0, 10) === value;
function uniqueIds(value: unknown, maximum = 100): value is string[] {
  return (
    Array.isArray(value) &&
    value.length > 0 &&
    value.length <= maximum &&
    value.every(id) &&
    new Set(value).size === value.length
  );
}
function exactKeys(
  value: unknown,
  keys: readonly string[],
): value is Record<string, unknown> {
  return (
    object(value) &&
    Object.keys(value).length === keys.length &&
    keys.every((key) => Object.hasOwn(value, key))
  );
}

/** Context metadata is not a grant; every read still checks current server authority. */
export function buildOwnerDashboardContext(
  items: Workspace[],
  scope: WorkspaceScope | null,
  tenantId: string,
): OwnerDashboardContext | null {
  if (!scope) return null;
  if (!Array.isArray(items) || !Array.isArray(scope.workspace_ids))
    throw new WorkspaceError(503);
  if (!id(tenantId) || scope.tenant_id !== tenantId)
    throw new WorkspaceError(404);
  if (scope.mode === "unified" && !scope.workspace_ids.length && !items.length)
    return null;
  if (
    !uniqueIds(scope.workspace_ids) ||
    !["workspace", "unified"].includes(scope.mode)
  )
    throw new WorkspaceError(422);
  if (scope.mode === "workspace" && scope.workspace_ids.length !== 1)
    throw new WorkspaceError(422);
  const selected: Workspace[] = [];
  for (const identity of scope.workspace_ids) {
    const matches = items.filter((row) => row.id === identity);
    const row = matches[0];
    if (
      matches.length !== 1 ||
      !row ||
      row.tenant_id !== tenantId ||
      row.role !== "Owner" ||
      !["personal", "household", "business"].includes(row.type) ||
      !Number.isSafeInteger(row.version) ||
      row.version < 1
    )
      throw new WorkspaceError(404);
    selected.push(row);
  }
  if (scope.mode === "workspace" && selected[0].type !== "business")
    return null;
  return Object.freeze({
    kind: "owner",
    view: scope.mode === "unified" ? "unified" : "business",
    tenantId,
    workspaceIds: Object.freeze([...scope.workspace_ids]),
    workspaces: Object.freeze(selected),
  });
}

/** Reporting dates only; all monetary and qualification values come from the server. */
export function defaultOwnerDashboardQuery(
  context: OwnerDashboardContext,
): S["AnalyticsQuery"] {
  const now = new Date();
  const end = new Date(
    Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1),
  );
  return {
    view: context.view,
    workspace_ids: [...context.workspaceIds],
    account_ids: null,
    start: `${now.getUTCFullYear()}-${String(now.getUTCMonth() + 1).padStart(2, "0")}-01`,
    end_exclusive: end.toISOString().slice(0, 10),
    basis: "account_activity",
    currency: null,
    include_pending: false,
  };
}

function validateQuery(query: S["AnalyticsQuery"]): void {
  if (
    !query ||
    !["business", "unified"].includes(query.view) ||
    !uniqueIds(query.workspace_ids) ||
    (query.view === "business" && query.workspace_ids.length !== 1) ||
    (query.account_ids != null && !uniqueIds(query.account_ids)) ||
    !["account_activity", "economic_purpose"].includes(query.basis) ||
    typeof query.include_pending !== "boolean" ||
    (query.currency != null && !["USD", "EUR"].includes(query.currency)) ||
    !dateOnly(query.start) ||
    !dateOnly(query.end_exclusive) ||
    query.start >= query.end_exclusive ||
    (Date.parse(query.end_exclusive) - Date.parse(query.start)) / 86400000 >
      3660
  )
    throw new WorkspaceError(422);
}

function validateOwnerDashboard(
  data: OwnerDashboardData,
  query: S["AnalyticsQuery"],
): OwnerDashboardData {
  try {
    if (!exactKeys(data, ["balances", "cashflow"]))
      throw new WorkspaceError(503);
    for (const list of [
      data.balances.report.groups,
      data.balances.report.workspace_groups,
      data.balances.report.accounts,
      data.cashflow.income.groups.flatMap((group) =>
        group.spending ? [group.spending] : [],
      ),
      data.cashflow.income.groups,
      data.cashflow.cash.groups,
    ]) {
      if (!Array.isArray(list) || list.length > 100)
        throw new WorkspaceError(503);
      for (const row of list)
        if (
          !row ||
          !["USD", "EUR"].includes(row.currency) ||
          row.currency_exponent !== 2
        )
          throw new WorkspaceError(503);
    }
    validateOwnerMetrics(data, query);
    if (typeof data.balances.accounts_truncated !== "boolean")
      throw new WorkspaceError(503);
    const accounts = new Map(
      data.balances.report.accounts.map((row) => [
        row.account_id,
        row.workspace_id,
      ]),
    );
    if (accounts.size !== data.balances.report.accounts.length)
      throw new WorkspaceError(503);
    for (const envelope of [data.balances, data.cashflow])
      if (
        typeof envelope.rule_version !== "string" ||
        !envelope.rule_version ||
        !/T.*(?:Z|\+00:00)$/.test(envelope.evaluated_at)
      )
        throw new WorkspaceError(503);
    if (!revision.test(data.cashflow.source_revision))
      throw new WorkspaceError(503);
    for (const row of data.balances.report.workspace_groups)
      if (!row.workspace_id || !query.workspace_ids.includes(row.workspace_id))
        throw new WorkspaceError(404);
    const check = (value: unknown, currency?: string): void => {
      if (!value || typeof value !== "object") return;
      if (Array.isArray(value)) {
        for (const item of value) check(item, currency);
        return;
      }
      const row = value as Record<string, unknown>;
      const ownCurrency =
        typeof row.currency === "string" ? row.currency : currency;
      if (
        row.currency != null &&
        (!["USD", "EUR"].includes(String(row.currency)) ||
          ("currency_exponent" in row && row.currency_exponent !== 2))
      )
        throw new WorkspaceError(503);
      if (currency && ownCurrency !== currency) throw new WorkspaceError(409);
      if (query.currency && ownCurrency && ownCurrency !== query.currency)
        throw new WorkspaceError(409);
      for (const key of [
        "workspace_id",
        "source_workspace_id",
        "target_workspace_id",
      ])
        if (
          row[key] != null &&
          (!id(row[key]) ||
            (!(key === "workspace_id" && row.dimension === "purpose") &&
              !query.workspace_ids.includes(row[key])))
        )
          throw new WorkspaceError(404);
      for (const key of ["workspace_ids", "purpose_workspaces"])
        if (
          row[key] != null &&
          (!Array.isArray(row[key]) ||
            !row[key].length ||
            row[key].length > 100 ||
            new Set(row[key]).size !== row[key].length ||
            row[key].some(
              (workspace) =>
                !id(workspace) || !query.workspace_ids.includes(workspace),
            ))
        )
          throw new WorkspaceError(404);
      if (
        row.account_id != null &&
        (!id(row.account_id) ||
          (!accounts.has(row.account_id) &&
            !data.balances.accounts_truncated) ||
          (query.account_ids && !query.account_ids.includes(row.account_id)) ||
          (accounts.has(row.account_id) &&
            typeof row.workspace_id === "string" &&
            accounts.get(row.account_id) !== row.workspace_id))
      )
        throw new WorkspaceError(404);
      for (const key of ["account_ids", "missing_account_ids"])
        if (
          row[key] !== undefined &&
          (!Array.isArray(row[key]) ||
            new Set(row[key]).size !== row[key].length ||
            row[key].some(
              (account) =>
                !id(account) ||
                (!accounts.has(account) && !data.balances.accounts_truncated) ||
                (query.account_ids && !query.account_ids.includes(account)),
            ))
        )
          throw new WorkspaceError(404);
      for (const item of Object.values(row)) check(item, ownCurrency);
    };
    check(data);
    if (
      data.cashflow.cash.request.start !== query.start ||
      data.cashflow.cash.request.end_exclusive !== query.end_exclusive
    )
      throw new WorkspaceError(409);
    return data;
  } catch (error) {
    if (error instanceof WorkspaceError) throw error;
    throw new WorkspaceError(503);
  }
}

function result<T>(reply: { data?: T; response: Response }): T {
  if (!reply.data) throw new WorkspaceError(reply.response.status);
  return reply.data;
}

export async function readOwnerDashboard(
  tenant: TenantScope,
  query: S["AnalyticsQuery"],
  signal: AbortSignal,
): Promise<OwnerDashboardData> {
  validateQuery(query);
  signal.throwIfAborted();
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  const options = {
    body: { query },
    headers,
    signal,
    cache: "no-store" as const,
  };
  const balances = result(
    await api.POST("/api/v1/analytics/owner/balances", options),
  );
  signal.throwIfAborted();
  const cashflow = result(
    await api.POST("/api/v1/analytics/owner/cashflow", {
      ...options,
      body: { query, period: "month" },
    }),
  );
  signal.throwIfAborted();
  // Cashflow already contains the server's canonical SpendingGroup for each
  // income currency. Consume that DTO directly; do not repeat its calculation
  // or invent a standalone spending envelope/revision.
  return validateOwnerDashboard({ balances, cashflow }, query);
}

function validateRecipientDashboard(
  value: RecipientDashboardData,
  businessId: string,
  projectionIds: string[],
): RecipientDashboardData {
  try {
    if (
      !exactKeys(value, ["data", "evidence", "scope_key", "cache_key"]) ||
      !revision.test(value.scope_key) ||
      !revision.test(value.cache_key)
    )
      throw new WorkspaceError(503);
    const data = value.data;
    if (
      !exactKeys(data, [
        "status",
        "reason",
        "metric",
        "coverage",
        "items",
        "totals",
        "groups",
        "revision",
      ]) ||
      !revision.test(data.revision) ||
      data.metric !== "granted_business_expenses_v1" ||
      data.coverage !== "selected_grants_only" ||
      !["ready", "withheld"].includes(data.status) ||
      (data.status === "ready"
        ? data.reason !== null
        : !["unproven_overlap", "canonical_proof_unavailable"].includes(
            String(data.reason),
          ))
    )
      throw new WorkspaceError(503);
    for (const list of [data.items, data.totals, data.groups, value.evidence])
      if (!Array.isArray(list) || list.length > 100)
        throw new WorkspaceError(503);
    if (
      !data.items.length ||
      data.items.length > projectionIds.length ||
      (data.status === "withheld" && (data.totals.length || data.groups.length))
    )
      throw new WorkspaceError(503);
    validateAnalyticsWire(value);
    const ids = new Set<string>();
    const merchant = (entry: unknown) =>
      entry === null || (typeof entry === "string" && entry.length <= 255);
    for (const item of data.items) {
      if (
        !exactKeys(item, [
          "id",
          "business_id",
          "amount_minor",
          "currency",
          "currency_exponent",
          "date",
          "merchant",
          "purpose",
        ]) ||
        !id(item.id) ||
        !projectionIds.includes(item.id) ||
        ids.has(item.id) ||
        item.business_id !== businessId ||
        item.purpose !== "business" ||
        !/^-[1-9][0-9]{0,18}$/.test(item.amount_minor) ||
        !dateOnly(item.date) ||
        !merchant(item.merchant)
      )
        throw new WorkspaceError(404);
      ids.add(item.id);
    }
    const totals = new Set<string>(),
      groups = new Set<string>();
    for (const [isGroup, rows] of [
      [false, data.totals],
      [true, data.groups],
    ] as const) {
      for (const item of rows) {
        if (
          !exactKeys(item, [
            "business_id",
            "currency",
            "currency_exponent",
            "amount_minor",
            "count",
            ...(isGroup ? ["date", "merchant"] : []),
          ]) ||
          item.business_id !== businessId ||
          !/^(?:0|[1-9][0-9]{0,63})$/.test(item.amount_minor) ||
          !Number.isSafeInteger(item.count) ||
          item.count < 1 ||
          item.count > 100
        )
          throw new WorkspaceError(503);
        const group = item as S["RecipientGroup"];
        if (isGroup && (!dateOnly(group.date) || !merchant(group.merchant)))
          throw new WorkspaceError(503);
        const identity = JSON.stringify([
          item.currency,
          item.currency_exponent,
          ...(isGroup ? [group.date, group.merchant] : []),
        ]);
        const seen = isGroup ? groups : totals;
        if (seen.has(identity)) throw new WorkspaceError(503);
        seen.add(identity);
      }
    }
    if (value.evidence.length !== ids.size) throw new WorkspaceError(503);
    const evidenceIds = new Set<string>();
    for (const evidence of value.evidence) {
      if (
        !exactKeys(evidence, ["kind", "object_id", "scope_key", "revision"]) ||
        evidence.kind !== "recipient" ||
        !ids.has(evidence.object_id) ||
        evidenceIds.has(evidence.object_id) ||
        evidence.scope_key !== value.scope_key ||
        !revision.test(evidence.revision)
      )
        throw new WorkspaceError(404);
      evidenceIds.add(evidence.object_id);
    }
    return value;
  } catch (error) {
    if (error instanceof WorkspaceError) throw error;
    throw new WorkspaceError(503);
  }
}

/** The exact selected grants remain visibly partial; never resolve an Owner source. */
export async function readRecipientDashboard(
  tenant: TenantScope,
  businessId: string,
  projectionIds: string[],
  signal: AbortSignal,
): Promise<RecipientDashboardData> {
  if (!id(businessId) || !uniqueIds(projectionIds, 25))
    throw new WorkspaceError(422);
  signal.throwIfAborted();
  const headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  const data = result(
    await workspaceApi(tenant).POST("/api/v1/analytics/recipient/summary", {
      body: { business_id: businessId, projection_ids: [...projectionIds] },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  signal.throwIfAborted();
  return validateRecipientDashboard(data, businessId, projectionIds);
}
