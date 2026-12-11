"use client";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import Link from "next/link";
import { useTenant } from "./tenant-provider";
import { tenantQueryKey, type TenantScope } from "@/lib/tenant-controller";
import { SESSION_INVALID, SESSION_VERIFIED } from "@/lib/session-events";
import { subscribeTenantReset } from "@/lib/tenant-events";
import { beginVerification } from "@/lib/session-fetch";
import {
  checkResponse,
  verifiedWorkspace,
  workspaceApi,
  type Workspace,
  type WorkspaceScope,
  WorkspaceError,
} from "@/lib/workspaces";

type State = {
  tenantScope: TenantScope;
  isCurrent: () => boolean;
  items: Workspace[];
  scope: WorkspaceScope | null;
  selection: string;
  status: "loading" | "ready" | "error";
  hasMore: boolean;
  reload: (preferred?: string) => Promise<void>;
  choose: (choice: string) => Promise<void>;
  more: () => Promise<void>;
};
type Snapshot = {
  items: Workspace[];
  selection: string;
  scope: WorkspaceScope;
  hasMore: boolean;
  offset: number;
};
const Context = createContext<State | null>(null);
// One tab-local intent, never facts or permission. Revalidate it after an error
// remount; it cannot carry across actor, tenant or server-session generation.
let rememberedChoice: { key: string; value: string } | null = null;
if (typeof window !== "undefined")
  window.addEventListener(SESSION_INVALID, () => {
    rememberedChoice = null;
  });
class SelectionUnavailable extends Error {
  constructor(
    readonly items: Workspace[],
    readonly hasMore: boolean,
    readonly offset: number,
  ) {
    super("Selected workspace is unavailable");
  }
}

async function admittedVerification<T>(
  signal: AbortSignal,
  read: () => Promise<T>,
  denied: (error: unknown) => void,
): Promise<T> {
  const admission = beginVerification(signal);
  try {
    await admission.ready;
    signal.throwIfAborted();
    return await read();
  } catch (error) {
    denied(error);
    throw error;
  } finally {
    admission.release();
  }
}

