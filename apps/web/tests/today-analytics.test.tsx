import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  TodayLiquidityCard,
  TodayMetricCards,
  TodayAnalytics,
} from "@/components/today-analytics";
import {
  validateAnalyticsWire,
  validateTodayAnalytics,
  todayPresentationView,
  type Liquidity,
  type TodayAnalyticsData,
  type TodayQuery,
} from "@/lib/today-analytics";
import { WorkspaceError } from "@/lib/workspaces";
import { SESSION_VERIFIED } from "@/lib/session-events";

const T = "11111111-1111-4111-8111-111111111111",
  W = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  A = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  P = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
const proof = "a".repeat(64),
  instant = "2026-12-10T10:00:00Z";
const context = {
  id: W,
  tenant_id: T,
  name: "Personal",
  type: "personal" as const,
  role: "Owner" as const,
  version: 1,
  created_at: instant,
  business: null,
};
const tenant = {
  actor: T,
  tenant: T,
  sessionGeneration: proof,
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic",
};
const q: TodayQuery = {
  view: "personal",
  workspace_ids: [W],
  account_ids: null,
  start: "2026-12-01",
  end_exclusive: "2026-12-11",
  basis: "account_activity",
  currency: null,
  include_pending: false,
};
const usd = (amount_minor: string) => ({
  amount_minor,
  currency: "USD" as const,
  currency_exponent: 2 as const,
});
function data(query = q): TodayAnalyticsData {
  const envelope = {
    scope_key: proof,
    authority_revision: proof,
    revision: proof,
    evaluated_at: instant,
    rule_version: "synthetic-test",
  };
  const metric = {
    metric_id: "cash",
    observed: usd("9007199254740993"),
    complete: null,
    status: "not_ready",
    known_accounts: 1,
    eligible_accounts: 2,
    missing_account_ids: [A],
    observation_ids: [],
    warnings: [],
    missing_requirements: ["stale_balance_observation"],
  };
  // Explicit synthetic fixture, not a transport fallback or financial calculation.
  const value = {
    balances: {
      ...envelope,
      accounts_truncated: false,
      reconciliation: [],
      report: {
        request: {
          evaluated_at: instant,
          history_start: null,
          history_end_exclusive: null,
        },
        groups: [
          {
            currency: "USD",
            currency_exponent: 2,
            workspace_id: W,
            account_ids: [A],
            cash_current: metric,
            cash_available: { ...metric, observed: null },
            liabilities: { ...metric, observed: usd("1200") },
            net_position: { ...metric, observed: null },
            debt_overpayment: null,
            warnings: [],
          },
        ],
        workspace_groups: [],
        accounts: [],
        rule_version: "test",
      },
    },
    spending: {
      ...envelope,
      source_revision: proof,
      report: {
        request: {
          ...query,
          period: "month",
          purpose_workspaces: null,
          purposes: null,
        },
        groups: [],
        rule_version: "test",
      },
    },
    cashflow: {
      ...envelope,
      source_revision: proof,
      income: {
        request: {
          ...query,
          period: "month",
          purpose_workspaces: null,
          purposes: null,
        },
        groups: [],
        rule_version: "test",
      },
      cash: {
        request: {
          start: query.start,
          end_exclusive: query.end_exclusive,
          period: "month",
        },
        groups: [],
        rule_version: "test",
      },
    },
    plans: [],
    insights: { items: [], next_cursor: null },
  } as TodayAnalyticsData;
  if (query.currency === "EUR") value.balances.report.groups = [];
  return value;
}
function liquidity(): Liquidity {
  const path = {
    estimate: usd("0"),
    reserve_shortfall: usd("20000"),
    nominal_cash_shortfall: usd("10000"),
    minimum_cash: usd("-10000"),
    minimum_headroom: usd("-20000"),
    minimum_headroom_date: "2026-12-13",
    ending_cash: usd("-10000"),
    daily_allowance: usd("0"),
    income_assumptions: [],
  };
  return {
    plan_id: P,
    report: {
      inputs: {
        workspace_id: W,
        account_ids: [A],
        currency: "USD",
        currency_exponent: 2,
        start: "2026-12-10",
        end_exclusive: "2026-12-21",
        reserves: [],
        coverage: {
          accounts: true,
          obligations: true,
          essential_spending: true,
        },
      },
      metric_id: "safe_to_spend_estimate",
      readiness: "ready",
      primary: path,
      conditional: {
        ...path,
        estimate: usd("40000"),
        ending_cash: usd("90000"),
        income_assumptions: [[P, "2026-12-11", usd("100000")]],
      },
      starting_cash: usd("50000"),
      reserve: usd("10000"),
      missing_requirements: [],
      conditional_missing: [],
      observation_ids: [],
      included_commitments: [],
      excluded_accounts: [],
      pending_policy: "test",
      rule_version: "test",
    },
    metric_readiness: { missing_requirements: [] },
    warnings: [],
    scope_key: proof,
    authority_revision: proof,
    revision: proof,
    evaluated_at: instant,
  } as unknown as Liquidity;
}
const fixture = vi.hoisted(() => ({
  isolated: vi.fn(() => false),
  layout: vi.fn(),
  read: vi.fn(),
  liquidity: vi.fn(),
  deny: vi.fn(),
  current: () => true,
  presentationProof: null as (() => string | null) | null,
}));
const capturedPresentationProof = () => fixture.presentationProof?.() ?? null;
vi.mock("@/components/presentation-provider", async (original) => {
  const actual =
    await original<typeof import("@/components/presentation-provider")>();
  return {
    ...actual,
    usePresentationProof: (value: string | null | (() => string | null)) => {
      fixture.presentationProof =
        typeof value === "function" ? value : () => value;
      actual.usePresentationProof(value);
    },
  };
});
vi.mock("@/lib/dashboard-catalog", async (original) => ({
  ...(await original<object>()),
  isolatedCatalog: fixture.isolated,
  readLayout: fixture.layout,
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope: tenant,
    isCurrent: fixture.current,
    items: [context],
  }),
}));
vi.mock("@/lib/today-analytics", async (original) => ({
  ...(await original<object>()),
  readTodayAnalytics: fixture.read,
  readTodayLiquidity: fixture.liquidity,
}));

