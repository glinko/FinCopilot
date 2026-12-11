import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ReviewCommitments } from "@/components/review-commitments";
import type { PresentationEditor } from "@/components/presentation-provider";
import { WorkspaceError } from "@/lib/workspaces";
import { O, P, tenant, workspace, account, plan } from "./future-fixtures";
import {
  commitmentResult,
  occurrence,
  paymentPage,
  PAYMENT,
} from "./review-commitment-fixtures";
const state = vi.hoisted(() => ({
  inventory: vi.fn(),
  read: vi.fn(),
  series: vi.fn(),
  choices: vi.fn(),
  write: vi.fn(),
  settle: vi.fn(),
  current: true,
  masked: false,
  listeners: new Set<() => void>(),
  draft: null as PresentationEditor | null,
}));
vi.mock("@/lib/future-planning", async (original) => ({
  ...(await original<object>()),
  readFutureInventory: state.inventory,
}));
vi.mock("@/lib/review-commitments", async (original) => ({
  ...(await original<object>()),
  readCommitments: state.read,
  readCommitmentSeries: state.series,
  readSettlementChoices: state.choices,
  writeOccurrence: state.write,
  settleOccurrence: state.settle,
}));
vi.mock("@/components/presentation-provider", () => ({
  usePresentationProof: () => {},
  usePresentationDraft: (editor: PresentationEditor) => {
    state.draft = editor;
  },
}));
vi.mock("@/lib/session-fetch", () => ({
  getVerificationMasked: () => state.masked,
  subscribeVerificationMask: (listener: () => void) => {
    state.listeners.add(listener);
    return () => state.listeners.delete(listener);
  },
}));
const current = () => state.current;
const denied = vi.fn();
beforeEach(() => {
  vi.clearAllMocks();
  state.current = true;
  state.masked = false;
  state.listeners.clear();
  state.draft = null;
  state.inventory.mockResolvedValue({
    plans: [plan()],
    accounts: [account],
    accountsLimited: false,
  });
  state.read.mockResolvedValue(commitmentResult());
  state.series.mockResolvedValue({ items: [], next_cursor: null });
  state.choices.mockResolvedValue(paymentPage());
  state.write.mockResolvedValue({ ...occurrence(), revision: 2 });
  state.settle.mockResolvedValue({ ...occurrence(), revision: 2 });
});
function view() {
  return render(
    <ReviewCommitments
      tenant={tenant}
      workspace={workspace}
      current={current}
      denied={denied}
    />,
  );
}
async function open() {
  view();
  await userEvent.selectOptions(
    await screen.findByLabelText("Commitment plan"),
    P,
  );
  await screen.findByRole("heading", { name: "bill · confirmed" });
}
async function edit() {
  await open();
  await userEvent.click(
    screen.getByRole("button", { name: "Edit commitment" }),
  );
  await screen.findByLabelText("Minimum amount (USD)");
}
it("uses server calendar order and overdue qualification without inventing a reason for an omitted record", async () => {
  const value = commitmentResult();
  const outside = structuredClone(value.calendar.items[0]);
  outside.id = PAYMENT;
  outside.kind = "expected_income";
  outside.state = "dismissed";
  outside.effective_state = "dismissed";
  value.calendar.items.unshift(outside);
  value.calendar.prepared.calendar[0].presentation = "overdue_unmatched";
  state.read.mockResolvedValue(value);
  await open();
  const rows = screen.getAllByRole("heading", { level: 4 });
  expect(rows.map((row) => row.textContent)).toEqual([
    "bill · confirmed",
    "expected income · dismissed",
  ]);
  expect(screen.getByText("Calendar: overdue unmatched")).toBeVisible();
  expect(
    screen.getByText(
      /Not included in the current server calendar; this record is not shown as upcoming/,
    ),
  ).toBeVisible();
});
it("shows exact huge amount separately from an unknown date/amount and a pending payment", async () => {
  const value = commitmentResult();
  const item = structuredClone(value.calendar.items[0]);
  item.id = PAYMENT;
  item.amount = null;
  item.due = null;
  item.effective_state = "matched_pending";
  item.settlement_id = O;
  item.settlement = {
    transaction_id: O,
    source_revision: 2,
    status: "pending",
    cash_reflection: "unverified",
  };
  value.calendar.items.push(item);
  state.read.mockResolvedValue(value);
  await open();
  expect(
    screen.getByText(/90071992547409.93 USD to 90071992547409.93 USD/),
  ).toBeVisible();
  expect(screen.getByText("Due date unknown · Amount unknown")).toBeVisible();
  expect(
    screen.getByText(/Payment pending; cash reflection unverified/),
  ).toBeVisible();
  expect(screen.queryByText("0.00 USD")).not.toBeInTheDocument();
});
it("distinguishes empty plan inventory, unavailable calendar and partial calendar", async () => {
  state.inventory.mockResolvedValue({
    plans: [],
    accounts: [account],
    accountsLimited: false,
  });
  const first = view();
  expect(
    await screen.findByText(/No saved plan in this workspace/),
  ).toBeVisible();
  first.unmount();
  state.inventory.mockResolvedValue({
    plans: [plan()],
    accounts: [account],
    accountsLimited: false,
  });
  state.read.mockResolvedValue({ plan: plan(), calendar: null });
  view();
  await userEvent.selectOptions(
    await screen.findByLabelText("Commitment plan"),
    P,
  );
  expect(
    await screen.findByText(
      /Calendar unavailable. The server could not establish/,
    ),
  ).toBeVisible();
  expect(screen.queryByText(/No recorded commitments/)).not.toBeInTheDocument();
});
it("shows partial calendar and incomplete requirements without inventing complete future totals", async () => {
  const value = commitmentResult();
  value.calendar.truncated = true;
  value.calendar.prepared.readiness = "not_ready";
  value.calendar.prepared.missing_requirements = [
    "planning_occurrences_truncated",
  ];
  state.read.mockResolvedValue(value);
  await open();
  expect(screen.getByText(/Partial calendar/)).toBeVisible();
  expect(screen.getByText(/Planning inputs are incomplete/)).toBeVisible();
});
it("preserves a rejected edit draft and blocks replay after uncertain result", async () => {
  state.write.mockRejectedValue(new WorkspaceError(409));
  await edit();
  const minimum = screen.getByLabelText("Minimum amount (USD)");
  await userEvent.clear(minimum);
  await userEvent.type(minimum, "100.01");
  await userEvent.click(
    screen.getByRole("checkbox", { name: /I confirm this planning decision/ }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Save commitment" }),
  );
  expect(
    await screen.findByText(/The save result is unconfirmed/),
  ).toBeVisible();
  expect(minimum).toHaveValue("100.01");
  expect(
    screen.getByRole("button", { name: "Save commitment" }),
  ).toBeDisabled();
  await act(async () => {
    expect(await state.draft!.save!()).toBe(false);
  });
  expect(state.write).toHaveBeenCalledTimes(1);
  const before = state.inventory.mock.calls.length;
  let release!: (value: unknown) => void;
  state.inventory.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        release = resolve;
      }),
  );
  const discard = vi.spyOn(window, "confirm").mockReturnValue(true);
  await userEvent.click(screen.getByRole("button", { name: "Close draft" }));
  await waitFor(() =>
    expect(state.inventory.mock.calls.length).toBe(before + 1),
  );
  expect(
    screen.queryByRole("button", { name: "Add commitment" }),
  ).not.toBeInTheDocument();
  await act(async () =>
    release({ plans: [plan()], accounts: [account], accountsLimited: false }),
  );
  expect(
    await screen.findByRole("button", { name: "Add commitment" }),
  ).toBeVisible();
  expect(state.write).toHaveBeenCalledTimes(1);
  discard.mockRestore();
});
it("requires explicit confirmation again after changing an amount and registers a dirty protected draft", async () => {
  await edit();
  const checkbox = screen.getByRole("checkbox", {
    name: /I confirm this planning decision/,
  });
  await userEvent.click(checkbox);
  expect(checkbox).toBeChecked();
  await userEvent.clear(screen.getByLabelText("Minimum amount (USD)"));
  await userEvent.type(screen.getByLabelText("Minimum amount (USD)"), "50.01");
  expect(checkbox).not.toBeChecked();
  expect(state.draft!.dirty()).toBe(true);
  expect(
    screen.getByRole("button", { name: "Save commitment" }),
  ).toBeDisabled();
  expect(state.write).not.toHaveBeenCalled();
});
it("saves one explicitly confirmed exact planning record and reloads its canonical calendar", async () => {
  await edit();
  const initialReads = state.read.mock.calls.length;
  await userEvent.clear(screen.getByLabelText("Minimum amount (USD)"));
  await userEvent.type(screen.getByLabelText("Minimum amount (USD)"), "100.01");
  await userEvent.click(
    screen.getByRole("checkbox", { name: /I confirm this planning decision/ }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Save commitment" }),
  );
  expect(await screen.findByText(/Commitment decision saved/)).toBeVisible();
  await waitFor(() =>
    expect(state.read.mock.calls.length).toBeGreaterThan(initialReads),
  );
  expect(state.write).toHaveBeenCalledTimes(1);
  expect(state.write.mock.calls[0][3].amount.minimum.amount_minor).toBe(
    "10001",
  );
  expect(state.write.mock.calls[0][4].revision).toBe(1);
});
it("lets the user create unknown planning inputs without silently attesting amounts or due dates", async () => {
  await open();
  await userEvent.click(screen.getByRole("button", { name: "Add commitment" }));
  expect(screen.getByLabelText("Minimum amount (USD)")).toHaveValue("");
  expect(screen.getByLabelText("Earliest due date")).toHaveValue("");
  await userEvent.click(
    screen.getByRole("checkbox", { name: /I confirm this planning decision/ }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Save commitment" }),
  );
  await waitFor(() => expect(state.write).toHaveBeenCalledTimes(1));
  expect(state.write.mock.calls[0][3]).toMatchObject({
    amount: null,
    due: null,
    origin: "manual",
    series_id: null,
  });
});
it("shows expected income as conditional, never part of the primary estimate", async () => {
  await edit();
  await userEvent.selectOptions(
    screen.getByLabelText("Commitment kind"),
    "expected_income",
  );
  expect(
    screen.getByText(
      "Expected income remains conditional and never increases the primary estimate.",
    ),
  ).toBeVisible();
});
it("requires an explicit stored payment choice and sends the selected current record once", async () => {
  await open();
  await userEvent.click(
    screen.getByRole("button", { name: "Review payment link" }),
  );
  const select = await screen.findByLabelText("Stored payment");
  await waitFor(() =>
    expect(within(select).getAllByRole("option")).toHaveLength(2),
  );
  await userEvent.selectOptions(select, PAYMENT);
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: /I confirm this payment-link decision/,
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Save payment link" }),
  );
  await waitFor(() => expect(state.settle).toHaveBeenCalledTimes(1));
  expect(state.settle.mock.calls[0][4].transaction.source_revision).toBe(3);
});
it("clears old figures and editors when current read is denied rather than restoring cached plan", async () => {
  await open();
  state.read.mockRejectedValue(new WorkspaceError(404));
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(denied).toHaveBeenCalled());
  expect(screen.queryByText(/90071992547409.93/)).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Commitment plan")).not.toBeInTheDocument();
});
it("does not display a delayed calendar response after session masking", async () => {
  let resolve!: (value: ReturnType<typeof commitmentResult>) => void;
  state.read.mockImplementation(
    () =>
      new Promise((next) => {
        resolve = next;
      }),
  );
  view();
  await userEvent.selectOptions(
    await screen.findByLabelText("Commitment plan"),
    P,
  );
  await waitFor(() => expect(state.read).toHaveBeenCalled());
  await act(async () => {
    state.masked = true;
    for (const listener of state.listeners) listener();
    resolve(commitmentResult());
  });
  expect(screen.queryByText(/90071992547409.93/)).not.toBeInTheDocument();
  expect(
    screen.getByText("Loading current plans and commitments…"),
  ).toBeVisible();
});
it("keeps an in-flight save unconfirmed when verification changes and suppresses its late success", async () => {
  let resolve!: () => void;
  state.write.mockImplementation(
    () =>
      new Promise<void>((next) => {
        resolve = next;
      }),
  );
  await edit();
  await userEvent.clear(screen.getByLabelText("Minimum amount (USD)"));
  await userEvent.type(screen.getByLabelText("Minimum amount (USD)"), "100.01");
  await userEvent.click(
    screen.getByRole("checkbox", { name: /I confirm this planning decision/ }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Save commitment" }),
  );
  await waitFor(() => expect(state.write).toHaveBeenCalled());
  await act(async () => {
    state.masked = true;
    for (const listener of state.listeners) listener();
    resolve();
  });
  expect(
    screen.queryByText(/Commitment decision saved/),
  ).not.toBeInTheDocument();
  expect(
    screen.getByText(
      /Access is being verified. The save result is unconfirmed/,
    ),
  ).toBeVisible();
  expect(state.write).toHaveBeenCalledTimes(1);
});
