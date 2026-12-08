import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useMemo } from "react";
import { beforeEach, expect, it, vi } from "vitest";
import { PrivacyLifecycle } from "@/components/privacy-lifecycle";
import type { PrivacyAction, PrivacyJob } from "@/lib/privacy-lifecycle";

const { state } = vi.hoisted(() => ({
  state: {
    scope: {
      actor: "11111111-1111-4111-8111-111111111111",
      tenant: "22222222-2222-4222-8222-222222222222",
      sessionGeneration: "a".repeat(64),
      tenantVersion: 1,
      membershipVersion: 1,
      settingsVersion: 1,
      generation: 1,
      instance: "synthetic",
    },
  },
}));
const initial = { ...state.scope };
const workspace = "33333333-3333-4333-8333-333333333333",
  identity = "44444444-4444-4444-8444-444444444444";
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => {
    const scope = state.scope;
    const isCurrent = useMemo(() => () => state.scope === scope, [scope]);
    return {
      tenantScope: scope,
      isCurrent,
      items: [{ id: workspace, name: "Synthetic source" }],
    };
  },
}));
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
const job = (): PrivacyJob => ({
  id: identity,
  tenant_id: state.scope.tenant,
  kind: "export",
  scope: { kind: "workspace", workspace_id: workspace },
  revision: 1,
  status: "queued",
  stages: [{ name: "local", state: "pending", reason: "queued" }],
  created_at: "2026-12-07T00:00:00Z",
  updated_at: "2026-12-07T00:00:00Z",
  expires_at: "2026-12-07T01:00:00Z",
});
const action = (): PrivacyAction => ({
  kind: "export",
  scope: { kind: "workspace", workspace_id: workspace },
  request_id: identity,
});
const session = () => ({
  user: { id: state.scope.actor },
  session_generation: state.scope.sessionGeneration,
  active_tenant: {
    tenant_id: state.scope.tenant,
    tenant_version: 1,
    membership_version: 1,
  },
  csrf_token: "current-csrf",
});
const page = (rows: PrivacyJob[] = []) => ({
  tenant_id: state.scope.tenant,
  items: rows,
  next_offset: null,
});
beforeEach(() => {
  state.scope = { ...initial };
  history.replaceState({}, "", "/settings/privacy");
});

it("renders separate local/provider/backup outcomes without promoting pending deletion", async () => {
  const deletion: PrivacyJob = {
    ...job(),
    kind: "delete",
    status: "waiting_external",
    expires_at: null,
    stages: [
      { name: "processing", state: "confirmed", reason: "processing_blocked" },
      { name: "local", state: "confirmed", reason: "verified" },
      {
        name: "external",
        state: "manual_action",
        reason: "external_not_activated",
      },
      {
        name: "backup",
        state: "manual_action",
        reason: "backup_confirmation_required",
      },
    ],
  };
  vi.stubGlobal("fetch", async (request: Request) =>
    request.url.endsWith("/action") ? json({}, 404) : json(page([deletion])),
  );
  render(<PrivacyLifecycle />);
  expect(await screen.findByText("Application data: Verified")).toBeVisible();
  expect(
    screen.getByText("Provider data: Further action required"),
  ).toBeVisible();
  expect(
    screen.getByText("Backup copies: Further action required"),
  ).toBeVisible();
  expect(
    screen.queryByRole("button", { name: "Download private export" }),
  ).not.toBeInTheDocument();
  expect(localStorage.length).toBe(0);
});

it("submits only the exact reauthenticated action even if form selection changes", async () => {
  const requests: Request[] = [];
  let submitted = false;
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    if (request.url.endsWith("/session")) return json(session());
    if (request.url.endsWith("/action"))
      return submitted
        ? json({}, 404)
        : json({
            tenant_id: state.scope.tenant,
            action: action(),
            expires_at: "2026-12-07T00:05:00Z",
          });
    if (request.method === "POST") {
      submitted = true;
      return json(job(), 202);
    }
    return json(page(submitted ? [job()] : []));
  });
  render(<PrivacyLifecycle />);
  const confirm = await screen.findByRole("button", {
    name: "Create export request",
  });
  await userEvent.selectOptions(
    screen.getByLabelText("Action", { exact: true }),
    "delete",
  );
  await userEvent.click(confirm);
  expect(await screen.findByText(/Request recorded/)).toBeVisible();
  const mutation = requests.find((request) => request.method === "POST")!;
  expect(await mutation.json()).toEqual(action());
  expect(mutation.headers.get("X-CSRF-Token")).toBe("current-csrf");
  expect(mutation.headers.get("X-Tenant-Id")).toBe(state.scope.tenant);
  expect(mutation.headers.get("X-Session-Generation")).toBe(
    state.scope.sessionGeneration,
  );
  expect(
    screen.queryByRole("button", { name: "Create export request" }),
  ).not.toBeInTheDocument();
  expect(localStorage.length).toBe(0);
});

