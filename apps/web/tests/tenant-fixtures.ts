import type {
  BrowserIdentity,
  Configuration,
  Tenant,
  TenantGateway,
} from "@/lib/tenants";
export const ACTOR = "11111111-1111-4111-8111-111111111111";
export const A: Tenant = {
  id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  slug: "fincopilot",
  display_name: "FinCopilot",
  role: "tenant_user",
  tenant_version: 1,
  membership_version: 1,
};
export const B: Tenant = {
  id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  slug: "harbor",
  display_name: "Harbor",
  role: "tenant_admin",
  tenant_version: 1,
  membership_version: 1,
};
export function config(tenant: Tenant): Configuration {
  return {
    tenant_id: tenant.id,
    tenant_version: tenant.tenant_version,
    membership_version: tenant.membership_version,
    settings_version: 1,
    brand: {
      display_name: tenant.display_name,
      logo_asset: "orbit",
      accent_color: tenant.id === A.id ? "#245cbd" : "#7a3f18",
      canvas_color: tenant.id === A.id ? "#f6f8fb" : "#fff7ed",
      text_color: tenant.id === A.id ? "#16283f" : "#332419",
    },
    features: { workspace_management: true },
  };
}
export function gateway(
  overrides: Partial<Omit<TenantGateway, "actor">> & {
    actor?: (signal: AbortSignal) => Promise<string>;
  } = {},
): TenantGateway {
  let count = 1;
  let current: BrowserIdentity = {
    actor: ACTOR,
    generation: "1".padStart(64, "0"),
    active: null,
  };
  const { actor, ...rest } = overrides;
  return {
    actor: async (signal) => ({
      ...current,
      actor: actor ? await actor(signal) : current.actor,
    }),
    select: async (tenant, expected) => {
      current = {
        actor: expected.actor,
        generation: String(++count).padStart(64, "0"),
        active: {
          tenant_id: tenant.id,
          tenant_version: tenant.tenant_version,
          membership_version: tenant.membership_version,
        },
      };
      return current;
    },
    page: async (offset) => ({
      items: offset ? [] : [A, B],
      limit: 100,
      offset,
      has_more: false,
    }),
    configuration: async (tenant) => config(tenant),
    ...rest,
  };
}
export function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
