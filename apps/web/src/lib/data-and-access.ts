import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { checkResponse, csrfHeaders, workspaceApi } from "./workspaces";
import { SESSION_INVALID } from "./session-events";
import { signalTenantReset } from "./tenant-events";
import type { Workspace } from "./workspaces";

export type AnalysisAgreement = components["schemas"]["AgreementState"];
export type AnalysisAuthority = components["schemas"]["StaffAuthorityState"];
export type AnalysisDocument = components["schemas"]["StaffDocument"];
export type AnalysisAudit = components["schemas"]["StaffAuditPage"];

export const analysisFields = {
  label: "Account label",
  account_type: "Account type",
  currency: "Currency",
  currency_exponent: "Currency precision",
  current: "Current balance",
  available: "Available balance",
  observed_at: "Balance observation time",
  date: "Transaction date",
  amount_minor: "Transaction amount",
  status: "Transaction status",
  merchant: "Transaction merchant",
} as const;
export type AnalysisSelection = {
  workspace_ids: string[];
  fields: string[];
  start: string;
  end_exclusive: string;
};

export function validAnalysisSelection(
  scope: TenantScope,
  workspaces: readonly Workspace[],
  selection: AnalysisSelection,
) {
  const { workspace_ids: ids, fields, start, end_exclusive: end } = selection;
  const date = (value: string) => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return NaN;
    const parsed = Date.parse(value + "T00:00:00Z");
    return Number.isFinite(parsed) &&
      new Date(parsed).toISOString().slice(0, 10) === value
      ? parsed
      : NaN;
  };
  const days = (date(end) - date(start)) / 86400000;
  return (
    ids.length > 0 &&
    ids.length <= 100 &&
    new Set(ids).size === ids.length &&
    ids.every((id) =>
      workspaces.some(
        (item) =>
          item.id === id &&
          item.tenant_id === scope.tenant &&
          item.role === "Owner",
      ),
    ) &&
    fields.length > 0 &&
    fields.length <= 12 &&
    new Set(fields).size === fields.length &&
    fields.every((field) => Object.hasOwn(analysisFields, field)) &&
    days > 0 &&
    days <= 3660
  );
}

export async function decideAnalysis({
  scope,
  document,
  agreement,
  workspaces,
  selection,
  action,
  signal,
  isCurrent,
}: {
  scope: TenantScope;
  document: AnalysisDocument;
  agreement: AnalysisAgreement | null;
  workspaces: readonly Workspace[];
  selection: AnalysisSelection;
  action: "accept" | "refuse";
  signal: AbortSignal;
  isCurrent: () => boolean;
}) {
  if (
    !isCurrent() ||
    document.tenant_id !== scope.tenant ||
    (agreement && agreement.customer_id !== scope.actor) ||
    !validAnalysisSelection(scope, workspaces, selection)
  )
    throw new Error("Access information unavailable");
  const body = {
    ...selection,
    workspace_ids: [...selection.workspace_ids],
    fields: [...selection.fields],
    action,
    expected_revision: agreement?.revision ?? 0,
    document_id: document.document_id,
    document_version: document.document_version,
    document_digest: document.document_digest,
    later_sources: false,
    request_id: crypto.randomUUID(),
  };
  try {
    const headers = await csrfHeaders(scope);
    signal.throwIfAborted();
    if (!isCurrent()) throw new Error("Access information unavailable");
    const { data, response } = await workspaceApi(scope).POST(
      "/api/v1/staff-analysis/agreement",
      { headers, signal, body },
    );
    signal.throwIfAborted();
    if (!data) checkResponse(response.status);
    const equal = (left: string[], right: string[]) =>
      left.length === right.length &&
      [...left]
        .sort()
        .every((value, index) => value === [...right].sort()[index]);
    if (
      !isCurrent() ||
      data!.customer_id !== scope.actor ||
      data!.state !== (action === "accept" ? "accepted" : "refused") ||
      data!.revision !== body.expected_revision + 1 ||
      data!.document_id !== body.document_id ||
      data!.document_version !== body.document_version ||
      data!.document_digest !== body.document_digest ||
      data!.later_sources !== false ||
      data!.start !== body.start ||
      data!.end_exclusive !== body.end_exclusive ||
      !equal(data!.workspace_ids, body.workspace_ids) ||
      !equal(data!.fields, body.fields)
    )
      throw new Error("Access information unavailable");
    return data!;
  } finally {
    // Refusal may remove a previously accepted scope, even when its response is
    // lost. Invalidate protected views on either outcome, as withdrawal does.
    if (action === "refuse" && typeof window !== "undefined") {
      window.dispatchEvent(new Event(SESSION_INVALID));
      signalTenantReset();
    }
  }
}

