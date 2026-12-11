import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import {
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
  type Workspace,
} from "./workspaces";
import {
  futureQuery,
  validateFuturePlan,
  type FuturePlan,
  type FutureCalendar,
} from "./future-planning";
import { dateOnly, validateAnalyticsWire } from "./today-analytics";
import { financialQuery, type FinancialPage } from "./financial";

type S = components["schemas"];
export type ReviewOccurrence = S["PlanningOccurrenceView"];
export type OccurrenceInput = S["OccurrenceInput"];
export type ReviewSeries = S["RecurringSeriesResponse"];
const hash = /^[a-f0-9]{64}$/;
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
function reply<T>(value: { data?: T; response: Response }): T {
  if (!value.data) throw new WorkspaceError(value.response.status);
  return value.data;
}
function same(a: unknown, b: unknown): boolean {
  const canonical = (v: unknown): unknown =>
    Array.isArray(v)
      ? v.map(canonical)
      : v && typeof v === "object"
        ? Object.fromEntries(
            Object.entries(v)
              .sort(([x], [y]) => x.localeCompare(y))
              .map(([k, c]) => [k, canonical(c)]),
          )
        : v;
  return JSON.stringify(canonical(a)) === JSON.stringify(canonical(b));
}
export function validateOccurrence(
  value: ReviewOccurrence,
  plan: FuturePlan,
  tenant: TenantScope,
  workspace: Workspace,
): ReviewOccurrence {
  validateAnalyticsWire(value);
  if (
    value.tenant_id !== tenant.tenant ||
    value.workspace_id !== workspace.id ||
    value.plan_id !== plan.id ||
    !plan.account_ids.includes(value.account_id)
  )
    throw new WorkspaceError(404);
  if (
    !uuid.test(value.id) ||
    !Number.isSafeInteger(value.revision) ||
    value.revision < 1 ||
    !hash.test(value.current_evidence_revision)
  )
    throw new WorkspaceError(503);
  validateOccurrenceInput(value, plan);
  if (value.current_evidence_revision !== plan.current_evidence_revision)
    throw new WorkspaceError(409);
  if (
    value.settlement &&
    (!uuid.test(value.settlement.transaction_id) ||
      !Number.isSafeInteger(value.settlement.source_revision) ||
      value.settlement.source_revision < 1)
  )
    throw new WorkspaceError(503);
  return value;
}
export function validateOccurrenceInput(
  input: OccurrenceInput,
  plan: FuturePlan,
): OccurrenceInput {
  if (
    !uuid.test(input.id) ||
    !plan.account_ids.includes(input.account_id) ||
    !["bill", "essential_spending", "debt_payment", "expected_income"].includes(
      input.kind,
    ) ||
    !["confirmed", "dismissed"].includes(input.state) ||
    !["manual", "recurring"].includes(input.origin) ||
    (input.origin === "recurring"
      ? !input.series_id || !uuid.test(input.series_id)
      : !!input.series_id)
  )
    throw new WorkspaceError(422);
  validateAnalyticsWire(input);
  if (input.amount) {
    for (const money of [input.amount.minimum, input.amount.maximum])
      if (
        money.currency !== plan.currency ||
        money.currency_exponent !== plan.inputs.currency_exponent ||
        !/^[1-9][0-9]{0,18}$/.test(money.amount_minor) ||
        BigInt(money.amount_minor) > 9223372036854775807n
      )
        throw new WorkspaceError(422);
    if (
      BigInt(input.amount.minimum.amount_minor) >
      BigInt(input.amount.maximum.amount_minor)
    )
      throw new WorkspaceError(422);
  }
  if (
    input.due &&
    (!dateOnly(input.due.start) ||
      !dateOnly(input.due.end) ||
      input.due.start > input.due.end)
  )
    throw new WorkspaceError(422);
  return input;
}
export async function readCommitments(
  tenant: TenantScope,
  workspace: Workspace,
  selected: FuturePlan,
  signal: AbortSignal,
) {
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
    plan.id !== selected.id ||
    plan.revision !== selected.revision ||
    plan.current_evidence_revision !== selected.current_evidence_revision
  )
    throw new WorkspaceError(409);
  signal.throwIfAborted();
  const response = await api.POST(
    "/api/v1/analytics/owner/plans/calendar",
    options,
  );
  if (!response.data) {
    if (response.response.status === 503) return { plan, calendar: null };
    throw new WorkspaceError(response.response.status);
  }
  const raw = response.data;
  if (
    !Object.hasOwn(raw.prepared, "estimate") ||
    (raw.prepared as Record<string, unknown>).estimate !== null
  )
    throw new WorkspaceError(503);
  const calendar = raw as FutureCalendar;
  validateAnalyticsWire(calendar);
  if (
    calendar.plan_revision !== plan.revision ||
    calendar.evidence_revision !== plan.current_evidence_revision ||
    !same(calendar.inputs, plan.inputs)
  )
    throw new WorkspaceError(409);
  if (
    calendar.items.length > 100 ||
    new Set(calendar.items.map((v) => v.id)).size !== calendar.items.length
  )
    throw new WorkspaceError(503);
  calendar.items.forEach((value) =>
    validateOccurrence(value, plan, tenant, workspace),
  );
  const items = new Map(calendar.items.map((value) => [value.id, value]));
  if (
    calendar.prepared.calendar.length > calendar.items.length ||
    new Set(calendar.prepared.calendar.map((v) => v.occurrence.id)).size !==
      calendar.prepared.calendar.length ||
    calendar.prepared.calendar.some(({ occurrence }) => {
      const item = items.get(occurrence.id);
      return (
        !item ||
        !same(occurrence, {
          id: item.id,
          account_id: item.account_id,
          kind: item.kind,
          amount: item.amount,
          due: item.due,
          state: item.effective_state,
          origin: item.origin,
          series_id: item.series_id ?? null,
        })
      );
    })
  )
    throw new WorkspaceError(503);
  return { plan, calendar };
}
export async function readOccurrence(
  tenant: TenantScope,
  workspace: Workspace,
  plan: FuturePlan,
  id: string,
  signal: AbortSignal,
) {
  const value = reply(
    await workspaceApi(tenant).POST(
      "/api/v1/analytics/owner/occurrences/read",
      {
        body: { query: futureQuery(workspace, plan.inputs), id },
        headers: await csrfHeaders(tenant),
        signal,
        cache: "no-store",
      },
    ),
  );
  if (value.id !== id) throw new WorkspaceError(404);
  return validateOccurrence(value, plan, tenant, workspace);
}
export async function readCommitmentSeries(
  tenant: TenantScope,
  workspace: Workspace,
  plan: FuturePlan,
  signal: AbortSignal,
) {
  const value = reply(
    await workspaceApi(tenant).POST("/api/v1/analytics/owner/recurring/page", {
      body: {
        query: {
          ...futureQuery(workspace, plan.inputs),
          account_ids: plan.account_ids,
          basis: "account_activity",
        },
        limit: 25,
        cursor: null,
      },
      headers: await csrfHeaders(tenant),
      signal,
      cache: "no-store",
    }),
  );
  // Series overrides carry a naked nullable minor-unit string, not a Money DTO.
  for (const item of value.items) {
    validateAnalyticsWire(item.candidate);
    if (
      !uuid.test(item.id) ||
      !hash.test(item.current_evidence_revision) ||
      !Number.isSafeInteger(item.revision) ||
      item.revision < 1 ||
      (item.override.amount_minor != null &&
        !/^[1-9][0-9]{0,18}$/.test(item.override.amount_minor))
    )
      throw new WorkspaceError(503);
  }
  if (
    value.items.length > 25 ||
    new Set(value.items.map((v) => v.id)).size !== value.items.length ||
    value.items.some(
      (v) =>
        v.tenant_id !== tenant.tenant ||
        v.workspace_id !== workspace.id ||
        !plan.account_ids.includes(v.account_id),
    )
  )
    throw new WorkspaceError(404);
  return value;
}
export async function readSettlementChoices(
  tenant: TenantScope,
  workspace: Workspace,
  plan: FuturePlan,
  signal: AbortSignal,
  cursor?: string,
): Promise<FinancialPage> {
  const value = reply(
    await workspaceApi(tenant).GET("/api/v1/financial/transactions", {
      params: {
        query: {
          ...financialQuery({
            tenant_id: tenant.tenant,
            mode: "workspace",
            workspace_ids: [workspace.id],
          }),
          limit: 25,
          cursor,
        },
      },
      signal,
      cache: "no-store",
    }),
  );
  validateAnalyticsWire(value);
  if (
    value.tenant_id !== tenant.tenant ||
    value.items.length > 25 ||
    new Set(value.items.map((v) => v.transaction.id)).size !==
      value.items.length ||
    value.items.some(
      (v) =>
        v.transaction.tenant_id !== tenant.tenant ||
        v.transaction.source_workspace_id !== workspace.id,
    )
  )
    throw new WorkspaceError(404);
  if (
    value.items.some(
      (v) =>
        !uuid.test(v.transaction.id) ||
        !uuid.test(v.transaction.account_id) ||
        !Number.isSafeInteger(v.transaction.source_revision) ||
        v.transaction.source_revision < 1 ||
        !dateOnly(v.transaction.transaction_date),
    ) ||
    (value.next_cursor !== null &&
      (typeof value.next_cursor !== "string" ||
        value.next_cursor.length > 4096))
  )
    throw new WorkspaceError(503);
  // Preserve server pagination; this is an explicit bounded picker, never a matching engine.
  return {
    ...value,
    items: value.items.filter(
      (v) =>
        plan.account_ids.includes(v.transaction.account_id) &&
        v.transaction.amount.currency === plan.currency &&
        v.transaction.status !== "removed",
    ),
  };
}
export async function writeOccurrence(
  tenant: TenantScope,
  workspace: Workspace,
  plan: FuturePlan,
  input: OccurrenceInput,
  previous: ReviewOccurrence | null,
  requestId: string,
  signal: AbortSignal,
  current: () => boolean,
) {
  validateOccurrenceInput(input, plan);
  if (!current() || plan.effective_state !== "confirmed")
    throw new WorkspaceError(409);
  if (previous) {
    const fresh = await readOccurrence(
      tenant,
      workspace,
      plan,
      previous.id,
      signal,
    );
    if (
      fresh.revision !== previous.revision ||
      fresh.current_evidence_revision !== previous.current_evidence_revision ||
      input.id !== previous.id
    )
      throw new WorkspaceError(409);
  }
  signal.throwIfAborted();
  if (!current()) throw new WorkspaceError(409);
  const headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  if (!current()) throw new WorkspaceError(409);
  const value = reply(
    await workspaceApi(tenant).POST(
      "/api/v1/analytics/owner/occurrences/write",
      {
        body: {
          query: futureQuery(workspace, plan.inputs),
          plan_id: plan.id,
          data: input,
          confirmed: true,
          decision: {
            expected_revision: previous?.revision ?? 0,
            evidence_revision: plan.current_evidence_revision,
            request_id: requestId,
            confirmed: true,
          },
        },
        headers,
        signal,
        cache: "no-store",
      },
    ),
  );
  if (!current()) throw new WorkspaceError(409);
  const result = validateOccurrence(value, plan, tenant, workspace);
  if (
    result.id !== input.id ||
    result.revision !== (previous?.revision ?? 0) + 1
  )
    throw new WorkspaceError(409);
  return result;
}
export async function settleOccurrence(
  tenant: TenantScope,
  workspace: Workspace,
  plan: FuturePlan,
  previous: ReviewOccurrence,
  transaction: FinancialPage["items"][number] | null,
  requestId: string,
  signal: AbortSignal,
  current: () => boolean,
) {
  const fresh = await readOccurrence(
    tenant,
    workspace,
    plan,
    previous.id,
    signal,
  );
  if (
    !current() ||
    fresh.revision !== previous.revision ||
    fresh.current_evidence_revision !== previous.current_evidence_revision
  )
    throw new WorkspaceError(409);
  if (
    transaction &&
    (transaction.transaction.tenant_id !== tenant.tenant ||
      !plan.account_ids.includes(transaction.transaction.account_id) ||
      transaction.transaction.amount.currency !== plan.currency)
  )
    throw new WorkspaceError(404);
  const headers = await csrfHeaders(tenant);
  signal.throwIfAborted();
  if (!current()) throw new WorkspaceError(409);
  const value = reply(
    await workspaceApi(tenant).POST(
      "/api/v1/analytics/owner/occurrences/settle",
      {
        body: {
          query: futureQuery(workspace, plan.inputs),
          id: previous.id,
          confirmed: true,
          decision: {
            expected_revision: previous.revision,
            evidence_revision: previous.current_evidence_revision,
            request_id: requestId,
            confirmed: true,
            transaction_id: transaction?.transaction.id ?? null,
            source_revision: transaction?.transaction.source_revision ?? null,
          },
        },
        headers,
        signal,
        cache: "no-store",
      },
    ),
  );
  if (!current()) throw new WorkspaceError(409);
  const result = validateOccurrence(value, plan, tenant, workspace);
  if (result.id !== previous.id || result.revision !== previous.revision + 1)
    throw new WorkspaceError(409);
  return result;
}