async function readScope(
  tenant: TenantScope,
  value: string,
  signal: AbortSignal,
) {
  const { data, response } = await workspaceApi(tenant).GET(
    "/api/v1/workspaces/scope",
    {
      params: {
        query: {
          mode: value === "unified" || !value ? "unified" : "workspace",
          workspace_id: value && value !== "unified" ? [value] : undefined,
        },
      },
      cache: "no-store",
      signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
    },
  );
  if (!data) checkResponse(response.status);
  if (data!.tenant_id !== tenant.tenant)
    throw new Error("Workspace scope unavailable");
  return data!;
}
async function readSnapshot(
  tenant: TenantScope,
  preferred: string,
  signal: AbortSignal,
): Promise<Snapshot> {
  const api = workspaceApi(tenant);
  const { data, response } = await api.GET("/api/v1/workspaces", {
    params: { query: { limit: 100, offset: 0 } },
    cache: "no-store",
    signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
  });
  if (!data) checkResponse(response.status);
  const items = data!.items.map((row) => verifiedWorkspace(row, tenant));
  let selection = preferred;
  if (
    selection &&
    selection !== "unified" &&
    !items.some((row) => row.id === selection)
  ) {
    const selected = await api.GET("/api/v1/workspaces/{workspace_id}", {
      params: { path: { workspace_id: selection } },
      cache: "no-store",
      signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
    });
    if (selected.data) items.push(verifiedWorkspace(selected.data, tenant));
    else if (selected.response.status === 404)
      throw new SelectionUnavailable(items, data!.has_more, data!.items.length);
    else checkResponse(selected.response.status);
  }
  if (!selection) selection = items[0]?.id ?? "";
  let resolved: WorkspaceScope;
  try {
    resolved = await readScope(tenant, selection, signal);
  } catch (error) {
    if (error instanceof WorkspaceError && error.status === 404)
      throw new SelectionUnavailable(items, data!.has_more, data!.items.length);
    throw error;
  }
  return {
    items,
    selection,
    scope: resolved,
    hasMore: data!.has_more,
    offset: data!.items.length,
  };
}
export function useWorkspaces() {
  const value = useContext(Context);
  if (!value) throw new Error("Workspace provider is required");
  return value;
}
export function TenantWorkspaceProvider({ children }: { children: ReactNode }) {
  const { status, scope } = useTenant();
  return status === "ready" && scope ? (
    <WorkspaceProvider
      key={JSON.stringify(tenantQueryKey(scope, "workspaces"))}
      tenant={scope}
    >
      {children}
    </WorkspaceProvider>
  ) : (
    children
  );
}
export function useOptionalWorkspaces() {
  return useContext(Context);
}
export function WorkspaceProvider({
  children,
  tenant,
}: {
  children: ReactNode;
  tenant: TenantScope;
}) {
  const alive = useRef(false);
  const pending = useRef<AbortController | null>(null);
  const begin = useCallback(() => {
    pending.current?.abort();
    pending.current = new AbortController();
    return pending.current.signal;
  }, []);
  const isCurrent = useCallback(() => alive.current, []);
  const [items, setItems] = useState<Workspace[]>([]);
  const [scope, setScope] = useState<WorkspaceScope | null>(null);
  const [status, setStatus] = useState<State["status"]>("loading");
  const [selection, setSelection] = useState("");
  const [hasMore, setHasMore] = useState(false);
  const intentKey = JSON.stringify([
    tenant.actor,
    tenant.tenant,
    tenant.sessionGeneration,
  ]);
  const choice = useRef(
    rememberedChoice?.key === intentKey ? rememberedChoice.value : "",
  );
  const remember = useCallback(
    (value: string) => {
      choice.current = value;
      rememberedChoice = { key: intentKey, value };
    },
    [intentKey],
  );
  const generation = useRef(0);
  const offset = useRef(0);
  const verified = useRef(false);
  const refreshing = useRef<Promise<void> | null>(null);
  const apply = useCallback(
    (snapshot: Snapshot, request: number) => {
      if (request !== generation.current) return;
      remember(snapshot.selection);
      verified.current = true;
      offset.current = snapshot.offset;
      setItems(snapshot.items);
      setScope(snapshot.scope);
      setSelection(snapshot.selection);
      setHasMore(snapshot.hasMore);
      setStatus("ready");
    },
    [remember],
  );
  const fail = useCallback((request: number, error?: unknown) => {
    if (request !== generation.current) return;
    // Intent is not authorization. Keep it for a fresh retry, but discard the
    // verified scope and facts; a failed read must not select another workspace.
    verified.current = false;
    if (error instanceof SelectionUnavailable) offset.current = error.offset;
    setItems(error instanceof SelectionUnavailable ? error.items : []);
    setScope(null);
    setSelection("");
    setHasMore(error instanceof SelectionUnavailable ? error.hasMore : false);
    setStatus("error");
  }, []);
  const reload = useCallback(
    (preferred?: string) => {
      if (preferred === undefined && refreshing.current)
        return refreshing.current;
      const request = ++generation.current;
      if (preferred !== undefined) remember(preferred);
      if (!verified.current || preferred !== undefined) {
        verified.current = false;
        setStatus("loading");
        setScope(null);
      }
      const signal = begin();
      const task = (async () => {
        try {
          await admittedVerification(
            signal,
            async () => {
              apply(
                await readSnapshot(tenant, preferred ?? choice.current, signal),
                request,
              );
            },
            (error) => fail(request, error),
          );
        } catch (error) {
          fail(request, error);
        }
      })();
      refreshing.current = task;
      void task.finally(() => {
        if (refreshing.current === task) refreshing.current = null;
      });
      return task;
    },
    [apply, fail, tenant, begin, remember],
  );
  const choose = useCallback(
    (value: string) => {
      const request = ++generation.current;
      remember(value);
      verified.current = false;
      setStatus("loading");
      setScope(null);
      const signal = begin();
      const task = (async () => {
        try {
          await admittedVerification(
            signal,
            async () => {
              const resolved = await readScope(tenant, value, signal);
              if (request !== generation.current) return;
              remember(value);
              verified.current = true;
              setSelection(value);
              setScope(resolved);
              setStatus("ready");
            },
            (error) => fail(request, error),
          );
        } catch (error) {
          fail(request, error);
        }
      })();
      refreshing.current = task;
      void task.finally(() => {
        if (refreshing.current === task) refreshing.current = null;
      });
      return task;
    },
    [fail, tenant, begin, remember],
  );
  const more = useCallback(async () => {
    const request = ++generation.current;
    setStatus("loading");
    const signal = begin();
    try {
      await admittedVerification(
        signal,
        async () => {
          const reply = await workspaceApi(tenant).GET("/api/v1/workspaces", {
            params: { query: { limit: 100, offset: offset.current } },
            cache: "no-store",
            signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
          });
          if (!reply.data) checkResponse(reply.response.status);
          if (request !== generation.current) return;
          const data = reply.data!;
          const extra = data.items.map((row) => verifiedWorkspace(row, tenant));
          offset.current += data.items.length;
          setItems((previous) => [
            ...new Map(
              [...previous, ...extra].map((row) => [row.id, row]),
            ).values(),
          ]);
          setHasMore(data.has_more);
          setStatus("ready");
        },
        (error) => fail(request, error),
      );
    } catch {
      fail(request);
    }
  }, [fail, tenant, begin]);
  useEffect(() => {
    const request = ++generation.current;
    alive.current = true;
    const signal = begin();
    void admittedVerification(
      signal,
      async () => {
        apply(await readSnapshot(tenant, choice.current, signal), request);
      },
      (error) => fail(request, error),
    ).catch((error: unknown) => fail(request, error));
    const requestGeneration = generation;
    const wake = () => void reload();
    window.addEventListener("focus", wake);
    window.addEventListener(SESSION_VERIFIED, wake);
    const unsubscribeReset = subscribeTenantReset(() => {
      rememberedChoice = null;
    });
    return () => {
      alive.current = false;
      pending.current?.abort();
      ++requestGeneration.current;
      window.removeEventListener("focus", wake);
      window.removeEventListener(SESSION_VERIFIED, wake);
      unsubscribeReset();
    };
  }, [apply, fail, reload, tenant, begin]);
  return (
    <Context.Provider
      value={{
        tenantScope: tenant,
        isCurrent,
        items,
        scope,
        selection,
        status,
        hasMore,
        reload,
        choose,
        more,
      }}
    >
      {children}
    </Context.Provider>
  );
}
export function WorkspaceSelector() {
  const state = useWorkspaces();
  const ready = state.status === "ready";
  const canChoose = state.status !== "loading" && !!state.items.length;
  return (
    <div className="workspace-choice">
      <label htmlFor="workspace-choice" className="sr-only">
        Workspace
      </label>
      <select
        id="workspace-choice"
        value={ready ? state.selection : ""}
        disabled={!canChoose}
        onChange={(event) => void state.choose(event.target.value)}
        aria-describedby="workspace-scope-note"
      >
        {(!ready || !state.items.length) && (
          <option value="">
            {state.status === "error"
              ? "Workspaces unavailable"
              : state.status === "loading"
                ? "Loading workspaces…"
                : "No workspaces yet"}
          </option>
        )}
        {canChoose &&
          state.items.map((row) => (
            <option value={row.id} key={row.id}>
              {row.name} · {row.type}
            </option>
          ))}
        {canChoose && (
          <option value="unified">Unified · authorized spaces</option>
        )}
      </select>
      {state.hasMore && ready && (
        <button type="button" onClick={() => void state.more()}>
          Load more workspaces
        </button>
      )}
      {state.status === "error" ? (
        <button type="button" onClick={() => void state.reload()}>
          Retry workspaces
        </button>
      ) : (
        <Link href="/onboarding">Create workspace</Link>
      )}
    </div>
  );
}
export function WorkspaceScopeNote() {
  const { status, scope, items, selection } = useWorkspaces();
  return (
    <div
      className="workspace-scope-note"
      id="workspace-scope-note"
      aria-live="polite"
    >
      {status === "error"
        ? "Workspace access could not be verified. Retry or choose a smaller scope."
        : status === "loading"
          ? "Verifying workspace scope…"
          : !items.length
            ? "Create your first synthetic workspace to get started."
            : scope?.mode === "unified"
              ? `Unified view · ${scope.workspace_ids.length} authorized spaces. Ownership stays separate.`
              : `${items.find((row) => row.id === selection)?.name ?? "Workspace"} · Owner access`}
    </div>
  );
}
