import {
  render,
  screen,
  fireEvent,
  waitFor,
  within,
} from "@testing-library/react";
import { it, expect, vi } from "vitest";
import { DashboardPresets } from "@/app/dashboard-presets/editor";
import { layout, type Settings } from "@/app/dashboard-presets/catalog";

vi.mock("@/lib/dashboard-catalog", () => ({
  isolatedCatalog: () => fixture.isolated,
}));
const fixture = vi.hoisted(() => {
  const scope = {
    tenant: "00000000-0000-4000-8000-000000000001",
    actor: "00000000-0000-4000-8000-000000000002",
    sessionGeneration: "g1",
    membershipVersion: 4,
    tenantVersion: 8,
    settingsVersion: 5,
    instance: "one",
    generation: 1,
  };
  return {
    scope,
    role: "tenant_admin",
    isolated: true,
    controller: { accepts: (current: unknown) => scope === current },
  };
});
vi.mock("@/components/tenant-provider", () => ({
  useTenant: () => ({
    scope: fixture.scope,
    controller: fixture.controller,
    status: "ready",
    configuration: { brand: { display_name: "Harbor" } },
    items: [{ id: fixture.scope.tenant, role: fixture.role }],
  }),
}));
it("does not render the editor outside the isolated site", () => {
  fixture.isolated = false;
  try {
    render(<DashboardPresets />);
    expect(
      screen.getByText("Dashboard presets are unavailable here."),
    ).toBeDefined();
  } finally {
    fixture.isolated = true;
  }
});
const { scope } = fixture;
function settings(): Settings {
  return {
    tenant_id: scope.tenant,
    revision: 2,
    draft_revision: 4,
    proof: "a".repeat(64),
    catalog_version: 1,
    can_edit: true,
    analytics_enabled: true,
    fallback: false,
    effective: layout("overview", "standard"),
    draft: null,
    history: [
      {
        revision: 1,
        preset: layout("cash_focus", "compact"),
        at: "2026-12-14T00:00:00Z",
      },
    ],
  };
}
function server(data = settings(), role = "tenant_admin") {
  fixture.role = role;
  const requests: Request[] = [];
  const posts: Request[] = [];
  let generation = scope.sessionGeneration,
    reject = 0;
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    const url = new URL(request.url);
    if (url.pathname === "/api/auth/session")
      return Response.json({
        user: { id: scope.actor },
        session_generation: generation,
        csrf_token: "session-proof",
        active_tenant: {
          tenant_id: scope.tenant,
          tenant_version: scope.tenantVersion,
          membership_version: scope.membershipVersion,
        },
      });
    if (
      url.pathname !== "/api/v1/dashboard-presets" ||
      request.headers.get("X-Session-Generation") !== generation ||
      request.headers.get("X-Tenant-Id") !== scope.tenant
    )
      return Response.json({}, { status: 404 });
    if (request.method === "GET") return Response.json(data);
    posts.push(request.clone());
    if (reject) return Response.json({}, { status: reject });
    const body = await request.json();
    let preview = null;
    if (body.action === "preview") preview = body.preset;
    else {
      data.proof = String(++data.draft_revision).padStart(64, "0");
      if (body.action === "save") data.draft = body.preset;
      else {
        data.revision++;
        data.effective = data.draft ?? data.history[0].preset;
        data.draft = null;
      }
    }
    return Response.json({
      revision: data.revision,
      draft_revision: data.draft_revision,
      preview,
      expires_at: preview ? new Date(Date.now() + 300000).toISOString() : null,
    });
  });
  render(<DashboardPresets />);
  return {
    posts,
    requests,
    rotate() {
      generation = "g2";
    },
    conflict() {
      reject = 409;
    },
  };
}
const button = (name: string) => screen.getByRole("button", { name });
const click = (name: string) => fireEvent.click(button(name));
const edit = async () =>
  expect(await screen.findByLabelText("Template")).toHaveValue("overview");
