import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import {
  ReviewInbox,
  ReviewRecurring,
  ReviewRelationships,
} from "@/components/review-inbox";
import {
  PresentationProvider,
  PresentationSwitcher,
} from "@/components/presentation-provider";
import { WorkspaceError } from "@/lib/workspaces";
import {
  tenant,
  workspace,
  query,
  series,
  relationship,
  HASH,
} from "./review-fixtures";
const f = vi.hoisted(() => ({
  recurring: vi.fn(),
  detail: vi.fn(),
  refresh: vi.fn(),
  writeSeries: vi.fn(),
  relationships: vi.fn(),
  writeRelationship: vi.fn(),
  transactions: vi.fn(),
  propose: vi.fn(),
  current: true,
  role: "Owner",
  mode: "workspace",
  denied: vi.fn(),
  legacy: [] as {
    denied?: () => void;
    changed?: (workspaceId: string) => void;
  }[],
  legacyText: "Existing protected transaction review",
}));
vi.mock("@/lib/review-inbox", async (original) => ({
  ...(await original<object>()),
  readReviewSeries: f.recurring,
  readReviewSeriesDetail: f.detail,
  refreshReviewSeries: f.refresh,
  writeReviewSeries: f.writeSeries,
  readReviewRelationships: f.relationships,
  writeReviewRelationship: f.writeRelationship,
  readReviewTransactions: f.transactions,
  proposeReviewRelationship: f.propose,
}));
const current = () => f.current;
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    items: [{ ...workspace, role: f.role }],
    scope: {
      tenant_id: tenant.tenant,
      workspace_ids: [workspace.id],
      mode: f.mode,
    },
    tenantScope: tenant,
    status: "ready",
    isCurrent: current,
  }),
}));
vi.mock("@/components/financial-browser", () => ({
  FinancialBrowser: ({
    onDenied,
    onChanged,
  }: {
    onDenied?: () => void;
    onChanged?: (workspaceId: string) => void;
  }) => {
    f.legacy.push({ denied: onDenied, changed: onChanged });
    return <div>{f.legacyText}</div>;
  },
}));
vi.mock("@/components/review-commitments", () => ({
  ReviewCommitments: () => <div>Existing commitment editor</div>,
}));
const context = { tenant, workspace, query, current, denied: f.denied };
beforeEach(() => {
  vi.clearAllMocks();
  f.current = true;
  f.role = "Owner";
  f.mode = "workspace";
  f.legacy = [];
  f.legacyText = "Existing protected transaction review";
  f.recurring.mockResolvedValue({ items: [series()], next_cursor: null });
  f.detail.mockResolvedValue({
    series: series(),
    history: {
      items: [
        { revision: 1, state: "inferred", recorded_at: "2026-12-11T12:00:00Z" },
      ],
      next_revision: null,
      coverage: "current_authorized",
    },
  });
  f.relationships.mockResolvedValue({
    items: [relationship()],
    next_cursor: null,
    coverage: "bounded_local_window",
    scope_key: HASH,
    authority_revision: HASH,
  });
  f.transactions.mockResolvedValue([]);
  f.refresh.mockResolvedValue({ items: [series()], truncated: false });
  f.writeSeries.mockResolvedValue({
    ...series(),
    revision: 2,
    state: "confirmed",
  });
  f.writeRelationship.mockResolvedValue({
    ...relationship(),
    revision: 2,
    state: "confirmed",
  });
});
it("requires current Owner source rights instead of widening a granted business entry", () => {
  f.role = "Accountant";
  render(<ReviewInbox />);
  expect(
    screen.getByRole("heading", { name: "No Owner review context" }),
  ).toBeVisible();
  expect(
    screen.queryByText("Existing protected transaction review"),
  ).not.toBeInTheDocument();
  expect(f.recurring).not.toHaveBeenCalled();
  expect(f.relationships).not.toHaveBeenCalled();
});
it("keeps review sections on the same tree and uses an explicit workspace for Unified mutations", async () => {
  f.mode = "unified";
  render(<ReviewInbox />);
  expect(
    screen.getByRole("navigation", { name: "Review sections" }),
  ).toBeVisible();
  expect(
    screen.getByRole("combobox", { name: /Review workspace/ }),
  ).toHaveValue(workspace.id);
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
  expect(
    screen.getByText("Existing protected transaction review"),
  ).toBeVisible();
  expect(screen.getByText("Existing commitment editor")).toBeVisible();
});
it("does not detect or confirm recurrence by merely opening the stored list", async () => {
  render(<ReviewRecurring context={context} />);
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
  expect(f.refresh).not.toHaveBeenCalled();
  expect(f.writeSeries).not.toHaveBeenCalled();
  expect(f.detail).not.toHaveBeenCalled();
});
it("shows exact observed evidence and persists only an explicitly confirmed recurring decision", async () => {
  const user = userEvent.setup();
  render(<ReviewRecurring context={context} />);
  await user.click(
    await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    }),
  );
  const region = await screen.findByRole("region", {
    name: "Recurring evidence and decision",
  });
  expect(
    within(region).getByText("90071992547409.93 USD to 90071992547409.93 USD"),
  ).toBeVisible();
  const save = within(region).getByRole("button", {
    name: "Save recurring decision",
  });
  expect(save).toBeDisabled();
  await user.click(
    within(region).getByRole("checkbox", {
      name: /I confirm this recurring decision/,
    }),
  );
  await user.click(save);
  await waitFor(() => expect(f.writeSeries).toHaveBeenCalledOnce());
  expect(f.writeSeries.mock.calls[0][3]).toMatchObject({
    state: "confirmed",
    confirmed: true,
    amount_minor: null,
  });
});
it("revokes form confirmation when the proposed recurring details change", async () => {
  const user = userEvent.setup();
  render(<ReviewRecurring context={context} />);
  await user.click(
    await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    }),
  );
  await user.click(
    await screen.findByRole("checkbox", {
      name: /I confirm this recurring decision/,
    }),
  );
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Recurring decision" }),
    "dismissed",
  );
  expect(
    screen.getByRole("button", { name: "Save recurring decision" }),
  ).toBeDisabled();
  expect(f.writeSeries).not.toHaveBeenCalled();
});
it("keeps a conflicted recurring draft and forbids an automatic replay", async () => {
  f.writeSeries.mockRejectedValue(new WorkspaceError(409));
  const user = userEvent.setup();
  render(<ReviewRecurring context={context} />);
  await user.click(
    await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    }),
  );
  const amount = await screen.findByRole("textbox", {
    name: "Amount override (USD)",
  });
  await user.type(amount, "12.34");
  await user.click(
    screen.getByRole("checkbox", { name: /I confirm this recurring decision/ }),
  );
  await user.click(
    screen.getByRole("button", { name: "Save recurring decision" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Your draft was kept",
  );
  expect(amount).toHaveValue("12.34");
  expect(
    screen.getByRole("button", { name: "Save recurring decision" }),
  ).toBeDisabled();
  expect(f.writeSeries).toHaveBeenCalledOnce();
});
it("requires explicit local refresh before reviewing captured recurring evidence", async () => {
  const row = series();
  if ("merchant" in row.candidate)
    row.candidate.delivery = "captured_requires_refresh";
  f.detail.mockResolvedValue({
    series: row,
    history: {
      items: [],
      next_revision: null,
      coverage: "captured_requires_refresh",
    },
  });
  const user = userEvent.setup();
  render(<ReviewRecurring context={context} />);
  await user.click(
    await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    }),
  );
  expect(
    await screen.findByText(/stored evidence needs a local refresh/),
  ).toBeVisible();
  expect(
    screen.getByRole("option", { name: "Confirm recurring pattern" }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", { name: "Save recurring decision" }),
  ).toBeDisabled();
  await user.click(
    screen.getByRole("button", { name: "Refresh local recurring evidence" }),
  );
  await waitFor(() => expect(f.refresh).toHaveBeenCalledOnce());
  expect(f.writeSeries).not.toHaveBeenCalled();
});
it("shows a relationship as a candidate and requires an explicit confirm decision", async () => {
  const user = userEvent.setup();
  render(<ReviewRelationships context={context} />);
  await user.click(
    await screen.findByRole("button", { name: "Review relationship 1" }),
  );
  expect(
    screen.getByRole("combobox", { name: "Relationship decision" }),
  ).toHaveValue("rejected");
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Relationship decision" }),
    "confirmed",
  );
  await user.click(
    screen.getByRole("checkbox", {
      name: "I reviewed the source facts and confirm this decision.",
    }),
  );
  await user.click(
    screen.getByRole("button", { name: "Save relationship decision" }),
  );
  await waitFor(() => expect(f.writeRelationship).toHaveBeenCalledOnce());
  expect(f.writeRelationship.mock.calls[0][3]).toBe("confirmed");
  expect(f.writeRelationship.mock.calls[0][4]).toBe("9007199254740993");
});
it("can confirm after an explicit refresh even though the later SQL read remains labelled captured", async () => {
  const row = series();
  if ("merchant" in row.candidate)
    row.candidate.delivery = "captured_requires_refresh";
  f.detail.mockResolvedValue({
    series: row,
    history: {
      items: [],
      next_revision: null,
      coverage: "captured_requires_refresh",
    },
  });
  f.refresh.mockResolvedValue({ items: [row], truncated: false });
  const user = userEvent.setup();
  render(<ReviewRecurring context={context} />);
  await user.click(
    await screen.findByRole("button", {
      name: "Refresh local recurring evidence",
    }),
  );
  await waitFor(() => expect(f.refresh).toHaveBeenCalledOnce());
  await user.click(
    await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    }),
  );
  const option = await screen.findByRole("option", {
    name: "Confirm recurring pattern",
  });
  expect(option).toBeEnabled();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Recurring decision" }),
    "confirmed",
  );
  await user.click(
    screen.getByRole("checkbox", { name: /I confirm this recurring decision/ }),
  );
  await user.click(
    screen.getByRole("button", { name: "Save recurring decision" }),
  );
  await waitFor(() => expect(f.writeSeries).toHaveBeenCalledOnce());
});
it("permits explicit dismissal of incompatible evidence without manufacturing a fresh detection", async () => {
  const row = series();
  row.candidate = { evidence_status: "incompatible", requires_refresh: true };
  f.detail.mockResolvedValue({
    series: row,
    history: {
      items: [],
      next_revision: null,
      coverage: "source_incompatible",
    },
  });
  const user = userEvent.setup();
  render(<ReviewRecurring context={context} />);
  await user.click(
    await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    }),
  );
  expect(
    await screen.findByRole("option", { name: "Confirm recurring pattern" }),
  ).toBeDisabled();
  expect(
    screen.getByRole("textbox", {
      name: "Amount override (stored currency unavailable)",
    }),
  ).toBeDisabled();
  await user.click(
    screen.getByRole("checkbox", { name: /I confirm this recurring decision/ }),
  );
  await user.click(
    screen.getByRole("button", { name: "Save recurring decision" }),
  );
  await waitFor(() => expect(f.writeSeries).toHaveBeenCalledOnce());
  expect(f.writeSeries.mock.calls[0][3].state).toBe("dismissed");
});
it("fences all Owner review siblings when the source picker loses access", async () => {
  f.transactions.mockRejectedValue(new WorkspaceError(404));
  const user = userEvent.setup();
  render(<ReviewInbox />);
  await user.click(
    await screen.findByRole("button", { name: "Suggest a relationship" }),
  );
  expect(
    await screen.findByRole("heading", { name: "Review access unavailable" }),
  ).toBeVisible();
  expect(
    screen.queryByText("Synthetic monthly service"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Existing commitment editor"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Existing protected transaction review"),
  ).not.toBeInTheDocument();
});
it("keeps a relationship draft but disables its proof after another confirmed review mutation", async () => {
  const user = userEvent.setup();
  render(<ReviewRelationships context={context} />);
  await user.click(
    await screen.findByRole("button", { name: "Review relationship 1" }),
  );
  const amount = screen.getByRole("textbox", { name: "Matched amount (USD)" });
  await user.clear(amount);
  await user.type(amount, "12.34");
  await act(async () => {
    window.dispatchEvent(
      new CustomEvent("fincopilot:review-changed", {
        detail: { tenant_id: tenant.tenant, workspace_id: workspace.id },
      }),
    );
  });
  expect(amount).toHaveValue("12.34");
  expect(amount).toBeDisabled();
  expect(
    screen.getByRole("button", { name: "Reload current relationship records" }),
  ).toBeVisible();
  expect(f.writeRelationship).not.toHaveBeenCalled();
});
it("keeps invalid matched amounts as a visible draft without calling a writer", async () => {
  const user = userEvent.setup();
  render(<ReviewRelationships context={context} />);
  await user.click(
    await screen.findByRole("button", { name: "Review relationship 1" }),
  );
  const amount = screen.getByRole("textbox", { name: "Matched amount (USD)" });
  await user.clear(amount);
  await user.type(amount, "0");
  await user.click(
    screen.getByRole("checkbox", {
      name: "I reviewed the source facts and confirm this decision.",
    }),
  );
  await user.click(
    screen.getByRole("button", { name: "Save relationship decision" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "positive matched amount",
  );
  expect(amount).toHaveValue("0");
  expect(f.writeRelationship).not.toHaveBeenCalled();
});
it("clears current review details after source authorization is denied", async () => {
  f.relationships.mockRejectedValue(new WorkspaceError(404));
  render(<ReviewInbox />);
  expect(
    await screen.findByRole("heading", { name: "Review access unavailable" }),
  ).toBeVisible();
  expect(
    screen.queryByText("Synthetic monthly service"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Existing commitment editor"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Existing protected transaction review"),
  ).not.toBeInTheDocument();
});
it("a legacy source denial clears transaction rows and every new review consumer", async () => {
  render(<ReviewInbox />);
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
  const denied = f.legacy.at(-1)?.denied;
  expect(denied).toBeTypeOf("function");
  await act(async () => denied?.());
  expect(
    screen.getByRole("heading", { name: "Review access unavailable" }),
  ).toBeVisible();
  expect(
    screen.queryByText("Existing protected transaction review"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Synthetic monthly service"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Existing commitment editor"),
  ).not.toBeInTheDocument();
});
it("an old global-scope denial callback cannot mask a newly selected scope", async () => {
  const view = render(<ReviewInbox />);
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
  const oldDenied = f.legacy.at(-1)?.denied;
  await act(async () => {
    f.mode = "unified";
    view.rerender(<ReviewInbox />);
  });
  expect(
    await screen.findByRole("combobox", { name: /Review workspace/ }),
  ).toBeVisible();
  await act(async () => oldDenied?.());
  expect(
    screen.queryByRole("heading", { name: "Review access unavailable" }),
  ).not.toBeInTheDocument();
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
});
it("recovery remounts a fresh read and late old rows or denial cannot restore or mask it", async () => {
  let oldResolve!: (value: unknown) => void,
    freshResolve!: (value: unknown) => void;
  f.recurring
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          oldResolve = resolve;
        }),
    )
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          freshResolve = resolve;
        }),
    );
  const user = userEvent.setup();
  render(<ReviewInbox />);
  await waitFor(() => expect(f.recurring).toHaveBeenCalledOnce());
  const oldDenied = f.legacy.at(-1)?.denied;
  await act(async () => oldDenied?.());
  f.legacyText = "Fresh transaction review loading";
  await user.click(
    screen.getByRole("button", { name: "Reload current review" }),
  );
  await waitFor(() => expect(f.recurring).toHaveBeenCalledTimes(2));
  await act(async () => {
    oldResolve({ items: [series()], next_cursor: null });
    oldDenied?.();
  });
  expect(
    screen.queryByText("Existing protected transaction review"),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByText("Synthetic monthly service"),
  ).not.toBeInTheDocument();
  expect(screen.getByText("Fresh transaction review loading")).toBeVisible();
  expect(
    screen.queryByRole("heading", { name: "Review access unavailable" }),
  ).not.toBeInTheDocument();
  const fresh = series();
  if ("merchant" in fresh.candidate)
    fresh.candidate.merchant = "Fresh monthly pattern";
  await act(async () => freshResolve({ items: [fresh], next_cursor: null }));
  expect(await screen.findByText("Fresh monthly pattern")).toBeVisible();
});
it("a confirmed legacy interpretation change notifies only its current workspace siblings", async () => {
  render(<ReviewInbox />);
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
  const changed = f.legacy.at(-1)?.changed;
  await act(async () => changed?.("ffffffff-ffff-4fff-8fff-ffffffffffff"));
  expect(
    screen.queryByRole("button", {
      name: "Reload current relationship records",
    }),
  ).not.toBeInTheDocument();
  await act(async () => changed?.(workspace.id));
  expect(
    screen.getByRole("button", { name: "Reload current relationship records" }),
  ).toBeVisible();
  expect(
    screen.getByRole("button", { name: "Reload current recurring records" }),
  ).toBeVisible();
});
it("removes the previous Owner context synchronously when current selection no longer authorizes it", async () => {
  const view = render(<ReviewInbox />);
  expect(await screen.findByText("Synthetic monthly service")).toBeVisible();
  await act(async () => {
    f.current = false;
    view.rerender(<ReviewInbox />);
  });
  expect(
    screen.getByRole("heading", { name: "No Owner review context" }),
  ).toBeVisible();
  expect(
    screen.queryByText("Synthetic monthly service"),
  ).not.toBeInTheDocument();
});
it("does not present an unavailable recurring source as an empty list", async () => {
  f.recurring.mockRejectedValue(new WorkspaceError(503));
  render(<ReviewRecurring context={context} />);
  expect(await screen.findByRole("alert")).toBeVisible();
  expect(
    screen.queryByText(/No stored recurring patterns/),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Retry recurring patterns" }),
  ).toBeVisible();
});

