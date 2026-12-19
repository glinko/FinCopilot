import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import {
  UnderstandDashboard,
  UnderstandReportView,
} from "@/components/understand-dashboard";
import { UnderstandRecipientChart } from "@/components/understand-recipient";
import type { RecipientDashboardData } from "@/lib/context-dashboard";
import { WorkspaceError } from "@/lib/workspaces";
import {
  PresentationProvider,
  PresentationSwitcher,
} from "@/components/presentation-provider";
import type { PresentationPreference } from "@/lib/presentation";
import {
  ACCOUNT,
  PROOF,
  PURCHASE,
  REFUND,
  WORKSPACE,
  evidence,
  money,
  query,
  report,
  scope,
  tenant,
  trends,
  workspace,
} from "./understand-fixtures";
import type { UnderstandTrends } from "@/lib/understand";

const calls = vi.hoisted(() => ({
  read: vi.fn(),
  evidence: vi.fn(),
  trends: vi.fn(),
}));
vi.mock("@/lib/understand", async (original) => ({
  ...(await original<typeof import("@/lib/understand")>()),
  readUnderstand: calls.read,
  readUnderstandEvidence: calls.evidence,
  readUnderstandTrends: calls.trends,
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => state,
}));
vi.mock("@/components/financial-browser", () => ({
  FinancialBrowser: () => <p>Existing server-paginated history browser</p>,
}));
function current() {
  return true;
}
let state = {
  tenantScope: tenant,
  isCurrent: current,
  items: [workspace],
  scope,
  status: "ready",
};
beforeEach(() => {
  state = {
    tenantScope: tenant,
    isCurrent: current,
    items: [workspace],
    scope,
    status: "ready",
  };
  calls.read.mockReset().mockImplementation(async (_tenant, q) => report(q));
  calls.evidence
    .mockReset()
    .mockImplementation(async (_tenant, _q, _report, ids) => evidence(ids));
  calls.trends.mockReset().mockImplementation(async (_tenant, request) => {
    const value = trends();
    value.report.periods.current = {
      start: request.query.start,
      end_exclusive: request.query.end_exclusive,
    };
    value.report.periods.previous = {
      start: request.previous_start,
      end_exclusive: request.previous_end_exclusive,
    };
    value.previous_query = {
      ...request.query,
      start: request.previous_start,
      end_exclusive: request.previous_end_exclusive,
      account_ids: request.query.account_ids ?? [ACCOUNT],
    };
    return value;
  });
});

