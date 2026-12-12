import { act, render, screen } from "@testing-library/react";
import { useMemo } from "react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import PrivacySettings from "@/app/(workspace)/settings/privacy/page";

// Existing permission tests retain their focused consent HTTP contracts. The
// independently mounted lifecycle child is exercised in privacy-lifecycle tests
// and the actual hosted OIDC browser flow.
vi.mock("@/components/privacy-lifecycle", () => ({
  PrivacyLifecycle: () => null,
}));
vi.mock("@/components/data-and-access", () => ({
  DataAndAccess: () => null,
}));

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

vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => {
    const scope = state.scope;
    const isCurrent = useMemo(() => () => state.scope === scope, [scope]);
    return { tenantScope: scope, isCurrent };
  },
}));

const WORKSPACE = "33333333-3333-4333-8333-333333333333";
const CONSENT = "44444444-4444-4444-8444-444444444444";
const initialScope = { ...state.scope };
const permission = () => ({
  id: CONSENT,
  tenant_id: state.scope.tenant,
  workspace_id: WORKSPACE,
  purpose: "financial_data",
  policy_version: "phase0-synthetic-v1",
  revision: 1,
  granted_at: "2026-12-04T00:00:00Z",
  revoked_at: null as string | null,
});
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
const session = () => ({
  user: { id: state.scope.actor },
  session_generation: state.scope.sessionGeneration,
  active_tenant: {
    tenant_id: state.scope.tenant,
    tenant_version: state.scope.tenantVersion,
    membership_version: state.scope.membershipVersion,
  },
  csrf_token: "synthetic-csrf",
});
const page = (items: ReturnType<typeof permission>[]) => ({
  tenant_id: state.scope.tenant,
  items,
  limit: 50,
  offset: 0,
  has_more: false,
});

beforeEach(() => {
  state.scope = { ...initialScope };
});

it("lists actual scoped permissions and revokes through current session CSRF", async () => {
  const requests: Request[] = [];
  let revoked = false;
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    if (request.url.endsWith("/session")) return json(session());
    if (request.method === "POST") {
      revoked = true;
      return new Response(null, { status: 204 });
    }
    return json(
      page([
        {
          ...permission(),
          revoked_at: revoked ? "2026-12-04T00:01:00Z" : null,
        },
      ]),
    );
  });
  render(<PrivacySettings />);
  expect(
    await screen.findByRole("heading", { name: "Scoped permissions" }),
  ).toBeVisible();
  const revoke = await screen.findByRole("button", {
    name: "Revoke permission",
  });
  expect(screen.getByLabelText("Financial data for AI")).toBeDisabled();
  await userEvent.click(revoke);
  expect(await screen.findByText("Permission revoked")).toBeVisible();
  const mutation = requests.find((request) => request.method === "POST")!;
  expect(new URL(mutation.url).pathname).toBe(
    `/api/v1/consents/${CONSENT}/revoke`,
  );
  expect(mutation.headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
  expect(mutation.headers.get("X-Tenant-Id")).toBe(state.scope.tenant);
  expect(mutation.headers.get("X-Session-Generation")).toBe(
    state.scope.sessionGeneration,
  );
  expect(
    screen.queryByRole("button", { name: "Revoke permission" }),
  ).not.toBeInTheDocument();
  expect(localStorage.length).toBe(0);
});

it("renders an empty list without inventing permission or activating AI", async () => {
  vi.stubGlobal("fetch", async (request: Request) =>
    request.url.endsWith("/session") ? json(session()) : json(page([])),
  );
  render(<PrivacySettings />);
  expect(await screen.findByText("No scoped permissions")).toBeVisible();
  expect(
    screen.queryByRole("button", { name: "Revoke permission" }),
  ).not.toBeInTheDocument();
  expect(screen.getByLabelText("Financial data for AI")).toBeDisabled();
});

it("shows a safe failure instead of backend payload on a failed list", async () => {
  vi.stubGlobal("fetch", async (request: Request) =>
    request.url.endsWith("/session")
      ? json(session())
      : json(
          { error: { message: "synthetic-private-token-9007199254740993" } },
          503,
        ),
  );
  render(<PrivacySettings />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Permissions unavailable",
  );
  expect(screen.queryByText(/synthetic-private-token/)).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Revoke permission" }),
  ).not.toBeInTheDocument();
});

it("does not call an uncertain revocation a success or render response details", async () => {
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.url.endsWith("/session")) return json(session());
    if (request.method === "POST")
      return json({ error: { message: "synthetic-private-mutation" } }, 503);
    return json(page([permission()]));
  });
  render(<PrivacySettings />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Revoke permission" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Permissions unavailable",
  );
  expect(screen.queryByText("Permission revoked")).not.toBeInTheDocument();
  expect(
    screen.queryByText(/synthetic-private-mutation/),
  ).not.toBeInTheDocument();
});

it("drops late permissions from the prior tenant and session generation", async () => {
  let release!: (response: Response) => void;
  const prior = new Promise<Response>((resolve) => {
    release = resolve;
  });
  let oldStarted = false;
  const old = permission();
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.url.endsWith("/session")) return json(session());
    if (request.headers.get("X-Tenant-Id") === initialScope.tenant) {
      oldStarted = true;
      return prior;
    }
    return json(page([]));
  });
  const view = render(<PrivacySettings />);
  await vi.waitFor(() => expect(oldStarted).toBe(true));
  state.scope = {
    ...state.scope,
    tenant: "55555555-5555-4555-8555-555555555555",
    sessionGeneration: "b".repeat(64),
    generation: 2,
  };
  view.rerender(<PrivacySettings />);
  expect(await screen.findByText("No scoped permissions")).toBeVisible();
  await act(async () =>
    release(
      json({
        tenant_id: old.tenant_id,
        items: [old],
        limit: 100,
        offset: 0,
        has_more: false,
      }),
    ),
  );
  expect(
    screen.queryByRole("button", { name: "Revoke permission" }),
  ).not.toBeInTheDocument();
  expect(screen.queryByText(WORKSPACE)).not.toBeInTheDocument();
});
