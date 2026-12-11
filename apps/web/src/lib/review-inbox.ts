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
  validateAnalyticsWire,
  type TodayQuery,
} from "./today-analytics";
import type { FinancialRecord } from "./financial";

type S = components["schemas"];
export type ReviewQuery = TodayQuery;
export type ReviewSeries = S["RecurringSeriesResponse"];
export type ReviewSeriesDecision = S["SeriesReview"];
export type ReviewHistory = S["DecisionHistoryResponse"];
export type ReviewRelationship = S["RelationshipView"];
export type ReviewRelationshipPage = S["RelationshipPageResponse"];
const hash = /^[a-f0-9]{64}$/;
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
export const reviewCadences = [
  "weekly",
  "biweekly",
  "semimonthly",
  "monthly",
  "quarterly",
  "annual",
] as const;
const recurringQuery = (query: ReviewQuery): ReviewQuery => ({
  ...query,
  basis: "account_activity",
});
function reply<T>(value: { data?: T; response: Response }): T {
  if (!value.data) throw new WorkspaceError(value.response.status);
  return value.data;
}
export function defaultReviewQuery(workspace: Workspace): ReviewQuery {
  const today = new Date().toISOString().slice(0, 10),
    time = Date.parse(today + "T00:00:00Z");
  return {
    view: workspace.type,
    workspace_ids: [workspace.id],
    account_ids: null,
    start: new Date(time - 365 * 86400000).toISOString().slice(0, 10),
    end_exclusive: new Date(time + 86400000).toISOString().slice(0, 10),
    currency: "USD",
    basis: "cash_movement",
    include_pending: false,
  };
}
export function validateReviewQuery(
  query: ReviewQuery,
  workspace: Workspace,
): ReviewQuery {
  if (
    query.workspace_ids.length !== 1 ||
    query.workspace_ids[0] !== workspace.id ||
    query.view !== workspace.type ||
    !dateOnly(query.start) ||
    !dateOnly(query.end_exclusive) ||
    query.start >= query.end_exclusive ||
    !["USD", "EUR"].includes(query.currency ?? "") ||
    query.include_pending ||
    query.basis !== "cash_movement"
  )
    throw new WorkspaceError(422);
  return query;
}
export function validateReviewSeries(
  row: ReviewSeries,
  tenant: TenantScope,
  query: ReviewQuery,
): ReviewSeries {
  validateAnalyticsWire(row.candidate);
  if (
    row.override.amount_minor != null &&
    !/^[1-9][0-9]{0,18}$/.test(row.override.amount_minor)
  )
    throw new WorkspaceError(503);
  if (
    row.tenant_id !== tenant.tenant ||
    !query.workspace_ids.includes(row.workspace_id) ||
    !uuid.test(row.id) ||
    !uuid.test(row.account_id)
  )
    throw new WorkspaceError(404);
  if (
    !hash.test(row.current_evidence_revision) ||
    !hash.test(row.evidence_revision) ||
    !Number.isSafeInteger(row.revision) ||
    row.revision < 1
  )
    throw new WorkspaceError(503);
  const candidate = row.candidate;
  if (
    "merchant" in candidate &&
    (candidate.workspace_id !== row.workspace_id ||
      candidate.account_id !== row.account_id ||
      candidate.key !== row.key ||
      candidate.typical_amount.currency !== query.currency ||
      candidate.min_amount.currency !== query.currency ||
      candidate.max_amount.currency !== query.currency ||
      candidate.transaction_ids.length !== candidate.source_revisions.length ||
      new Set(candidate.transaction_ids).size !==
        candidate.transaction_ids.length ||
      candidate.transaction_ids.some((id) => !uuid.test(id)))
  )
    throw new WorkspaceError(503);
  return row;
}
function selectedSeries(
  items: ReviewSeries[],
  tenant: TenantScope,
  query: ReviewQuery,
) {
  // The persisted series inventory is account-scoped, not currency-filtered.
  // Validate every returned row before choosing this display's currency; keep
  // the server cursor so a window of other currencies never becomes end-of-list.
  items.forEach((row) =>
    validateReviewSeries(row, tenant, {
      ...query,
      currency:
        "typical_amount" in row.candidate
          ? row.candidate.typical_amount.currency
          : query.currency,
    }),
  );
  return items.filter(
    (row) =>
      !("typical_amount" in row.candidate) ||
      row.candidate.typical_amount.currency === query.currency,
  );
}
export async function readReviewSeries(
  tenant: TenantScope,
  query: ReviewQuery,
  cursor: string | null,
  signal: AbortSignal,
) {
  const data = reply(
    await workspaceApi(tenant).POST("/api/v1/analytics/owner/recurring/page", {
      body: { query: recurringQuery(query), limit: 25, cursor },
      headers: await csrfHeaders(tenant),
      signal,
      cache: "no-store",
    }),
  );
  if (
    data.items.length > 25 ||
    new Set(data.items.map((row) => row.id)).size !== data.items.length ||
    (data.next_cursor !== null && !uuid.test(data.next_cursor))
  )
    throw new WorkspaceError(503);
  return { ...data, items: selectedSeries(data.items, tenant, query) };
}
export async function readReviewSeriesDetail(
  tenant: TenantScope,
  query: ReviewQuery,
  id: string,
  signal: AbortSignal,
) {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const series = validateReviewSeries(
    reply(
      await api.POST("/api/v1/analytics/owner/recurring/read", {
        body: { query: recurringQuery(query), id },
        headers,
        signal,
        cache: "no-store",
      }),
    ),
    tenant,
    query,
  );
  if (series.id !== id) throw new WorkspaceError(404);
  signal.throwIfAborted();
  const history = reply(
    await api.POST("/api/v1/analytics/owner/recurring/history", {
      body: { query: recurringQuery(query), id, limit: 25, after_revision: 0 },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  if (
    history.items.length > 25 ||
    history.items.some(
      (row) => !Number.isSafeInteger(row.revision) || row.revision < 1,
    )
  )
    throw new WorkspaceError(503);
  return { series, history };
}
export async function refreshReviewSeries(
  tenant: TenantScope,
  query: ReviewQuery,
  signal: AbortSignal,
) {
  const data = reply(
    await workspaceApi(tenant).POST(
      "/api/v1/analytics/owner/recurring/refresh",
      {
        body: { query: recurringQuery(query), confirmed: true },
        headers: await csrfHeaders(tenant),
        signal,
        cache: "no-store",
      },
    ),
  );
  if (
    ![data.scope_key, data.authority_revision, data.revision].every((value) =>
      hash.test(value),
    )
  )
    throw new WorkspaceError(503);
  return { ...data, items: selectedSeries(data.items, tenant, query) };
}
export async function writeReviewSeries(
  tenant: TenantScope,
  query: ReviewQuery,
  initial: ReviewSeries,
  decision: Omit<
    ReviewSeriesDecision,
    "expected_revision" | "evidence_revision" | "request_id"
  >,
  requestId: string,
  signal: AbortSignal,
  current: () => boolean,
): Promise<ReviewSeries> {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const fresh = validateReviewSeries(
    reply(
      await api.POST("/api/v1/analytics/owner/recurring/read", {
        body: { query: recurringQuery(query), id: initial.id },
        headers,
        signal,
        cache: "no-store",
      }),
    ),
    tenant,
    query,
  );
  if (
    !current() ||
    fresh.id !== initial.id ||
    fresh.revision !== initial.revision ||
    fresh.current_evidence_revision !== initial.current_evidence_revision
  )
    throw new WorkspaceError(409);
  signal.throwIfAborted();
  const data = validateReviewSeries(
    reply(
      await api.POST("/api/v1/analytics/owner/recurring/review", {
        body: {
          query: recurringQuery(query),
          id: initial.id,
          confirmed: true,
          decision: {
            ...decision,
            confirmed: true,
            expected_revision: initial.revision,
            evidence_revision: initial.current_evidence_revision,
            request_id: requestId,
          },
        },
        headers,
        signal,
        cache: "no-store",
      }),
    ),
    tenant,
    query,
  );
  if (
    !current() ||
    data.id !== initial.id ||
    data.revision !== initial.revision + 1 ||
    data.state !== decision.state
  )
    throw new WorkspaceError(409);
  return data;
}
export function validateReviewRelationship(
  row: ReviewRelationship,
  tenant: TenantScope,
  query: ReviewQuery,
): ReviewRelationship {
  validateAnalyticsWire(row);
  if (
    row.tenant_id !== tenant.tenant ||
    !query.workspace_ids.includes(row.workspace_id) ||
    (row.target_workspace_id !== null &&
      !query.workspace_ids.includes(row.target_workspace_id)) ||
    !uuid.test(row.id) ||
    !uuid.test(row.source_id) ||
    (row.target_id !== null && !uuid.test(row.target_id))
  )
    throw new WorkspaceError(404);
  if (
    row.currency !== query.currency ||
    row.currency_exponent !== 2 ||
    !/^[1-9][0-9]{0,18}$/.test(row.matched_amount_minor) ||
    !hash.test(row.current_evidence_revision) ||
    !hash.test(row.evidence_revision) ||
    !Number.isSafeInteger(row.revision) ||
    row.revision < 1
  )
    throw new WorkspaceError(503);
  return row;
}
export async function readReviewRelationships(
  tenant: TenantScope,
  query: ReviewQuery,
  cursor: string | null,
  signal: AbortSignal,
) {
  const data = reply(
    await workspaceApi(tenant).POST(
      "/api/v1/analytics/owner/relationships/page",
      {
        body: { query, cursor, limit: 25 },
        headers: await csrfHeaders(tenant),
        signal,
        cache: "no-store",
      },
    ),
  );
  if (
    data.items.length > 25 ||
    new Set(data.items.map((row) => row.id)).size !== data.items.length ||
    ![data.scope_key, data.authority_revision].every((value) =>
      hash.test(value),
    ) ||
    (data.next_cursor !== null && !uuid.test(data.next_cursor))
  )
    throw new WorkspaceError(503);
  data.items.forEach((row) => validateReviewRelationship(row, tenant, query));
  return data;
}
export async function writeReviewRelationship(
  tenant: TenantScope,
  query: ReviewQuery,
  initial: ReviewRelationship,
  state: "confirmed" | "rejected",
  amount: string,
  requestId: string,
  signal: AbortSignal,
  current: () => boolean,
) {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const fresh = reply(
    await api.POST("/api/v1/analytics/owner/relationships/read", {
      body: { query, id: initial.id },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  if (
    ![fresh.scope_key, fresh.authority_revision].every((value) =>
      hash.test(value),
    )
  )
    throw new WorkspaceError(503);
  validateReviewRelationship(fresh.relationship, tenant, query);
  if (
    !current() ||
    fresh.relationship.id !== initial.id ||
    fresh.relationship.revision !== initial.revision ||
    fresh.relationship.current_evidence_revision !==
      initial.current_evidence_revision
  )
    throw new WorkspaceError(409);
  signal.throwIfAborted();
  const value = reply(
    await api.POST("/api/v1/analytics/owner/relationships/review", {
      body: {
        query,
        id: initial.id,
        confirmed: true,
        decision: {
          state,
          expected_revision: initial.revision,
          evidence_revision: initial.current_evidence_revision,
          request_id: requestId,
          confirmed: true,
          matched_amount_minor: amount,
        },
      },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  if (
    ![value.scope_key, value.authority_revision].every((item) =>
      hash.test(item),
    )
  )
    throw new WorkspaceError(503);
  validateReviewRelationship(value.relationship, tenant, query);
  if (
    !current() ||
    value.relationship.id !== initial.id ||
    value.relationship.revision !== initial.revision + 1 ||
    value.relationship.state !== state
  )
    throw new WorkspaceError(409);
  return value.relationship;
}
export async function readReviewTransactions(
  tenant: TenantScope,
  query: ReviewQuery,
  signal: AbortSignal,
): Promise<FinancialRecord[]> {
  const data = reply(
    await workspaceApi(tenant).GET("/api/v1/financial/transactions", {
      params: {
        query: {
          mode: "workspace",
          workspace_id: query.workspace_ids,
          start: query.start,
          end: query.end_exclusive,
          limit: 25,
        },
      },
      signal,
      cache: "no-store",
    }),
  );
  if (
    data.tenant_id !== tenant.tenant ||
    data.items.length > 25 ||
    data.items.some(
      (row) =>
        row.transaction.tenant_id !== tenant.tenant ||
        !query.workspace_ids.includes(row.transaction.source_workspace_id),
    )
  )
    throw new WorkspaceError(404);
  validateAnalyticsWire(data);
  return data.items.filter(
    (row) =>
      row.transaction.amount.currency === query.currency &&
      row.transaction.status === "posted" &&
      row.transaction.transaction_date >= query.start &&
      row.transaction.transaction_date < query.end_exclusive &&
      (!query.account_ids ||
        query.account_ids.includes(row.transaction.account_id)),
  );
}
export async function proposeReviewRelationship(
  tenant: TenantScope,
  query: ReviewQuery,
  source: string,
  target: string | null,
  kind: ReviewRelationship["kind"],
  amount: string,
  requestId: string,
  signal: AbortSignal,
  current: () => boolean,
) {
  const api = workspaceApi(tenant),
    headers = await csrfHeaders(tenant);
  const proof = reply(
    await api.POST("/api/v1/analytics/owner/relationships/prepare", {
      body: { query, source_id: source, target_id: target },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  if (
    !current() ||
    proof.source_id !== source ||
    proof.target_id !== target ||
    ![proof.evidence_revision, proof.scope_key, proof.authority_revision].every(
      (value) => hash.test(value),
    )
  )
    throw new WorkspaceError(409);
  signal.throwIfAborted();
  const value = reply(
    await api.POST("/api/v1/analytics/owner/relationships/propose", {
      body: {
        query,
        confirmed: true,
        request_id: requestId,
        data: {
          kind,
          source_id: source,
          target_id: target,
          matched_amount_minor: amount,
          currency: query.currency as "USD" | "EUR",
          currency_exponent: 2,
          evidence_revision: proof.evidence_revision,
        },
      },
      headers,
      signal,
      cache: "no-store",
    }),
  );
  if (
    ![value.scope_key, value.authority_revision].every((item) =>
      hash.test(item),
    )
  )
    throw new WorkspaceError(503);
  validateReviewRelationship(value.relationship, tenant, query);
  if (
    !current() ||
    value.relationship.source_id !== source ||
    value.relationship.target_id !== target ||
    value.relationship.kind !== kind ||
    ![
      "candidate",
      "confirmed",
      "rejected",
      "invalidated",
      "needs_review",
    ].includes(value.relationship.state) ||
    value.relationship.matched_amount_minor !== amount
  )
    throw new WorkspaceError(409);
  return value.relationship;
}
