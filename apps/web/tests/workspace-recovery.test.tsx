import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import {
  WorkspaceProvider,
  WorkspaceSelector,
  WorkspaceScopeNote,
  useWorkspaces,
} from "@/components/workspace-provider";
import { DemoPanel } from "@/components/demo-panel";
import { SESSION_INVALID, SESSION_VERIFIED } from "@/lib/session-events";
import { workspaceApi, type Workspace } from "@/lib/workspaces";
import type { TenantScope } from "@/lib/tenant-controller";
import { A, B, ACTOR } from "./tenant-fixtures";

const tenant: TenantScope = {
  actor: ACTOR,
  tenant: A.id,
  sessionGeneration: "a".repeat(64),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic",
};
beforeEach(() => window.dispatchEvent(new Event(SESSION_INVALID)));
const row = (id: string): Workspace => ({
  id,
  tenant_id: A.id,
  name: id === A.id ? "Original personal" : "Activated demo",
  type: "personal",
  role: "Owner",
  version: 1,
  created_at: "2026-12-02T00:00:00Z",
  business: null,
});
const json = (value: unknown) =>
  new Response(JSON.stringify(value), {
    headers: { "Content-Type": "application/json" },
  });

function setup() {
  let available = [row(A.id), row(B.id)];
  let unavailable = false;
  let activated = false;
  const scopes: string[] = [];
  const fetcher = vi.fn(async (request: Request) => {
    const url = new URL(request.url);
    if (url.pathname === "/api/auth/session")
      return json({
        user: { id: ACTOR },
        csrf_token: "ephemeral",
        session_generation: tenant.sessionGeneration,
        active_tenant: {
          tenant_id: A.id,
          tenant_version: 1,
          membership_version: 1,
        },
      });
    if (url.pathname === "/api/v1/demo/activate") {
      expect(request.method).toBe("POST");
      expect(request.headers.get("X-CSRF-Token")).toBe("ephemeral");
      expect(await request.json()).toMatchObject({
        persona: "salaried",
        consent_version: "phase0-synthetic-v1",
      });
      activated = true;
      unavailable = true;
      return json({ dataset_id: B.id, workspace_ids: [B.id] });
    }
    if (url.pathname === "/api/v1/workspaces/scope") {
      const id = url.searchParams.get("workspace_id")!;
      scopes.push(id);
      if (unavailable) return new Response("{}", { status: 503 });
      return json({ tenant_id: A.id, mode: "workspace", workspace_ids: [id] });
    }
    if (url.pathname === "/api/v1/workspaces")
      return json({ items: available, limit: 100, offset: 0, has_more: false });
    if (url.pathname.startsWith("/api/v1/workspaces/"))
      return new Response("{}", { status: 404 });
    if (url.pathname === "/api/v1/demo/profiles")
      return json([{ key: "salaried", label: "Salaried" }]);
    if (url.pathname === "/api/v1/demo/current")
      return json({ dataset_id: activated ? B.id : null });
    if (url.pathname === "/api/v1/summary/cash")
      return json({ tenant_id: A.id, groups: [] });
    if (["/api/v1/accounts", "/api/v1/transactions"].includes(url.pathname))
      return json([]);
    throw new Error("Unexpected test request " + url.pathname);
  });
  vi.stubGlobal("fetch", fetcher);
  function Probe() {
    const state = useWorkspaces();
    return (
      <>
        <WorkspaceSelector />
        <WorkspaceScopeNote />
        <output aria-label="Authorized workspace">
          {state.scope?.workspace_ids.join(",") ?? "unverified"}
        </output>
        <button onClick={() => void state.reload(B.id)}>
          Activate selection
        </button>
      </>
    );
  }
  render(
    <WorkspaceProvider tenant={tenant}>
      <Probe />
      <DemoPanel view="today" />
    </WorkspaceProvider>,
  );
  return {
    scopes,
    fetcher,
    deny: (value: boolean) => {
      unavailable = value;
    },
    removeDemo: () => {
      available = [row(A.id)];
    },
  };
}

