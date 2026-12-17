import { createApiClient, type components } from "@fincopilot/api-client";
import { sessionFetch } from "./session-fetch";
import { browserIdentity } from "./tenants";
import type { TenantScope } from "./tenant-controller";
import { csrfHeaders, workspaceApi, WorkspaceError } from "./workspaces";

const path = "/api/v1/organization-invitations";
const uuid = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
export type Invitation = components["schemas"]["OrganizationInvitation"];
type Command =
  | { action: "issue"; recipient_subject: string }
  | { action: "resend" | "cancel"; invitation: Invitation };
export const invitationStatus = {
  pending: "Pending",
  accepted: "Accepted",
  cancelled: "Canceled",
  expired: "Expired",
  invalidated: "Invalidated",
};
function check(item: Invitation, scope: TenantScope) {
  if (
    item.tenant_id !== scope.tenant ||
    !uuid.test(item.invitation_id) ||
    !Object.hasOwn(invitationStatus, item.status) ||
    typeof item.can_resend !== "boolean" ||
    !Number.isSafeInteger(item.revision) ||
    item.revision < 1 ||
    !Number.isFinite(Date.parse(item.expires_at))
  )
    throw new WorkspaceError(409);
}
export async function readInvitations(scope: TenantScope, signal: AbortSignal) {
  const { data, response } = await workspaceApi(scope).GET(path, {
    signal,
    cache: "no-store",
  });
  if (!data) throw new WorkspaceError(response.status);
  if (
    data.tenant_id !== scope.tenant ||
    data.items.length > 50 ||
    new Set(data.items.map((i) => i.invitation_id)).size !== data.items.length
  )
    throw new WorkspaceError(409);
  data.items.forEach((i) => check(i, scope));
  return data.items;
}
export async function changeInvitation(
  scope: TenantScope,
  signal: AbortSignal,
  command: Command,
) {
  if (command.action === "issue") {
    if (!/^[!-~]{1,255}$/.test(command.recipient_subject))
      throw new WorkspaceError(422);
  } else {
    check(command.invitation, scope);
    if (
      command.invitation.status !== "pending" ||
      (command.action === "resend" && !command.invitation.can_resend)
    )
      throw new WorkspaceError(409);
  }
  const headers = await csrfHeaders(scope);
  signal.throwIfAborted();
  const request_id = crypto.randomUUID();
  const body =
    command.action === "issue"
      ? { ...command, request_id }
      : {
          action: command.action,
          invitation_id: command.invitation.invitation_id,
          expected_revision: command.invitation.revision,
          request_id,
        };
  const { data, response } = await workspaceApi(scope).POST(path, {
    headers,
    signal,
    body,
  });
  if (!data) throw new WorkspaceError(response.status);
  check(data, scope);
  return readInvitations(scope, signal);
}

const transport = () => ({
  baseUrl: window.location.origin,
  fetch: (request: Request) => sessionFetch(request),
});
async function identity(signal: AbortSignal) {
  const { data } = await createApiClient(transport()).GET("/api/auth/session", {
    signal,
    cache: "no-store",
  });
  if (!data || !data.csrf_token) throw new WorkspaceError(401);
  const { actor, generation } = browserIdentity(data);
  return { actor, generation, csrf: data.csrf_token };
}
export async function invitationInbox(signal: AbortSignal) {
  const { actor, generation } = await identity(signal);
  const client = createApiClient({
    ...transport(),
    headers: { "X-Session-Generation": generation },
  });
  const { data, response } = await client.GET(`${path}/inbox`, {
    signal,
    cache: "no-store",
  });
  if (!data) throw new WorkspaceError(response.status);
  async function recheck(next: AbortSignal) {
    const current = await identity(next);
    if (actor !== current.actor || generation !== current.generation)
      throw new WorkspaceError(409);
    next.throwIfAborted();
    return current.csrf;
  }
  await recheck(signal);
  if (
    data.items.length > 50 ||
    new Set(data.items.map((i) => i.invitation_id)).size !== data.items.length
  )
    throw new WorkspaceError(409);
  return data.items.map(
    ({ invitation_id, tenant_id, token, display_name, expires_at }) => {
      if (
        !uuid.test(invitation_id) ||
        !uuid.test(tenant_id) ||
        !Number.isFinite(Date.parse(expires_at)) ||
        !display_name.trim() ||
        display_name.length > 100 ||
        !/^([a-f0-9]{64})$/.test(token)
      )
        throw new WorkspaceError(409);
      // Retain the capability only within the click handler. Never route or render it.
      return {
        id: invitation_id,
        organization: display_name,
        expires: expires_at,
        async accept(next: AbortSignal) {
          const csrf = await recheck(next);
          const accepted = await client.POST(`${path}/accept`, {
            signal: next,
            headers: { "X-CSRF-Token": csrf },
            body: { invitation_id, tenant_id, token },
          });
          if (accepted.data?.tenant_id !== tenant_id)
            throw new WorkspaceError(409);
          await recheck(next);
        },
      };
    },
  );
}
