import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import {
  checkResponse,
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
} from "./workspaces";
import { SESSION_INVALID, SESSION_RECHECK } from "./session-events";
import { signalTenantReset } from "./tenant-events";

export type TenantMember = components["schemas"]["TenantMember"];
export type TenantMemberPage = components["schemas"]["TenantMemberPage"];
export type TenantMemberUpdate = components["schemas"]["TenantMemberUpdate"];

function verifiedMember(scope: TenantScope, member: TenantMember) {
  if (
    member.tenant_id !== scope.tenant ||
    !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(member.user_id) ||
    !["tenant_admin", "tenant_user"].includes(member.role) ||
    typeof member.active !== "boolean" ||
    !Number.isSafeInteger(member.version) ||
    member.version < 1 ||
    member.version > 2147483647
  )
    throw new WorkspaceError(404);
  return member;
}

export async function tenantMembers(
  scope: TenantScope,
  signal: AbortSignal,
  offset = 0,
) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/tenants/{tenant_id}/members",
    {
      params: {
        path: { tenant_id: scope.tenant },
        query: { limit: 25, offset },
      },
      cache: "no-store",
      signal,
    },
  );
  if (!data) checkResponse(response.status);
  const page = data!;
  if (
    page.tenant_id !== scope.tenant ||
    page.limit !== 25 ||
    page.offset !== offset ||
    page.items.length > 25 ||
    new Set(page.items.map((item) => item.user_id)).size !==
      page.items.length ||
    typeof page.has_more !== "boolean" ||
    (page.has_more && page.items.length !== 25)
  )
    throw new WorkspaceError(404);
  return {
    ...page,
    items: page.items.map((member) => verifiedMember(scope, member)),
  };
}

export async function tenantMember(
  scope: TenantScope,
  userId: string,
  signal: AbortSignal,
) {
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/tenants/{tenant_id}/members/{user_id}",
    {
      params: { path: { tenant_id: scope.tenant, user_id: userId } },
      cache: "no-store",
      signal,
    },
  );
  if (!data) checkResponse(response.status);
  if (data!.user_id !== userId) throw new WorkspaceError(404);
  return verifiedMember(scope, data!);
}

export async function updateTenantMember(
  scope: TenantScope,
  member: TenantMember,
  role: TenantMember["role"],
  active: boolean,
) {
  let rejectedWithoutEffect = false;
  try {
    verifiedMember(scope, member);
    const { data, response } = await workspaceApi(scope).POST(
      "/api/v1/tenants/{tenant_id}/members/{user_id}",
      {
        params: { path: { tenant_id: scope.tenant, user_id: member.user_id } },
        headers: await csrfHeaders(scope),
        signal: AbortSignal.timeout(10000),
        body: {
          expected_version: member.version,
          role,
          active,
          idempotency_key: crypto.randomUUID(),
        },
      },
    );
    if (!data) {
      rejectedWithoutEffect = response.status === 422;
      checkResponse(response.status);
    }
    const updated = verifiedMember(scope, data!);
    if (
      updated.user_id !== member.user_id ||
      updated.role !== role ||
      updated.active !== active ||
      updated.version <= member.version
    )
      throw new WorkspaceError(409);
    return updated;
  } finally {
    // Only an explicit server validation rejection guarantees no write effect.
    // Its caller already clears the directory and rechecks current tenant access,
    // preserving the rejection message in an unchanged authorized context.
    // Success and every uncertain outcome invalidate all protected views.
    if (!rejectedWithoutEffect && typeof window !== "undefined") {
      window.dispatchEvent(new Event(SESSION_INVALID));
      signalTenantReset();
      window.dispatchEvent(new Event(SESSION_RECHECK));
    }
  }
}