it("renders one canonical cashflow read as chart and exact accessible table", async () => {
  render(<UnderstandDashboard />);
  const chart = await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  expect(within(chart).getByText("120.00 USD")).toBeVisible();
  const table = screen.getByRole("table", {
    name: "Exact category spending values · USD",
  });
  expect(within(table).getByText("150.00 USD")).toBeVisible();
  expect(within(table).getByText("30.00 USD")).toBeVisible();
  expect(within(table).getByText("120.00 USD")).toBeVisible();
  expect(
    screen.getByRole("region", { name: "category spending table · USD" }),
  ).toHaveAttribute("tabindex", "0");
  expect(
    screen.getByRole("region", { name: "Cash movement table · USD" }),
  ).toHaveAttribute("tabindex", "0");
  expect(calls.read).toHaveBeenCalledTimes(1);
  expect(calls.evidence).not.toHaveBeenCalled();
  expect(calls.trends).not.toHaveBeenCalled();
});
it("keyboard chart drill-down carries server-issued contribution IDs and keeps bankfacts separate", async () => {
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  const chart = await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  const button = within(chart).getByRole("button", { name: "food" });
  button.focus();
  await user.keyboard("{Enter}");
  const panel = await screen.findByRole("region", {
    name: "food · Contribution evidence",
  });
  expect((await within(panel).findAllByText("−500.00 USD"))[0]).toBeVisible();
  expect(
    within(panel).getByText("Authoritative observed report amount:", {
      exact: false,
    }),
  ).toHaveTextContent("120.00 USD");
  expect(within(panel).getAllByText("Bank/source facts")).toHaveLength(2);
  expect(
    within(panel).getAllByText("Interpretation & provenance"),
  ).toHaveLength(2);
  expect(calls.evidence.mock.calls[0][3]).toEqual([PURCHASE, REFUND]);
  expect(calls.evidence.mock.calls[0][2].source_revision).toBe(
    report().source_revision,
  );
  await user.click(
    within(panel).getByRole("button", { name: "Close evidence" }),
  );
  expect(button).toHaveFocus();
});
it("table and chart select the identical bucket and source proof", async () => {
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  const table = await screen.findByRole("table", {
    name: "Exact category spending values · USD",
  });
  await user.click(within(table).getByRole("button", { name: "food" }));
  await waitFor(() => expect(calls.evidence).toHaveBeenCalledTimes(1));
  expect(calls.evidence.mock.calls[0][3]).toEqual([PURCHASE, REFUND]);
});
it("clears the entire report after stale or denied selected evidence", async () => {
  calls.evidence.mockRejectedValue(new WorkspaceError(409));
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  const chart = await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(within(chart).getByRole("button", { name: "food" }));
  await screen.findByRole("alert");
  expect(
    screen.queryByRole("group", { name: "Observed category spending · USD" }),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole("region", { name: "food · Contribution evidence" }),
  ).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Reload report" })).toBeVisible();
});
it("new filters hide previous-scope values before the next response", async () => {
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  let release!: (value: ReturnType<typeof report>) => void;
  calls.read.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        release = resolve;
      }),
  );
  await user.selectOptions(screen.getByLabelText("Currency"), "EUR");
  await user.click(
    screen.getByRole("button", { name: "Apply report filters" }),
  );
  expect(
    screen.queryByRole("group", { name: "Observed category spending · USD" }),
  ).not.toBeInTheDocument();
  await act(async () => {
    const value = report();
    value.income.groups = [];
    value.cash.groups = [];
    release(value);
  });
  expect(
    await screen.findByText(
      "No observations in this authorized reporting window.",
      { exact: false },
    ),
  ).toBeVisible();
});
it("a denied refresh cannot retain earlier financial facts", async () => {
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  calls.read.mockRejectedValueOnce(new WorkspaceError(404));
  act(() => window.dispatchEvent(new Event("focus")));
  await screen.findByRole("alert");
  expect(
    screen.queryByRole("table", {
      name: "Exact category spending values · USD",
    }),
  ).not.toBeInTheDocument();
});
it("comparison explains zero baseline without inventing relative growth", async () => {
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(screen.getByRole("button", { name: "Compare periods" }));
  const table = await screen.findByRole("table", {
    name: "Period changes · USD",
  });
  expect(
    screen.getByRole("region", { name: "Period comparison table · USD" }),
  ).toHaveAttribute("tabindex", "0");
  expect(within(table).getByText("Undefined")).toBeVisible();
  expect(within(table).getByText("0.00 USD")).toBeVisible();
  expect(within(table).getByText("Comparable")).toBeVisible();
  expect(calls.trends).toHaveBeenCalledTimes(1);
});
it("unknown history comparisons remain not comparable with observed changes qualified", async () => {
  calls.trends.mockImplementation(async () => {
    const value = trends();
    const metric = value.report.groups[0].metrics[0];
    metric.comparable = false;
    metric.absolute_change = null;
    metric.warnings = ["history_coverage_unknown"];
    return value;
  });
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(screen.getByRole("button", { name: "Compare periods" }));
  const table = await screen.findByRole("table", {
    name: "Period changes · USD",
  });
  expect(within(table).getByText("Not comparable")).toBeVisible();
  expect(within(table).getByText("Unknown")).toBeVisible();
  expect(within(table).getByText("Undefined")).toBeVisible();
});
it("history reuses server-paginated browser instead of filtering report IDs", async () => {
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(
    screen.getByRole("button", { name: "Search stored history" }),
  );
  expect(
    screen.getByText("Existing server-paginated history browser"),
  ).toBeVisible();
  expect(
    screen.queryByRole("group", { name: "Observed category spending · USD" }),
  ).not.toBeInTheDocument();
});
it("source access failure exposes only the separate granted entry route", () => {
  state = {
    ...state,
    items: [
      { ...workspace, role: "Accountant" } as unknown as typeof workspace,
    ],
  };
  render(<UnderstandDashboard />);
  expect(
    screen.getByRole("link", { name: "Open granted business entries" }),
  ).toHaveAttribute("href", "/business-shares");
  expect(calls.read).not.toHaveBeenCalled();
});
it("empty or unavailable spending never becomes a zero chart", () => {
  const value = report();
  value.income.groups[0].spending = null;
  render(
    <UnderstandReportView
      data={value}
      query={query}
      onEvidenceInvalid={() => {}}
    />,
  );
  expect(screen.getByText("Spending unavailable")).toBeVisible();
  expect(
    screen.queryByRole("group", { name: "Observed category spending · USD" }),
  ).not.toBeInTheDocument();
});
it("recipient chart uses only minimized same-revision groups and links to the permitted entry", async () => {
  const user = userEvent.setup();
  const data: RecipientDashboardData["data"] = {
    status: "ready",
    reason: null,
    metric: "granted_business_expenses_v1",
    coverage: "selected_grants_only",
    revision: PROOF,
    items: [
      {
        id: PURCHASE,
        business_id: WORKSPACE,
        amount_minor: "-12000",
        currency: "USD",
        currency_exponent: 2,
        date: "2026-12-03",
        merchant: "Synthetic Café",
        purpose: "business",
      },
      {
        id: REFUND,
        business_id: WORKSPACE,
        amount_minor: "-3000",
        currency: "USD",
        currency_exponent: 2,
        date: "2026-12-03",
        merchant: "Synthetic Café",
        purpose: "business",
      },
    ],
    totals: [{ business_id: WORKSPACE, ...money("15000"), count: 2 }],
    groups: [
      {
        business_id: WORKSPACE,
        ...money("15000"),
        count: 2,
        date: "2026-12-03",
        merchant: "Synthetic Café",
      },
    ],
  };
  render(<UnderstandRecipientChart data={data} />);
  const chart = screen.getByRole("group", {
    name: "Granted portions chart · USD",
  });
  expect(within(chart).getByText("150.00 USD")).toBeVisible();
  await user.click(
    within(chart).getByRole("button", { name: "2026-12-03 · Synthetic Café" }),
  );
  expect(screen.getAllByRole("link")).toHaveLength(2);
  expect(screen.getAllByRole("link")[0]).toHaveAttribute(
    "href",
    `/business-shares/${PURCHASE}`,
  );
  expect(calls.read).not.toHaveBeenCalled();
  expect(screen.queryByText(ACCOUNT)).not.toBeInTheDocument();
});

