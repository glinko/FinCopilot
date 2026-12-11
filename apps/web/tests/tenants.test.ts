import { afterEach, expect, it, vi } from "vitest";
import { TenantController, tenantQueryKey } from "@/lib/tenant-controller";
import {
  TenantError,
  contrast,
  validateConfiguration,
  validateTenant,
} from "@/lib/tenants";
import { A, ACTOR, B, config, deferred, gateway } from "./tenant-fixtures";
import { getVerificationMasked, sessionFetch } from "@/lib/session-fetch";

afterEach(() => vi.useRealTimers());
it("reserves the complete tenant verification before starting its unchanged four-second transport bound", async () => {
  const configuration = deferred<ReturnType<typeof config>>();
  let hold = false;
  const g = gateway({
    configuration: (tenant) =>
      hold ? configuration.promise : Promise.resolve(config(tenant)),
  });
  const actor = vi.spyOn(g, "actor");
  const controller = new TenantController(g);
  await controller.reload();
  await controller.choose(A.id);
  const original = controller.getSnapshot().scope!;
  actor.mockClear();
  const financial = deferred<Response>();
  vi.stubGlobal(
    "fetch",
    vi.fn(() => financial.promise),
  );
  const active = sessionFetch("/api/v1/analytics/owner/cashflow", {
    method: "POST",
  });
  hold = true;
  vi.useFakeTimers();
  const pending = controller.reload();
  await vi.advanceTimersByTimeAsync(4500);
  expect(actor).not.toHaveBeenCalled();
  expect(controller.getSnapshot().scope).toBe(original);
  expect(getVerificationMasked()).toBe(true);

  financial.resolve(new Response("{}"));
  await active;
  await vi.advanceTimersByTimeAsync(0);
  expect(actor).toHaveBeenCalled();
  await vi.advanceTimersByTimeAsync(3999);
  expect(controller.getSnapshot().scope).toBe(original);
  await vi.advanceTimersByTimeAsync(2);
  expect(controller.getSnapshot().status).toBe("error");
  expect(controller.getSnapshot().scope).toBeNull();
  configuration.resolve(config(A));
  await pending;
  expect(controller.getSnapshot().scope).toBeNull();
  controller.stop();
});
it("cancels a queued tenant verification without contacting its gateway or restoring its old scope", async () => {
  const g = gateway();
  const actor = vi.spyOn(g, "actor");
  const controller = new TenantController(g);
  await controller.reload();
  await controller.choose(A.id);
  actor.mockClear();
  const financial = deferred<Response>();
  vi.stubGlobal(
    "fetch",
    vi.fn(() => financial.promise),
  );
  const active = sessionFetch("/api/v1/analytics/owner/cashflow", {
    method: "POST",
  });
  const pending = controller.reload();
  controller.clear();
  await pending;
  expect(actor).not.toHaveBeenCalled();
  expect(controller.getSnapshot().status).toBe("unverified");
  expect(controller.getSnapshot().scope).toBeNull();
  financial.resolve(new Response("{}"));
  await active;
  expect(controller.getSnapshot().scope).toBeNull();
  controller.stop();
});
it("clears a warm scope when bounded verification admission fails before transport begins", async () => {
  const g = gateway();
  const actor = vi.spyOn(g, "actor");
  const controller = new TenantController(g);
  await controller.reload();
  await controller.choose(A.id);
  actor.mockClear();
  const financial = deferred<Response>();
  vi.stubGlobal(
    "fetch",
    vi.fn(() => financial.promise),
  );
  const active = sessionFetch("/api/v1/analytics/owner/cashflow", {
    method: "POST",
  });
  vi.useFakeTimers();
  const pending = controller.reload();
  await vi.advanceTimersByTimeAsync(15001);
  await pending;
  expect(actor).not.toHaveBeenCalled();
  expect(controller.getSnapshot().status).toBe("error");
  expect(controller.getSnapshot().scope).toBeNull();
  financial.resolve(new Response("{}"));
  await active;
  expect(controller.getSnapshot().scope).toBeNull();
  controller.stop();
});
it("coalesces routine checks and retains exactly the verified scope while unchanged", async () => {
  let held = false;
  const late = deferred<ReturnType<typeof config>>();
  const g = gateway({
    configuration: (t) => (held ? late.promise : Promise.resolve(config(t))),
  });
  const c = new TenantController(g);
  await c.reload();
  await c.choose(A.id);
  const old = c.getSnapshot().scope!;
  const observed: string[] = [];
  c.subscribe(() => observed.push(c.getSnapshot().status));
  held = true;
  const first = c.reload();
  expect(c.reload()).toBe(first);
  expect(c.accepts(old)).toBe(true);
  late.resolve(config(A));
  await first;
  expect(c.getSnapshot().scope).toBe(old);
  expect(observed).toEqual(["ready"]);
  c.stop();
});
it("replaces a warm scope when settings or server generation change and clears it on denial", async () => {
  let version = 1,
    changed = false,
    denied = false;
  const g = gateway({
    configuration: async (t) => {
      if (denied) throw new TenantError();
      return { ...config(t), settings_version: version };
    },
  });
  const actor = g.actor;
  g.actor = async (signal) => {
    const identity = await actor(signal);
    return changed ? { ...identity, generation: "f".repeat(64) } : identity;
  };
  const c = new TenantController(g);
  await c.reload();
  await c.choose(A.id);
  const first = c.getSnapshot().scope!;
  version++;
  await c.reload();
  expect(c.accepts(first)).toBe(false);
  const second = c.getSnapshot().scope!;
  changed = true;
  await c.reload();
  expect(c.accepts(second)).toBe(false);
  expect(c.getSnapshot().scope?.sessionGeneration).toBe("f".repeat(64));
  denied = true;
  await c.reload();
  expect(c.getSnapshot().scope).toBeNull();
  expect(c.getSnapshot().status).toBe("error");
  c.stop();
});
it("expires a retained scope at the deadline and ignores the late transport after recovery", async () => {
  let held = false;
  const late = deferred<ReturnType<typeof config>>();
  const c = new TenantController(
    gateway({
      configuration: (t) => (held ? late.promise : Promise.resolve(config(t))),
    }),
  );
  await c.reload();
  await c.choose(A.id);
  const old = c.getSnapshot().scope!;
  vi.useFakeTimers();
  held = true;
  const pending = c.reload();
  await vi.advanceTimersByTimeAsync(4001);
  expect(c.accepts(old)).toBe(false);
  expect(c.getSnapshot().scope).toBeNull();
  held = false;
  await c.reload();
  const recovered = c.getSnapshot().scope!;
  expect(recovered).not.toBe(old);
  late.resolve(config(A));
  await pending;
  expect(c.getSnapshot().scope).toBe(recovered);
  c.stop();
});
it("ignores changed settings from an aborted warm refresh after an explicit switch", async () => {
  const late = deferred<ReturnType<typeof config>>();
  let hold = false,
    started = false;
  const c = new TenantController(
    gateway({
      configuration: (t) => {
        if (hold && t.id === A.id) {
          started = true;
          return late.promise;
        }
        return Promise.resolve(config(t));
      },
    }),
  );
  await c.reload();
  await c.choose(A.id);
  hold = true;
  const pending = c.reload();
  await vi.waitFor(() => expect(started).toBe(true));
  await c.choose(B.id);
  const current = c.getSnapshot().scope!;
  expect(current.tenant).toBe(B.id);
  late.resolve({ ...config(A), settings_version: 2 });
  await pending;
  expect(c.getSnapshot().scope).toBe(current);
  c.stop();
});
it("rejects changed server generation for the same actor while configuration is in flight", async () => {
  const late = deferred<ReturnType<typeof config>>();
  const g = gateway({ configuration: () => late.promise });
  const actor = g.actor;
  let changed = false,
    started = false;
  g.actor = async (signal) => {
    const value = await actor(signal);
    return changed ? { ...value, generation: "f".repeat(64) } : value;
  };
  g.configuration = () => {
    started = true;
    return late.promise;
  };
  const controller = new TenantController(g);
  await controller.reload();
  const pending = controller.choose(A.id);
  await vi.waitFor(() => expect(started).toBe(true));
  changed = true;
  late.resolve(config(A));
  await pending;
  expect(controller.getSnapshot().status).toBe("error");
  expect(controller.getSnapshot().scope).toBeNull();
  controller.stop();
});
it("does not select a default organization and namespaces scope keys by actor/tenant/epoch", async () => {
  const c = new TenantController(gateway());
  await c.reload();
  expect(c.getSnapshot().status).toBe("choose");
  await c.choose(A.id);
  const a = c.getSnapshot().scope!;
  await c.choose(B.id);
  const b = c.getSnapshot().scope!;
  expect(tenantQueryKey(a, "metadata")).not.toEqual(
    tenantQueryKey(b, "metadata"),
  );
  expect(c.accepts(a)).toBe(false);
  await c.choose(A.id);
  expect(c.accepts(a)).toBe(false);
  expect(tenantQueryKey(c.getSnapshot().scope!, "metadata")).not.toEqual(
    tenantQueryKey(a, "metadata"),
  );
  c.stop();
});
it("ignores a late A response even when the transport ignores abort", async () => {
  const late = deferred<ReturnType<typeof config>>();
  let signal!: AbortSignal;
  let delayed = false;
  const c = new TenantController(
    gateway({
      configuration: async (t, s) => {
        if (t.id === A.id && !delayed) {
          delayed = true;
          signal = s;
          return late.promise;
        }
        return config(t);
      },
    }),
  );
  await c.reload();
  const pending = c.choose(A.id);
  await vi.waitFor(() => expect(signal).toBeDefined());
  c.clear();
  await c.reload();
  await c.choose(B.id);
  expect(signal.aborted).toBe(true);
  late.resolve(config(A));
  await pending;
  expect(c.getSnapshot().scope?.tenant).toBe(B.id);
  c.stop();
});
it("clears immediately on switch, denied grant, identity change and logout invalidation", async () => {
  let actor = ACTOR;
  let deny = false;
  const c = new TenantController(
    gateway({
      actor: async () => actor,
      configuration: async (t) => {
        if (deny) throw new TenantError();
        return config(t);
      },
    }),
  );
  await c.reload();
  await c.choose(A.id);
  const old = c.getSnapshot().scope!;
  deny = true;
  const request = c.choose(B.id);
  expect(c.getSnapshot().configuration).toBeNull();
  expect(c.accepts(old)).toBe(false);
  await request;
  expect(c.getSnapshot().status).toBe("error");
  deny = false;
  await c.reload();
  await c.choose(A.id);
  actor = "22222222-2222-4222-8222-222222222222";
  await c.reload();
  expect(c.getSnapshot().status).toBe("choose");
  expect(c.getSnapshot().scope).toBeNull();
  await c.choose(B.id);
  c.clear();
  expect(c.getSnapshot().items).toEqual([]);
  expect(c.getSnapshot().configuration).toBeNull();
  c.stop();
});
it("rejects an identity change while settings are in flight", async () => {
  let actor = ACTOR;
  const late = deferred<ReturnType<typeof config>>();
  const c = new TenantController(
    gateway({ actor: async () => actor, configuration: () => late.promise }),
  );
  await c.reload();
  const pending = c.choose(A.id);
  await vi.waitFor(() => expect(c.getSnapshot().status).toBe("loading"));
  // Wait until configuration is actually requested before changing the identity.
  await new Promise((resolve) => setTimeout(resolve, 0));
  actor = "22222222-2222-4222-8222-222222222222";
  late.resolve(config(A));
  await pending;
  expect(c.getSnapshot().status).toBe("error");
  expect(c.getSnapshot().scope).toBeNull();
  c.stop();
});
it("bounds requests even when a transport does not reject on abort", async () => {
  vi.useFakeTimers();
  const late = deferred<string>();
  const c = new TenantController(gateway({ actor: () => late.promise }));
  const pending = c.reload();
  await vi.advanceTimersByTimeAsync(4001);
  expect(c.getSnapshot().status).toBe("error");
  late.resolve(ACTOR);
  await pending;
  expect(c.getSnapshot().scope).toBeNull();
  expect(c.getSnapshot().status).toBe("error");
  c.stop();
});
it("revokes old scopes on unauthorized response and supports strict-mode stop/restart", async () => {
  const denied = vi.fn();
  let expired = false;
  const c = new TenantController(
    gateway({
      actor: async () => {
        if (expired) throw new TenantError(true);
        return ACTOR;
      },
    }),
    denied,
  );
  await c.reload();
  await c.choose(A.id);
  const old = c.getSnapshot().scope!;
  c.stop();
  await c.reload();
  expect(c.getSnapshot().status).toBe("ready");
  expect(c.accepts(old)).toBe(false);
  await c.choose(B.id);
  expired = true;
  await c.reload();
  expect(c.getSnapshot().status).toBe("error");
  expect(denied).toHaveBeenCalledOnce();
  c.stop();
});
it("refreshes previously loaded pages and never silently truncates eligible metadata", async () => {
  const many = Array.from({ length: 100 }, (_, i) => ({
    ...A,
    id: `00000000-0000-4000-8000-${String(i).padStart(12, "0")}`,
  }));
  const offsets: number[] = [];
  const c = new TenantController(
    gateway({
      page: async (offset) => {
        offsets.push(offset);
        return {
          items: offset ? [B] : many,
          limit: 100,
          offset,
          has_more: offset === 0,
        };
      },
    }),
  );
  await c.reload();
  expect(c.getSnapshot().hasMore).toBe(true);
  await c.more();
  expect(offsets).toEqual([0, 0, 100]);
  expect(c.getSnapshot().items).toHaveLength(101);
  c.stop();
});
it("checks first-party and partner text/button/link contrast without granting features", () => {
  for (const tenant of [A, B]) {
    const c = validateConfiguration(config(tenant), tenant);
    expect(
      contrast(c.brand.accent_color, c.brand.canvas_color),
    ).toBeGreaterThanOrEqual(4.5);
  }
  expect(validateTenant(A)).toEqual(A);
});
it.each([
  {
    brand: { ...config(A).brand, logo_asset: "https://evil.invalid/logo.svg" },
  },
  { brand: { ...config(A).brand, display_name: "<script>bad</script>" } },
  { brand: { ...config(A).brand, html: "private-canary" } },
  {
    brand: {
      ...config(A).brand,
      accent_color: "red;url(https://evil.invalid)",
    },
  },
  { brand: { ...config(A).brand, accent_color: "#eeeeee" } },
  { brand: { ...config(A).brand, text_color: "#ffffff" } },
  { brand: { ...config(A).brand, display_name: "\u202ebad" } },
  { tenant_id: B.id },
  { membership_version: 2 },
  { tenant_version: 2 },
  { settings_version: 9007199254740992 },
  { features: { lending: true } },
  { features: { workspace_management: "true" } },
  { issuer: "https://evil.invalid" },
])("rejects untrusted settings before applying any theme (%j)", (changes) => {
  expect(() => validateConfiguration({ ...config(A), ...changes }, A)).toThrow(
    TenantError,
  );
});