async function renderReviewMode(
  mode: "CLASSIC" | "MODERN",
  children: React.ReactNode,
) {
  const gateway = {
    read: vi.fn(async () => ({
      principal_id: tenant.actor,
      choice: null,
      revision: 0,
      updated_at: null,
      default_mode: mode,
      effective_mode: mode,
      modern_available: true,
      fallback_reason: null,
      rollout_revision: 1,
      contract_version: "presentation-v1" as const,
    })),
    write: vi.fn(),
  };
  render(
    <PresentationProvider gateway={gateway}>
      <PresentationSwitcher />
      {children}
    </PresentationProvider>,
  );
  const selector = screen.getByRole("combobox", { name: "View" });
  await waitFor(() => expect(selector).toBeEnabled());
  expect(selector).toHaveValue(mode);
}

it.each(["CLASSIC", "MODERN"] as const)(
  "%s names the recurring evidence and requires keyboard confirmation before save",
  async (mode) => {
    const user = userEvent.setup();
    await renderReviewMode(mode, <ReviewRecurring context={context} />);
    const trigger = await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
      expanded: false,
    });
    await user.tab();
    await user.tab();
    expect(trigger).toHaveFocus();
    await user.keyboard("{Enter}");
    const detail = await screen.findByRole("region", {
      name: "Recurring evidence and decision",
    });
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    const confirm = within(detail).getByRole("checkbox", {
      name: /I confirm this recurring decision/,
    });
    const save = within(detail).getByRole("button", {
      name: "Save recurring decision",
    });
    expect(save).toBeDisabled();
    for (let i = 0; i < 16 && document.activeElement !== confirm; i++)
      await user.tab();
    expect(confirm).toHaveFocus();
    await user.keyboard(" ");
    expect(confirm).toBeChecked();
    expect(f.writeSeries).not.toHaveBeenCalled();
    await user.tab();
    expect(save).toHaveFocus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(f.writeSeries).toHaveBeenCalledOnce());
  },
);