it.each([404, 409])(
  "held %s evidence failure never commits a child denial beside old chart facts",
  async (status) => {
    let reject!: (error: unknown) => void;
    calls.evidence.mockImplementationOnce(
      () =>
        new Promise((_resolve, fail) => {
          reject = fail;
        }),
    );
    const user = userEvent.setup();
    const rendered = render(<UnderstandDashboard />);
    const chart = await screen.findByRole("group", {
      name: "Observed category spending · USD",
    });
    await user.click(within(chart).getByRole("button", { name: "food" }));
    await screen.findByRole("region", { name: "food · Contribution evidence" });
    const invalidCommits: boolean[] = [];
    const observer = new MutationObserver(() => {
      if (
        rendered.container.textContent?.includes(
          "Source evidence changed or became unavailable.",
        )
      )
        invalidCommits.push(
          !!screen.queryByRole("group", {
            name: "Observed category spending · USD",
          }),
        );
    });
    observer.observe(rendered.container, {
      subtree: true,
      childList: true,
      characterData: true,
    });
    await act(async () => reject(new WorkspaceError(status)));
    await screen.findByRole("alert");
    observer.disconnect();
    expect(invalidCommits).not.toContain(true);
    expect(
      screen.queryByRole("group", { name: "Observed category spending · USD" }),
    ).not.toBeInTheDocument();
  },
);

