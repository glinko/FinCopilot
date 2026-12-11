import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import {
  FutureExplanation,
  FuturePlanning,
} from "@/components/future-planning";
import { FuturePlanEditor } from "@/components/future-plan-editor";
import type { PresentationEditor } from "@/components/presentation-provider";
import { WorkspaceError } from "@/lib/workspaces";
import {
  A,
  W,
  O,
  tenant,
  workspace,
  account,
  plan,
  result,
  usd,
} from "./future-fixtures";
const state = vi.hoisted(() => ({
  inventory: vi.fn(),
  read: vi.fn(),
  write: vi.fn(),
  context: null as unknown,
  draft: null as PresentationEditor | null,
  masked: false,
  masking: null as (() => void) | null,
}));
vi.mock("@/lib/future-planning", async (original) => ({
  ...(await original<object>()),
  readFutureInventory: state.inventory,
  readFutureResult: state.read,
  writeFuturePlan: state.write,
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => state.context,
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
    state.masking = listener;
    return () => {
      state.masking = null;
    };
  },
}));
const current = () => true;
const context = () => ({
  tenantScope: tenant,
  isCurrent: current,
  items: [workspace],
  scope: { tenant_id: tenant.tenant, mode: "workspace", workspace_ids: [W] },
  status: "ready",
});
const noAction = () => {};
beforeEach(() => {
  vi.clearAllMocks();
  state.context = context();
  state.masked = false;
  state.draft = null;
  state.inventory.mockResolvedValue({
    plans: [plan()],
    accounts: [account],
    accountsLimited: false,
  });
  state.read.mockResolvedValue(result());
});
it("renders a primary zero and200shortfall distinctly from conditional400 and dated1000 income", () => {
  render(<FutureExplanation value={result()} workspace={workspace} />);
  const primary = screen
    .getByRole("heading", { name: "Safe to Spend · baseline estimate" })
    .closest("section")!;
  expect(
    within(primary).getByText(
      "Primary estimate · excludes every future inflow",
    ),
  ).toBeVisible();
  expect(within(primary).getAllByText("0.00 USD")).toHaveLength(2);
  expect(within(primary).getByText("200.00 USD")).toBeVisible();
  const conditional = screen
    .getByRole("heading", { name: "Separate conditional result" })
    .closest("section")!;
  expect(within(conditional).getByText("400.00 USD")).toBeVisible();
  expect(within(conditional).getByText("900.00 USD")).toBeVisible();
  expect(
    within(conditional).getByText("2026-12-11 · 1000.00 USD"),
  ).toBeVisible();
});
it("renders ExampleA exact server742 estimate and67.45 daily average without a client calculation", () => {
  const value = result();
  value.liquidity.report.primary!.estimate = usd("74200");
  value.liquidity.report.primary!.daily_allowance = usd("6745");
  render(<FutureExplanation value={value} workspace={workspace} />);
  expect(screen.getByText("742.00 USD")).toBeVisible();
  expect(screen.getByText("67.45 USD")).toBeVisible();
});
it("keeps unavailable/null cash separate from a reliable available zero", () => {
  const value = result();
  value.liquidity.report.primary = null;
  value.liquidity.report.conditional = null;
  value.liquidity.report.starting_cash = null;
  value.liquidity.report.reserve = null;
  value.liquidity.report.readiness = "not_ready";
  value.liquidity.report.missing_requirements = ["available_cash_unverified"];
  const view = render(
    <FutureExplanation value={value} workspace={workspace} />,
  );
  expect(
    screen.getByRole("heading", { name: "Estimate unavailable" }),
  ).toBeVisible();
  expect(screen.queryByText("0.00 USD")).toBeNull();
  const ready = result();
  ready.liquidity.report.starting_cash = usd("0");
  view.rerender(<FutureExplanation value={ready} workspace={workspace} />);
  expect(
    screen.queryByRole("heading", { name: "Estimate unavailable" }),
  ).toBeNull();
  expect(screen.getAllByText("0.00 USD").length).toBeGreaterThan(0);
});
it("labels business cash as operating cash and never personal spending money", () => {
  render(
    <FutureExplanation
      value={result()}
      workspace={{ ...workspace, type: "business" }}
    />,
  );
  expect(
    screen.getByRole("heading", {
      name: "Estimated unallocated operating cash",
    }),
  ).toBeVisible();
  expect(screen.queryByRole("heading", { name: /Safe to Spend/ })).toBeNull();
});
it("shows unavailable calendar and partial source reasons instead of an empty-calendar success", () => {
  const value = result();
  value.calendar = null;
  value.calendarUnavailable = true;
  render(<FutureExplanation value={value} workspace={workspace} />);
  expect(
    screen.getByRole("heading", { name: "Calendar unavailable" }),
  ).toBeVisible();
  expect(screen.queryByRole("table")).toBeNull();
});
it("shows confirmed/settled/provenance states in an accessible calendar table", () => {
  const value = result();
  value.calendar!.prepared.calendar = [
    {
      occurrence: {
        id: O,
        account_id: A,
        amount: { minimum: usd("60000"), maximum: usd("60000") },
        due: { start: "2026-12-13", end: "2026-12-13" },
        kind: "bill",
        origin: "manual",
        series_id: null,
        state: "settled",
      },
      presentation: "settled",
    },
  ];
  value.calendar!.truncated = true;
  render(<FutureExplanation value={value} workspace={workspace} />);
  expect(screen.getByRole("table")).toBeVisible();
  expect(
    screen.getByRole("columnheader", { name: "Due window" }),
  ).toBeVisible();
  expect(screen.getByRole("cell", { name: "settled" })).toBeVisible();
  expect(screen.getByText(/Only a bounded part/)).toBeVisible();
});
it("narrows Unified planning to one workspace without displaying a combined spending balance", async () => {
  const ctx = context();
  state.context = {
    ...ctx,
    items: [
      workspace,
      { ...workspace, id: O, name: "Business test", type: "business" },
    ],
    scope: { ...ctx.scope, mode: "unified", workspace_ids: [W, O] },
  };
  state.inventory.mockImplementation(async (_tenant, ws) => ({
    plans: [],
    accounts: [{ ...account, source_workspace_id: ws.id }],
    accountsLimited: false,
  }));
  render(<FuturePlanning />);
  await screen.findByText(/No saved planning inputs/);
  expect(
    screen.getByText(/Unified does not create a combined spendable balance/),
  ).toBeVisible();
  await userEvent.selectOptions(screen.getByLabelText("Planning workspace"), O);
  await screen.findByRole("heading", { name: "Business test · planning" });
  expect(state.inventory.mock.calls.at(-1)?.[1].id).toBe(O);
  expect(state.read).not.toHaveBeenCalled();
});
it("removes parent plan selectors, source accounts, editor and all figures on child access denial", async () => {
  render(<FuturePlanning />);
  await screen.findByText("400.00 USD");
  await userEvent.click(
    screen.getByRole("button", { name: "Review or edit plan inputs" }),
  );
  expect(screen.getByText(/Selected synthetic checking/)).toBeVisible();
  state.read.mockRejectedValue(new WorkspaceError(404));
  await act(async () => window.dispatchEvent(new Event("focus")));
  await screen.findByRole("heading", { name: "Planning access unavailable" });
  expect(screen.queryByText("400.00 USD")).toBeNull();
  expect(screen.queryByLabelText("Saved plan")).toBeNull();
  expect(screen.queryByText(/Selected synthetic checking/)).toBeNull();
  expect(
    screen.queryByRole("form", { name: "Edit planning inputs" }),
  ).toBeNull();
});
it("keeps denied inventory hidden throughout a held explicit recovery reload", async () => {
  render(<FuturePlanning />);
  await screen.findByText("400.00 USD");
  state.read.mockRejectedValue(new WorkspaceError(404));
  await userEvent.click(
    screen.getByRole("button", { name: "Recheck current estimate" }),
  );
  await screen.findByRole("heading", { name: "Planning access unavailable" });
  let release!: (value: {
    plans: ReturnType<typeof plan>[];
    accounts: (typeof account)[];
    accountsLimited: boolean;
  }) => void;
  state.inventory.mockReturnValue(
    new Promise((resolve) => {
      release = resolve;
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Reload current plans" }),
  );
  await screen.findByText(
    "Loading current planning records and permitted cash accounts…",
  );
  expect(screen.queryByLabelText("Saved plan")).toBeNull();
  expect(screen.queryByText("400.00 USD")).toBeNull();
  expect(
    screen.queryByRole("button", { name: "Review or edit plan inputs" }),
  ).toBeNull();
  await act(async () =>
    release({ plans: [], accounts: [], accountsLimited: false }),
  );
  await screen.findByText(/No saved planning inputs/);
  expect(screen.queryByText("400.00 USD")).toBeNull();
});
it("rejects late old-workspace financial results after a scope change", async () => {
  let release!: (value: ReturnType<typeof result>) => void;
  state.read.mockReturnValue(
    new Promise((resolve) => {
      release = resolve;
    }),
  );
  const view = render(<FuturePlanning />);
  await waitFor(() => expect(state.read).toHaveBeenCalledTimes(1));
  const ctx = context();
  state.context = {
    ...ctx,
    items: [{ ...workspace, id: O, name: "New context" }],
    scope: { ...ctx.scope, workspace_ids: [O] },
  };
  state.inventory.mockResolvedValue({
    plans: [],
    accounts: [],
    accountsLimited: false,
  });
  view.rerender(<FuturePlanning />);
  await screen.findByText(/No saved planning inputs/);
  await act(async () => release(result()));
  expect(screen.queryByText("400.00 USD")).toBeNull();
  expect(
    screen.queryByRole("heading", { name: "Personal test · planning" }),
  ).toBeNull();
});
it("never invokes Owner planning for a recipient-only context", () => {
  state.context = { ...context(), items: [] };
  render(<FuturePlanning />);
  expect(
    screen.getByRole("heading", { name: "No Owner planning context" }),
  ).toBeVisible();
  expect(state.inventory).not.toHaveBeenCalled();
});
it("honors an explicit workspace selection after choosing a Unified planning workspace", async () => {
  const ctx = context();
  const business = {
    ...workspace,
    id: O,
    name: "Business test",
    type: "business",
  };
  state.context = {
    ...ctx,
    items: [workspace, business],
    scope: { ...ctx.scope, mode: "unified", workspace_ids: [W, O] },
  };
  state.inventory.mockResolvedValue({
    plans: [],
    accounts: [],
    accountsLimited: false,
  });
  const view = render(<FuturePlanning />);
  await screen.findByText(/No saved planning inputs/);
  await userEvent.selectOptions(screen.getByLabelText("Planning workspace"), O);
  await screen.findByRole("heading", { name: "Business test · planning" });
  state.context = ctx;
  view.rerender(<FuturePlanning />);
  await screen.findByRole("heading", { name: "Personal test · planning" });
  expect(
    screen.queryByRole("heading", { name: "Business test · planning" }),
  ).toBeNull();
});
function editor(
  overrides: Partial<Parameters<typeof FuturePlanEditor>[0]> = {},
) {
  return (
    <FuturePlanEditor
      workspace={workspace}
      tenant={tenant}
      accounts={[account]}
      plan={plan()}
      proof={() => "current-synthetic-proof"}
      current={current}
      saved={noAction}
      denied={noAction}
      {...overrides}
    />
  );
}
it("hides the superseded existing-plan estimate while post-save inventory is held", async () => {
  render(<FuturePlanning />);
  await screen.findByText("400.00 USD");
  await userEvent.click(
    screen.getByRole("button", { name: "Review or edit plan inputs" }),
  );
  const updated = { ...plan(), revision: 2 };
  state.write.mockResolvedValue(updated);
  let release!: (value: {
    plans: ReturnType<typeof plan>[];
    accounts: (typeof account)[];
    accountsLimited: boolean;
  }) => void;
  state.inventory.mockReturnValue(
    new Promise((resolve) => {
      release = resolve;
    }),
  );
  await userEvent.click(
    screen.getByLabelText(
      "I confirm these planning inputs and selected scope.",
    ),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Confirm and save planning inputs" }),
  );
  await screen.findByText(
    "Loading current planning records and permitted cash accounts…",
  );
  expect(screen.queryByLabelText("Saved plan")).toBeNull();
  expect(screen.queryByText("400.00 USD")).toBeNull();
  expect(
    screen.queryByRole("heading", {
      name: "Safe to Spend · baseline estimate",
    }),
  ).toBeNull();
  expect(state.read).toHaveBeenCalledTimes(1);
  const fresh = result();
  fresh.plan = updated;
  fresh.liquidity.report.primary!.estimate = usd("12345");
  fresh.liquidity.report.conditional = null;
  state.read.mockResolvedValue(fresh);
  await act(async () =>
    release({ plans: [updated], accounts: [account], accountsLimited: false }),
  );
  await screen.findByText("123.45 USD");
  expect(state.read.mock.calls.at(-1)?.[2].revision).toBe(2);
  expect(screen.queryByText("400.00 USD")).toBeNull();
});
it("uses fresh prepare/write only after explicit confirmation and preserves exact reserve inputs", async () => {
  const saved = vi.fn();
  state.write.mockResolvedValue({ ...plan(), revision: 2 });
  render(editor({ saved }));
  const button = screen.getByRole("button", {
    name: "Confirm and save planning inputs",
  });
  expect(button).toBeDisabled();
  await userEvent.click(
    screen.getByLabelText(
      "I confirm these planning inputs and selected scope.",
    ),
  );
  await userEvent.click(button);
  await waitFor(() => expect(saved).toHaveBeenCalledOnce());
  expect(state.write.mock.calls[0][2].reserves[0].amount.amount_minor).toBe(
    "10000",
  );
  expect(state.write.mock.calls[0][3].revision).toBe(1);
});
it("presentation save obeys form validity and cannot silently submit a previous valid reserve", async () => {
  render(editor());
  const input = screen.getByLabelText("Reserve 1 amount (USD)");
  await userEvent.clear(input);
  await userEvent.type(input, "-1");
  await userEvent.click(
    screen.getByLabelText(
      "I confirm these planning inputs and selected scope.",
    ),
  );
  expect(state.draft?.dirty()).toBe(true);
  await expect(state.draft?.save?.()).resolves.toBe(false);
  expect(state.write).not.toHaveBeenCalled();
  await userEvent.click(
    screen.getByRole("button", { name: "Discard input changes" }),
  );
  expect(input).toHaveValue("100.00");
  expect((input as HTMLInputElement).validity.valid).toBe(true);
});
it("retains editable valid state after an explicitly rejected invalid update", async () => {
  state.write.mockRejectedValue(new WorkspaceError(422));
  render(editor());
  await userEvent.click(
    screen.getByLabelText(
      "I confirm these planning inputs and selected scope.",
    ),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Confirm and save planning inputs" }),
  );
  await screen.findByRole("alert");
  expect(screen.getByLabelText("Reserve 1 amount (USD)")).not.toBeDisabled();
  expect(screen.getByLabelText("Reserve 1 amount (USD)")).toHaveValue("100.00");
});
it("keeps original CAS revision and draft when a background refresh changes the saved plan", async () => {
  const view = render(editor());
  const input = screen.getByLabelText("Reserve 1 amount (USD)");
  await userEvent.clear(input);
  await userEvent.type(input, "120");
  view.rerender(editor({ plan: { ...plan(), revision: 2 } }));
  expect(screen.getByRole("alert")).toHaveTextContent(
    "Your draft is preserved",
  );
  expect(input).toHaveValue("120");
  await userEvent.click(
    screen.getByLabelText(
      "I confirm these planning inputs and selected scope.",
    ),
  );
  expect(
    screen.getByRole("button", { name: "Confirm and save planning inputs" }),
  ).toBeDisabled();
  await expect(state.draft?.save?.()).resolves.toBe(false);
  expect(state.write).not.toHaveBeenCalled();
});
it("cancels a pending save permanently when verification masks access", async () => {
  const saved = vi.fn();
  let release!: (value: ReturnType<typeof plan>) => void;
  state.write.mockReturnValue(
    new Promise((resolve) => {
      release = resolve;
    }),
  );
  render(editor({ saved }));
  await userEvent.click(
    screen.getByLabelText(
      "I confirm these planning inputs and selected scope.",
    ),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Confirm and save planning inputs" }),
  );
  await act(async () => {
    state.masked = true;
    state.masking?.();
  });
  await act(async () => {
    state.masked = false;
    state.masking?.();
    release({ ...plan(), revision: 2 });
  });
  expect(saved).not.toHaveBeenCalled();
  expect(
    screen.getByRole("button", { name: "Confirm and save planning inputs" }),
  ).toBeDisabled();
  expect(state.write).toHaveBeenCalledTimes(1);
});
