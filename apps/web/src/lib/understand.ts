import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import {
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
  type Workspace,
  type WorkspaceScope,
} from "./workspaces";
import { validateAnalyticsWire } from "./owner-metrics";
import { dateOnly } from "./today-analytics";

type S = components["schemas"];
export type UnderstandQuery = S["AnalyticsQuery"];
export type UnderstandReport = S["CashflowResponse"];
export type UnderstandTrends = S["TrendsResponse"];
export type UnderstandContext = {
  view: UnderstandQuery["view"];
  ids: string[];
  names: string[];
};
const idPattern =
  /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
const revision = /^[a-f0-9]{64}$/;

/** Metadata chooses a request, never creates a source permission. */
export function understandContext(
  items: Workspace[],
  scope: WorkspaceScope | null,
  tenant: string,
): UnderstandContext | null {
  if (
    !scope ||
    scope.tenant_id !== tenant ||
    !scope.workspace_ids.length ||
    new Set(scope.workspace_ids).size !== scope.workspace_ids.length
  )
    return null;
  const selected = scope.workspace_ids.map((identity) =>
    items.filter((row) => row.id === identity),
  );
  if (
    selected.some(
      (rows) =>
        rows.length !== 1 ||
        rows[0].tenant_id !== tenant ||
        rows[0].role !== "Owner" ||
        !["personal", "household", "business"].includes(rows[0].type),
    )
  )
    return null;
  if (scope.mode === "workspace" && selected.length !== 1) return null;
  return {
    view: scope.mode === "unified" ? "unified" : selected[0][0].type,
    ids: [...scope.workspace_ids],
    names: selected.map((rows) => rows[0].name),
  };
}

export function defaultUnderstandQuery(
  context: UnderstandContext,
  now = new Date(),
): UnderstandQuery {
  const year = now.getUTCFullYear(),
    month = now.getUTCMonth();
  return {
    view: context.view,
    workspace_ids: [...context.ids],
    account_ids: null,
    start: new Date(Date.UTC(year, month, 1)).toISOString().slice(0, 10),
    end_exclusive: new Date(Date.UTC(year, month, now.getUTCDate() + 1))
      .toISOString()
      .slice(0, 10),
    basis: "account_activity",
    currency: null,
    include_pending: false,
  };
}

export function validateUnderstandQuery(query: UnderstandQuery): void {
  if (
    !query ||
    !["personal", "household", "business", "unified"].includes(query.view) ||
    !query.workspace_ids.length ||
    query.workspace_ids.length > 100 ||
    new Set(query.workspace_ids).size !== query.workspace_ids.length ||
    !query.workspace_ids.every((id) => idPattern.test(id)) ||
    (query.view !== "unified" && query.workspace_ids.length !== 1) ||
    !["account_activity", "economic_purpose"].includes(query.basis) ||
    (query.currency != null && !["USD", "EUR"].includes(query.currency)) ||
    !dateOnly(query.start) ||
    !dateOnly(query.end_exclusive) ||
    query.start >= query.end_exclusive ||
    (Date.parse(query.end_exclusive) - Date.parse(query.start)) / 86400000 >
      3660 ||
    typeof query.include_pending !== "boolean" ||
    (query.account_ids != null &&
      (!query.account_ids.length ||
        query.account_ids.length > 100 ||
        new Set(query.account_ids).size !== query.account_ids.length ||
        !query.account_ids.every((id) => idPattern.test(id))))
  )
    throw new WorkspaceError(422);
}

function envelope(value: {
  scope_key: string;
  authority_revision: string;
  revision: string;
  evaluated_at: string;
}) {
  if (
    !value ||
    !revision.test(value.scope_key) ||
    !revision.test(value.authority_revision) ||
    !revision.test(value.revision) ||
    !Number.isFinite(Date.parse(value.evaluated_at))
  )
    throw new WorkspaceError(503);
  validateAnalyticsWire(value);
}

