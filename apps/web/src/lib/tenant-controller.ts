import {
  TenantError,
  validateConfiguration,
  sameIdentity,
  type Configuration,
  type Tenant,
  type TenantGateway,
} from "./tenants";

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
    timer: ReturnType<typeof setTimeout>;
  } | null = null;
  private pages = 1;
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
      clearTimeout(this.pending.timer);
      this.pending = null;
    }
    ++this.generation;
  }
  clear = () => {
    this.cancel();
    this.pages = 1;
    this.publish({ ...INITIAL_TENANT_STATE, status: "unverified" });
  };
  stop = () => {
    this.clear();
  };
  accepts = (scope: TenantScope) =>
    this.state.status === "ready" && this.state.scope === scope;
  reload = () => this.load(this.pages);
  more = () =>
    this.state.hasMore ? this.load(this.pages + 1) : Promise.resolve();
  choose = (tenant: string) => {
    if (!this.state.items.some((item) => item.id === tenant)) {
      this.clear();
      return Promise.resolve();
    }
    return this.load(this.pages, tenant);
  };
  private async load(pages: number, selected?: string) {
    const previousActor = this.state.actor;
    this.cancel();
    const generation = this.generation;
    const abort = new AbortController();
    const timer = setTimeout(() => {
      abort.abort();
      if (generation === this.generation)
        this.publish({ ...INITIAL_TENANT_STATE, status: "error" });
    }, 4000);
    this.pending = { abort, timer };
    const current = () =>
      generation === this.generation && !abort.signal.aborted;
    // Old configuration, selected IDs, caches in scoped descendants and drafts disappear now.
    this.publish({ ...INITIAL_TENANT_STATE });
    try {
      let identity = await this.gateway.actor(abort.signal);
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
      if (!sameIdentity(await this.gateway.actor(abort.signal), identity))
        throw new TenantError();
      if (!current()) return;
      this.pages = readPages;
      const scope = Object.freeze({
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
      clearTimeout(timer);
      if (generation === this.generation) this.pending = null;
    }
  }
}
