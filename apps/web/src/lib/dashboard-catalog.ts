import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { workspaceApi, csrfHeaders } from "./workspaces";

type Schema = components["schemas"];
export type Tool = Schema["DashboardTool"];
export type Navigation = Schema["DashboardNavigation"];
export type Preset = Schema["DashboardPreset"];
export type Widget = Schema["DashboardWidget"]["key"];
export type Layout = Pick<
  Schema["DashboardPresetView"],
  "revision" | "fallback" | "effective" | "analytics_enabled"
>;

export const profiles = {
  tenant_admin: "Tenant Administrator",
  statistics_analyst: "Statistics Analyst",
  account_reviewer: "Account Reviewer",
  transaction_analyst: "Transaction Analyst",
} as const;
export const tools: Record<
  Tool["key"],
  { profile: Tool["profile"]; label: string; href?: string }
> = {
  admin_dashboard: {
    profile: "tenant_admin",
    label: "Administrator dashboard",
    href: "/organization",
  },
  members: {
    profile: "tenant_admin",
    label: "Organization members",
    href: "/settings/organization",
  },
  dashboard_presets: {
    profile: "tenant_admin",
    label: "Dashboard presets",
    href: "/dashboard-presets",
  },
  statistics_dashboard: {
    profile: "statistics_analyst",
    label: "Organization statistics",
    href: "/staff/statistics",
  },
  account_dashboard: {
    profile: "account_reviewer",
    label: "Account review",
    href: "/staff/accounts",
  },
  transaction_dashboard: {
    profile: "transaction_analyst",
    label: "Transaction analysis",
    href: "/staff/transactions",
  },
};

const keys: Widget[] = ["financial_metrics", "safe_to_spend", "insights"];
export const builtIn: Preset = {
  template: "overview",
  density: "standard",
  widgets: keys.map((key) => ({ key, visible: true })),
};

export function isolatedCatalog() {
  return (
    typeof window !== "undefined" &&
    window.location.origin === "http://localhost:13000"
  );
}
function check(value: unknown): asserts value {
  if (!value) throw new Error("Dashboard configuration unavailable");
}
export function validatedLayout(
  value: Schema["DashboardPresetView"],
  scope: TenantScope,
): Layout {
  const {
    tenant_id,
    catalog_version,
    revision,
    effective,
    analytics_enabled,
    fallback,
  } = value;
  check(
    tenant_id === scope.tenant &&
      catalog_version === 1 &&
      Number.isSafeInteger(revision) &&
      revision >= 0 &&
      typeof analytics_enabled === "boolean" &&
      typeof fallback === "boolean",
  );
  if (!analytics_enabled) check(effective === null);
  else {
    check(
      effective &&
        ["overview", "cash_focus", "review_focus", "custom"].includes(
          effective.template,
        ) &&
        ["standard", "compact"].includes(effective.density),
    );
    const widgets = effective.widgets;
    check(
      widgets.length === keys.length &&
        new Set(widgets.map((w) => w.key)).size === keys.length &&
        widgets.every(
          (w) => keys.includes(w.key) && typeof w.visible === "boolean",
        ) &&
        widgets.some((w) => w.visible),
    );
    if (effective.template !== "custom") {
      const visible = [
        true,
        effective.template !== "review_focus",
        effective.template !== "cash_focus",
      ];
      check(
        widgets.every((w, i) => w.key === keys[i] && w.visible === visible[i]),
      );
    }
  }
  return { revision, effective, analytics_enabled, fallback };
}

export function validatedNavigation(
  nav: Navigation,
  scope: TenantScope,
): Navigation {
  check(
    nav.tenant_id === scope.tenant &&
      nav.schema_version === 1 &&
      Number.isSafeInteger(nav.revision) &&
      nav.revision >= 0 &&
      /^[a-f0-9]{64}$/.test(nav.proof),
  );
  check(
    nav.tools.length <= 6 &&
      new Set(nav.tools.map((t) => t.key)).size === nav.tools.length,
  );
  for (const tool of nav.tools)
    check(
      Object.hasOwn(tools, tool.key) &&
        tool.profile === tools[tool.key].profile &&
        typeof tool.available === "boolean" &&
        (!tool.available || tools[tool.key].href),
    );
  check(
    nav.expanded.every((p) => nav.tools.some((t) => t.profile === p)) &&
      (!nav.active_tool ||
        nav.tools.some((t) => t.available && t.key === nav.active_tool)),
  );
  return nav;
}
export async function readLayout(scope: TenantScope, signal: AbortSignal) {
  const { data } = await workspaceApi(scope).GET("/api/v1/dashboard-presets", {
    signal,
    cache: "no-store",
  });
  check(data);
  return validatedLayout(data, scope);
}
export async function readNavigation(scope: TenantScope, signal: AbortSignal) {
  const { data } = await workspaceApi(scope).GET(
    "/api/v1/dashboard-presets/navigation",
    { signal, cache: "no-store" },
  );
  check(data);
  return validatedNavigation(data, scope);
}
export async function saveNavigation(
  scope: TenantScope,
  signal: AbortSignal,
  current: Navigation,
  expanded: Navigation["expanded"],
  active_tool: Navigation["active_tool"],
) {
  const { data } = await workspaceApi(scope).POST(
    "/api/v1/dashboard-presets/navigation",
    {
      signal,
      headers: await csrfHeaders(scope),
      body: {
        schema_version: 1,
        request_id: crypto.randomUUID(),
        expected_revision: current.revision,
        expanded,
        active_tool,
        proof: current.proof,
      },
    },
  );
  check(data);
  return validatedNavigation(data, scope);
}