/** Reject mismatched scope metadata and imprecise wire money instead of repairing it. */
export function validateUnderstandReport(
  value: UnderstandReport,
  query: UnderstandQuery,
): UnderstandReport {
  try {
    envelope(value);
    if (
      !revision.test(value.source_revision) ||
      value.income.request.start !== query.start ||
      value.income.request.end_exclusive !== query.end_exclusive ||
      value.income.request.basis !== query.basis ||
      value.cash.request.start !== query.start ||
      value.cash.request.end_exclusive !== query.end_exclusive ||
      value.income.groups.length > 100 ||
      value.cash.groups.length > 100
    )
      throw new WorkspaceError(409);
    const scan = (item: unknown, currency?: string): void => {
      if (!item || typeof item !== "object") return;
      if (Array.isArray(item)) {
        for (const row of item) scan(row, currency);
        return;
      }
      const row = item as Record<string, unknown>;
      const ownCurrency =
        typeof row.currency === "string" ? row.currency : currency;
      if (
        (ownCurrency && !["USD", "EUR"].includes(ownCurrency)) ||
        (query.currency && ownCurrency && ownCurrency !== query.currency) ||
        (currency && ownCurrency !== currency)
      )
        throw new WorkspaceError(409);
      for (const key of ["workspace_id", "source_workspace_id"])
        if (
          row[key] != null &&
          (typeof row[key] !== "string" ||
            !query.workspace_ids.includes(row[key] as string))
        ) {
          // Purpose buckets describe the target attribution; they do not grant its source.
          if (!(key === "workspace_id" && row.dimension === "purpose"))
            throw new WorkspaceError(404);
        }
      if (
        row.account_id != null &&
        (typeof row.account_id !== "string" ||
          !idPattern.test(row.account_id) ||
          (query.account_ids && !query.account_ids.includes(row.account_id)))
      )
        throw new WorkspaceError(404);
      if (
        row.transaction_ids != null &&
        (!Array.isArray(row.transaction_ids) ||
          row.transaction_ids.length > 100 ||
          new Set(row.transaction_ids).size !== row.transaction_ids.length ||
          row.transaction_ids.some(
            (id) => typeof id !== "string" || !idPattern.test(id),
          ))
      )
        throw new WorkspaceError(503);
      for (const child of Object.values(row)) scan(child, ownCurrency);
    };
    scan(value);
    return value;
  } catch (error) {
    if (error instanceof WorkspaceError) throw error;
    throw new WorkspaceError(503);
  }
}

export async function readUnderstand(
  tenant: TenantScope,
  query: UnderstandQuery,
  signal: AbortSignal,
): Promise<UnderstandReport> {
  validateUnderstandQuery(query);
  signal.throwIfAborted();
  const headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  const result = await workspaceApi(tenant).POST(
    "/api/v1/analytics/owner/cashflow",
    { body: { query, period: "month" }, headers, signal, cache: "no-store" },
  );
  if (!result.data) throw new WorkspaceError(result.response.status);
  signal.throwIfAborted();
  return validateUnderstandReport(result.data, query);
}

/** Calendar controls only; equal elapsed MTD windows match the server's defined clipping. */
export function understandComparison(
  query: UnderstandQuery,
  mode: "previous_period" | "month_to_date",
  asOf = new Date(),
): S["TrendsRequest"] {
  validateUnderstandQuery(query);
  if (mode === "previous_period") {
    const days =
      (Date.parse(query.end_exclusive) - Date.parse(query.start)) / 86400000;
    const prior = new Date(Date.parse(query.start) - days * 86400000)
      .toISOString()
      .slice(0, 10);
    if (!dateOnly(prior)) throw new WorkspaceError(422);
    return {
      query,
      previous_start: prior,
      previous_end_exclusive: query.start,
      mode: "equal_elapsed",
    };
  }
  const year = asOf.getUTCFullYear(),
    month = asOf.getUTCMonth();
  const current = new Date(Date.UTC(year, month, 1)),
    previous = new Date(Date.UTC(year, month - 1, 1));
  const elapsed = Math.min(
    asOf.getUTCDate(),
    new Date(Date.UTC(year, month, 0)).getUTCDate(),
  );
  return {
    query: {
      ...query,
      start: current.toISOString().slice(0, 10),
      end_exclusive: new Date(current.getTime() + elapsed * 86400000)
        .toISOString()
        .slice(0, 10),
    },
    previous_start: previous.toISOString().slice(0, 10),
    previous_end_exclusive: new Date(previous.getTime() + elapsed * 86400000)
      .toISOString()
      .slice(0, 10),
    mode: "equal_elapsed",
  };
}

