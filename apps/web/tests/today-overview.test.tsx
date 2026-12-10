import { act, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TodayOverview } from "@/components/today-overview";
import { DemoPanel } from "@/components/demo-panel";
import { todayContext, validateTodayFacts, type TodayFacts } from "@/lib/today";
import type { Workspace, WorkspaceScope } from "@/lib/workspaces";

const T = "11111111-1111-4111-8111-111111111111";
const W = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const A = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const X = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
const other = "dddddddd-dddd-4ddd-8ddd-dddddddddddd";
const context: Workspace = {
  tenant_id: T,
  id: W,
  name: "Synthetic personal",
  type: "personal",
  role: "Owner",
  version: 1,
  created_at: "2026-12-02T00:00:00Z",
  business: null,
};
const scope: WorkspaceScope = {
  tenant_id: T,
  mode: "workspace",
  workspace_ids: [W],
};
function facts(): TodayFacts {
  return {
    accounts: [
      {
        tenant_id: T,
        id: A,
        connection_id: X,
        source_workspace_id: W,
        name: "Synthetic checking",
        provider: "mock",
        currency: "USD",
        currency_exponent: 2,
        account_type: "checking",
        ownership: "individual",
        usage: "personal",
      },
    ],
    transactions: [
      {
        tenant_id: T,
        id: X,
        account_id: A,
        source_workspace_id: W,
        source_revision: 1,
        allocation_revision: 0,
        classification_revision: 0,
        allocation_state: "unresolved",
        amount: {
          amount_minor: "-1234",
          currency: "USD",
          currency_exponent: 2,
        },
        source_amount: {
          amount_minor: "-1234",
          currency: "USD",
          currency_exponent: 2,
        },
        source_sign: "debit_negative",
        transaction_date: "2026-12-01",
        status: "posted",
        merchant_name: "Synthetic merchant",
        provider_category: null,
      },
    ],
    cash: {
      tenant_id: T,
      mode: "workspace",
      workspace_ids: [W],
      groups: [
        {
          ownership: "individual",
          currency: "USD",
          currency_exponent: 2,
          known_current_minor: "9007199254740993",
          account_count: 2,
          valued_account_count: 1,
          oldest_observed_at: null,
          observation_complete: false,
        },
      ],
    },
  };
}
const check = (value: TodayFacts) =>
  validateTodayFacts(T, scope, value.accounts, value.transactions, value.cash);

const fixture = vi.hoisted(() => ({
  state: {} as Record<string, unknown>,
  request: vi.fn(),
  reload: vi.fn(),
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => fixture.state,
}));
vi.mock("@/lib/workspaces", async (load) => ({
  ...(await load<object>()),
  workspaceApi: () => ({ GET: fixture.request }),
}));

describe("Today verified legacy facts", () => {
  it("retains exact DTO identities and large money strings without summing currencies", () => {
    const value = facts();
    const checked = check(value);
    expect(checked.accounts).toBe(value.accounts);
    expect(checked.cash).toBe(value.cash);
    expect(checked.cash.groups[0].known_current_minor).toBe("9007199254740993");
    expect(todayContext([context], scope, T)).toBe(context);
    expect(
      todayContext([{ ...context, type: "business" }], scope, T),
    ).toBeNull();
    expect(
      todayContext([{ ...context, tenant_id: other }], scope, T),
    ).toBeNull();
    expect(
      todayContext([context], { ...scope, mode: "unified" }, T),
    ).toBeNull();
  });
  it.each([
    "tenant",
    "scope",
    "duplicate-account",
    "foreign-account",
    "foreign-transaction",
    "duplicate-group",
    "fake-number",
    "bad-coverage",
    "false-zero",
    "bad-time",
  ])("rejects %s rather than repairing it into a valid total", (kind) => {
    const value = facts();
    if (kind === "tenant") value.cash.tenant_id = other;
    if (kind === "scope") value.cash.workspace_ids = [other];
    if (kind === "duplicate-account") value.accounts.push(value.accounts[0]);
    if (kind === "foreign-account")
      value.accounts[0].source_workspace_id = other;
    if (kind === "foreign-transaction") value.transactions[0].tenant_id = other;
    if (kind === "duplicate-group")
      value.cash.groups.push(value.cash.groups[0]);
    if (kind === "fake-number")
      value.cash.groups[0].known_current_minor = "NaN";
    if (kind === "bad-coverage") value.cash.groups[0].valued_account_count = 3;
    if (kind === "false-zero") {
      value.cash.groups[0].valued_account_count = 0;
      value.cash.groups[0].known_current_minor = "0";
    }
    if (kind === "bad-time")
      value.cash.groups[0].oldest_observed_at = "not-a-time";
    expect(() => check(value)).toThrow("Today data is unavailable");
  });
  it("distinguishes an actual zero observation from an unknown balance", () => {
    const value = facts();
    value.cash.groups[0].known_current_minor = "0";
    expect(check(value).cash.groups[0].known_current_minor).toBe("0");
    value.cash.groups[0].valued_account_count = 0;
    value.cash.groups[0].known_current_minor = null;
    expect(check(value).cash.groups[0].known_current_minor).toBeNull();
  });
});

