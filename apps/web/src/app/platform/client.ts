import { createApiClient, type components } from "@fincopilot/api-client";
import { sessionFetch } from "@/lib/session-fetch";
type Schema = components["schemas"];
export type Tenant = Schema["PlatformTenant"];
export type View = Schema["PlatformSavedView"];
export type Query = Pick<View, "q" | "status" | "sort"> & { offset: number };
export type Preferences = Schema["PlatformPreferences"];
export type IncidentQueue = Schema["IncidentQueue"];
export type IncidentChange = Schema["IncidentChange"];
export type Command =
  | { kind: "incident"; change: IncidentChange }
  | { kind: "create"; display_name: string; slug: string }
  | { kind: "accept"; invitation_id: string }
  | { kind: "issue"; tenant: Tenant; recipient_subject: string }
  | { kind: "revoke"; tenant: Tenant; invitation_id: string }
  | {
      kind: "lifecycle";
      tenant: Tenant;
      action: Schema["PlatformLifecycleChange"]["action"];
      reason: Schema["PlatformLifecycleChange"]["reason"];
    }
  | { kind: "save"; preferences: Preferences };

async function required<T>(value: Promise<{ data?: T; response: Response }>) {
  const { data, response } = await value;
  if (!data) throw new Error(String(response.status));
  return data;
}
const base = "/api/v1/platform-management";
async function connect(signal: AbortSignal, expected?: string) {
  const transport = {
    baseUrl: window.location.origin,
    fetch: (request: Request) => sessionFetch(request),
  };
  const session = await required(
    createApiClient(transport).GET("/api/auth/session", {
      cache: "no-store",
      signal,
    }),
  );
  const key = session.user.id + "/" + session.session_generation;
  if (expected && expected !== key) throw new Error("409");
  const client = createApiClient({
    ...transport,
    headers: { "X-Session-Generation": session.session_generation },
  });
  return {
    client,
    key,
    options: { cache: "no-store" as const, signal },
    write: { signal, headers: { "X-CSRF-Token": session.csrf_token } },
  };
}

export async function loadRegistry(
  signal: AbortSignal,
  query: Query,
  id?: string,
  expected?: string,
) {
  const { client, key, options } = await connect(signal, expected);
  const check = async (
    capability: "registry_read" | "tenant_lifecycle" | "first_admin_bootstrap",
  ) => {
    const res = await client.GET(`${base}/context`, {
      ...options,
      params: { query: { capability, scope_kind: "platform" } },
    });
    if (!res.data && res.response.status !== 404)
      throw new Error("Unavailable");
    return res.data ? res.data.grant_id + "/" + res.data.revision : null;
  };
  const inbox = await required(client.GET(`${base}/bootstrap`, options));
  const proof = await check("registry_read");
  if (!proof) {
    await connect(signal, key);
    return { key, inbox, registry: null };
  }
  const detail = (tenant_id: string) =>
    required(
      client.GET(`${base}/tenants/{tenant_id}`, {
        ...options,
        params: { path: { tenant_id } },
      }),
    );
  const page = await required(
    client.GET(`${base}/tenants`, { ...options, params: { query } }),
  );
  const preferences = await required(
    client.GET(`${base}/preferences`, options),
  );
  const pins = await Promise.all(
    preferences.pinned_tenant_ids.map(
      (t) => page.items.find((x) => x.tenant_id === t) ?? detail(t),
    ),
  );
  const selected = id ? await detail(id) : null;
  async function readStatistics(tenant_id: string) {
    const result = await client.GET(
      "/api/v1/operations/tenants/{tenant_id}/statistics",
      { ...options, params: { path: { tenant_id } } },
    );
    if (result.response.status === 404) return "denied" as const;
    if (
      !result.data ||
      result.data.tenant_id !== tenant_id ||
      result.data.source !== "mock" ||
      result.data.definition !== "synthetic-v1"
    )
      throw new Error("Unavailable");
    return result.data;
  }
  const statistics =
    selected?.status === "active"
      ? await readStatistics(selected.tenant_id)
      : null;
  async function readFindings(tenant_id: string) {
    const response = await client.GET("/api/v1/operations/incidents", {
      ...options,
      params: { query: { tenant_id } },
    });
    if (response.response.status === 404) return "denied" as const;
    if (
      !response.data ||
      response.data.items.some((row) => row.code !== "tenant_availability")
    )
      throw new Error("Unavailable");
    return response.data;
  }
  const findings = selected ? await readFindings(selected.tenant_id) : null;
  const lifecycle = await check("tenant_lifecycle"),
    bootstrap = await check("first_admin_bootstrap");
  if (proof !== (await check("registry_read"))) throw new Error("409");
  await connect(signal, key);
  return {
    key,
    inbox,
    registry: {
      page,
      preferences,
      pins,
      selected,
      statistics,
      findings,
      lifecycle,
      bootstrap,
      proof,
    },
  };
}
export async function execute(signal: AbortSignal, key: string, c: Command) {
  const { client, write } = await connect(signal, key);
  if (c.kind === "incident") {
    if (!c.change.tenant_id || c.change.code !== "tenant_availability")
      throw new Error("409");
    return required(
      client.POST("/api/v1/operations/incidents", { ...write, body: c.change }),
    );
  }
  const request_id = crypto.randomUUID();
  if (c.kind === "save") {
    const { revision, pinned_tenant_ids, saved_views } = c.preferences;
    return required(
      client.POST(`${base}/preferences`, {
        ...write,
        body: {
          expected_revision: revision,
          pinned_tenant_ids,
          saved_views,
          request_id,
        },
      }),
    );
  }
  if (c.kind === "accept")
    return required(
      client.POST(`${base}/bootstrap/{invitation_id}/accept`, {
        ...write,
        params: { path: { invitation_id: c.invitation_id } },
        body: { confirmed: true, request_id },
      }),
    );
  if (c.kind === "create")
    return required(
      client.POST(`${base}/tenants`, {
        ...write,
        body: { request_id, slug: c.slug, display_name: c.display_name },
      }),
    );
  const params = { path: { tenant_id: c.tenant.tenant_id } },
    body = { request_id, expected_revision: c.tenant.revision };
  if (c.kind === "issue")
    return required(
      client.POST(`${base}/tenants/{tenant_id}/bootstrap`, {
        ...write,
        params,
        body: { ...body, recipient_subject: c.recipient_subject },
      }),
    );
  if (c.kind === "revoke")
    return required(
      client.POST(`${base}/tenants/{tenant_id}/bootstrap/revoke`, {
        ...write,
        params,
        body: { ...body, invitation_id: c.invitation_id },
      }),
    );
  return required(
    client.POST(`${base}/tenants/{tenant_id}/lifecycle`, {
      ...write,
      params,
      body: { ...body, action: c.action, reason: c.reason, confirmed: true },
    }),
  );
}