export function validateUnderstandTrends(
  value: UnderstandTrends,
  request: S["TrendsRequest"],
): UnderstandTrends {
  try {
    envelope(value);
    const periods = value.report.periods;
    validateUnderstandQuery(value.previous_query);
    const previous = value.previous_query;
    if (
      !revision.test(value.current_revision) ||
      !revision.test(value.previous_revision) ||
      !revision.test(value.current_source_revision) ||
      !revision.test(value.previous_source_revision) ||
      !revision.test(value.previous_scope_key) ||
      previous.start !== request.previous_start ||
      previous.end_exclusive !== request.previous_end_exclusive ||
      previous.view !== request.query.view ||
      previous.basis !== request.query.basis ||
      previous.currency !== request.query.currency ||
      previous.include_pending !== request.query.include_pending ||
      JSON.stringify(previous.workspace_ids) !==
        JSON.stringify(request.query.workspace_ids) ||
      (request.query.account_ids &&
        (!previous.account_ids ||
          previous.account_ids.some(
            (id) => !request.query.account_ids!.includes(id),
          ))) ||
      periods.current.start !== request.query.start ||
      periods.current.end_exclusive !== request.query.end_exclusive ||
      periods.previous.start !== request.previous_start ||
      periods.previous.end_exclusive !== request.previous_end_exclusive ||
      periods.mode !== request.mode ||
      value.report.groups.length > 100 ||
      value.report.groups.some(
        (g) => request.query.currency && g.currency !== request.query.currency,
      )
    )
      throw new WorkspaceError(409);
    for (const group of value.report.groups)
      for (const metric of [
        ...group.metrics,
        ...group.contributors.map((c) => c.change),
      ]) {
        for (const ids of [metric.current_ids, metric.previous_ids])
          if (
            !Array.isArray(ids) ||
            ids.length > 100 ||
            new Set(ids).size !== ids.length ||
            ids.some((id) => !idPattern.test(id))
          )
            throw new WorkspaceError(503);
        for (const amount of [
          metric.current_observed,
          metric.previous_observed,
          metric.observed_change,
          metric.absolute_change,
        ])
          if (amount && amount.currency !== group.currency)
            throw new WorkspaceError(503);
        if (
          !metric.comparable &&
          (metric.absolute_change !== null || metric.relative_change !== null)
        )
          throw new WorkspaceError(503);
        if (
          metric.relative_change &&
          BigInt(metric.relative_change.denominator) <= 0n
        )
          throw new WorkspaceError(503);
      }
    return value;
  } catch (error) {
    if (error instanceof WorkspaceError) throw error;
    throw new WorkspaceError(503);
  }
}

export async function readUnderstandTrends(
  tenant: TenantScope,
  request: S["TrendsRequest"],
  signal: AbortSignal,
): Promise<UnderstandTrends> {
  validateUnderstandQuery(request.query);
  signal.throwIfAborted();
  const headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  const result = await workspaceApi(tenant).POST(
    "/api/v1/analytics/owner/trends",
    { body: request, headers, signal, cache: "no-store" },
  );
  if (!result.data) throw new WorkspaceError(result.response.status);
  signal.throwIfAborted();
  return validateUnderstandTrends(result.data, request);
}