describe("Today transport and financial presentation", () => {
  it.each([123, 1.23, "NaN", "1.23", "01", "-0"])(
    "rejects non-exact Money %s",
    (amount_minor) => {
      expect(() =>
        validateAnalyticsWire({
          amount_minor,
          currency: "USD",
          currency_exponent: 2,
        }),
      ).toThrow();
    },
  );
  it("retains >2^53 exact server DTO identity, source revisions and canonical route across presentations", () => {
    const value = data();
    expect(validateTodayAnalytics(value, q, tenant)).toBe(value);
    const view = todayPresentationView(value, q, tenant, "/today?kept=1#cash");
    expect(view.data).toBe(value);
    expect(view.href).toBe("/today?kept=1#cash");
    expect(
      view.data.balances.report.groups[0].cash_current.observed?.amount_minor,
    ).toBe("9007199254740993");
    expect(
      todayPresentationView(value, { ...q, currency: "EUR" }, tenant, view.href)
        .authorityKey,
    ).not.toBe(view.authorityKey);
  });
  it.each(["authority", "dates", "plan", "account"])(
    "rejects %s from another source/context",
    (kind) => {
      const value = data();
      if (kind === "authority")
        value.spending.authority_revision = "b".repeat(64);
      if (kind === "dates") value.spending.report.request.start = "2020-01-01";
      if (kind === "plan")
        value.plans = [
          { tenant_id: W, owner_id: T, workspace_id: W, account_ids: [] },
        ] as unknown as TodayAnalyticsData["plans"];
      if (kind === "account")
        value.balances.report.accounts = [
          { workspace_id: P, account_id: A },
        ] as unknown as TodayAnalyticsData["balances"]["report"]["accounts"];
      expect(() => validateTodayAnalytics(value, q, tenant)).toThrow();
    },
  );
  it("shows stale/current-only observations separately from unknown available cash and debt", () => {
    render(<TodayMetricCards data={data()} />);
    expect(screen.getByText("90071992547409.93 USD")).toBeVisible();
    expect(screen.getByText("Available cash")).toBeVisible();
    expect(screen.getAllByText("Unknown")).toHaveLength(4);
    expect(
      screen.getAllByText("Source observations are out of date."),
    ).toHaveLength(4);
    expect(screen.getByText("Liabilities")).toBeVisible();
    expect(screen.queryByText("0.00 USD")).toBeNull();
  });
  it("keeps actual primary zero and reserve shortfall separate from dated conditional future income", async () => {
    render(<TodayLiquidityCard value={liquidity()} />);
    expect(screen.getByText("0.00 USD", { exact: true })).toBeVisible();
    expect(screen.getByText("200.00 USD", { exact: true })).toBeVisible();
    expect(screen.getByText(/excludes all future income/)).toBeVisible();
    await userEvent.click(
      screen.getByText(
        "Conditional scenario — includes confirmed future income",
      ),
    );
    expect(screen.getByText("400.00 USD", { exact: true })).toBeVisible();
    expect(
      screen.getByText(/Conditional ending cash: 900.00 USD/),
    ).toBeVisible();
    expect(screen.getByText(/2026-12-11: 1000.00 USD/)).toBeVisible();
  });
  it("withholds not-ready estimates and never replaces missing available cash by current cash", () => {
    const value = liquidity();
    value.report.readiness = "not_ready";
    value.report.primary = null;
    value.report.conditional = null;
    value.report.missing_requirements = ["available_balance_unknown"];
    render(<TodayLiquidityCard value={value} />);
    expect(screen.getByText("Estimate unavailable")).toBeVisible();
    expect(screen.queryByText("0.00 USD")).toBeNull();
    expect(
      screen.getByText("Available cash has not been established."),
    ).toBeVisible();
  });
});

