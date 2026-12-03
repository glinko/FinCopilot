import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { WorkspaceCreation } from "@/components/workspace-forms";

const { reload, push } = vi.hoisted(() => ({
  reload: vi.fn().mockResolvedValue(undefined),
  push: vi.fn(),
}));
const scope = {
  actor: "11111111-1111-4111-8111-111111111111",
  tenant: "22222222-2222-4222-8222-222222222222",
  sessionGeneration: "a".repeat(64),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic",
};
const session = {
  user: { id: scope.actor },
  session_generation: scope.sessionGeneration,
  active_tenant: {
    tenant_id: scope.tenant,
    tenant_version: 1,
    membership_version: 1,
  },
  csrf_token: "synthetic-csrf",
};
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({ reload, tenantScope: scope, isCurrent: () => true }),
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

it("creates explicit Business through the typed API with session CSRF", async () => {
  const id = "11111111-1111-4111-8111-111111111111";
  const requests: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    return new Response(
      JSON.stringify(
        request.url.endsWith("/session")
          ? session
          : {
              id,
              tenant_id: scope.tenant,
              name: "Synthetic LLC",
              type: "business",
              role: "Owner",
              version: 1,
              created_at: "2026-12-02T00:00:00Z",
              business: {
                id,
                legal_name: null,
                entity_type: "unknown",
                verification_status: "unverified",
              },
            },
      ),
      {
        status: request.method === "POST" ? 201 : 200,
        headers: { "Content-Type": "application/json" },
      },
    );
  });
  render(<WorkspaceCreation />);
  expect(
    screen.getByRole("button", { name: "Create workspace" }),
  ).toBeDisabled();
  await userEvent.type(
    screen.getByLabelText("Workspace name"),
    "Synthetic LLC",
  );
  await userEvent.selectOptions(
    screen.getByLabelText("Workspace type"),
    "business",
  );
  expect(screen.getByText(/do not enter EIN, SSN/)).toBeVisible();
  await userEvent.click(
    screen.getByRole("button", { name: "Create workspace" }),
  );
  await vi.waitFor(() => expect(push).toHaveBeenCalledWith("/today"));
  const mutation = requests.find((request) => request.method === "POST")!;
  expect(mutation.headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
  expect(mutation.headers.get("X-Tenant-Id")).toBe(scope.tenant);
  expect(mutation.headers.get("X-Session-Generation")).toBe(
    scope.sessionGeneration,
  );
  expect(await mutation.json()).toEqual({
    name: "Synthetic LLC",
    type: "business",
    business: { legal_name: null, entity_type: "unknown" },
  });
  expect(reload).toHaveBeenCalledWith(id);
  expect(localStorage.length).toBe(0);
});

it("keeps a failed creation an error without leaking response details", async () => {
  vi.stubGlobal(
    "fetch",
    async (request: Request) =>
      new Response(
        JSON.stringify(
          request.url.endsWith("/session")
            ? session
            : { error: { message: "private-detail-must-not-render" } },
        ),
        {
          status: request.method === "POST" ? 503 : 200,
          headers: { "Content-Type": "application/json" },
        },
      ),
  );
  render(<WorkspaceCreation />);
  await userEvent.type(screen.getByLabelText("Workspace name"), "Synthetic");
  await userEvent.click(
    screen.getByRole("button", { name: "Create workspace" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "couldn’t confirm creation",
  );
  expect(
    screen.queryByText("private-detail-must-not-render"),
  ).not.toBeInTheDocument();
});
