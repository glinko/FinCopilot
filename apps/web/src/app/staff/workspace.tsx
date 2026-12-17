"use client";
import { useTenant } from "@/components/tenant-provider";
import { useDashboardCatalog } from "@/components/use-dashboard-catalog";
import { readNavigation } from "@/lib/dashboard-catalog";
import { tenantQueryKey, type TenantScope } from "@/lib/tenant-controller";
import { workspaceApi } from "@/lib/workspaces";
import { Statistics } from "../platform/statistics";
import { Records } from "./records";

const access = {
  accounts: "account_dashboard",
  transactions: "transaction_dashboard",
  statistics: "statistics_dashboard",
} as const;
export function StaffWorkspace({ kind }: { kind: keyof typeof access }) {
  const { status, scope, configuration } = useTenant();
  const { value, enabled, retry } = useDashboardCatalog(
    status === "ready" ? scope : null,
    readNavigation,
  );
  if (!enabled || !scope || !configuration)
    return <p role="status">Organization tools are unavailable.</p>;
  if (value === undefined)
    return <p role="status">Checking organization access…</p>;
  if (!value?.tools.some((t) => t.key === access[kind] && t.available))
    return (
      <div role="alert">
        This tool is unavailable for your current access.{" "}
        <button onClick={retry}>Check access again</button>
      </div>
    );
  return (
    <div
      className="staff-review"
      key={JSON.stringify([...tenantQueryKey(scope, kind), value.proof])}
    >
      <p>{configuration.brand.display_name} · Read only</p>
      {kind === "statistics" ? (
        <Aggregate scope={scope} />
      ) : (
        <Records kind={kind} scope={scope} />
      )}
    </div>
  );
}

async function snapshot(scope: TenantScope, signal: AbortSignal) {
  const result = await workspaceApi(scope).GET(
    "/api/v1/operations/tenants/{tenant_id}/statistics",
    {
      signal,
      cache: "no-store",
      params: { path: { tenant_id: scope.tenant } },
    },
  );
  if (result.response.status === 404) return "denied" as const;
  const data = result.data;
  if (
    !data ||
    data.tenant_id !== scope.tenant ||
    data.source !== "mock" ||
    data.definition !== "synthetic-v1"
  )
    return "unavailable" as const;
  return data;
}
function Aggregate({ scope }: { scope: TenantScope }) {
  const { value, retry } = useDashboardCatalog(scope, snapshot);
  return (
    <>
      <h1>Statistical overview</h1>
      <p>
        Protected group totals only. Individual customer records are unavailable
        in this view.
      </p>
      {value === undefined ? (
        <p role="status">Checking snapshot…</p>
      ) : (
        <Statistics snapshot={value ?? "unavailable"} />
      )}
      {(value === null || value === "unavailable") && (
        <button onClick={retry}>Check snapshot again</button>
      )}
    </>
  );
}
