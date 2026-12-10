import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { DemoPanel } from "@/components/demo-panel";

const fixture = vi.hoisted(() => ({
  workspace: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  dataset: null as string | null,
  post: vi.fn(),
  reload: vi.fn().mockResolvedValue(undefined),
  activeReads: 0,
  peakReads: 0,
  denyAccounts: false,
  financialReads: [] as string[],
}));
const tenant = "11111111-1111-4111-8111-111111111111";
const first = fixture.workspace;
const tenantScope = { tenant, sessionGeneration: "a".repeat(64) };
const isCurrent = () => true;

vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope,
    isCurrent,
    items: [],
    reload: fixture.reload,
    scope: { mode: "workspace", workspace_ids: [fixture.workspace] },
    status: "ready",
  }),
}));
vi.mock("@/lib/workspaces", () => ({
  workspaceApi: () => ({
    GET: (path: string, options?: { params?: { query?: { workspace_id?: string[] } } }) => {
      const selected = options?.params?.query?.workspace_id?.[0];
      if (selected && selected !== first) return new Promise(() => {});
      const data = path === "/api/v1/demo/profiles" ? []
        : path === "/api/v1/demo/current" ? { dataset_id: fixture.dataset }
        : path === "/api/v1/accounts" ? [{ tenant_id: tenant, id: first,
            name: "First workspace account", account_type: "checking", currency: "USD" }]
        : path === "/api/v1/transactions" ? []
        : { tenant_id: tenant, mode: "workspace", workspace_ids: [first], groups: [] };
      return (async () => {
        if (["/api/v1/accounts", "/api/v1/transactions", "/api/v1/summary/cash"].includes(path)) {
          fixture.financialReads.push(path);
          fixture.peakReads = Math.max(fixture.peakReads, ++fixture.activeReads);
          await new Promise(resolve => setTimeout(resolve, 2));
          fixture.activeReads--;
          if (fixture.denyAccounts && path === "/api/v1/accounts")
            return { response: { status: 403 } };
        }
        return { data, response: { status: 200 } };
      })();
    },
    POST: fixture.post,
  }),
  checkResponse: () => { throw new Error("Request failed"); },
  csrfHeaders: async () => ({}),
}));

it("hides a previous workspace response before the new read completes", async () => {
  fixture.workspace = first;
  fixture.dataset = null;
  const rendered = render(<DemoPanel view="accounts" />);
  await screen.findByText(/First workspace account/);
  fixture.workspace = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
  rendered.rerender(<DemoPanel view="accounts" />);
  expect(screen.queryByText(/First workspace account/)).toBeNull();
  expect(screen.getByRole("status")).toHaveTextContent("Loading authorized records");
});

it("restores the reset control from the authenticated dataset registry", async () => {
  fixture.workspace = first;
  fixture.dataset = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
  fixture.post.mockResolvedValue({ response: { status: 204 } });
  vi.stubGlobal("confirm", () => true);
  render(<DemoPanel view="accounts" />);
  await userEvent.click(await screen.findByRole("button", { name: "Reset this dataset" }));
  await waitFor(() => expect(fixture.post).toHaveBeenCalledWith("/api/v1/demo/reset",
    expect.objectContaining({ body: { dataset_id: fixture.dataset } })));
  await waitFor(() => expect(fixture.reload).toHaveBeenCalled());
  vi.unstubAllGlobals();
});

it("does not fill the shared authority pool with parallel source snapshot reads", async () => {
  fixture.workspace = first; fixture.dataset = null;
  fixture.activeReads = 0; fixture.peakReads = 0; fixture.financialReads = [];
  render(<DemoPanel view="accounts" />);
  await screen.findByText(/First workspace account/);
  expect(fixture.peakReads).toBe(1);
  expect(fixture.financialReads).toEqual(["/api/v1/accounts", "/api/v1/transactions", "/api/v1/summary/cash"]);
});
it("stops the source snapshot after denial instead of sending remaining financial reads", async () => {
  fixture.workspace = first; fixture.dataset = null;
  fixture.financialReads = []; fixture.denyAccounts = true;
  render(<DemoPanel view="accounts" />);
  await screen.findByText("Records are unavailable. Change workspace or retry.");
  expect(fixture.financialReads).toEqual(["/api/v1/accounts"]);
  expect(screen.queryByText(/First workspace account/)).toBeNull();
  fixture.denyAccounts = false;
});