function presentationGateway(mode: "CLASSIC" | "MODERN" = "CLASSIC") {
  let preference: PresentationPreference = {
    principal_id: tenant.actor,
    choice: null,
    revision: 0,
    updated_at: null,
    default_mode: mode,
    effective_mode: mode,
    modern_available: true,
    fallback_reason: null,
    rollout_revision: 1,
    contract_version: "presentation-v1",
  };
  return {
    read: vi.fn(async () => preference),
    write: vi.fn(
      async (
        _previous: PresentationPreference,
        choice: "CLASSIC" | "MODERN" | null,
      ) => {
        preference = {
          ...preference,
          choice,
          revision: preference.revision + 1,
          effective_mode: choice ?? "CLASSIC",
        };
        return preference;
      },
    ),
  };
}

it("pending comparison selection preserves applied copy and supports presentation Cancel and Discard", async () => {
  const user = userEvent.setup(),
    gateway = presentationGateway();
  render(
    <PresentationProvider gateway={gateway}>
      <PresentationSwitcher />
      <UnderstandDashboard />
    </PresentationProvider>,
  );
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(screen.getByRole("button", { name: "Compare periods" }));
  await screen.findByRole("table", { name: "Period changes · USD" });
  await user.selectOptions(
    screen.getByLabelText("Comparison"),
    "month_to_date",
  );
  expect(
    screen.queryByText("Uses the common elapsed calendar days;", {
      exact: false,
    }),
  ).not.toBeInTheDocument();
  await user.selectOptions(screen.getByLabelText("View"), "MODERN");
  const dialog = await screen.findByRole("dialog");
  expect(within(dialog).getByText("Comparison period")).toBeVisible();
  await user.click(
    within(dialog).getByRole("button", { name: "Cancel switching" }),
  );
  expect(screen.getByLabelText("Comparison")).toHaveValue("month_to_date");
  expect(gateway.write).not.toHaveBeenCalled();
  await user.selectOptions(screen.getByLabelText("View"), "MODERN");
  await user.click(
    within(await screen.findByRole("dialog")).getByRole("button", {
      name: "Discard edits and switch",
    }),
  );
  await waitFor(() => expect(gateway.write).toHaveBeenCalledTimes(1));
  expect(screen.getByLabelText("Comparison")).toHaveValue("previous_period");
  expect(calls.trends).toHaveBeenCalledTimes(1);
});

it("saving comparison draft applies a new verified read before another presentation attempt", async () => {
  const user = userEvent.setup(),
    gateway = presentationGateway();
  render(
    <PresentationProvider gateway={gateway}>
      <PresentationSwitcher />
      <UnderstandDashboard />
    </PresentationProvider>,
  );
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(screen.getByRole("button", { name: "Compare periods" }));
  await screen.findByRole("table", { name: "Period changes · USD" });
  await user.selectOptions(
    screen.getByLabelText("Comparison"),
    "month_to_date",
  );
  await user.selectOptions(screen.getByLabelText("View"), "MODERN");
  await user.click(
    within(await screen.findByRole("dialog")).getByRole("button", {
      name: "Save edits first",
    }),
  );
  await waitFor(() => expect(calls.trends).toHaveBeenCalledTimes(2));
  expect(
    await screen.findByText("Uses the common elapsed calendar days;", {
      exact: false,
    }),
  ).toBeVisible();
  expect(gateway.write).not.toHaveBeenCalled();
});

