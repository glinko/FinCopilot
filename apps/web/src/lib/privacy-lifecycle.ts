import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { checkResponse, csrfHeaders, workspaceApi } from "./workspaces";

export type PrivacyAction = components["schemas"]["PrivacyAction"];
export type PrivacyJob = components["schemas"]["PrivacyJob"];
export type ReadyPrivacyAction = components["schemas"]["ReadyPrivacyAction"];

function checked(scope: TenantScope, value: PrivacyJob): PrivacyJob {
  if (value.tenant_id !== scope.tenant) throw new Error("Privacy unavailable");
  return value;
}

export async function privacyJobs(
  scope: TenantScope,
  signal: AbortSignal,
  offset = 0,
) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/privacy/jobs",
    {
      cache: "no-store",
      signal,
      params: { query: { limit: 25, offset } },
    },
  );
  if (!data) checkResponse(response.status);
  if (data!.tenant_id !== scope.tenant) throw new Error("Privacy unavailable");
  data!.items.forEach((row) => checked(scope, row));
  return data!;
}

export async function privacyAction(scope: TenantScope, signal: AbortSignal) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/privacy/action",
    {
      cache: "no-store",
      signal,
    },
  );
  if (response.status === 404) return null;
  if (!data) checkResponse(response.status);
  if (data!.tenant_id !== scope.tenant) throw new Error("Privacy unavailable");
  return data!;
}

export async function authorizePrivacy(
  scope: TenantScope,
  action: PrivacyAction,
) {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/privacy/authorize",
    {
      headers: await csrfHeaders(scope),
      body: { ...action, confirmed: true },
      signal: AbortSignal.timeout(10000),
    },
  );
  if (!data) checkResponse(response.status);
  const target = new URL(data!.authorization_url);
  // The target itself comes from the configured server OIDC provider, never
  // from a returnTo/query-string supplied by a visitor.
  if (
    !["http:", "https:"].includes(target.protocol) ||
    target.username ||
    target.password
  )
    throw new Error("Privacy unavailable");
  return target.href;
}

export async function submitPrivacy(scope: TenantScope, action: PrivacyAction) {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/privacy/jobs",
    {
      body: action,
      headers: await csrfHeaders(scope),
      signal: AbortSignal.timeout(10000),
    },
  );
  if (!data) checkResponse(response.status);
  return checked(scope, data!);
}

export async function dispatchPrivacy(scope: TenantScope, id: string) {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/privacy/jobs/{job_id}/dispatch",
    {
      headers: await csrfHeaders(scope),
      params: { path: { job_id: id } },
      signal: AbortSignal.timeout(10000),
    },
  );
  if (!data) checkResponse(response.status);
  return checked(scope, data!);
}

export async function downloadPrivacy(
  scope: TenantScope,
  id: string,
  signal: AbortSignal,
) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/privacy/jobs/{job_id}/download",
    {
      params: { path: { job_id: id } },
      parseAs: "blob",
      cache: "no-store",
      signal,
    },
  );
  if (!data) checkResponse(response.status);
  if (
    !(data instanceof Blob) ||
    data.size > 20000000 ||
    !response.headers.get("content-type")?.startsWith("application/x-ndjson")
  )
    throw new Error("Privacy unavailable");
  return data;
}