function plannedData(): TodayAnalyticsData {
  const value = data();
  value.plans = [
    {
      id: P,
      revision: 1,
      current_evidence_revision: proof,
      inputs: liquidity().report.inputs,
      currency: "USD",
      effective_state: "confirmed",
    },
  ] as unknown as TodayAnalyticsData["plans"];
  return value;
}

describe("Today live controller", () => {
  it("freezes presentation on unsettled or failed selected liquidity and keys the actual response", async () => {
    fixture.presentationProof = null;
    fixture.read.mockReset().mockResolvedValue(plannedData());
    let first!: (value: Liquidity) => void;
    fixture.liquidity.mockReset().mockImplementationOnce(
      () =>
        new Promise<Liquidity>((resolve) => {
          first = resolve;
        }),
    );
    render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    await userEvent.selectOptions(
      await screen.findByLabelText("Saved plan"),
      P,
    );
    await waitFor(() => expect(fixture.liquidity).toHaveBeenCalledTimes(1));
    expect(capturedPresentationProof()).toBeNull();
    await act(async () => first(liquidity()));
    await screen.findByText("200.00 USD", { exact: true });
    const original = capturedPresentationProof();
    expect(original).toBeTypeOf("string");

    let refreshed!: (value: Liquidity) => void;
    fixture.liquidity.mockImplementationOnce(
      () =>
        new Promise<Liquidity>((resolve) => {
          refreshed = resolve;
        }),
    );
    fixture.read.mockResolvedValue(plannedData());
    await userEvent.click(
      screen.getByRole("button", { name: "Reload current analytics" }),
    );
    await waitFor(() => expect(fixture.liquidity).toHaveBeenCalledTimes(2));
    expect(capturedPresentationProof()).toBeNull();
    const changed = liquidity();
    changed.report.primary!.reserve_shortfall = usd("30000");
    changed.revision = "b".repeat(64);
    await act(async () => refreshed(changed));
    await screen.findByText("300.00 USD", { exact: true });
    const next = capturedPresentationProof();
    expect(next).toBeTypeOf("string");
    expect(next).not.toBe(original);

    fixture.liquidity.mockRejectedValueOnce(new WorkspaceError(503));
    fixture.read.mockResolvedValue(plannedData());
    await userEvent.click(
      screen.getByRole("button", { name: "Reload current analytics" }),
    );
    await waitFor(() => expect(fixture.liquidity).toHaveBeenCalledTimes(3));
    await screen.findByRole("alert");
    expect(capturedPresentationProof()).toBeNull();
  });
  it("coalesces focus and session checks while the same authorized query is still running", async () => {
    let finish!: (value: TodayAnalyticsData) => void;
    fixture.read.mockReset().mockImplementation(
      () =>
        new Promise<TodayAnalyticsData>((resolve) => {
          finish = resolve;
        }),
    );
    render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    await waitFor(() => expect(fixture.read).toHaveBeenCalledTimes(1));
    const signal = fixture.read.mock.calls[0][2] as AbortSignal;
    await act(async () => {
      window.dispatchEvent(new Event("focus"));
      window.dispatchEvent(new Event(SESSION_VERIFIED));
    });
    expect(fixture.read).toHaveBeenCalledTimes(1);
    expect(signal.aborted).toBe(false);
    await act(async () => finish(data()));
    fixture.read.mockResolvedValue(data());
    await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
    await waitFor(() => expect(fixture.read).toHaveBeenCalledTimes(2));
  });
  it("removes a saved-plan estimate when refresh no longer returns that plan", async () => {
    const initial = plannedData();
    fixture.read.mockReset().mockResolvedValue(initial);
    fixture.liquidity.mockReset().mockResolvedValue(liquidity());
    render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    await userEvent.selectOptions(
      await screen.findByLabelText("Saved plan"),
      P,
    );
    expect(
      await screen.findByText("200.00 USD", { exact: true }),
    ).toBeVisible();
    fixture.read.mockResolvedValue(data());
    await userEvent.click(
      screen.getByRole("button", { name: "Reload current analytics" }),
    );
    await screen.findByText(/No authorized plan matches/);
    expect(screen.queryByText("200.00 USD", { exact: true })).toBeNull();
    expect(screen.queryByText("0.00 USD", { exact: true })).toBeNull();
  });
  it.each(["unchanged", "plan", "evidence", "authority", "source"])(
    "keeps liquidity only for matching current revisions on %s refresh",
    async (change) => {
      fixture.read.mockReset().mockResolvedValue(plannedData());
      fixture.liquidity.mockReset().mockResolvedValueOnce(liquidity());
      render(
        <TodayAnalytics
          context={context}
          accounts={[]}
          hasMore={false}
          more={() => {}}
          onAccessLost={fixture.deny}
        />,
      );
      await userEvent.selectOptions(
        await screen.findByLabelText("Saved plan"),
        P,
      );
      const oldValue = await screen.findByText("200.00 USD", { exact: true });
      const next = plannedData();
      if (change === "plan") next.plans[0].revision = 2;
      if (change === "evidence")
        next.plans[0].current_evidence_revision = "b".repeat(64);
      if (change === "authority")
        next.balances.authority_revision = "b".repeat(64);
      if (change === "source") next.balances.revision = "b".repeat(64);
      let finish!: (value: Liquidity) => void;
      fixture.liquidity.mockImplementation(
        () =>
          new Promise((resolve) => {
            finish = resolve;
          }),
      );
      fixture.read.mockResolvedValue(next);
      await userEvent.click(
        screen.getByRole("button", { name: "Reload current analytics" }),
      );
      await waitFor(() => expect(fixture.liquidity).toHaveBeenCalledTimes(2));
      if (change === "unchanged")
        expect(screen.getByText("200.00 USD", { exact: true })).toBe(oldValue);
      else expect(screen.queryByText("200.00 USD", { exact: true })).toBeNull();
      const refreshed = liquidity();
      refreshed.report.primary!.reserve_shortfall = usd("30000");
      await act(async () => finish(refreshed));
      expect(
        await screen.findByText("300.00 USD", { exact: true }),
      ).toBeVisible();
    },
  );
  it("rejects a late liquidity reply after its plan disappears", async () => {
    fixture.read.mockReset().mockResolvedValue(plannedData());
    let finish!: (value: Liquidity) => void;
    fixture.liquidity.mockReset().mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    await userEvent.selectOptions(
      await screen.findByLabelText("Saved plan"),
      P,
    );
    await waitFor(() => expect(finish).toBeTypeOf("function"));
    fixture.read.mockResolvedValue(data());
    await userEvent.click(
      screen.getByRole("button", { name: "Reload current analytics" }),
    );
    await screen.findByText(/No authorized plan matches/);
    await act(async () => finish(liquidity()));
    expect(screen.queryByText("200.00 USD", { exact: true })).toBeNull();
    expect(screen.queryByText("0.00 USD", { exact: true })).toBeNull();
    expect(
      screen.queryByText("Checking current plan and cash evidence…"),
    ).toBeNull();
  });
  it("applies explicit filters, keeps healthy refresh DOM/drafts and removes values on denial", async () => {
    fixture.read
      .mockReset()
      .mockImplementation(async (_tenant, query) => data(query));
    const renderView = render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    const value = await screen.findByText("90071992547409.93 USD");
    await userEvent.selectOptions(
      screen.getByLabelText("Reporting currency"),
      "EUR",
    );
    expect(fixture.read).toHaveBeenCalledTimes(1);
    await act(async () => window.dispatchEvent(new Event("focus")));
    await waitFor(() => expect(fixture.read).toHaveBeenCalledTimes(2));
    expect(screen.getByText("90071992547409.93 USD")).toBe(value);
    expect(screen.getByLabelText("Reporting currency")).toHaveValue("EUR");
    await userEvent.click(
      screen.getByRole("button", { name: "Apply report selection" }),
    );
    await waitFor(() =>
      expect(fixture.read.mock.calls.at(-1)?.[1].currency).toBe("EUR"),
    );
    fixture.read.mockRejectedValue(new WorkspaceError(404));
    await userEvent.click(
      screen.getByRole("button", { name: "Reload current analytics" }),
    );
    await waitFor(() => expect(fixture.deny).toHaveBeenCalled());
    expect(screen.queryByText("90071992547409.93 USD")).toBeNull();
    renderView.unmount();
  });
  it("ignores late financial replies after unmounting the previous context", async () => {
    let finish!: (value: TodayAnalyticsData) => void;
    fixture.read.mockReset().mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    const view = render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    await waitFor(() => expect(finish).toBeTypeOf("function"));
    view.unmount();
    await act(async () => finish(data()));
    expect(screen.queryByText("90071992547409.93 USD")).toBeNull();
  });
});