/** Visual scale only. Exact values remain in the identical table/labels. */
export function understandBarWidth(amount: string, maximum: string): string {
  const value = BigInt(amount),
    max = BigInt(maximum);
  const absolute = value < 0n ? -value : value;
  return max > 0n ? `${(absolute * 10000n) / max / 100n}%` : "0%";
}

/** Exact unitless relative change, truncating display at two decimal places. */
export function understandPercent(value: S["ExactRatioView"] | null): string {
  if (!value) return "Undefined";
  const numerator = BigInt(value.numerator),
    denominator = BigInt(value.denominator);
  if (denominator <= 0n) return "Undefined";
  const hundredths = (numerator * 10000n) / denominator,
    abs = hundredths < 0n ? -hundredths : hundredths;
  return `${hundredths < 0n ? "−" : ""}${abs / 100n}.${String(abs % 100n).padStart(2, "0")}%`;
}

export type UnderstandEvidenceData = S["OwnerMetricEvidenceResponse"];
export type UnderstandEvidenceProof = Pick<
  UnderstandReport,
  "scope_key" | "authority_revision" | "source_revision"
>;

export function validateUnderstandEvidence(
  value: UnderstandEvidenceData,
  tenant: TenantScope,
  query: UnderstandQuery,
  report: UnderstandEvidenceProof,
  identities: string[],
): UnderstandEvidenceData {
  try {
    validateAnalyticsWire(value);
    if (
      value.scope_key !== report.scope_key ||
      value.authority_revision !== report.authority_revision ||
      value.source_revision !== report.source_revision ||
      value.coverage !== "bounded_local_window" ||
      typeof value.truncated !== "boolean" ||
      value.items.length !== identities.length ||
      value.evidence.length !== identities.length ||
      new Set(value.items.map((row) => row.transaction.id)).size !==
        identities.length ||
      new Set(value.evidence.map((ref) => ref.object_id)).size !==
        identities.length
    )
      throw new WorkspaceError(409);
    for (const row of value.items)
      if (
        !identities.includes(row.transaction.id) ||
        row.transaction.tenant_id !== tenant.tenant ||
        !query.workspace_ids.includes(row.transaction.source_workspace_id) ||
        (query.account_ids &&
          !query.account_ids.includes(row.transaction.account_id)) ||
        row.transaction.transaction_date < query.start ||
        row.transaction.transaction_date >= query.end_exclusive ||
        (query.currency && row.transaction.amount.currency !== query.currency)
      )
        throw new WorkspaceError(404);
    for (const reference of value.evidence)
      if (
        reference.kind !== "owner" ||
        reference.scope_key !== report.scope_key ||
        !identities.includes(reference.object_id) ||
        !revision.test(reference.revision)
      )
        throw new WorkspaceError(409);
    return value;
  } catch (error) {
    if (error instanceof WorkspaceError) throw error;
    throw new WorkspaceError(503);
  }
}

export async function readUnderstandEvidence(
  tenant: TenantScope,
  query: UnderstandQuery,
  report: UnderstandEvidenceProof,
  identities: string[],
  signal: AbortSignal,
): Promise<UnderstandEvidenceData> {
  validateUnderstandQuery(query);
  if (
    !identities.length ||
    identities.length > 25 ||
    new Set(identities).size !== identities.length ||
    !identities.every((id) => idPattern.test(id))
  )
    throw new WorkspaceError(422);
  signal.throwIfAborted();
  const headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  const result = await workspaceApi(tenant).POST(
    "/api/v1/analytics/owner/evidence/metric",
    {
      body: {
        query,
        source_revision: report.source_revision,
        transaction_ids: identities,
      },
      headers,
      signal,
      cache: "no-store",
    },
  );
  if (!result.data) throw new WorkspaceError(result.response.status);
  signal.throwIfAborted();
  return validateUnderstandEvidence(
    result.data,
    tenant,
    query,
    report,
    identities,
  );
}