it("keeps private settings out of an ordinary member's browser", () => {
  const s = server(settings(), "tenant_user");
  expect(
    screen.getByText(/require an organization administrator/),
  ).toBeVisible();
  expect(s.requests).toHaveLength(0);
});
it("disables controls and all history when dashboard analytics is unavailable", async () => {
  server({
    ...settings(),
    analytics_enabled: false,
    can_edit: false,
    effective: null,
  });
  expect(
    await screen.findByText(/Dashboard analytics is unavailable/),
  ).toBeVisible();
  expect(screen.queryByText("Publication history")).toBeNull();
});
it("never renders a foreign tenant's response", async () => {
  server({ ...settings(), tenant_id: scope.actor });
  await screen.findByRole("alert");
  expect(screen.queryByText("Save draft")).toBeNull();
});
it("previews only visible server-approved sections without fetching financial data or writing a preference", async () => {
  const s = server();
  await edit();
  fireEvent.change(screen.getByLabelText("Template"), {
    target: { value: "review_focus" },
  });
  fireEvent.change(screen.getByLabelText("Density"), {
    target: { value: "compact" },
  });
  click("Move Insights up");
  expect(screen.getByLabelText("Template")).toHaveValue("custom");
  click("Validate and preview");
  const preview = await screen.findByRole("region", {
    name: "Synthetic preview",
  });
  const items = within(preview).getAllByRole("listitem");
  expect(items).toHaveLength(2);
  expect(items[0]).toHaveTextContent("Financial metrics");
  expect(items[1]).toHaveTextContent("Insights");
  expect(within(preview).queryByText("Safe to spend")).toBeNull();
  expect(
    s.requests.every((r) =>
      ["/api/v1/dashboard-presets", "/api/auth/session"].includes(
        new URL(r.url).pathname,
      ),
    ),
  ).toBe(true);
  const body = await s.posts[0].json();
  expect(body.preset).toEqual({
    template: "custom",
    density: "compact",
    widgets: [
      { key: "financial_metrics", visible: true },
      { key: "insights", visible: true },
      { key: "safe_to_spend", visible: false },
    ],
  });
  fireEvent.click(screen.getByLabelText("Insights"));
  expect(
    screen.queryByRole("region", { name: "Synthetic preview" }),
  ).toBeNull();
});
it("blocks an empty layout and disallows unsaved publication", async () => {
  const s = server();
  await edit();
  for (const name of ["Financial metrics", "Safe to spend", "Insights"])
    fireEvent.click(screen.getByLabelText(name));
  expect(screen.getByRole("alert")).toHaveTextContent("at least one");
  expect(button("Publish draft")).toBeDisabled();
  expect(button("Save draft")).toBeDisabled();
  expect(button("Validate and preview")).toBeDisabled();
  expect(s.posts).toHaveLength(0);
});
it("publishes a saved draft with fresh scoped revision and confirmation", async () => {
  const s = server();
  await edit();
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  fireEvent.change(screen.getByLabelText("Template"), {
    target: { value: "cash_focus" },
  });
  click("Save draft");
  await screen.findByText("Draft saved.");
  expect(s.posts[0].headers.get("X-CSRF-Token")).toBe("session-proof");
  expect(await s.posts[0].json()).toMatchObject({
    proof: "a".repeat(64),
    action: "save",
    draft_revision: 4,
    expected_revision: 2,
    preset: layout("cash_focus", "standard"),
  });
  click("Publish draft");
  expect(s.posts).toHaveLength(1);
  confirm.mockReturnValue(true);
  click("Publish draft");
  await screen.findByText("Published revision 3.");
  expect(await s.posts[1].json()).toEqual({
    action: "publish",
    proof: "5".padStart(64, "0"),
    draft_revision: 5,
    expected_revision: 2,
    request_id: expect.any(String),
  });
});
it("restores by revision without sending an obsolete widget configuration", async () => {
  const s = server();
  await edit();
  vi.spyOn(window, "confirm").mockReturnValue(true);
  click("Restore revision 1");
  await screen.findByText("Published revision 3.");
  expect(await s.posts[0].json()).toEqual({
    action: "restore",
    restore_revision: 1,
    expected_revision: 2,
    draft_revision: 4,
    proof: "a".repeat(64),
    request_id: expect.any(String),
  });
});
it("discards stale data instead of replaying a revision conflict", async () => {
  const s = server();
  await edit();
  s.conflict();
  click("Save draft");
  expect(await screen.findByRole("alert")).toHaveTextContent("changed");
  expect(screen.queryByLabelText("Template")).toBeNull();
  expect(s.posts).toHaveLength(1);
});
it("checks the session generation again before writing", async () => {
  const s = server();
  await edit();
  s.rotate();
  click("Save draft");
  await waitFor(() => expect(screen.queryByText("Save draft")).toBeNull());
  expect(s.posts).toHaveLength(0);
});
