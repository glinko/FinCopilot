import { render, screen, within, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ConnectionsPanel } from "@/components/connections-panel";

const f = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  current: true,
  view: {},
}));
const scope = {
  tenant: "tenant",
  actor: "actor",
  tenantVersion: 1,
  membershipVersion: 1,
  sessionGeneration: "a".repeat(64),
};
const current = () => f.current;
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope: scope,
    selection: "workspace",
    status: "ready",
    isCurrent: current,
    items: [{ id: "workspace", role: "Owner", version: 1 }],
  }),
}));
vi.mock("@/lib/workspaces", () => ({
  workspaceApi: () => ({ GET: f.get, POST: f.post }),
  csrfHeaders: async () => ({ "X-CSRF-Token": "synthetic" }),
  checkResponse: () => {
    throw new Error("unconfirmed");
  },
}));
const ok = (data: unknown) => ({ data, response: { status: 200, ok: true } });
const initial = () => ({
  id: "connection",
  tenant_id: "tenant",
  workspace_id: "workspace",
  provider: "mock",
  environment: "synthetic",
  revision: 0,
  generation: 1,
  control: "enabled",
  authorization: "unknown",
  connectivity: "unknown",
  coverage: "unknown",
  enrichment: "unknown",
  provider_observed_at: null,
  acquisition_enabled: true,
  repair_available: true,
  next_action_at: null,
  refresh: "unsupported",
});
beforeEach(() => {
  f.get.mockReset();
  f.post.mockReset();
  f.current = true;
  f.view = initial();
  f.get.mockImplementation(async (path: string) =>
    ok(path === "/api/v1/connections" ? [f.view] : f.view),
  );
});

it("checks the installed Quiltt source explicitly without requesting bank refresh", async () => {
  f.view = {
    ...initial(),
    provider: "quiltt",
    environment: "sandbox",
    acquisition_enabled: false,
  };
  f.post.mockImplementation(async () => {
    f.view = {
      ...f.view,
      revision: 1,
      connectivity: "active",
      acquisition_enabled: true,
    };
    return ok(f.view);
  });
  render(<ConnectionsPanel />);
  const card = await screen.findByRole("article", { name: "Connection 1" });
  const user = userEvent.setup();
  await user.click(
    within(card).getByRole("button", { name: "Check provider status" }),
  );
  await within(card).findByText(/Provider connectivity checked/);
  expect(f.post).toHaveBeenCalledTimes(1);
  expect(f.post).toHaveBeenCalledWith(
    "/api/v1/connections/{connection_id}/check",
    expect.objectContaining({
      params: { path: { connection_id: "connection" } },
      headers: { "X-CSRF-Token": "synthetic" },
    }),
  );
  expect(
    within(card).getByText(/History coverage: unknown/),
  ).toBeInTheDocument();
  expect(within(card).getByText(/Enrichment: unknown/)).toBeInTheDocument();
});

it("does not offer a Quiltt check without the matching installed Sandbox capability", async () => {
  f.view = {
    ...initial(),
    provider: "quiltt",
    environment: "sandbox",
    repair_available: false,
  };
  render(<ConnectionsPanel />);
  const card = await screen.findByRole("article", { name: "Connection 1" });
  expect(
    within(card).queryByRole("button", { name: "Check provider status" }),
  ).not.toBeInTheDocument();
  expect(f.post).not.toHaveBeenCalled();
});

it("requires explicit repair and sends only the authorized repair contract", async () => {
  f.post.mockImplementation(async (path: string) => {
    if (path.endsWith("/repair")) {
      f.view = { ...f.view, revision: 1, acquisition_enabled: false };
      return ok({
        id: "attempt",
        connection_id: "connection",
        state: "open",
        expires_at: new Date(Date.now() + 300000).toISOString(),
      });
    }
    f.view = {
      ...f.view,
      revision: 2,
      connectivity: "syncing",
      acquisition_enabled: true,
    };
    return ok({
      id: "attempt",
      connection_id: "connection",
      state: "verified",
      expires_at: new Date(Date.now() + 300000).toISOString(),
    });
  });
  const user = userEvent.setup();
  render(<ConnectionsPanel />);
  const card = await screen.findByRole("article", { name: "Connection 1" });
  expect(
    within(card).getByRole("button", { name: "Repair connection" }),
  ).toBeDisabled();
  await user.click(within(card).getByRole("checkbox"));
  await user.click(
    within(card).getByRole("button", { name: "Repair connection" }),
  );
  await user.click(
    await within(card).findByRole("button", { name: "Verify Mock repair" }),
  );
  await within(card).findByText(/Repair verified by the server/);
  expect(f.post.mock.calls[0][1].body).toEqual({
    request_id: expect.any(String),
    nonce: expect.stringMatching(/^[a-f0-9]{64}$/),
    confirmed: true,
    expected_revision: 0,
    consent_version: "lifecycle-synthetic-v1",
  });
  expect(
    within(card).getByText(/History coverage: unknown/),
  ).toBeInTheDocument();
});

it("unsupported refresh does not imply a new bank observation", async () => {
  f.post.mockResolvedValue(
    ok({
      status: "unsupported",
      reason: "refresh_not_enabled",
      next_action_at: null,
    }),
  );
  render(<ConnectionsPanel />);
  const user = userEvent.setup();
  await user.click(
    await screen.findByRole("button", { name: "Request bank refresh" }),
  );
  await screen.findByText(/No new bank data was requested/);
  expect(screen.getByText(/Provider observation: unknown/)).toBeInTheDocument();
});

it("does not reopen a repair when a retry returns an already committed result", async () => {
  f.post.mockResolvedValue(
    ok({
      id: "attempt",
      connection_id: "connection",
      state: "verified",
      expires_at: new Date(Date.now() + 300000).toISOString(),
    }),
  );
  render(<ConnectionsPanel />);
  const user = userEvent.setup();
  const card = await screen.findByRole("article", { name: "Connection 1" });
  await user.click(within(card).getByRole("checkbox"));
  await user.click(
    within(card).getByRole("button", { name: "Repair connection" }),
  );
  await within(card).findByText(/Repair was already verified/);
  expect(
    within(card).queryByRole("button", { name: "Verify Mock repair" }),
  ).not.toBeInTheDocument();
  expect(
    within(card).getByText(/History coverage: unknown/),
  ).toBeInTheDocument();
});

it("drops a delayed source response after the current context is lost", async () => {
  let finish!: (value: unknown) => void;
  f.get.mockImplementation(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  render(<ConnectionsPanel />);
  await screen.findByText(/Checking connection access/);
  await new Promise((resolve) => setTimeout(resolve, 10));
  f.current = false;
  await act(async () => finish(ok([initial()])));
  expect(screen.queryByRole("article")).not.toBeInTheDocument();
});
