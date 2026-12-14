import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import {
  checkResponse,
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
} from "./workspaces";

export type EnrollmentReviewItem = components["schemas"]["ReviewItem"];
export type EnrollmentDecision =
  components["schemas"]["ReviewDecision"]["decision"];
export type CustomerInvitation = components["schemas"]["InvitationView"];
export type EnrollmentReviewPage = components["schemas"]["ReviewPage"] & {
  offset: number;
  limit: 25;
};
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
const revision = (value: unknown): value is number =>
  Number.isSafeInteger(value) &&
  Number(value) >= 1 &&
  Number(value) <= 2147483647;
const date = (value: unknown): value is string =>
  typeof value === "string" &&
  value.length <= 40 &&
  /(?:Z|[+-]\d{2}:\d{2})$/.test(value) &&
  Number.isFinite(Date.parse(value));
const unavailable = () => {
  throw new WorkspaceError(409);
};
function fields(
  value: unknown,
  keys: string[],
): asserts value is Record<string, unknown> {
  if (
    !value ||
    typeof value !== "object" ||
    Array.isArray(value) ||
    Object.keys(value).sort().join(",") !== [...keys].sort().join(",")
  )
    unavailable();
}
function verifiedReview(
  scope: TenantScope,
  value: unknown,
): EnrollmentReviewItem {
  fields(value, [
    "request_id",
    "revision",
    "state",
    "tenant_id",
    "policy_revision",
    "workspace_id",
    "expires_at",
    "user_id",
  ]);
  if (
    value.tenant_id !== scope.tenant ||
    typeof value.user_id !== "string" ||
    !UUID.test(value.user_id) ||
    typeof value.request_id !== "string" ||
    !UUID.test(value.request_id) ||
    !revision(value.revision) ||
    !revision(value.policy_revision) ||
    ![
      "pending",
      "approved",
      "rejected",
      "joining",
      "completed",
      "revoked",
      "expired",
    ].includes(String(value.state)) ||
    (value.workspace_id !== null &&
      (typeof value.workspace_id !== "string" ||
        !UUID.test(value.workspace_id))) ||
    (value.expires_at !== null && !date(value.expires_at))
  )
    unavailable();
  if (
    (value.state === "completed") !== (value.workspace_id !== null) ||
    (["pending", "approved", "expired"].includes(String(value.state)) &&
      value.expires_at === null)
  )
    unavailable();
  return value as EnrollmentReviewItem;
}
function verifiedInvitation(value: unknown): CustomerInvitation {
  fields(value, [
    "invitation_id",
    "revision",
    "state",
    "expires_at",
    "delivery_state",
  ]);
  if (
    typeof value.invitation_id !== "string" ||
    !UUID.test(value.invitation_id) ||
    !revision(value.revision) ||
    !date(value.expires_at) ||
    !["pending", "consumed", "revoked", "expired"].includes(
      String(value.state),
    ) ||
    ![
      "pending",
      "sending",
      "captured",
      "rejected",
      "rate_limited",
      "unknown",
      "unavailable",
    ].includes(String(value.delivery_state))
  )
    unavailable();
  return value as CustomerInvitation;
}

export async function customerEnrollmentRequests(
  scope: TenantScope,
  signal: AbortSignal,
  offset = 0,
): Promise<EnrollmentReviewPage> {
  if (
    !Number.isSafeInteger(offset) ||
    offset < 0 ||
    offset > 10000 ||
    offset % 25 !== 0
  )
    unavailable();
  const { data, response } = await workspaceApi(scope).GET(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/requests",
    {
      params: { path: { tenant_id: scope.tenant }, query: { offset } },
      headers: await csrfHeaders(scope),
      signal,
      cache: "no-store",
    },
  );
  if (!data) checkResponse(response.status);
  fields(data, ["items", "has_more", "offset", "limit"]);
  if (
    !Array.isArray(data.items) ||
    data.items.length > 25 ||
    typeof data.has_more !== "boolean" ||
    data.offset !== offset ||
    data.limit !== 25 ||
    (data.has_more && data.items.length !== 25)
  )
    unavailable();
  const items = data.items.map((item) => verifiedReview(scope, item));
  if (
    new Set(items.map((item) => item.user_id)).size !== items.length ||
    items.some(
      (item) => !["pending", "approved", "expired"].includes(item.state),
    )
  )
    unavailable();
  return { items, has_more: data.has_more, offset, limit: 25 };
}

export async function decideCustomerEnrollment(
  scope: TenantScope,
  item: EnrollmentReviewItem,
  decision: EnrollmentDecision,
  signal: AbortSignal,
): Promise<EnrollmentReviewItem> {
  verifiedReview(scope, item);
  if (!(
    (item.state === "pending" &&
      ["approve", "reject", "revoke"].includes(decision)) ||
    (item.state === "approved" && decision === "revoke")
  ))
    unavailable();
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/requests/{user_id}",
    {
      params: { path: { tenant_id: scope.tenant, user_id: item.user_id } },
      headers: await csrfHeaders(scope),
      signal,
      body: {
        request_id: crypto.randomUUID(),
        expected_revision: item.revision,
        decision,
      },
    },
  );
  if (!data) checkResponse(response.status);
  const result = verifiedReview(scope, data);
  const expected = {
    approve: "approved",
    reject: "rejected",
    revoke: "revoked",
  }[decision];
  if (
    result.user_id !== item.user_id ||
    result.request_id !== item.request_id ||
    result.policy_revision !== item.policy_revision ||
    result.revision <= item.revision ||
    result.state !== expected
  )
    unavailable();
  return result;
}

export async function issueCustomerInvitation(
  scope: TenantScope,
  recipient: string,
  signal: AbortSignal,
): Promise<CustomerInvitation> {
  if (
    recipient.length > 254 ||
    !/^[^\s<>@\x00-\x1f\x7f]+@[^\s<>@\x00-\x1f\x7f]+$/.test(recipient)
  )
    unavailable();
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations",
    {
      params: { path: { tenant_id: scope.tenant } },
      headers: await csrfHeaders(scope),
      signal,
      body: { request_id: crypto.randomUUID(), recipient },
    },
  );
  if (!data) checkResponse(response.status);
  return verifiedInvitation(data);
}

export async function revokeCustomerInvitation(
  scope: TenantScope,
  invitation: CustomerInvitation,
  signal: AbortSignal,
): Promise<CustomerInvitation> {
  verifiedInvitation(invitation);
  if (invitation.state !== "pending") unavailable();
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations/{invitation_id}/revoke",
    {
      params: {
        path: {
          tenant_id: scope.tenant,
          invitation_id: invitation.invitation_id,
        },
      },
      headers: await csrfHeaders(scope),
      signal,
      body: {
        request_id: crypto.randomUUID(),
        expected_revision: invitation.revision,
      },
    },
  );
  if (!data) checkResponse(response.status);
  const result = verifiedInvitation(data);
  if (
    result.invitation_id !== invitation.invitation_id ||
    result.revision <= invitation.revision ||
    result.state !== "revoked"
  )
    unavailable();
  return result;
}