describe("Today presentation", () => {
  it("labels recorded, partial and unknown timing without making a spending estimate", () => {
    render(
      <TodayOverview context={context} state="ready" facts={check(facts())} />,
    );
    expect(screen.getByText("90071992547409.93 USD")).toBeVisible();
    expect(screen.getByText(/Partial coverage/)).toBeVisible();
    expect(screen.getByText("Observation time unknown")).toBeVisible();
    expect(screen.getByText("Freshness unverified")).toBeVisible();
    expect(
      screen.getByRole("link", { name: "Synthetic checking" }),
    ).toHaveAttribute("href", `/accounts/${A}`);
    expect(
      screen.getByText(/not available cash or a spending estimate/),
    ).toBeVisible();
    expect(
      screen.getAllByText("Not available in this preview yet."),
    ).toHaveLength(2);
    expect(
      screen.getByText(/not interpreted here as income or spending/),
    ).toBeVisible();
  });
  it("keeps currencies and joint ownership separate with an old observation explicitly unverified", () => {
    const value = facts();
    value.cash.groups.push({
      ...value.cash.groups[0],
      ownership: "joint",
      currency: "EUR",
      known_current_minor: "2500",
      oldest_observed_at: "2020-01-01T00:00:00Z",
      observation_complete: true,
    });
    render(
      <TodayOverview
        context={{ ...context, type: "household" }}
        state="ready"
        facts={check(value)}
      />,
    );
    expect(screen.getByText("25.00 EUR")).toBeVisible();
    expect(screen.getAllByText("Freshness unverified")).toHaveLength(2);
    expect(screen.getByText("Joint ownership")).toBeVisible();
    expect(screen.getByText(/sharing is not enabled here/)).toBeVisible();
    expect(screen.getByText("2020-01-01 00:00 UTC")).toBeVisible();
  });
  it("shows empty and unknown states as different from a real zero", () => {
    const value = facts();
    value.cash.groups[0].known_current_minor = null;
    value.cash.groups[0].valued_account_count = 0;
    const { rerender } = render(
      <TodayOverview context={context} state="ready" facts={check(value)} />,
    );
    expect(screen.getByText("Balance unavailable")).toBeVisible();
    expect(screen.queryByText("0.00 USD")).not.toBeInTheDocument();
    rerender(
      <TodayOverview
        context={context}
        state="ready"
        facts={{
          accounts: [],
          transactions: [],
          cash: { ...value.cash, groups: [] },
        }}
      />,
    );
    expect(
      screen.getByRole("link", { name: /Open account setup/ }),
    ).toHaveAttribute("href", "/accounts");
    expect(
      screen.queryByText("Recorded cash balances"),
    ).not.toBeInTheDocument();
  });
  it("never renders prior facts while loading or after a failed scope check", () => {
    const value = check(facts());
    const { rerender } = render(
      <TodayOverview context={context} state="loading" facts={value} />,
    );
    expect(screen.getByRole("status")).toHaveTextContent(
      "Loading your account snapshot",
    );
    expect(screen.queryByText("Synthetic merchant")).not.toBeInTheDocument();
    rerender(<TodayOverview context={context} state="error" facts={value} />);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Your balances are unknown",
    );
    expect(screen.queryByText("Synthetic checking")).not.toBeInTheDocument();
  });
});

