import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import {
  AccountDesignation,
  AccountDiscovery,
} from "@/components/account-setup";

const f = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), current: true }));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope: { tenant: "tenant-a", sessionGeneration: "generation-a" },
    isCurrent: () => f.current,
    items: [
      {
        id: "business",
        name: "Owned business",
        role: "Owner",
        type: "business",
      },
      {
        id: "household",
        name: "Owned household",
        role: "Owner",
        type: "household",
      },
      {
        id: "foreign",
        name: "Shared business",
        role: "Accountant",
        type: "business",
      },
    ],
  }),
}));
vi.mock("@/lib/workspaces", () => ({
  workspaceApi: () => ({ GET: f.get, POST: f.post }),
  csrfHeaders: async () => ({ "X-CSRF-Token": "synthetic" }),
  checkResponse: () => {
    throw new Error("unconfirmed");
  },
}));
const success = (data: unknown) => ({
  data,
  response: { ok: true, status: 200 },
});
beforeEach(() => {
  f.get.mockReset();
  f.post.mockReset();
  f.current = true;
});

it("imports only after explicit setup and preserves unknown currency for review", async () => {
  f.post.mockResolvedValue(
    success({
      items: [{ stage_id: "stage", account_id: null, state: "needs_review" }],
    }),
  );
  render(
    <AccountDiscovery
      attemptId="attempt"
      issuer="quiltt"
      nonce={"a".repeat(64)}
    />,
  );
  expect(f.post).not.toHaveBeenCalled();
  await userEvent.click(
    screen.getByRole("button", { name: "Set up verified accounts" }),
  );
  await screen.findByText(/currency metadata is missing or unsupported/);
  expect(f.post.mock.calls[0][1].body).toEqual({
    issuer: "quiltt",
    nonce: "a".repeat(64),
  });
  expect(
    screen.queryByRole("button", { name: "Save account usage" }),
  ).not.toBeInTheDocument();
});

it("requires an owned business target and sends a revision without ownership or grants", async () => {
  f.get.mockResolvedValue(success(null));
  f.post.mockResolvedValue(
    success({
      id: "version",
      tenant_id: "tenant-a",
      account_id: "account",
      revision: 1,
      designation: "business",
      target_workspace_id: "business",
    }),
  );
  const user = userEvent.setup();
  render(<AccountDesignation accountId="account" />);
  await user.click(screen.getByRole("button", { name: "Edit account usage" }));
  await user.selectOptions(await screen.findByLabelText("Usage"), "business");
  expect(
    screen.getByRole("button", { name: "Save account usage" }),
  ).toBeDisabled();
  expect(
    screen.queryByRole("option", { name: "Shared business" }),
  ).not.toBeInTheDocument();
  await user.selectOptions(
    screen.getByLabelText("Target workspace"),
    "business",
  );
  await user.click(screen.getByRole("button", { name: "Save account usage" }));
  await screen.findByText(/Account usage saved/);
  expect(f.post.mock.calls[0][1].body).toEqual({
    expected_revision: 0,
    designation: "business",
    target_workspace_id: "business",
  });
  expect(
    screen.getByText(/Selecting a workspace grants no access/),
  ).toBeInTheDocument();
});

it("discards discovery responses after tenant access changes", async () => {
  let resolve!: (data: unknown) => void;
  f.post.mockImplementation(
    () =>
      new Promise((done) => {
        resolve = done;
      }),
  );
  render(
    <AccountDiscovery
      attemptId="attempt"
      issuer="mock"
      nonce={"a".repeat(64)}
    />,
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Set up verified accounts" }),
  );
  f.current = false;
  await act(async () =>
    resolve(
      success({
        items: [
          {
            stage_id: "private",
            account_id: "private-account",
            state: "imported",
          },
        ],
      }),
    ),
  );
  expect(screen.queryByText("Connected account 1")).not.toBeInTheDocument();
});

it("requires reloading after a revision conflict instead of overwriting a newer decision", async () => {
  f.get.mockResolvedValue(success(null));
  f.post.mockResolvedValue({ response: { ok: false, status: 409 } });
  const user = userEvent.setup();
  render(<AccountDesignation accountId="account" />);
  await user.click(screen.getByRole("button", { name: "Edit account usage" }));
  await user.click(
    await screen.findByRole("button", { name: "Save account usage" }),
  );
  await screen.findByText(/Reload its current usage/);
  expect(
    screen.queryByRole("button", { name: "Save account usage" }),
  ).not.toBeInTheDocument();
});
