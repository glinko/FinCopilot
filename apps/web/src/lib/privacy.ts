import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { workspaceApi, checkResponse, csrfHeaders } from "./workspaces";
import { SESSION_INVALID } from "./session-events";
import { signalTenantReset } from "./tenant-events";

export type Consent = components["schemas"]["Consent"];

export async function listConsents(
  scope: TenantScope,
  signal: AbortSignal,
  offset = 0,
) {
  const { data, response } = await workspaceApi(scope).GET("/api/v1/consents", {
    params: { query: { limit: 50, offset } },
    cache: "no-store",
    signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
  });
  if (!data) checkResponse(response.status);
  if (
    data!.tenant_id !== scope.tenant ||
    data!.items.some((row) => row.tenant_id !== scope.tenant)
  )
    throw new Error("Permissions unavailable");
  return data!;
}

export async function revokeConsent(scope: TenantScope, id: string) {
  try {
    const headers = await csrfHeaders(scope);
    const { response } = await workspaceApi(scope).POST(
      "/api/v1/consents/{consent_id}/revoke",
      {
        params: { path: { consent_id: id } },
        headers,
        signal: AbortSignal.timeout(4000),
      },
    );
    if (response.status !== 204) checkResponse(response.status);
  } finally {
    // A response can be lost after commit. Invalidate views; only a fresh
    // server authorization check, never this event, grants access.
    if (typeof window !== "undefined") {
      window.dispatchEvent(new Event(SESSION_INVALID));
      signalTenantReset();
    }
  }
}
