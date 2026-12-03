import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import {
  createWorkspace,
  verifiedWorkspace,
  type Workspace,
} from "@/lib/workspaces";
import { TenantController, type TenantScope } from "@/lib/tenant-controller";
import {
  TenantBoundary,
  TenantProvider,
  TenantSelector,
} from "@/components/tenant-provider";
import {
  TenantWorkspaceProvider,
  useWorkspaces,
} from "@/components/workspace-provider";
import { A, B, ACTOR, gateway } from "./tenant-fixtures";

const scope: TenantScope = {
  actor: ACTOR,
  tenant: A.id,
  sessionGeneration: "a".repeat(64),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic",
};
const workspace = (tenant: string): Workspace => ({
  tenant_id: tenant,
  id: tenant,
  name: tenant === A.id ? "Only A" : "Only B",
  type: "personal",
  role: "Owner",
  version: 1,
  created_at: "2026-12-02T00:00:00Z",
  business: null,
});
const json = (value: unknown) =>
  new Response(JSON.stringify(value), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });

it("rejects stale session/tenant proof before sending a workspace mutation", async () => {
  const fetcher = vi.fn(async () =>
    json({
      user: { id: ACTOR },
      csrf_token: "ephemeral",
      session_generation: scope.sessionGeneration,
      active_tenant: {
        tenant_id: B.id,
        tenant_version: 1,
        membership_version: 1,
      },
    }),
  );
  vi.stubGlobal("fetch", fetcher);
  await expect(
    createWorkspace(scope, { name: "Must not write in B", type: "personal" }),
  ).rejects.toMatchObject({ status: 409 });
  expect(fetcher).toHaveBeenCalledTimes(1);
  expect(fetcher.mock.calls[0]).toBeDefined();
});

it("rejects a workspace DTO for another tenant", () => {
  expect(() => verifiedWorkspace(workspace(B.id), scope)).toThrow();
  expect(verifiedWorkspace(workspace(A.id), scope).tenant_id).toBe(A.id);
});

it("discards a delayed old-tenant workspace response after switching", async () => {
  let resolveA: (response: Response) => void = () => {};
  let requestedA = false;
  vi.stubGlobal("fetch", async (request: Request) => {
    const tenant = request.headers.get("X-Tenant-Id")!;
    if (new URL(request.url).pathname.endsWith("/workspaces") && tenant === A.id) {
      requestedA = true;
      return new Promise<Response>((resolve) => {
        resolveA = resolve;
      });
    }
    if (request.url.includes("/scope"))
      return json({
        tenant_id: tenant,
        mode: "workspace",
        workspace_ids: [tenant],
      });
    return json({
      items: [workspace(tenant)],
      limit: 100,
      offset: 0,
      has_more: false,
    });
  });
  function Records() {
    const state = useWorkspaces();
    return (
      <p>
        {state.status === "ready"
          ? state.items.map((w) => w.name).join(",")
          : "Verifying"}
      </p>
    );
  }
  const controller = new TenantController(gateway());
  render(
    <TenantProvider controller={controller}>
      <TenantWorkspaceProvider>
        <TenantSelector />
        <TenantBoundary>
          <Records />
        </TenantBoundary>
      </TenantWorkspaceProvider>
    </TenantProvider>,
  );
  await screen.findByRole("option", { name: A.display_name });
  await userEvent.selectOptions(screen.getByRole("combobox"), A.id);
  await vi.waitFor(() => expect(requestedA).toBe(true));
  await userEvent.selectOptions(screen.getByRole("combobox"), B.id);
  expect(await screen.findByText("Only B")).toBeInTheDocument();
  await act(async () =>
    resolveA(
      json({
        items: [workspace(A.id)],
        limit: 100,
        offset: 0,
        has_more: false,
      }),
    ),
  );
  expect(screen.queryByText("Only A")).not.toBeInTheDocument();
  expect(screen.getByText("Only B")).toBeInTheDocument();
});