it.each(["CLASSIC", "MODERN"] as const)(
  "%s announces loading and failure before a keyboard retry returns a bounded empty window",
  async (mode) => {
    const user = userEvent.setup();
    let fail!: (reason: Error) => void;
    f.recurring
      .mockImplementationOnce(
        () =>
          new Promise((_, reject) => {
            fail = reject;
          }),
      )
      .mockResolvedValueOnce({ items: [], next_cursor: null });
    await renderReviewMode(mode, <ReviewRecurring context={context} />);
    const region = within(
      screen.getByRole("region", { name: "Recurring patterns" }),
    );
    expect(region.getByRole("status")).toHaveTextContent(
      "Loading stored recurring patterns",
    );
    await act(async () => fail(new WorkspaceError(503)));
    const alert = await region.findByRole("alert");
    expect(
      region.queryByText(/No stored recurring patterns/),
    ).not.toBeInTheDocument();
    await user.tab();
    await user.tab();
    expect(
      within(alert).getByRole("button", { name: "Retry recurring patterns" }),
    ).toHaveFocus();
    await user.keyboard("{Enter}");
    expect(
      await region.findByText(/No stored recurring patterns/),
    ).toBeVisible();
    expect(
      region.getByText(/recurring coverage is not established/),
    ).toBeVisible();
    expect(region.queryByRole("alert")).not.toBeInTheDocument();
    expect(f.writeSeries).not.toHaveBeenCalled();
  },
);

it.each(["CLASSIC", "MODERN"] as const)(
  "%s announces review revocation and removes focused private details",
  async (mode) => {
    const user = userEvent.setup();
    await renderReviewMode(mode, <ReviewInbox />);
    const trigger = await screen.findByRole("button", {
      name: "Review pattern Synthetic monthly service",
    });
    trigger.focus();
    await user.keyboard("{Enter}");
    const panel = await screen.findByRole("region", {
      name: "Recurring evidence and decision",
    });
    within(panel).getByRole("combobox", { name: "Recurring decision" }).focus();
    const denied = f.legacy.at(-1)!.denied!;
    act(() => denied());
    const alert = await screen.findByRole("alert");
    expect(
      within(alert).getByRole("heading", { name: "Review access unavailable" }),
    ).toBeVisible();
    expect(
      within(alert).getByRole("button", { name: "Reload current review" }),
    ).toBeEnabled();
    expect(panel).not.toBeInTheDocument();
    expect(trigger).not.toBeInTheDocument();
    expect(
      screen.queryByText("Synthetic monthly service"),
    ).not.toBeInTheDocument();
    expect(f.writeSeries).not.toHaveBeenCalled();
  },
);
