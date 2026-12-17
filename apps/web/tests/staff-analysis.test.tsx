// @vitest-environment-options {"url":"http://localhost:13000/"}
import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { StaffWorkspace } from "@/app/staff/workspace";
import type { TenantScope } from "@/lib/tenant-controller";

const initial = {
  tenant: "tenant",
  actor: "actor",
  tenantVersion: 2,
  membershipVersion: 3,
  settingsVersion: 1,
  sessionGeneration: "a".repeat(64),
  instance: "test",
  generation: 1,
};
let scope: TenantScope = initial;
vi.mock("@/components/tenant-provider", () => ({
  useTenant: () => ({
    scope,
    status: "ready",
    configuration: { brand: { display_name: "River" } },
    controller: { accepts: (value: TenantScope) => value === scope },
  }),
}));
afterEach(() => {
  scope = initial;
  vi.unstubAllGlobals();
});
const profiles = {
  accounts: { key: "account_dashboard", profile: "account_reviewer" },
  transactions: {
    key: "transaction_dashboard",
    profile: "transaction_analyst",
  },
  statistics: { key: "statistics_dashboard", profile: "statistics_analyst" },
};
type Kind = keyof typeof profiles;
function fixture(
  kind: Kind,
  respond: () => Response | Promise<Response>,
  available = true,
) {
  const events: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    const path = new URL(request.url).pathname;
    if (path === "/api/v1/dashboard-presets/navigation")
      return Response.json({
        tenant_id: scope.tenant,
        schema_version: 1,
        revision: 0,
        active_tool: null,
        proof: "a".repeat(64),
        expanded: [],
        tools: [{ ...profiles[kind], available }],
      });
    if (path === "/api/auth/session")
      return Response.json({
        session_generation: scope.sessionGeneration,
        user: { id: scope.actor },
        csrf_token: "test",
        active_tenant: {
          tenant_id: scope.tenant,
          tenant_version: 2,
          membership_version: 3,
        },
      });
    events.push(request);
    return respond();
  });
  const view = render(<StaffWorkspace kind={kind} />);
  return { events, view };
}
function page(row: object, next: number | null = null) {
  return Response.json({
    purpose: "customer_financial_analysis",
    coverage: "authorized_selected_scope",
    revision: "b".repeat(64),
    items: [
      {
        customer_id: "customer",
        workspace_id: "workspace",
        id: "item",
        ...row,
      },
    ],
    total_count: next ? 26 : 1,
    next_offset: next,
    statistics: [],
  });
}
async function search(kind: Kind) {
  const submit = await screen.findByRole("button", { name: "Search " + kind });
  fireEvent.change(screen.getByLabelText("From"), {
    target: { value: "2026-11-01" },
  });
  fireEvent.change(screen.getByLabelText("Before"), {
    target: { value: "2026-12-01" },
  });
  fireEvent.click(submit);
}
it.each(["accounts", "transactions", "statistics"] as const)(
  "denies an unavailable %s destination before any read",
  async (kind) => {
    const { events } = fixture(kind, () => page({}), false);
    expect(await screen.findByRole("alert")).toHaveTextContent("unavailable");
    expect(events).toHaveLength(0);
  },
);
it("keeps exact account values separate, checks permission on pagination and clears old results", async () => {
  let number = 0;
  const { events } = fixture("accounts", () =>
    number++ === 0
      ? page(
          {
            label: "Checking",
            current: {
              currency: "USD",
              amount_minor: "9007199254740993",
              currency_exponent: 2,
            },
            available: null,
          },
          25,
        )
      : Response.json({}, { status: 404 }),
  );
  await search("accounts");
  expect(await screen.findByText("90071992547409.93 USD")).toBeVisible();
  expect(screen.getAllByText("Unavailable").length).toBeGreaterThan(0);
  expect(screen.getByRole("heading", { name: "Results" })).toHaveFocus();
  expect(events[0].url).toMatch(/staff-analysis\/accounts\/query$/);
  expect(events[0].headers.get("X-Tenant-Id")).toBe(scope.tenant);
  expect(events[0].headers.get("X-Session-Generation")).toBe(
    scope.sessionGeneration,
  );
  expect(events[0].headers.get("X-CSRF-Token")).toBe("test");
  fireEvent.click(screen.getByRole("button", { name: "Next page" }));
  expect(screen.queryByText("Checking")).toBeNull();
  await screen.findByText(/Access could not be verified/);
  expect(await events[1].json()).toMatchObject({ offset: 25, limit: 25 });
});
it("sends only selected transaction fields and removes the result when the selection changes", async () => {
  const { events } = fixture("transactions", () =>
    page({
      account_id: "account",
      merchant: "Books",
      amount_minor: "-253",
      currency: "EUR",
      currency_exponent: 2,
      status: "posted",
    }),
  );
  fireEvent.click(await screen.findByLabelText("Status"));
  await search("transactions");
  expect(await screen.findByText("−2.53 EUR")).toBeVisible();
  expect(screen.queryByText("posted")).toBeNull();
  expect(await events[0].json()).toMatchObject({
    kind: "transactions",
    start: "2026-11-01",
    end_exclusive: "2026-12-01",
    fields: [
      "merchant",
      "date",
      "amount_minor",
      "currency",
      "currency_exponent",
    ],
  });
  fireEvent.change(screen.getByRole("searchbox"), {
    target: { value: "other" },
  });
  expect(screen.queryByText("Books")).toBeNull();
});
it("discards a late response from a previous organization", async () => {
  const pending = Promise.withResolvers<Response>();
  const { events, view } = fixture("accounts", () => pending.promise);
  await search("accounts");
  await waitFor(() => expect(events).toHaveLength(1));
  scope = { ...initial, tenant: "another" };
  view.rerender(<StaffWorkspace kind="accounts" />);
  await act(async () => pending.resolve(page({ label: "Private" })));
  await screen.findByRole("button", { name: "Search accounts" });
  expect(screen.queryByText("Private")).toBeNull();
  expect(events[0].signal.aborted).toBe(true);
});
it("shows suppression without any identified request or drill-down", async () => {
  const { events } = fixture("statistics", () =>
    Response.json({
      tenant_id: scope.tenant,
      source: "mock",
      definition: "synthetic-v1",
      state: "suppressed",
      as_of: "2026-11-01T10:00:00Z",
      metrics: null,
    }),
  );
  expect(await screen.findByText(/entire snapshot is hidden/)).toBeVisible();
  expect(events.map((e) => new URL(e.url).pathname)).toEqual([
    "/api/v1/operations/tenants/tenant/statistics",
  ]);
  expect(screen.queryByRole("link")).toBeNull();
});

