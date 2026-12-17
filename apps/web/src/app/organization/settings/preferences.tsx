"use client";

import type { components } from "@fincopilot/api-client";
import Link from "next/link";
import { useCallback, useState } from "react";
import { useTenant } from "@/components/tenant-provider";
import { useDashboardCatalog } from "@/components/use-dashboard-catalog";
import { workspaceApi, csrfHeaders } from "@/lib/workspaces";
import { tenantQueryKey, type TenantScope } from "@/lib/tenant-controller";
import styles from "@/components/organization-overview.module.css";
import form from "./preferences.module.css";

type Settings = components["schemas"]["OrganizationSettings"];
type Event = components["schemas"]["OrganizationEvent"];
const actions: Record<Event["action"], string> = {
  "membership.update": "Membership updated",
  "settings.update": "Settings updated",
  "invitation.issue": "Invitation issued",
  "invitation.resend": "Invitation replaced",
  "invitation.cancel": "Invitation canceled",
  "invitation.accept": "Invitation accepted",
};
const labels: Record<Event["fields"][number], string> = {
  role: "Role",
  active: "Participation",
  display_name: "Display name",
  logo_asset: "Logo",
};
function validate(value: Settings | undefined, scope: TenantScope) {
  if (
    !value ||
    value.tenant_id !== scope.tenant ||
    !Number.isSafeInteger(value.settings_version) ||
    value.settings_version < 1 ||
    !value.display_name?.trim() ||
    !["orbit", null].includes(value.logo_asset) ||
    !/^[a-f0-9]{64}$/.test(value.proof)
  )
    throw new Error("Unexpected settings");
  return value;
}
async function read(scope: TenantScope, signal: AbortSignal) {
  const { data } = await workspaceApi(scope).GET(
    "/api/v1/organization-settings",
    { signal, cache: "no-store" },
  );
  return validate(data, scope);
}
export function OrganizationPreferences() {
  const { scope, items, configuration, status } = useTenant();
  if (
    !scope ||
    status !== "ready" ||
    configuration?.tenant_id !== scope.tenant ||
    !items.some((i) => i.id === scope.tenant && i.role === "tenant_admin")
  )
    return (
      <p role="alert">
        Only an active administrator can change organization settings.
      </p>
    );
  return (
    <Panel
      scope={scope}
      key={JSON.stringify(tenantQueryKey(scope, "organization-settings"))}
    />
  );
}
function Panel({ scope }: { scope: TenantScope }) {
  const { controller } = useTenant();
  const { value, enabled, retry, store, saving } = useDashboardCatalog(
    scope,
    read,
  );
  const [error, setError] = useState("");
  if (!enabled)
    return <p role="alert">Organization settings are unavailable here.</p>;
  if (value === undefined) return <p role="status">Checking settings…</p>;
  if (!value || error)
    return (
      <div role="alert">
        {error || "Unable to verify administrator access."}{" "}
        <button
          onClick={() => {
            setError("");
            retry();
            void controller.reload();
          }}
        >
          Reload settings
        </button>
      </div>
    );
  async function save(
    display_name: string,
    logo_asset: Settings["logo_asset"],
    base: Settings,
  ) {
    if (
      !window.confirm(
        "Save internal settings for " +
          base.display_name +
          " (" +
          scope.tenant +
          ")?",
      )
    )
      return;
    let reason = "We couldn’t confirm this change. Reload before trying again.";
    const ok = await store(async (signal) => {
      const headers = await csrfHeaders(scope);
      if (!controller.accepts(scope) || signal.aborted)
        throw new Error("Scope changed");
      const { data, response } = await workspaceApi(scope).POST(
        "/api/v1/organization-settings",
        {
          body: {
            display_name,
            logo_asset,
            expected_version: base.settings_version,
            proof: base.proof,
          },
          signal,
          headers,
          cache: "no-store",
        },
      );
      if (response.status === 409)
        reason =
          "These settings changed. Reload to review the current revision.";
      if (response.status === 422)
        reason = "This name is not allowed. Reload and choose another name.";
      const result = validate(data, scope);
      if (
        result.settings_version !== base.settings_version + 1 ||
        result.display_name !== display_name ||
        result.logo_asset !== logo_asset
      )
        throw new Error("Unexpected revision");
      return result;
    });
    if (!controller.accepts(scope)) return;
    if (ok) await controller.reload();
    else setError(reason);
  }
  return (
    <div className={styles.overview}>
      <header>
        <Link href="/organization/" prefetch={false}>
          Back to administration
        </Link>
        <h1>Organization settings</h1>
        <p>
          These settings apply inside the organization. The public registration
          page and sign-in options stay unchanged.
        </p>
      </header>
      <Editor key={value.proof} value={value} save={save} busy={saving} />
      <History key={"history-" + value.proof} scope={scope} />
    </div>
  );
}
function Editor({
  value,
  save,
  busy,
}: {
  value: Settings;
  save: (
    name: string,
    logo: Settings["logo_asset"],
    base: Settings,
  ) => Promise<void>;
  busy: boolean;
}) {
  const [name, setName] = useState(value.display_name);
  const [logo, setLogo] = useState(value.logo_asset);
  const invalid =
    !/^[\p{L}\p{N} &'’.,()-]+$/u.test(name) ||
    !/[\p{L}\p{N}]/u.test(name) ||
    name !== name.trim() ||
    /[\p{L}\p{N}]\.[\p{L}\p{N}]/u.test(name);
  const dirty = name !== value.display_name || logo !== value.logo_asset;
  return (
    <section aria-labelledby="internal-title">
      <h2 id="internal-title">Internal identity</h2>
      <p role="status">
        {busy
          ? "Saving settings…"
          : "Current revision " + value.settings_version}
      </p>
      <form
        className={form.editor}
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy && !invalid && dirty) void save(name, logo, value);
        }}
      >
        <label>
          Display name
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={100}
            required
            disabled={busy}
            aria-invalid={invalid}
            aria-describedby="name-help"
          />
        </label>
        <p id="name-help">
          Use up to 100 characters. Start and end without spaces. Links and
          markup are not allowed.
        </p>
        {invalid && <p role="alert">Enter a valid organization name.</p>}
        <label>
          Logo
          <select
            disabled={busy}
            value={logo ?? ""}
            onChange={(e) =>
              setLogo(e.target.value === "orbit" ? "orbit" : null)
            }
          >
            <option value="">Default</option>
            <option value="orbit">Orbit</option>
          </select>
        </label>
        <button type="submit" disabled={busy || invalid || !dirty}>
          Save settings
        </button>
      </form>
    </section>
  );
}
function History({ scope }: { scope: TenantScope }) {
  const [offset, setOffset] = useState(0);
  return (
    <ActivityPage
      key={offset}
      offset={offset}
      scope={scope}
      change={setOffset}
    />
  );
}
function ActivityPage({
  offset,
  scope,
  change,
}: {
  offset: number;
  scope: TenantScope;
  change: (index: number) => void;
}) {
  const fetchPage = useCallback(
    async (target: TenantScope, signal: AbortSignal) => {
      const { data } = await workspaceApi(target).GET(
        "/api/v1/organization-activity",
        { params: { query: { offset } }, cache: "no-store", signal },
      );
      if (
        !data ||
        data.tenant_id !== target.tenant ||
        !Array.isArray(data.items) ||
        data.items.length > 25 ||
        (data.next_offset !== null && data.next_offset !== offset + 25) ||
        !data.items.every(
          (row) =>
            Object.hasOwn(actions, row.action) &&
            row.fields.every((key) => Object.hasOwn(labels, key)) &&
            Number.isFinite(Date.parse(row.recorded_at)) &&
            Number.isSafeInteger(row.revision) &&
            row.revision > 0,
        )
      )
        throw new Error("Unexpected activity");
      return data;
    },
    [offset],
  );
  const { value, retry } = useDashboardCatalog(scope, fetchPage);
  return (
    <section aria-labelledby="admin-history">
      <h2 id="admin-history">Administrative history</h2>
      {value === undefined ? (
        <p role="status">Checking activity…</p>
      ) : !value ? (
        <div role="alert">
          Activity unavailable. <button onClick={retry}>Retry history</button>
        </div>
      ) : value.items.length === 0 ? (
        <p>No changes on this page.</p>
      ) : (
        <ol>
          {value.items.map((row, i) => (
            <li key={i}>
              <div>
                <strong>{actions[row.action]}</strong>
                {row.fields.length > 0 && (
                  <p>{row.fields.map((k) => labels[k]).join(", ")}</p>
                )}
                Changed by {row.actor_id === scope.actor ? "you" : row.actor_id}
              </div>
              <div>
                <time dateTime={row.recorded_at}>
                  {new Date(row.recorded_at)
                    .toISOString()
                    .slice(0, 16)
                    .replace("T", " ")}{" "}
                  UTC
                </time>
                <p>Revision {row.revision}</p>
              </div>
            </li>
          ))}
        </ol>
      )}
      {offset > 0 && (
        <button onClick={() => change(offset - 25)}>Newer changes</button>
      )}
      {value?.next_offset != null && (
        <button onClick={() => change(offset + 25)}>Older changes</button>
      )}
    </section>
  );
}
