import { createApiClient, type components } from "@fincopilot/api-client";
import { verificationFetch } from "./verification-fetch";

export type Tenant = components["schemas"]["TenantSummary"];
export type Configuration = components["schemas"]["TenantConfiguration"];
type TenantPage = components["schemas"]["TenantList"];
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const color = /^#[0-9a-f]{6}$/i;
const text = (v: unknown): v is string =>
  typeof v === "string" &&
  v.length > 0 &&
  v.length <= 100 &&
  !!v.trim() &&
  !/[<>\p{C}]/u.test(v);
const version = (v: unknown): v is number =>
  Number.isSafeInteger(v) && Number(v) > 0 && Number(v) <= 2147483647;
function record(v: unknown): v is Record<string, unknown> {
  return !!v && typeof v === "object" && !Array.isArray(v);
}
function keys(v: Record<string, unknown>, names: string[]) {
  return Object.keys(v).sort().join("|") === [...names].sort().join("|");
}
export class TenantError extends Error {
  constructor(public readonly unauthenticated = false) {
    super("Organization access unavailable");
  }
}
function invalid(): never {
  throw new TenantError();
}
function luminance(hex: string) {
  const channels = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
}
export function contrast(a: string, b: string) {
  const x = luminance(a),
    y = luminance(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}

export function validateTenant(v: unknown): Tenant {
  if (
    !record(v) ||
    !keys(v, [
      "id",
      "slug",
      "display_name",
      "role",
      "tenant_version",
      "membership_version",
    ]) ||
    typeof v.id !== "string" ||
    !uuid.test(v.id) ||
    !text(v.display_name) ||
    typeof v.slug !== "string" ||
    !/^[a-z][a-z0-9-]{0,62}$/.test(v.slug) ||
    !["tenant_user", "tenant_admin"].includes(String(v.role)) ||
    !version(v.tenant_version) ||
    !version(v.membership_version)
  )
    invalid();
  return v as Tenant;
}
export function validateConfiguration(
  v: unknown,
  tenant: Tenant,
): Configuration {
  if (
    !record(v) ||
    !keys(v, [
      "tenant_id",
      "tenant_version",
      "membership_version",
      "settings_version",
      "brand",
      "features",
    ]) ||
    v.tenant_id !== tenant.id ||
    v.tenant_version !== tenant.tenant_version ||
    v.membership_version !== tenant.membership_version ||
    !version(v.settings_version) ||
    !record(v.brand) ||
    !record(v.features)
  )
    invalid();
  const b = v.brand;
  if (
    !keys(b, [
      "display_name",
      "logo_asset",
      "accent_color",
      "canvas_color",
      "text_color",
    ]) ||
    !text(b.display_name) ||
    ![null, "orbit"].includes(b.logo_asset as string | null) ||
    ![b.accent_color, b.canvas_color, b.text_color].every(
      (c) => typeof c === "string" && color.test(c),
    )
  )
    invalid();
  const accent = b.accent_color as string,
    canvas = b.canvas_color as string,
    ink = b.text_color as string;
  if (
    [
      contrast(ink, canvas),
      contrast(ink, "#ffffff"),
      contrast(accent, canvas),
      contrast(accent, "#ffffff"),
      contrast("#526378", canvas),
    ].some((ratio) => ratio < 4.5)
  )
    invalid();
  if (
    Object.entries(v.features).some(
      ([k, value]) =>
        k !== "workspace_management" || typeof value !== "boolean",
    )
  )
    invalid();
  return v as Configuration;
}
function validatePage(v: unknown, offset: number): TenantPage {
  if (
    !record(v) ||
    !keys(v, ["items", "limit", "offset", "has_more"]) ||
    !Array.isArray(v.items) ||
    v.items.length > 100 ||
    v.limit !== 100 ||
    v.offset !== offset ||
    typeof v.has_more !== "boolean" ||
    (v.has_more && v.items.length !== 100)
  )
    invalid();
  const items = v.items.map(validateTenant);
  if (new Set(items.map((i) => i.id)).size !== items.length) invalid();
  return { items, limit: 100, offset, has_more: v.has_more };
}
export type BrowserIdentity = Readonly<{
  actor: string;
  generation: string;
  active: components["schemas"]["ActiveTenant"] | null;
}>;
export function sameIdentity(a: BrowserIdentity, b: BrowserIdentity) {
  return (
    a.actor === b.actor &&
    a.generation === b.generation &&
    JSON.stringify(a.active) === JSON.stringify(b.active)
  );
}
export function browserIdentity(data: unknown): BrowserIdentity {
  if (
    !record(data) ||
    !record(data.user) ||
    typeof data.user?.id !== "string" ||
    !uuid.test(data.user.id) ||
    typeof data.session_generation !== "string" ||
    !/^[a-f0-9]{64}$/.test(data.session_generation)
  )
    invalid();
  const active = data.active_tenant;
  if (
    active !== null &&
    (!record(active) ||
      !keys(active, ["tenant_id", "tenant_version", "membership_version"]) ||
      typeof active.tenant_id !== "string" ||
      !uuid.test(active.tenant_id) ||
      !version(active.tenant_version) ||
      !version(active.membership_version))
  )
    invalid();
  return {
    actor: data.user.id,
    generation: data.session_generation,
    active: active as BrowserIdentity["active"],
  };
}
export interface TenantGateway {
  actor(signal: AbortSignal): Promise<BrowserIdentity>;
  select(
    tenant: Tenant,
    expected: BrowserIdentity,
    signal: AbortSignal,
  ): Promise<BrowserIdentity>;
  page(offset: number, signal: AbortSignal): Promise<TenantPage>;
  configuration(
    tenant: Tenant,
    signal: AbortSignal,
    expected: BrowserIdentity,
  ): Promise<Configuration>;
}
function api() {
  return createApiClient({
    baseUrl: window.location.origin,
    fetch: verificationFetch,
  });
}
function check(status: number): never {
  throw new TenantError(status === 401);
}
async function session(signal: AbortSignal) {
  const { data, response } = await api().GET("/api/auth/session", {
    cache: "no-store",
    signal,
  });
  if (!data) check(response.status);
  return data!;
}
export const tenantGateway: TenantGateway = {
  async actor(signal) {
    return browserIdentity(await session(signal));
  },
  async select(tenant, expected, signal) {
    // CSRF is used only for this request; never copied into store/state/cache.
    const fresh = await session(signal);
    if (
      !sameIdentity(browserIdentity(fresh), expected) ||
      !/^[a-f0-9]{64}$/.test(fresh.csrf_token)
    )
      invalid();
    const { data, response } = await api().POST("/api/auth/tenant", {
      body: { tenant_id: tenant.id, session_generation: expected.generation },
      headers: { "X-CSRF-Token": fresh.csrf_token },
      cache: "no-store",
      signal,
    });
    if (!data) check(response.status);
    const result = browserIdentity(data!);
    if (
      result.actor !== expected.actor ||
      result.active?.tenant_id !== tenant.id
    )
      invalid();
    return result;
  },
  async page(offset, signal) {
    const { data, response } = await api().GET("/api/v1/tenants", {
      params: { query: { limit: 100, offset } },
      cache: "no-store",
      signal,
    });
    if (!data) check(response.status);
    return validatePage(data, offset);
  },
  async configuration(tenant, signal, expected) {
    if (
      expected.active?.tenant_id !== tenant.id ||
      expected.active.tenant_version !== tenant.tenant_version ||
      expected.active.membership_version !== tenant.membership_version
    )
      invalid();
    const { data, response } = await api().GET(
      "/api/v1/tenants/{tenant_id}/settings",
      {
        params: { path: { tenant_id: tenant.id } },
        headers: {
          "X-Tenant-Id": tenant.id,
          "X-Session-Generation": expected.generation,
        },
        cache: "no-store",
        signal,
      },
    );
    if (!data) check(response.status);
    return validateConfiguration(data, tenant);
  },
};