it("uses only the effective layout, suppresses disabled reads and keeps active filters when the order changes", async () => {
  fixture.isolated.mockReturnValue(true);
  fixture.read.mockReset().mockResolvedValue(plannedData());
  fixture.layout
    .mockResolvedValueOnce({
      analytics_enabled: false,
      effective: null,
      fallback: true,
      revision: 0,
    })
    .mockResolvedValue({
      analytics_enabled: true,
      revision: 1,
      fallback: false,
      effective: {
        density: "compact",
        template: "custom",
        widgets: [
          { key: "insights", visible: true },
          { key: "financial_metrics", visible: true },
          { key: "safe_to_spend", visible: false },
        ],
      },
    });
  try {
    const { container } = render(
      <TodayAnalytics
        context={context}
        accounts={[]}
        hasMore={false}
        more={() => {}}
        onAccessLost={fixture.deny}
      />,
    );
    await screen.findByText("Analytics are unavailable for this organization.");
    expect(fixture.read).not.toHaveBeenCalled();
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
    await screen.findByText("Insights & review");
    expect(screen.queryByLabelText("Saved plan")).toBeNull();
    const widgets = () =>
      Array.from(container.querySelectorAll("[data-widget]"), (node) =>
        node.getAttribute("data-widget"),
      );
    expect(widgets()).toEqual(["insights", "financial_metrics"]);
    const filters = container.querySelector(".today-filters");
    expect(filters).toBeTruthy();
    expect(container.querySelector(".today-analytics")).toHaveAttribute(
      "data-density",
      "compact",
    );
    const { builtIn } = await import("@/lib/dashboard-catalog");
    fixture.layout.mockResolvedValue({
      analytics_enabled: true,
      revision: 2,
      effective: builtIn,
      fallback: true,
    });
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
    await screen.findByLabelText("Saved plan");
    expect(widgets()).toEqual([
      "financial_metrics",
      "safe_to_spend",
      "insights",
    ]);
    expect(container.querySelector(".today-filters")).toBe(filters);
  } finally {
    fixture.isolated.mockReturnValue(false);
  }
});