it("keeps empty results distinct from a failed read", async () => {
  let failed = false;
  fixture("accounts", () =>
    failed
      ? Response.json({}, { status: 503 })
      : Response.json({
          purpose: "customer_financial_analysis",
          coverage: "authorized_selected_scope",
          revision: "c".repeat(64),
          items: [],
          total_count: 0,
          next_offset: null,
          statistics: [],
        }),
  );
  await search("accounts");
  expect(await screen.findByText(/No matching records/)).toBeVisible();
  failed = true;
  fireEvent.click(screen.getByRole("button", { name: "Search accounts" }));
  expect(await screen.findByText(/Records are unavailable/)).toBeVisible();
  expect(screen.queryByText(/No matching records/)).toBeNull();
});
it("does not restore prior customer records from the browser history", async () => {
  const { events } = fixture("accounts", () => page({ label: "Private" }));
  await search("accounts");
  await screen.findByText("Private");
  act(() => {
    window.dispatchEvent(new Event("pagehide"));
  });
  expect(screen.queryByText("Private")).toBeNull();
  act(() => {
    window.dispatchEvent(new Event("pageshow"));
  });
  await screen.findByRole("button", { name: "Search accounts" });
  expect(screen.queryByText("Private")).toBeNull();
  expect(events).toHaveLength(1);
});
it("rejects a foreign snapshot even when it claims to be ready", async () => {
  fixture("statistics", () =>
    Response.json({
      tenant_id: "other",
      source: "mock",
      definition: "synthetic-v1",
      state: "ready",
      as_of: "2026-11-01T10:00:00Z",
      metrics: { clients: 68 },
    }),
  );
  expect(
    await screen.findByText("No authorized snapshot is available."),
  ).toBeVisible();
  expect(screen.queryByRole("table")).toBeNull();
});