function enableComparisonEvidence() {
  const original = calls.trends.getMockImplementation()!;
  calls.trends.mockImplementation(async (...args) => {
    const value = (await original(...args)) as UnderstandTrends;
    value.current_revision = "e".repeat(64);
    value.previous_revision = "f".repeat(64);
    const metric = value.report.groups[0].metrics[0];
    metric.previous_ids = [REFUND];
    metric.previous_observed = money("8000");
    metric.warnings = [];
    value.report.groups[0].contributors = [
      {
        dimension: "merchant",
        key: "Synthetic Café",
        change: { ...metric, current_ids: [PURCHASE] },
      },
    ];
    return value;
  });
}

it("comparison metric and contributor drill-down replay their frozen current and exact prior source frames", async () => {
  enableComparisonEvidence();
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(screen.getByRole("button", { name: "Compare periods" }));
  const table = await screen.findByRole("table", {
    name: "Period changes · USD",
  });
  await user.click(
    within(table).getByRole("button", {
      name: "View current net spending evidence",
    }),
  );
  await screen.findByRole("region", {
    name: "Current net spending · Contribution evidence",
  });
  await waitFor(() => expect(calls.evidence).toHaveBeenCalledTimes(1));
  const current = calls.evidence.mock.calls[0];
  expect(current[1].start).toBe(calls.trends.mock.calls[0][1].query.start);
  expect(current[2].source_revision).toBe(trends().current_source_revision);
  expect(current[2].source_revision).not.toBe("e".repeat(64));
  expect(current[3]).toEqual([PURCHASE, REFUND]);
  await user.click(screen.getByRole("button", { name: "Close evidence" }));
  await user.click(
    within(table).getByRole("button", {
      name: "View previous net spending evidence",
    }),
  );
  await screen.findByRole("region", {
    name: "Previous net spending · Contribution evidence",
  });
  await waitFor(() => expect(calls.evidence).toHaveBeenCalledTimes(2));
  const previous = calls.evidence.mock.calls[1];
  expect(previous[1].start).toBe(calls.trends.mock.calls[0][1].previous_start);
  expect(previous[1].end_exclusive).toBe(
    calls.trends.mock.calls[0][1].previous_end_exclusive,
  );
  expect(previous[1].account_ids).toEqual([ACCOUNT]);
  expect(previous[2].scope_key).toBe(trends().previous_scope_key);
  expect(previous[2].source_revision).toBe(trends().previous_source_revision);
  expect(previous[2].source_revision).not.toBe("f".repeat(64));
  expect(previous[3]).toEqual([REFUND]);
  await user.click(screen.getByRole("button", { name: "Close evidence" }));
  await user.click(
    screen.getByText("Merchant and category contributions to changes"),
  );
  await user.click(
    screen.getByRole("button", {
      name: "View current merchant Synthetic Café evidence",
    }),
  );
  await waitFor(() => expect(calls.evidence).toHaveBeenCalledTimes(3));
  expect(calls.evidence.mock.calls[2][3]).toEqual([PURCHASE]);
  await user.click(screen.getByRole("button", { name: "Close evidence" }));
  await user.click(
    screen.getByRole("button", {
      name: "View previous merchant Synthetic Café evidence",
    }),
  );
  await waitFor(() => expect(calls.evidence).toHaveBeenCalledTimes(4));
  expect(calls.evidence.mock.calls[3][2].source_revision).toBe(
    trends().previous_source_revision,
  );
  expect(calls.evidence.mock.calls[3][3]).toEqual([REFUND]);
  expect(calls.trends).toHaveBeenCalledTimes(1);
  expect(calls.read).toHaveBeenCalledTimes(1);
});

