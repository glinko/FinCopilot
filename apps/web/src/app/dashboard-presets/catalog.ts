import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "@/lib/tenant-controller";
import { csrfHeaders, workspaceApi, WorkspaceError } from "@/lib/workspaces";

type Schema = components["schemas"];
export type Preset = Schema["DashboardPreset"];
export type Settings = Schema["DashboardPresetView"];
export type Widget = Preset["widgets"][number]["key"];
export const labels: Record<Widget, string> = {
  financial_metrics: "Financial metrics",
  safe_to_spend: "Safe to spend",
  insights: "Insights",
};
export const templates: Record<Preset["template"], string> = {
  overview: "Overview",
  cash_focus: "Cash focus",
  review_focus: "Review focus",
  custom: "Custom",
};
export const widgets = Object.keys(labels) as Widget[];

export function layout(
  template: Preset["template"],
  density: Preset["density"],
): Preset {
  return {
    template,
    density,
    widgets: widgets.map((key) => ({
      key,
      visible:
        !(template === "cash_focus" && key === "insights") &&
        !(template === "review_focus" && key === "safe_to_spend"),
    })),
  };
}
function valid(p: Preset) {
  return (
    Object.hasOwn(templates, p.template) &&
    ["standard", "compact"].includes(p.density) &&
    Array.isArray(p.widgets) &&
    p.widgets.length === widgets.length &&
    p.widgets.some((w) => w.visible) &&
    widgets.every((key) =>
      p.widgets.some((w) => w.key === key && typeof w.visible === "boolean"),
    )
  );
}
const endpoint = "/api/v1/dashboard-presets";
export async function read(
  scope: TenantScope,
  signal: AbortSignal,
): Promise<Settings> {
  const { data, response } = await workspaceApi(scope).GET(endpoint, {
    signal,
    cache: "no-store",
  });
  if (!data) throw new WorkspaceError(response.status);
  if (
    data.tenant_id !== scope.tenant ||
    data.catalog_version !== 1 ||
    !data.proof ||
    (data.draft && !valid(data.draft)) ||
    (data.effective && !valid(data.effective)) ||
    data.history.some((row) => !valid(row.preset))
  )
    throw new WorkspaceError(409);
  return data;
}

export type Command =
  | { action: "preview" | "save"; preset: Preset }
  | { action: "publish" }
  | { action: "restore"; restore_revision: number };

export async function change(
  scope: TenantScope,
  signal: AbortSignal,
  source: Settings,
  command: Command,
) {
  if (
    !source.can_edit ||
    !source.analytics_enabled ||
    source.tenant_id !== scope.tenant
  )
    throw new WorkspaceError(404);
  const headers = await csrfHeaders(scope);
  const body: Schema["DashboardPresetChange"] = {
    ...command,
    request_id: crypto.randomUUID(),
    proof: source.proof,
    expected_revision: source.revision,
    draft_revision: source.draft_revision,
  };
  const { data, response } = await workspaceApi(scope).POST(endpoint, {
    headers,
    signal,
    body,
  });
  if (!data) throw new WorkspaceError(response.status);
  const next = await read(scope, signal);
  if (
    !next.can_edit ||
    !next.analytics_enabled ||
    next.revision !== data.revision ||
    next.draft_revision !== data.draft_revision
  )
    throw new WorkspaceError(409);
  if (command.action === "preview") {
    const until = Date.parse(data.expires_at ?? "");
    if (
      !data.preview ||
      !valid(data.preview) ||
      source.proof !== next.proof ||
      !Number.isFinite(until) ||
      until <= Date.now()
    )
      throw new WorkspaceError(409);
    return {
      next,
      preview: {
        preset: data.preview,
        until: Math.min(until, Date.now() + 300000),
      },
    };
  }
  return { next, preview: null };
}
