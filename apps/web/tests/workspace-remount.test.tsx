import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import {
  WorkspaceProvider,
  WorkspaceSelector,
  useWorkspaces,
} from "@/components/workspace-provider";
import { SESSION_INVALID } from "@/lib/session-events";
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
const json = (value: unknown) =>
  new Response(JSON.stringify(value), {
    headers: { "Content-Type": "application/json" },
  });
beforeEach(() => window.dispatchEvent(new Event(SESSION_INVALID)));
function Content() {
  const state = useWorkspaces();
  return (
    <>
      <WorkspaceSelector />
      <output aria-label="Verified scope">
        {state.scope?.workspace_ids.join(",") ?? "unverified"}
      </output>
    </>
  );
}
function fixture() {
  let unavailable = false;
  vi.stubGlobal("fetch", async (request: Request) => {
    if (unavailable) return new Response("{}", { status: 403 });
    const url = new URL(request.url);
    if (url.pathname.endsWith("/scope"))
      return json({
        tenant_id: A.id,
        mode: "workspace",
        workspace_ids: [url.searchParams.get("workspace_id")],
      });
    return json({
      items: [A.id, B.id].map((id) => ({
        id,
        tenant_id: A.id,
        name: id === A.id ? "Original" : "Demo",
        type: "personal",
        role: "Owner",
        version: 1,
        created_at: "2026-12-02T00:00:00Z",
        business: null,
      })),
      limit: 100,
      offset: 0,
      has_more: false,
    });
  });
  const view = (key: string, scope = tenant) => (
    <WorkspaceProvider key={key} tenant={scope}>
      <Content />
    </WorkspaceProvider>
  );
  const mounted = render(view("first"));
  return {
    remount: (key: string, scope = tenant) =>
      mounted.rerender(view(key, scope)),
    deny: (value: boolean) => {
      unavailable = value;
    },
  };
}

it("revalidates the same choice after an error remount and never renders cached authority", async () => {
  const state = fixture();
  const select = await screen.findByRole("combobox", { name: "Workspace" });
  await waitFor(() => expect(select).toHaveValue(A.id));
  await userEvent.selectOptions(select, B.id);
  await waitFor(() => expect(select).toHaveValue(B.id));
  state.deny(true);
  state.remount("failed");
  await screen.findByRole("button", { name: "Retry workspaces" });
  expect(screen.getByLabelText("Verified scope")).toHaveTextContent(
    "unverified",
  );
  state.deny(false);
  state.remount("recovered", {
    ...tenant,
    generation: 2,
    instance: "recovered-ui",
  });
  await waitFor(() =>
    expect(screen.getByLabelText("Verified scope")).toHaveTextContent(B.id),
  );
  expect(screen.getByRole("combobox", { name: "Workspace" })).toHaveValue(B.id);
});

it.each(["new-session", "new-actor", "sign-out"])(
  "does not reuse choice after %s",
  async (boundary) => {
    const state = fixture();
    const select = await screen.findByRole("combobox", { name: "Workspace" });
    await waitFor(() => expect(select).toHaveValue(A.id));
    await userEvent.selectOptions(select, B.id);
    await waitFor(() => expect(select).toHaveValue(B.id));
    if (boundary === "sign-out")
      await act(async () => window.dispatchEvent(new Event(SESSION_INVALID)));
    state.remount(
      "new",
      boundary === "new-session"
        ? { ...tenant, sessionGeneration: "b".repeat(64) }
        : boundary === "new-actor"
          ? { ...tenant, actor: B.id }
          : tenant,
    );
    await waitFor(() =>
      expect(screen.getByRole("combobox", { name: "Workspace" })).toHaveValue(
        A.id,
      ),
    );
  },
);