it("drops a late prior-tenant job response after a generation change", async () => {
  let release!: (response: Response) => void;
  let started = false;
  const previous = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const old = job();
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.url.endsWith("/action")) return json({}, 404);
    if (request.headers.get("X-Tenant-Id") === initial.tenant) {
      started = true;
      return previous;
    }
    return json(page());
  });
  const view = render(<PrivacyLifecycle />);
  await waitFor(() => expect(started).toBe(true));
  state.scope = {
    ...state.scope,
    tenant: "55555555-5555-4555-8555-555555555555",
    sessionGeneration: "b".repeat(64),
    generation: 2,
  };
  view.rerender(<PrivacyLifecycle />);
  expect(
    await screen.findByText("No currently permitted privacy requests."),
  ).toBeVisible();
  await act(async () =>
    release(
      json({ tenant_id: old.tenant_id, items: [old], next_offset: null }),
    ),
  );
  expect(screen.queryByText(/Request: 44444444/)).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Download private export" }),
  ).not.toBeInTheDocument();
});

it("discards a late export body after session generation changes before browser download", async () => {
  let release!: (response: Response) => void,
    requested = false;
  const body = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const create = vi.fn(),
    click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
  vi.stubGlobal(
    "URL",
    class extends URL {
      static createObjectURL = create;
    },
  );
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.url.endsWith("/action")) return json({}, 404);
    if (request.url.endsWith("/download")) {
      requested = true;
      return body;
    }
    return json(
      page(
        request.headers.get("X-Session-Generation") ===
          initial.sessionGeneration
          ? [{ ...job(), status: "ready" }]
          : [],
      ),
    );
  });
  const view = render(<PrivacyLifecycle />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Download private export" }),
  );
  await waitFor(() => expect(requested).toBe(true));
  state.scope = {
    ...state.scope,
    sessionGeneration: "c".repeat(64),
    generation: 2,
  };
  view.rerender(<PrivacyLifecycle />);
  await act(async () =>
    release(
      new Response('{"private":"synthetic-body"}\n', {
        headers: { "Content-Type": "application/x-ndjson" },
      }),
    ),
  );
  expect(
    await screen.findByText("No currently permitted privacy requests."),
  ).toBeVisible();
  expect(create).not.toHaveBeenCalled();
  expect(click).not.toHaveBeenCalled();
  expect(screen.queryByText(/synthetic-body/)).not.toBeInTheDocument();
});

it("hides private failure payloads and requires explicit refresh before another action", async () => {
  vi.stubGlobal("fetch", async () =>
    json({ error: { message: "synthetic-private-export-token" } }, 503),
  );
  render(<PrivacyLifecycle />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Privacy lifecycle unavailable",
  );
  expect(
    screen.queryByText(/synthetic-private-export-token/),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Reauthenticate for selected action" }),
  ).toBeDisabled();
});

it("downloads a current private artifact and releases its temporary browser URL", async () => {
  const create = vi.fn(() => "blob:synthetic-private-export"),
    revoke = vi.fn();
  vi.stubGlobal(
    "URL",
    class extends URL {
      static createObjectURL = create;
      static revokeObjectURL = revoke;
    },
  );
  const click = vi
    .spyOn(HTMLAnchorElement.prototype, "click")
    .mockImplementation(() => {});
  const requests: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    if (request.url.endsWith("/action")) return json({}, 404);
    if (request.url.endsWith("/download")) {
      const response = new Response(null, {
        headers: { "Content-Type": "application/x-ndjson" },
      });
      vi.spyOn(response, "blob").mockResolvedValue(
        new Blob(['{"amount_minor":"-12345"}\n'], {
          type: "application/x-ndjson",
        }),
      );
      return response;
    }
    return json(page([{ ...job(), status: "ready" }]));
  });
  render(<PrivacyLifecycle />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Download private export" }),
  );
  expect(await screen.findByText(/Export downloaded/)).toBeVisible();
  expect(create).toHaveBeenCalledOnce();
  expect(click).toHaveBeenCalledOnce();
  await waitFor(
    () => expect(revoke).toHaveBeenCalledWith("blob:synthetic-private-export"),
    { timeout: 2000 },
  );
  const request = requests.find((value) => value.url.endsWith("/download"))!;
  expect(request.headers.get("X-Tenant-Id")).toBe(state.scope.tenant);
  expect(request.headers.get("X-Session-Generation")).toBe(
    state.scope.sessionGeneration,
  );
  expect(localStorage.length).toBe(0);
});