function state(workspace: Workspace, currentScope: WorkspaceScope) {
  return {
    tenantScope: {
      actor: T,
      tenant: T,
      sessionGeneration: "a".repeat(64),
      tenantVersion: 1,
      membershipVersion: 1,
      settingsVersion: 1,
      generation: 1,
      instance: "synthetic",
    },
    items: [workspace],
    scope: currentScope,
    status: "ready",
    isCurrent: () => true,
    reload: fixture.reload,
  };
}
function responses(value: TodayFacts) {
  return (path: string) =>
    Promise.resolve({
      data:
        path === "/api/v1/accounts"
          ? value.accounts
          : path === "/api/v1/transactions"
            ? value.transactions
            : path === "/api/v1/summary/cash"
              ? value.cash
              : path === "/api/v1/demo/profiles"
                ? []
                : { dataset_id: null },
      response: { status: 200 },
    });
}
describe("Today existing scoped loader integration", () => {
  it("keeps the existing DOM and does not refetch on an equivalent scope refresh", async () => {
    fixture.state = state(context, scope);
    fixture.request.mockClear();
    fixture.request.mockImplementation(responses(facts()));
    const { rerender } = render(<DemoPanel view="today" />);
    const account = await screen.findByText("Synthetic checking");
    const calls = fixture.request.mock.calls.length;
    fixture.state = {
      ...fixture.state,
      scope: { ...scope, workspace_ids: [...scope.workspace_ids] },
      items: [{ ...context }],
    };
    rerender(<DemoPanel view="today" />);
    await act(async () => {
      await Promise.resolve();
    });
    expect(screen.getByText("Synthetic checking")).toBe(account);
    expect(fixture.request).toHaveBeenCalledTimes(calls);
    fixture.request.mockClear();
  });
  it("uses one existing read path and clears foreign payloads", async () => {
    fixture.state = state(context, scope);
    fixture.request.mockImplementation(responses(facts()));
    const { unmount } = render(<DemoPanel view="today" />);
    expect(await screen.findByText("Synthetic checking")).toBeVisible();
    expect(
      fixture.request.mock.calls.filter(
        ([path]) => path === "/api/v1/summary/cash",
      ),
    ).toHaveLength(1);
    unmount();
    fixture.request.mockClear();
    const foreign = facts();
    foreign.accounts[0].source_workspace_id = other;
    fixture.request.mockImplementation(responses(foreign));
    render(<DemoPanel view="today" />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Snapshot unavailable",
    );
    expect(screen.queryByText("Synthetic checking")).not.toBeInTheDocument();
  });
  it("rejects a late old-scope response after switching to Household", async () => {
    fixture.state = state(context, scope);
    let finish!: (value: unknown) => void;
    fixture.request.mockImplementation((path: string) =>
      path === "/api/v1/summary/cash"
        ? new Promise((resolve) => {
            finish = resolve;
          })
        : responses(facts())(path),
    );
    const { rerender } = render(<DemoPanel view="today" />);
    await waitFor(() => expect(finish).toBeTypeOf("function"));
    const household = {
      ...context,
      id: other,
      type: "household" as const,
      name: "Synthetic household",
    };
    const second = facts();
    second.accounts[0].source_workspace_id = other;
    second.accounts[0].name = "Household source";
    second.transactions[0].source_workspace_id = other;
    second.cash.workspace_ids = [other];
    fixture.state = state(household, { ...scope, workspace_ids: [other] });
    fixture.request.mockImplementation(responses(second));
    rerender(<DemoPanel view="today" />);
    expect(await screen.findByText("Household source")).toBeVisible();
    await act(async () => {
      finish({ data: facts().cash, response: { status: 200 } });
    });
    expect(screen.queryByText("Synthetic checking")).not.toBeInTheDocument();
    expect(screen.getByText("Household source")).toBeVisible();
  });
});