function checkedAuthority(scope: TenantScope, authority: AnalysisAuthority) {
  if (
    (authority.agreement && authority.agreement.customer_id !== scope.actor) ||
    (authority.source_rights &&
      authority.source_rights.customer_id !== scope.actor)
  )
    throw new Error("Access information unavailable");
  return authority;
}

export async function analysisAccess(scope: TenantScope, signal: AbortSignal) {
  const api = workspaceApi(scope);
  const [document, authority] = await Promise.all([
    api.GET("/api/v1/staff-analysis/document", { cache: "no-store", signal }),
    api.GET("/api/v1/staff-analysis/authority", { cache: "no-store", signal }),
  ]);
  if (!document.data) checkResponse(document.response.status);
  if (!authority.data) checkResponse(authority.response.status);
  if (document.data!.tenant_id !== scope.tenant)
    throw new Error("Access information unavailable");
  return {
    document: document.data!,
    authority: checkedAuthority(scope, authority.data!),
  };
}

export async function analysisAudit(
  scope: TenantScope,
  signal: AbortSignal,
  offset = 0,
) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/staff-analysis/audit",
    {
      cache: "no-store",
      signal,
      params: { query: { limit: 25, offset } },
    },
  );
  if (!data) checkResponse(response.status);
  const next = data!.next_offset;
  if (
    next !== null &&
    (!Number.isInteger(next) || next <= offset || next > 10000)
  )
    throw new Error("Access activity unavailable");
  // This endpoint also legitimately includes the actor's own staff activity.
  // Customer transparency shows only activity concerning the session principal.
  return {
    items: data!.items.filter((item) => item.customer_id === scope.actor),
    next_offset: next,
  };
}

export async function withdrawAnalysis(
  scope: TenantScope,
  document: AnalysisDocument,
  agreement: AnalysisAgreement,
) {
  try {
    if (
      document.tenant_id !== scope.tenant ||
      agreement.customer_id !== scope.actor ||
      agreement.state !== "accepted"
    )
      throw new Error("Access information unavailable");
    const { data, response } = await workspaceApi(scope).POST(
      "/api/v1/staff-analysis/agreement",
      {
        headers: await csrfHeaders(scope),
        signal: AbortSignal.timeout(10000),
        body: {
          action: "withdraw",
          expected_revision: agreement.revision,
          document_id: document.document_id,
          document_version: document.document_version,
          document_digest: document.document_digest,
          workspace_ids: agreement.workspace_ids,
          fields: agreement.fields,
          start: agreement.start,
          end_exclusive: agreement.end_exclusive,
          later_sources: agreement.later_sources,
          request_id: crypto.randomUUID(),
        },
      },
    );
    if (!data) checkResponse(response.status);
    if (
      data!.customer_id !== scope.actor ||
      data!.state !== "withdrawn" ||
      data!.revision <= agreement.revision
    )
      throw new Error("Access information unavailable");
    return data!;
  } finally {
    // A timeout may follow a committed withdrawal. Drop other protected views
    // on either outcome; only a new server check can establish current rights.
    if (typeof window !== "undefined") {
      window.dispatchEvent(new Event(SESSION_INVALID));
      signalTenantReset();
    }
  }
}
