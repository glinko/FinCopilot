import {
  TenantError,
  validateConfiguration,
  sameIdentity,
  type Configuration,
  type Tenant,
  type TenantGateway,
  type BrowserIdentity,
} from "./tenants";
import { beginVerification } from "./session-fetch";

export type TenantScope = Readonly<{
  actor: string;
  tenant: string;
  sessionGeneration: string;
  tenantVersion: number;
  membershipVersion: number;
  settingsVersion: number;
  generation: number;
  instance: string;
}>;
export type TenantState = Readonly<{
  status: "loading" | "choose" | "empty" | "ready" | "error" | "unverified";
  items: readonly Tenant[];
  configuration: Configuration | null;
  scope: TenantScope | null;
  actor: string | null;
  hasMore: boolean;
}>;
export const INITIAL_TENANT_STATE: TenantState = {
  status: "loading",
  items: [],
  configuration: null,
  scope: null,
  actor: null,
  hasMore: false,
};
export function tenantQueryKey(scope: TenantScope, resource: string) {
  return [
    scope.instance,
    scope.actor,
    scope.tenant,
    scope.sessionGeneration,
    scope.tenantVersion,
    scope.membershipVersion,
    scope.settingsVersion,
    scope.generation,
    resource,
  ] as const;
}

/** Session-local metadata store, not financial authorization or a global cache. */
export class TenantController {
  private state = INITIAL_TENANT_STATE;
  private listeners = new Set<() => void>();
  private generation = 0;
  private pending: {
    abort: AbortController;
    timer: ReturnType<typeof setTimeout> | null;
  } | null = null;
  private pages = 1;
  private inFlight: Promise<void> | null = null;
  private readonly instance = crypto.randomUUID();
  constructor(
    private readonly gateway: TenantGateway,
    private readonly unauthenticated: () => void = () => {},
  ) {}
  getSnapshot = () => this.state;
  getServerSnapshot = () => INITIAL_TENANT_STATE;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private publish(state: TenantState) {
    this.state = state;
    for (const listener of this.listeners) listener();
  }
  private cancel() {
    if (this.pending) {
      this.pending.abort.abort();
      if (this.pending.timer !== null) clearTimeout(this.pending.timer);
      this.pending = null;
    }
    ++this.generation;
  }
  clear = () => {
    this.cancel();
    this.inFlight = null;
    this.pages = 1;
    this.publish({ ...INITIAL_TENANT_STATE, status: "unverified" });
  };
  stop = () => {
    this.clear();
  };
  accepts = (scope: TenantScope) =>
    this.state.status === "ready" && this.state.scope === scope;
  reload = () => this.inFlight ?? this.start(this.pages);
  more = () =>
    this.state.hasMore ? this.start(this.pages + 1) : Promise.resolve();
  choose = (tenant: string) => {
    if (!this.state.items.some((item) => item.id === tenant)) {
      this.clear();
      return Promise.resolve();
    }
    return this.start(this.pages, tenant);
  };
  private start(pages: number, selected?: string) {
    const request = this.load(pages, selected);
    this.inFlight = request;
    void request.finally(() => {
      if (this.inFlight === request) this.inFlight = null;
    });
    return request;
  }
  private async load(pages: number, selected?: string) {
    const previous = this.state;
    const retained =
      selected === undefined && previous.status === "ready" ? previous : null;
    const matches = (identity: BrowserIdentity) =>
      !!retained?.scope &&
      identity.actor === retained.scope.actor &&
      identity.generation === retained.scope.sessionGeneration &&
      identity.active?.tenant_id === retained.scope.tenant &&
      identity.active?.tenant_version === retained.scope.tenantVersion &&
      identity.active?.membership_version === retained.scope.membershipVersion;
    const previousActor = this.state.actor;
    this.cancel();
    const generation = this.generation;
    const abort = new AbortController();
    const pending = {
      abort,
      timer: null as ReturnType<typeof setTimeout> | null,
    };
    this.pending = pending;
    const batch = beginVerification(abort.signal);
    const current = () =>
      generation === this.generation && !abort.signal.aborted;
    // Explicit selection/reset is a boundary. A routine same-context check is
    // not: retain the verified scope until evidence changes or the deadline fails.
    if (!retained) this.publish({ ...INITIAL_TENANT_STATE });
    try {
      await batch.ready;
      if (!current()) return;
      pending.timer = setTimeout(() => {
        if (generation === this.generation) {
          this.inFlight = null;
          this.publish({ ...INITIAL_TENANT_STATE, status: "error" });
        }
        abort.abort();
      }, 4000);
      let identity = await this.gateway.actor(abort.signal);
      if (!current()) return;
      if (retained && !matches(identity))
        this.publish({ ...INITIAL_TENANT_STATE });
      const items: Tenant[] = [];
      let hasMore = false;
      let readPages = 0;
      for (; readPages < pages; readPages++) {
        const offset = readPages * 100;
        if (offset > 10000) throw new TenantError();
        const page = await this.gateway.page(offset, abort.signal);
        items.push(...page.items);
        hasMore = page.has_more;
        if (!hasMore) {
          ++readPages;
          break;
        }
      }
      if (
        new Set(items.map((t) => t.id)).size !== items.length ||
        !sameIdentity(await this.gateway.actor(abort.signal), identity)
      )
        throw new TenantError();
      if (!current()) return;
      let tenant = items.find((t) => t.id === selected);
      if (selected && !tenant) throw new TenantError();
      if (tenant && selected) {
        const before = identity;
        identity = await this.gateway.select(tenant, identity, abort.signal);
        if (
          identity.actor !== before.actor ||
          identity.active?.tenant_id !== selected
        )
          throw new TenantError();
      } else if (previousActor === null || previousActor === identity.actor) {
        tenant = items.find((t) => t.id === identity.active?.tenant_id);
      }
      if (!tenant) {
        this.pages = readPages;
        this.publish({
          status: items.length ? "choose" : "empty",
          items,
          actor: identity.actor,
          hasMore,
          configuration: null,
          scope: null,
        });
        return;
      }
      const configuration = validateConfiguration(
        await this.gateway.configuration(tenant, abort.signal, identity),
        tenant,
      );
      if (!current()) return;
      const unchanged =
        !!retained?.scope &&
        matches(identity) &&
        retained.scope.tenantVersion === configuration.tenant_version &&
        retained.scope.membershipVersion === configuration.membership_version &&
        retained.scope.settingsVersion === configuration.settings_version &&
        JSON.stringify(retained.configuration) ===
          JSON.stringify(configuration);
      if (retained && !unchanged) this.publish({ ...INITIAL_TENANT_STATE });
      if (!sameIdentity(await this.gateway.actor(abort.signal), identity))
        throw new TenantError();
      if (!current()) return;
      this.pages = readPages;
      const scope = unchanged
        ? retained!.scope!
        : Object.freeze({
            actor: identity.actor,
            tenant: tenant.id,
            sessionGeneration: identity.generation,
            tenantVersion: configuration.tenant_version,
            membershipVersion: configuration.membership_version,
            settingsVersion: configuration.settings_version,
            generation,
            instance: this.instance,
          });
      this.publish({
        status: "ready",
        items,
        actor: identity.actor,
        hasMore,
        configuration,
        scope,
      });
    } catch (error) {
      if (!current()) return;
      this.publish({ ...INITIAL_TENANT_STATE, status: "error" });
      if (error instanceof TenantError && error.unauthenticated)
        this.unauthenticated();
    } finally {
      if (pending.timer !== null) clearTimeout(pending.timer);
      if (generation === this.generation) this.pending = null;
      batch.release();
    }
  }
}
