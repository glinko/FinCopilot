import type { TenantScope } from "./tenant-controller";
import { createApiClient, type components } from "@fincopilot/api-client";
import { verificationFetch } from "./verification-fetch";
import { sessionFetch } from "./session-fetch";

export type Workspace = components["schemas"]["Workspace"];
export type WorkspaceCreate = components["schemas"]["WorkspaceCreate"];
export type WorkspacePatch = components["schemas"]["WorkspacePatch"];
export type WorkspaceScope = components["schemas"]["ScopeResponse"];

export class WorkspaceError extends Error {
  constructor(public status: number) {
    super("Workspace request failed");
  }
}
export function workspaceApi(scope: TenantScope) {
  return createApiClient({
    fetch: (input) => {
      const url = new URL(input.url);
      // Retry only verification metadata, never a demo command or financial read.
      const metadata =
        url.pathname === "/api/auth/session" ||
        url.pathname === "/api/v1/workspaces" ||
        url.pathname === "/api/v1/workspaces/scope" ||
        /^\/api\/v1\/workspaces\/[a-f0-9-]{36}$/.test(url.pathname);
      return metadata ? verificationFetch(input) : sessionFetch(input);
    },
    headers: {
      "X-Tenant-Id": scope.tenant,
      "X-Session-Generation": scope.sessionGeneration,
    },
    baseUrl:
      typeof window === "undefined"
        ? "http://localhost:13000"
        : window.location.origin,
  });
}
export function checkResponse(status: number) {
  if (status === 401 && typeof window !== "undefined")
    window.location.replace("/login");
  throw new WorkspaceError(status);
}
export async function csrfHeaders(scope: TenantScope) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/auth/session",
    {
      cache: "no-store",
      signal: AbortSignal.timeout(4000),
    },
  );
  if (!data) checkResponse(response.status);
  if (
    data!.user.id !== scope.actor ||
    data!.session_generation !== scope.sessionGeneration ||
    data!.active_tenant?.tenant_id !== scope.tenant ||
    data!.active_tenant?.tenant_version !== scope.tenantVersion ||
    data!.active_tenant?.membership_version !== scope.membershipVersion
  )
    throw new WorkspaceError(409);
  return { "X-CSRF-Token": data!.csrf_token };
}
export async function createWorkspace(
  scope: TenantScope,
  body: WorkspaceCreate,
): Promise<Workspace> {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/workspaces",
    {
      body,
      headers: await csrfHeaders(scope),
      signal: AbortSignal.timeout(4000),
    },
  );
  if (!data) checkResponse(response.status);
  return verifiedWorkspace(data!, scope);
}
export async function createWorkspacePair(
  scope: TenantScope,
  personal: WorkspaceCreate,
  business: WorkspaceCreate,
): Promise<Workspace[]> {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/workspaces/pair",
    {
      body: { personal, business },
      headers: await csrfHeaders(scope),
      signal: AbortSignal.timeout(8000),
    },
  );
  if (!data) checkResponse(response.status);
  return data!.map((row) => verifiedWorkspace(row, scope));
}
export async function updateWorkspace(
  scope: TenantScope,
  id: string,
  body: WorkspacePatch,
): Promise<Workspace> {
  const { data, response } = await workspaceApi(scope).PATCH(
    "/api/v1/workspaces/{workspace_id}",
    {
      params: { path: { workspace_id: id } },
      body,
      headers: await csrfHeaders(scope),
      signal: AbortSignal.timeout(4000),
    },
  );
  if (!data) checkResponse(response.status);
  return verifiedWorkspace(data!, scope);
}

export function verifiedWorkspace(
  value: Workspace,
  scope: TenantScope,
): Workspace {
  if (value.tenant_id !== scope.tenant || value.role !== "Owner")
    throw new WorkspaceError(404);
  return value;
}
