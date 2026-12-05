import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ConnectorPanel } from "@/components/connector-panel";

const f = vi.hoisted(() => ({
  start: vi.fn(),
  action: vi.fn(),
  current: true,
  tenant: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  generation: "a".repeat(64),
  workspace: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    status: "ready",
    selection: f.workspace,
    tenantScope: { tenant: f.tenant, sessionGeneration: f.generation },
    isCurrent: () => f.current,
    items: [{ id: f.workspace, name: "Synthetic home", role: "Owner" }],
  }),
}));
vi.mock("@/lib/connectors", async (original) => ({
  ...(await original<typeof import("@/lib/connectors")>()),
  startConnector: f.start,
  connectorAction: f.action,
}));
const result = () => ({
  id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
  workspace_id: f.workspace,
  issuer: "mock",
  environment: "synthetic",
  state: "open",
  accounts: [],
  expires_at: new Date(Date.now() + 300000).toISOString(),
  connection_hint: "mock-" + "d".repeat(32),
});
beforeEach(() => {
  f.current = true;
  f.generation = "a".repeat(64);
  f.start.mockReset();
  f.action.mockReset();
  Object.defineProperty(HTMLDialogElement.prototype, "showModal", {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.setAttribute("open", "");
    },
  });
  f.start.mockImplementation(async () => result());
});
async function open() {
  const user = userEvent.setup();
  await user.click(screen.getByRole("checkbox"));
  await user.click(screen.getByRole("button", { name: "Connect demo bank" }));
  await screen.findByRole("dialog");
  return user;
}

it("requires explicit permissions, verifies, and distinguishes staged IDs from imported records", async () => {
  f.action.mockImplementation(async () => ({
    ...result(),
    state: "verified",
    connection_hint: null,
    accounts: [
      { id: "1", kind: "checking", currency: "USD" },
      { id: "2", kind: "credit_card", currency: "USD" },
    ],
  }));
  render(<ConnectorPanel />);
  expect(
    screen.getByRole("button", { name: "Connect demo bank" }),
  ).toBeDisabled();
  const user = await open();
  expect(f.start.mock.calls[0][1]).toMatchObject({
    workspace_id: f.workspace,
    confirmed: true,
    consent_version: "phase0-synthetic-v1",
    nonce: expect.stringMatching(/^[a-f0-9]{64}$/),
  });
  await user.click(
    screen.getByRole("button", { name: "Verify demo accounts" }),
  );
  await screen.findByText(/2 synthetic account identities verified/);
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(screen.getByRole("status")).toHaveTextContent(
    "Financial records have not been imported",
  );
  expect(localStorage.length + sessionStorage.length).toBe(0);
});

it("withdraws the attempt on cancel and enables a fresh explicit attempt", async () => {
  f.action.mockResolvedValue(null);
  render(<ConnectorPanel />);
  const user = await open();
  await user.click(screen.getByRole("button", { name: "Cancel connection" }));
  await screen.findByText(/Connection cancelled/);
  expect(f.action.mock.calls[0][3]).toBe("cancel");
  expect(
    screen.getByRole("button", { name: "Connect demo bank" }),
  ).toBeDisabled();
  expect(screen.getByRole("checkbox")).not.toBeChecked();
});

it("retains the same intent after uncertain start instead of creating duplicates", async () => {
  f.start.mockRejectedValueOnce(new Error("timeout"));
  render(<ConnectorPanel />);
  const user = userEvent.setup();
  await user.click(screen.getByRole("checkbox"));
  await user.click(screen.getByRole("button", { name: "Connect demo bank" }));
  await screen.findByRole("alert");
  await user.click(screen.getByRole("button", { name: "Retry same request" }));
  await screen.findByRole("dialog");
  expect(f.start.mock.calls[0][1]).toBe(f.start.mock.calls[1][1]);
});

it("recovers a lost completion response by checking status without retrying the mutation", async () => {
  f.action
    .mockRejectedValueOnce(new Error("timeout"))
    .mockResolvedValueOnce({
      ...result(),
      state: "verified",
      connection_hint: null,
      accounts: [],
    });
  render(<ConnectorPanel />);
  const user = await open();
  await user.click(
    screen.getByRole("button", { name: "Verify demo accounts" }),
  );
  await screen.findByRole("alert");
  await user.click(screen.getByRole("button", { name: "Check status" }));
  await screen.findByText(/0 synthetic account identities verified/);
  expect(f.action.mock.calls.map((args) => args[3])).toEqual([
    "complete",
    "status",
  ]);
});

it("drops late responses and in-memory nonce on session generation change", async () => {
  let resolve!: (data: ReturnType<typeof result>) => void;
  f.start.mockImplementation(
    () =>
      new Promise((done) => {
        resolve = done;
      }),
  );
  const rendered = render(<ConnectorPanel />);
  const user = userEvent.setup();
  await user.click(screen.getByRole("checkbox"));
  await user.click(screen.getByRole("button", { name: "Connect demo bank" }));
  await waitFor(() => expect(f.start).toHaveBeenCalled());
  const signal = f.start.mock.calls[0][2] as AbortSignal;
  f.generation = "b".repeat(64);
  rendered.rerender(<ConnectorPanel />);
  expect(signal.aborted).toBe(true);
  await act(async () => resolve(result()));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(screen.getByRole("checkbox")).not.toBeChecked();
});
