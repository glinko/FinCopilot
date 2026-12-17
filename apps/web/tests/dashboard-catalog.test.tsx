// @vitest-environment-options {"url":"http://localhost:13000/"}
import { render, screen, waitFor, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { it, expect, vi } from "vitest";
import {
  RoleNavigation,
  RoleBreadcrumb,
  useRoleNavigation,
} from "@/components/role-navigation";
import {
  builtIn,
  validatedLayout,
  validatedNavigation,
  isolatedCatalog,
  type Navigation,
} from "@/lib/dashboard-catalog";
import type { TenantScope } from "@/lib/tenant-controller";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
const scope = {
  actor: "actor",
  tenant: "tenant",
  sessionGeneration: "a".repeat(64),
  tenantVersion: 2,
  membershipVersion: 3,
  settingsVersion: 1,
  generation: 1,
  instance: "test",
};
const nav: Navigation = {
  tenant_id: scope.tenant,
  schema_version: 1,
  revision: 0,
  active_tool: null,
  expanded: ["tenant_admin"],
  proof: "a".repeat(64),
  tools: [
    { key: "account_dashboard", profile: "account_reviewer", available: false },
    { key: "dashboard_presets", profile: "tenant_admin", available: true },
    { key: "admin_dashboard", profile: "tenant_admin", available: false },
    { key: "members", profile: "tenant_admin", available: true },
  ],
};
function Shell({ identity }: { identity: TenantScope | null }) {
  const model = useRoleNavigation(identity, "/settings/organization/");
  return (
    <>
      <RoleNavigation model={model} />
      <RoleBreadcrumb model={model} organization="Harbor" />
    </>
  );
}

it("checks the exact scope, template and widget permutation before mounting", () => {
  const dto = {
    tenant_id: scope.tenant,
    catalog_version: 1 as const,
    revision: 1,
    draft_revision: 2,
    proof: nav.proof,
    analytics_enabled: true,
    can_edit: false,
    fallback: false,
    history: [],
    draft: null,
    effective: builtIn,
  };
  expect(validatedLayout(dto, scope).effective).toEqual(builtIn);
  expect(() =>
    validatedLayout({ ...dto, analytics_enabled: false }, scope),
  ).toThrow();
  expect(() =>
    validatedLayout({ ...dto, tenant_id: "other" }, scope),
  ).toThrow();
  expect(() =>
    validatedLayout(
      {
        ...dto,
        effective: {
          ...builtIn,
          widgets: builtIn.widgets.map(() => builtIn.widgets[0]!),
        },
      },
      scope,
    ),
  ).toThrow();
  expect(() =>
    validatedLayout(
      { ...dto, effective: { ...builtIn, template: "cash_focus" } },
      scope,
    ),
  ).toThrow();
  expect(() =>
    validatedNavigation({ ...nav, active_tool: "account_dashboard" }, scope),
  ).toThrow();
  expect(() =>
    validatedNavigation(
      {
        ...nav,
        tools: [
          { key: "members", profile: "account_reviewer", available: true },
        ],
      },
      scope,
    ),
  ).toThrow();
  expect(() =>
    validatedNavigation(
      {
        ...nav,
        tools: [
          {
            key: "transaction_dashboard",
            profile: "statistics_analyst",
            available: true,
          },
        ],
      },
      scope,
    ),
  ).toThrow();
  expect(() =>
    validatedNavigation(nav, { ...scope, tenant: "second" }),
  ).toThrow();
});

it("orders scoped tools, persists independent accessible groups and active path, invalidates on switch", async () => {
  expect(isolatedCatalog()).toBe(true);
  const events: Request[] = [];
  let current = nav;
  vi.stubGlobal("fetch", async (request: Request) => {
    events.push(request);
    const session = {
      session_generation: scope.sessionGeneration,
      user: { id: scope.actor },
      csrf_token: "test",
      active_tenant: {
        tenant_id: scope.tenant,
        tenant_version: 2,
        membership_version: 3,
      },
    };
    if (request.method === "POST") {
      const { expanded, active_tool } = await request.clone().json();
      current = {
        ...current,
        revision: current.revision + 1,
        expanded,
        active_tool,
      };
    }
    return Response.json(request.url.endsWith("/session") ? session : current);
  });
  const user = userEvent.setup();
  const page = render(<Shell identity={scope} />);
  const admin = await screen.findByRole("button", {
    name: "Tenant Administrator",
  });
  expect(screen.getAllByRole("button")[0]).toBe(admin);
  expect(admin).toHaveAttribute("aria-expanded", "true");
  expect(
    screen.getByRole("button", { name: /Administrator dashboard/ }),
  ).toBeDisabled();
  expect(
    screen.getByRole("link", { name: "Organization members" }),
  ).toHaveAttribute("aria-current", "page");
  expect(screen.getByText(/Harbor \/ Tenant Administrator/)).toBeVisible();
  expect(screen.queryByText("Statistics Analyst")).toBeNull();
  const reviewer = screen.getByRole("button", { name: "Account Reviewer" });
  reviewer.focus();
  await user.keyboard("{Enter}");
  await screen.findByRole("button", {
    name: /Account review · Not yet available/,
  });
  expect(admin).toHaveAttribute("aria-expanded", "true");
  expect(reviewer).toHaveFocus();
  const post = events.find((e) => e.method === "POST")!;
  expect(post.headers.get("X-Tenant-Id")).toBe(scope.tenant);
  expect(post.headers.get("X-Session-Generation")).toBe(
    scope.sessionGeneration,
  );
  expect(post.headers.get("X-CSRF-Token")).toBe("test");
  expect(await post.json()).toMatchObject({
    expanded: ["tenant_admin", "account_reviewer"],
    expected_revision: 0,
    active_tool: "members",
    proof: nav.proof,
  });
  await user.click(screen.getByRole("link", { name: "Dashboard presets" }));
  await waitFor(() => expect(push).toHaveBeenCalledWith("/dashboard-presets/"));
  expect(current.active_tool).toBe("dashboard_presets");
  current = { ...nav, tools: nav.tools.slice(0, 1), expanded: [] };
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() =>
    expect(screen.queryByText("Tenant Administrator")).toBeNull(),
  );
  expect(screen.queryByRole("link")).toBeNull();
  page.rerender(<Shell identity={{ ...scope, tenant: "other" }} />);
  expect(screen.queryByRole("navigation")).toBeNull();
  await screen.findByText("Retry organization tools");
  page.rerender(<Shell identity={null} />);
  expect(screen.queryByText("Retry organization tools")).toBeNull();
});

it("refreshes an empty menu on focus and polls visible roles for revocation", async () => {
  vi.useFakeTimers();
  const empty = { ...nav, tools: [], expanded: [] };
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(Response.json(empty))
    .mockResolvedValueOnce(Response.json(nav))
    .mockResolvedValueOnce(Response.json(empty));
  vi.stubGlobal("fetch", fetcher);
  const shell = render(<Shell identity={scope} />);
  try {
    const tick = async (ms: number) => {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(ms);
      });
    };
    await tick(0);
    await tick(30000);
    expect(fetcher).toHaveBeenCalledTimes(1);
    await act(async () => {
      window.dispatchEvent(new Event("focus"));
    });
    await tick(0);
    expect(
      screen.getByRole("navigation", { name: "Organization roles" }),
    ).toBeVisible();
    await tick(15000);
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect(
      screen.queryByRole("navigation", { name: "Organization roles" }),
    ).toBeNull();
    await tick(30000);
    expect(fetcher).toHaveBeenCalledTimes(3);
  } finally {
    shell.unmount();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  }
});
