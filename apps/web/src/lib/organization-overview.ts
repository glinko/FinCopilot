import { readNavigation } from "./dashboard-catalog";
import type { TenantScope } from "./tenant-controller";
import { tenantMembers } from "./tenant-members";
import { workspaceApi } from "./workspaces";

const uuid = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

export async function organizationOverview(
  scope: TenantScope,
  signal: AbortSignal,
) {
  const navigation = await readNavigation(scope, signal);
  function enabled(key: string) {
    return navigation.tools.some(
      (tool) =>
        tool.profile === "tenant_admin" && tool.key === key && tool.available,
    );
  }
  if (!enabled("admin_dashboard") || !enabled("members"))
    throw new Error("Access unavailable");
  const [directory, { data: activity }] = await Promise.all([
    tenantMembers(scope, signal),
    workspaceApi(scope).GET("/api/v1/tenants/{tenant_id}/members/audit", {
      params: {
        path: { tenant_id: scope.tenant },
        query: { offset: 0, limit: 5 },
      },
      cache: "no-store",
      signal,
    }),
  ]);
  if (
    !activity ||
    activity.tenant_id !== scope.tenant ||
    activity.limit !== 5 ||
    activity.offset !== 0 ||
    typeof activity.has_more !== "boolean" ||
    !Array.isArray(activity.items) ||
    activity.items.length > 5 ||
    (activity.has_more && activity.items.length !== 5) ||
    new Set(activity.items.map((item) => item.id)).size !==
      activity.items.length ||
    !activity.items.every(
      (item) =>
        [item.id, item.actor_id, item.user_id].every(
          (id) => typeof id === "string" && uuid.test(id),
        ) &&
        [item.role, item.previous_role].every(
          (role) => role === "tenant_user" || role === "tenant_admin",
        ) &&
        [item.active, item.previous_active].every(
          (active) => typeof active === "boolean",
        ) &&
        Number.isSafeInteger(item.previous_version) &&
        item.previous_version >= 1 &&
        item.version === item.previous_version + 1 &&
        typeof item.recorded_at === "string" &&
        Number.isFinite(Date.parse(item.recorded_at)),
    )
  )
    throw new Error("Activity unavailable");
  return { directory, activity, presets: enabled("dashboard_presets") };
}
