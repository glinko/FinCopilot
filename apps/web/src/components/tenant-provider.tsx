"use client";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  useSyncExternalStore,
  type CSSProperties,
  type ReactNode,
} from "react";
import { TenantController, tenantQueryKey } from "@/lib/tenant-controller";
import { tenantGateway } from "@/lib/tenants";
import { useOptionalWorkspaces } from "./workspace-provider";
import { signalTenantReset, subscribeTenantReset } from "@/lib/tenant-events";

const Context = createContext<TenantController | null>(null);
export function useOptionalTenant() {
  return useContext(Context);
}
export function useTenant() {
  const controller = useContext(Context);
  if (!controller) throw new Error("Organization provider is required");
  const state = useSyncExternalStore(
    controller.subscribe,
    controller.getSnapshot,
    controller.getServerSnapshot,
  );
  return { controller, ...state };
}
export function TenantProvider({
  children,
  controller: supplied,
}: {
  children: ReactNode;
  controller?: TenantController;
}) {
  const [controller] = useState(
    () =>
      supplied ??
      new TenantController(tenantGateway, () =>
        window.location.replace("/login"),
      ),
  );
  useEffect(() => {
    void controller.reload();
    const wake = () => void controller.reload();
    const visible = () => {
      if (document.visibilityState === "visible") wake();
    };
    const unsubscribeReset = subscribeTenantReset(() => controller.clear());
    window.addEventListener("focus", wake);
    window.addEventListener("pageshow", wake);
    document.addEventListener("visibilitychange", visible);
    const timer = window.setInterval(wake, 15000);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", wake);
      window.removeEventListener("pageshow", wake);
      document.removeEventListener("visibilitychange", visible);
      unsubscribeReset();
      controller.stop();
    };
  }, [controller]);
  return (
    <Context.Provider value={controller}>
      <TenantTheme>{children}</TenantTheme>
    </Context.Provider>
  );
}
function TenantTheme({ children }: { children: ReactNode }) {
  const { configuration, status } = useTenant();
  const b = status === "ready" ? configuration?.brand : null;
  const style = b
    ? ({
        "--blue": b.accent_color,
        "--canvas": b.canvas_color,
        "--ink": b.text_color,
      } as CSSProperties)
    : undefined;
  return (
    <div className="tenant-theme" style={style}>
      {children}
    </div>
  );
}
export function TenantSelector() {
  const state = useTenant();
  return (
    <div className="organization-choice">
      <label htmlFor="organization-choice">Organization</label>
      <select
        id="organization-choice"
        value={state.scope?.tenant ?? ""}
        disabled={!state.items.length || state.status === "loading"}
        onChange={(e) => {
          if (e.target.value) {
            signalTenantReset();
            void state.controller
              .choose(e.target.value)
              .finally(signalTenantReset);
          }
        }}
        aria-describedby="organization-scope-note"
      >
        <option value="">
          {state.status === "loading"
            ? "Verifying organizations…"
            : state.status === "empty"
              ? "No organizations available"
              : "Choose an organization"}
        </option>
        {state.items.map((t) => (
          <option key={t.id} value={t.id}>
            {t.display_name}
          </option>
        ))}
      </select>
      {state.hasMore && (
        <button type="button" onClick={() => void state.controller.more()}>
          Load more organizations
        </button>
      )}
      {["error", "unverified"].includes(state.status) && (
        <button type="button" onClick={() => void state.controller.reload()}>
          Retry organizations
        </button>
      )}
    </div>
  );
}
export function TenantScopeNote() {
  const { configuration, status } = useTenant();
  return (
    <div
      id="organization-scope-note"
      className="workspace-scope-note"
      aria-live="polite"
    >
      {status === "ready"
        ? `${configuration!.brand.display_name} · Settings preview. Organization membership grants no financial access.`
        : "Organization access must be verified before showing its content."}
    </div>
  );
}
export function TenantBoundary({ children }: { children: ReactNode }) {
  const { status, scope } = useTenant();
  if (status === "ready" && scope)
    return (
      <div key={JSON.stringify(tenantQueryKey(scope, "content"))}>
        {children}
      </div>
    );
  return (
    <section className="panel tenant-status" aria-live="polite">
      <h1>
        {status === "loading"
          ? "Verifying organization access"
          : status === "empty"
            ? "No organization access yet"
            : status === "error"
              ? "Organization unavailable"
              : "Choose an organization"}
      </h1>
      <p>
        {status === "error"
          ? "We couldn’t verify access. Retry before continuing."
          : status === "empty"
            ? "Sign-in does not enroll you in an organization. Contact your administrator."
            : "Select an authorized organization to view its settings preview."}
      </p>
    </section>
  );
}
/** This availability gate cannot be opened by branding/feature configuration. */
export function TenantWorkspaceGate({ children }: { children: ReactNode }) {
  const workspace = useOptionalWorkspaces();
  if (workspace) return children;
  return (
    <section className="panel tenant-status">
      <h2>Workspaces unavailable</h2>
      <p>
        This development preview supports organization settings only. Workspace
        actions will be available after their access controls are connected.
      </p>
    </section>
  );
}
