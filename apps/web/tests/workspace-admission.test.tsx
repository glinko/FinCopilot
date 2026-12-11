import { useState } from "react";
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { SessionGuard } from "@/components/session-guard";
import {
  WorkspaceProvider,
  WorkspaceSelector,
  useWorkspaces,
} from "@/components/workspace-provider";
import { sessionFetch } from "@/lib/session-fetch";
import { SESSION_INVALID } from "@/lib/session-events";
import type { TenantScope } from "@/lib/tenant-controller";
import { A, B, ACTOR } from "./tenant-fixtures";

afterEach(() => vi.useRealTimers());
const tenant: TenantScope = {
  actor: ACTOR,
  tenant: A.id,
  sessionGeneration: "a".repeat(64),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic-admission",
};
function Content() {
  const state = useWorkspaces();
  const [draft, setDraft] = useState("");
  return (
    <>
      <WorkspaceSelector />
      {state.status === "ready" && (
        <input
          aria-label="Scoped admission draft"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
        />
      )}
    </>
  );
}

it("masks a selected workspace during financial backpressure and restores its same verified draft without falling back", async () => {
  window.dispatchEvent(new Event(SESSION_INVALID));
  let finishFinancial!: (response: Response) => void;
  const selected: string[] = [];
  const fetcher = vi.fn(async (input: RequestInfo | URL) => {
    const path =
      typeof input === "string"
        ? input
        : input instanceof URL
          ? input.pathname
          : new URL(input.url).pathname;
    if (path === "/synthetic-financial-read")
      return new Promise<Response>((resolve) => {
        finishFinancial = resolve;
      });
    if (path === "/api/auth/session")
      return Response.json({
        user: { id: ACTOR },
        session_generation: tenant.sessionGeneration,
        active_tenant: {
          tenant_id: A.id,
          tenant_version: 1,
          membership_version: 1,
        },
      });
    const url = new URL((input as Request).url);
    if (path === "/api/v1/workspaces/scope") {
      const id = url.searchParams.get("workspace_id")!;
      selected.push(id);
      return Response.json({
        tenant_id: A.id,
        mode: "workspace",
        workspace_ids: [id],
      });
    }
    if (path === "/api/v1/workspaces")
      return Response.json({
        items: [A.id, B.id].map((id) => ({
          id,
          tenant_id: A.id,
          name: id === A.id ? "Original" : "Chosen demo",
          type: "personal",
          role: "Owner",
          version: 1,
          created_at: "2026-12-10T10:00:00Z",
          business: null,
        })),
        limit: 100,
        offset: 0,
        has_more: false,
      });
    throw new Error("Unexpected synthetic request");
  });
  vi.stubGlobal("fetch", fetcher);
  render(
    <SessionGuard clearOnUnverified>
      <WorkspaceProvider tenant={tenant}>
        <Content />
      </WorkspaceProvider>
    </SessionGuard>,
  );
  const choice = await screen.findByRole("combobox", { name: "Workspace" });
  await waitFor(() => expect(choice).toHaveValue(A.id));
  await userEvent.selectOptions(choice, B.id);
  await waitFor(() => expect(choice).toHaveValue(B.id));
  const input = screen.getByLabelText("Scoped admission draft");
  await userEvent.type(input, "keep selected demo draft");
  const previouslySelected = selected.length;
  vi.useFakeTimers();
  const financial = sessionFetch("/synthetic-financial-read", {
    method: "POST",
  });
  await act(async () => {
    await Promise.resolve();
  });
  expect(finishFinancial).toBeTypeOf("function");
  await act(async () => window.dispatchEvent(new Event("focus")));
  await act(async () => vi.advanceTimersByTimeAsync(6000));
  expect(screen.getByLabelText("Scoped admission draft")).toBe(input);
  expect(input).not.toBeVisible();
  expect(input.closest('[aria-hidden="true"]')).toHaveAttribute("inert");
  expect(input.closest('[aria-hidden="true"]')).toHaveStyle({
    visibility: "hidden",
  });
  expect(screen.getByText("Verifying access…")).toBeVisible();
  expect(screen.queryByText("Verifying your session")).not.toBeInTheDocument();
  expect(selected).toHaveLength(previouslySelected);
  await act(async () => {
    finishFinancial(Response.json({}));
    await financial;
  });
  await act(async () => vi.advanceTimersByTimeAsync(1));
  expect(screen.getByLabelText("Scoped admission draft")).toBe(input);
  expect(input).toBeVisible();
  expect(input).toHaveValue("keep selected demo draft");
  expect(choice).toHaveValue(B.id);
  expect(selected.slice(previouslySelected).length).toBeGreaterThan(0);
  expect(selected.slice(previouslySelected).every((id) => id === B.id)).toBe(
    true,
  );
  expect(screen.queryByText("Verifying access…")).not.toBeInTheDocument();
});