it("retries the activated Salaried workspace after failed verification without falling back or replaying activation", async () => {
  const state = setup();
  const activate = await screen.findByRole("button", {
    name: "Activate synthetic demo",
  });
  await waitFor(() => expect(activate).toBeEnabled());
  await userEvent.click(activate);
  await screen.findByText(
    "Workspace access could not be verified. Retry or choose a smaller scope.",
  );
  expect(screen.getByLabelText("Authorized workspace")).toHaveTextContent(
    "unverified",
  );
  state.deny(false);
  const before = state.scopes.length;
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() =>
    expect(screen.getByLabelText("Authorized workspace")).toHaveTextContent(
      B.id,
    ),
  );
  expect(state.scopes.slice(before)).toEqual([B.id]);
  expect(screen.getByRole("combobox", { name: "Workspace" })).toHaveValue(B.id);
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect(screen.getByRole("combobox", { name: "Workspace" })).toHaveValue(B.id);
  expect(
    state.fetcher.mock.calls.filter(([r]) => r.url.endsWith("/demo/activate")),
  ).toHaveLength(1);
});

it("keeps an explicitly chosen workspace as retry intent while hiding its denied scope", async () => {
  const state = setup();
  const selector = await screen.findByRole("combobox", { name: "Workspace" });
  await waitFor(() => expect(selector).toHaveValue(A.id));
  await userEvent.selectOptions(selector, B.id);
  await waitFor(() => expect(selector).toHaveValue(B.id));
  state.deny(true);
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() =>
    expect(screen.getByLabelText("Authorized workspace")).toHaveTextContent(
      "unverified",
    ),
  );
  state.deny(false);
  const before = state.scopes.length;
  await userEvent.click(
    screen.getByRole("button", { name: "Retry workspaces" }),
  );
  await waitFor(() => expect(selector).toHaveValue(B.id));
  expect(state.scopes.slice(before)).toEqual([B.id]);
});

it("does not substitute the first workspace after a real removal and requires an explicit alternative", async () => {
  const state = setup();
  const selector = await screen.findByRole("combobox", { name: "Workspace" });
  await waitFor(() => expect(selector).toHaveValue(A.id));
  await userEvent.selectOptions(selector, B.id);
  state.removeDemo();
  const before = state.scopes.length;
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  expect(screen.getByLabelText("Authorized workspace")).toHaveTextContent(
    "unverified",
  );
  expect(state.scopes.slice(before)).toEqual([]);
  expect(selector).toBeEnabled();
  expect(selector).toHaveValue("");
  await userEvent.selectOptions(selector, A.id);
  await waitFor(() =>
    expect(screen.getByLabelText("Authorized workspace")).toHaveTextContent(
      A.id,
    ),
  );
});

it("coalesces background verification with an explicit selection until it completes", async () => {
  const state = setup();
  const selector = await screen.findByRole("combobox", { name: "Workspace" });
  await waitFor(() => expect(selector).toHaveValue(A.id));
  const original = state.fetcher.getMockImplementation()!;
  let release!: (response: Response) => void;
  state.fetcher.mockImplementation(async (request) => {
    if (new URL(request.url).pathname.endsWith("/scope"))
      return new Promise<Response>((resolve) => {
        release = resolve;
      });
    return original(request);
  });
  await userEvent.selectOptions(selector, B.id);
  const before = state.fetcher.mock.calls.length;
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  expect(state.fetcher.mock.calls).toHaveLength(before);
  await act(async () =>
    release(
      json({ tenant_id: A.id, mode: "workspace", workspace_ids: [B.id] }),
    ),
  );
  expect(selector).toHaveValue(B.id);
});

it("retries only unavailable workspace metadata, never financial reads or writes", async () => {
  const fetcher = vi.fn(async () => new Response("{}", { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  const api = workspaceApi(tenant);
  await api.GET("/api/v1/workspaces", {
    params: { query: { limit: 100, offset: 0 } },
  });
  expect(fetcher).toHaveBeenCalledTimes(3);
  fetcher.mockClear();
  await api.GET("/api/v1/accounts", {
    params: { query: { mode: "workspace", workspace_id: [A.id] } },
  });
  expect(fetcher).toHaveBeenCalledTimes(1);
  fetcher.mockClear();
  await api.POST("/api/v1/workspaces", {
    body: { type: "personal", name: "No replay" },
  });
  expect(fetcher).toHaveBeenCalledTimes(1);
});
