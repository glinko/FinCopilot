import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DemoPanel } from "@/components/demo-panel";

const fixture = vi.hoisted(() => ({ workspace: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa" }));
const tenant = "11111111-1111-4111-8111-111111111111";
const first = fixture.workspace;

vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope: { tenant, sessionGeneration: "a".repeat(64) },
    isCurrent: () => true,
    reload: async () => {},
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
        : path === "/api/v1/accounts" ? [{ tenant_id: tenant, id: first,
            name: "First workspace account", account_type: "checking", currency: "USD" }]
        : path === "/api/v1/transactions" ? []
        : { tenant_id: tenant, mode: "workspace", workspace_ids: [first], groups: [] };
      return Promise.resolve({ data, response: { status: 200 } });
    },
  }),
  checkResponse: () => { throw new Error("Request failed"); },
  csrfHeaders: async () => ({}),
}));

it("hides a previous workspace response before the new read completes", async () => {
  fixture.workspace = first;
  const rendered = render(<DemoPanel view="accounts" />);
  await screen.findByText(/First workspace account/);
  fixture.workspace = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
  rendered.rerender(<DemoPanel view="accounts" />);
  expect(screen.queryByText(/First workspace account/)).toBeNull();
  expect(screen.getByRole("status")).toHaveTextContent("Loading authorized records");
});