it("a held prior evidence409 fences both comparison periods and retry cannot restore the denied result", async () => {
  enableComparisonEvidence();
  let reject!: (error: unknown) => void;
  calls.evidence.mockImplementationOnce(
    () =>
      new Promise((_resolve, fail) => {
        reject = fail;
      }),
  );
  const user = userEvent.setup();
  render(<UnderstandDashboard />);
  await screen.findByRole("group", {
    name: "Observed category spending · USD",
  });
  await user.click(screen.getByRole("button", { name: "Compare periods" }));
  const table = await screen.findByRole("table", {
    name: "Period changes · USD",
  });
  await user.click(
    within(table).getByRole("button", {
      name: "View previous net spending evidence",
    }),
  );
  await screen.findByRole("region", {
    name: "Previous net spending · Contribution evidence",
  });
  await act(async () => reject(new WorkspaceError(409)));
  await screen.findByRole("alert");
  expect(
    screen.queryByRole("table", { name: "Period changes · USD" }),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole("region", {
      name: "Previous net spending · Contribution evidence",
    }),
  ).not.toBeInTheDocument();
  let recover!: (value: UnderstandTrends) => void;
  calls.trends.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        recover = resolve;
      }),
  );
  await user.click(screen.getByRole("button", { name: "Retry comparison" }));
  expect(
    screen.queryByRole("table", { name: "Period changes · USD" }),
  ).not.toBeInTheDocument();
  await act(async () => recover(trends()));
  await screen.findByRole("table", { name: "Period changes · USD" });
});

it.each(["CLASSIC", "MODERN"] as const)(
  "%s exposes equivalent chart and table evidence by keyboard and removes stale values",
  async (mode) => {
    const user = userEvent.setup();
    render(
      <PresentationProvider gateway={presentationGateway(mode)}>
        <PresentationSwitcher />
        <UnderstandDashboard />
      </PresentationProvider>,
    );
    const selector = screen.getByRole("combobox", { name: "View" });
    await waitFor(() => expect(selector).toBeEnabled());
    expect(selector).toHaveValue(mode);
    const chart = await screen.findByRole("group", {
      name: "Observed category spending · USD",
    });
    const table = screen.getByRole("table", {
      name: "Exact category spending values · USD",
    });
    const scroll = screen.getByRole("region", {
      name: "category spending table · USD",
    });
    const row = within(table).getByRole("rowheader", { name: "food" });
    expect(row).toHaveAttribute("scope", "row");
    for (const label of ["Gross purchases", "Refunds", "Net", "Transactions"]) {
      expect(
        within(table).getByRole("columnheader", { name: label }),
      ).toHaveAttribute("scope", "col");
    }
    const exact = within(table).getByRole("row", { name: /food/ });
    expect(
      within(exact).getByRole("cell", { name: "120.00 USD" }),
    ).toBeVisible();
    expect(within(chart).getByText("120.00 USD")).toBeVisible();
    const trigger = within(chart).getByRole("button", { name: "food" });
    trigger.focus();
    for (const [index, button] of [
      trigger,
      within(row).getByRole("button", { name: "food" }),
    ].entries()) {
      if (index === 1) {
        scroll.focus();
        await user.tab();
      }
      expect(button).toHaveFocus();
      await user.keyboard("{Enter}");
      const panel = await screen.findByRole("region", {
        name: "food · Contribution evidence",
      });
      const heading = within(panel).getByRole("heading", {
        name: "food · Contribution evidence",
      });
      await waitFor(() => expect(heading).toHaveFocus());
      await waitFor(() => expect(panel).toHaveAttribute("aria-busy", "false"));
      expect(calls.evidence.mock.calls[index][3]).toEqual([PURCHASE, REFUND]);
      expect(calls.evidence.mock.calls[index][2].source_revision).toBe(
        report().source_revision,
      );
      await user.tab();
      expect(
        within(panel).getByRole("button", { name: "Close evidence" }),
      ).toHaveFocus();
      await user.keyboard("{Enter}");
      expect(button).toHaveFocus();
    }
    calls.evidence.mockRejectedValueOnce(new WorkspaceError(409));
    await user.keyboard("{Enter}");
    const alert = await screen.findByRole("alert");
    expect(
      within(alert).getByRole("button", { name: "Reload report" }),
    ).toBeEnabled();
    expect(table).not.toBeInTheDocument();
    expect(chart).not.toBeInTheDocument();
    expect(screen.queryByText("120.00 USD")).not.toBeInTheDocument();
  },
);
