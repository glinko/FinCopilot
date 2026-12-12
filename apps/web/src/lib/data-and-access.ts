import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { checkResponse, csrfHeaders, workspaceApi } from "./workspaces";
import { SESSION_INVALID } from "./session-events";
import { signalTenantReset } from "./tenant-events";

export type AnalysisAgreement = components["schemas"]["AgreementState"];
export type AnalysisAuthority = components["schemas"]["StaffAuthorityState"];
export type AnalysisDocument = components["schemas"]["StaffDocument"];
export type AnalysisAudit = components["schemas"]["StaffAuditPage"];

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
