// @vitest-environment-options {"url":"http://localhost:13000/"}
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, it, expect, vi } from "vitest";
import { OrganizationOverview } from "@/components/organization-overview";
import { A, ACTOR, B, config } from "./tenant-fixtures";

const scope = {
  actor: ACTOR,
  tenant: B.id,
  sessionGeneration: "1".padStart(64, "0"),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "test",
};
const state = () => ({
  status: "ready",
  scope,
  configuration: config(B),
  items: [B],
  controller: { accepts: () => true },
});
let context = state();
vi.mock("@/components/tenant-provider", () => ({ useTenant: () => context }));

const nav = (presets = true) => ({
  tenant_id: B.id,
  schema_version: 1,
  revision: 0,
  proof: "a".repeat(64),
  active_tool: null,
  expanded: ["tenant_admin"],
  tools: ["members", "admin_dashboard", "dashboard_presets"].map((key) => ({
    key,
    profile: "tenant_admin",
    available: key !== "dashboard_presets" || presets,
  })),
});
const directory = {
  tenant_id: B.id,
  items: [
    {
      tenant_id: B.id,
      user_id: ACTOR,
      role: "tenant_admin",
      version: 1,
      active: true,
    },
  ],
  has_more: false,
  offset: 0,
  limit: 25,
};
const audit = {
  tenant_id: B.id,
  items: [
    {
      id: B.id,
      actor_id: ACTOR,
      user_id: A.id,
      role: "tenant_user",
      previous_role: "tenant_admin",
      previous_version: 1,
      version: 2,
      active: true,
      previous_active: true,
      recorded_at: "2026-12-17T15:04:00Z",
    },
  ],
  has_more: false,
  offset: 0,
  limit: 5,
};

let navigation: () => unknown, history: () => unknown, members: () => unknown;
const requests: Request[] = [];
beforeEach(() => {
  context = state();
  requests.length = 0;
  navigation = () => nav();
  history = () => audit;
  members = () => directory;
  vi.stubGlobal("fetch", async (r: Request) => {
    requests.push(r);
    const path = new URL(r.url).pathname;
    if (path.endsWith("/organization-invitations"))
      return Response.json({ tenant_id: B.id, items: [] });
    return Response.json(
      await (path.endsWith("/navigation")
        ? navigation()
        : path.endsWith("/members/audit")
          ? history()
          : members()),
    );
  });
});
afterEach(() => vi.unstubAllGlobals());

it("renders verified settings, minimal activity and scoped participants without financial reads", async () => {
  render(<OrganizationOverview />);
  expect(screen.getByRole("status")).toBeVisible();
  expect(await screen.findByRole("heading", { name: "Harbor" })).toBeVisible();
  expect(screen.getByText("Changed by you")).toBeVisible();
  expect(
    screen.getByText("Administrator (Active) to Participant (Active)"),
  ).toBeVisible();
  expect(
    screen.getByRole("link", { name: "Manage participants" }),
  ).toHaveAttribute("href", "/settings/organization#participants-title");
  expect(
    screen.getByRole("link", { name: "Customer enrollment" }),
  ).toHaveAttribute("href", "/settings/organization#enrollment");
  expect(
    screen.getByRole("link", { name: "Dashboard presets" }),
  ).toHaveAttribute("href", "/dashboard-presets");
  expect(await screen.findByText("Pending invitations · 0")).toBeVisible();
  expect(requests.map((r) => new URL(r.url).pathname).sort()).toEqual([
    "/api/v1/dashboard-presets/navigation",
    "/api/v1/organization-invitations",
    "/api/v1/tenants/" + B.id + "/members",
    "/api/v1/tenants/" + B.id + "/members/audit",
  ]);
  for (const request of requests) {
    expect(request.headers.get("X-Tenant-Id")).toBe(B.id);
    expect(request.headers.get("X-Session-Generation")).toBe(
      scope.sessionGeneration,
    );
    expect(request.method).toBe("GET");
  }
});
it("makes partial counts explicit and hides unavailable editors", async () => {
  navigation = () => nav(false);
  members = () => ({
    ...directory,
    has_more: true,
    items: Array.from({ length: 25 }, () => ({
      ...directory.items[0],
      user_id: crypto.randomUUID(),
    })),
  });
  history = () => ({ ...audit, items: [] });
  render(<OrganizationOverview />);
  expect(
    await screen.findByText(/Counts cover only the first 25/),
  ).toBeVisible();
  expect(screen.queryByRole("link", { name: "Dashboard presets" })).toBeNull();
  expect(screen.getByText("No membership changes recorded.")).toBeVisible();
});
it("discards all results for foreign activity, retries by keyboard and clears on role loss", async () => {
  const user = userEvent.setup();
  history = () => ({ ...audit, tenant_id: A.id });
  const page = render(<OrganizationOverview />);
  const retry = await screen.findByRole("button", { name: "Retry overview" });
  expect(screen.queryByText("You")).toBeNull();
  history = () => audit;
  retry.focus();
  await user.keyboard("{Enter}");
  expect(await screen.findByText("You")).toBeVisible();
  context = { ...context, items: [{ ...B, role: "tenant_user" }] };
  page.rerender(<OrganizationOverview />);
  expect(screen.queryByText("You")).toBeNull();
  expect(screen.getByRole("alert")).toHaveTextContent(
    "Only an active administrator",
  );
});
it("requires the actual administrator tool before fetching participant metadata", async () => {
  navigation = () => ({ ...nav(), tools: [], expanded: [] });
  render(<OrganizationOverview />);
  await screen.findByRole("alert");
  expect(requests).toHaveLength(1);
});
it("ignores a late response after the organization is switched", async () => {
  const pending = Promise.withResolvers<typeof audit>();
  history = () => pending.promise;
  const page = render(<OrganizationOverview />);
  await waitFor(() => expect(requests).toHaveLength(3));
  context = {
    ...context,
    scope: { ...scope, tenant: A.id },
    items: [A],
    configuration: config(A),
  };
  page.rerender(<OrganizationOverview />);
  await act(async () => pending.resolve(audit));
  expect(screen.queryByText("Changed by you")).toBeNull();
  expect(screen.getByRole("alert")).toBeVisible();
});
