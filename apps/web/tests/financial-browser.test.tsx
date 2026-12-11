import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { FinancialBrowser } from "@/components/financial-browser";
import { TransactionInspector } from "@/components/transaction-inspector";
import { FinancialTransaction } from "@/components/financial-transaction";
import { amountMinor, amountText, exactMoney } from "@/lib/financial";
import { SESSION_VERIFIED } from "@/lib/session-events";

const f = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  current: true,
  selected: "source",
}));
const tenant = {
  tenant: "tenant",
  actor: "actor",
  tenantVersion: 1,
  membershipVersion: 1,
  sessionGeneration: "a".repeat(64),
};
const current = () => f.current;
const scope = {
  tenant_id: "tenant",
  mode: "workspace" as const,
  workspace_ids: ["source"],
};
const businessScope = { ...scope, workspace_ids: ["business"] };
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope: tenant,
    scope: f.selected === "source" ? scope : businessScope,
    status: "ready",
    isCurrent: current,
    items: [
      { id: "source", name: "Personal", type: "personal" },
      { id: "business", name: "Business", type: "business" },
    ],
  }),
}));
vi.mock("@/lib/workspaces", async (original) => ({
  ...(await original<object>()),
  workspaceApi: () => ({ GET: f.get, POST: f.post }),
  csrfHeaders: async () => ({ "X-CSRF-Token": "synthetic" }),
}));
const catalogue = {
  version: 1,
  categories: [
    { code: "uncategorized", parent: "activity", label: "Uncategorized" },
    { code: "expenses.equipment", parent: "expenses", label: "Equipment" },
  ],
};
const money = {
  amount_minor: "-9007199254740993",
  currency: "USD" as const,
  currency_exponent: 2 as const,
};
const record = () => ({
  transaction: {
    tenant_id: "tenant",
    id: "transaction",
    account_id: "account",
    source_workspace_id: "source",
    source_revision: 1,
    allocation_revision: 0,
    classification_revision: 0,
    allocation_state: "unresolved" as const,
    amount: money,
    source_amount: money,
    source_sign: "debit_negative" as const,
    transaction_date: "2026-12-07",
    status: "posted" as const,
    merchant_name: "Synthetic store",
    provider_category: null,
    classification: null,
    active_allocations: null,
  },
  category: {
    code: "uncategorized",
    label: "Uncategorized",
    state: "unknown",
    source: "unknown",
    confirmed: false,
    needs_review: true,
    reason: null,
    source_alignment: "unknown",
  },
  category_revision: 0,
  purpose: {
    purpose: "unknown",
    confirmed: false,
    needs_review: true,
    review_state: "candidate",
    reasons: [],
    review_revision: 0,
    input_token: "a".repeat(64),
  },
  enrichment_access: "available" as const,
});
const ok = (data: unknown) => ({ data, response: { status: 200 } });
beforeEach(() => {
  f.current = true;
  f.selected = "source";
  f.get.mockReset();
  f.post.mockReset();
  f.get.mockImplementation(async (path: string) =>
    ok(
      path.endsWith("/categories")
        ? catalogue
        : path.endsWith("/history")
          ? { tenant_id: "tenant", items: [], has_more: false, offset: 0 }
          : path.endsWith("/{identity}")
            ? record()
            : {
                tenant_id: "tenant",
                items: [record()],
                next_cursor: null,
                scanned: 1,
                coverage: "bounded_local_window",
                provider_calls: 0,
              },
    ),
  );
});

it("formats integer minor units beyond Number precision without rounding", () => {
  expect(exactMoney("-9007199254740993", "USD", 2)).toBe(
    "−90071992547409.93 USD",
  );
  expect(exactMoney("0", "EUR", 2)).toBe("0.00 EUR");
});

it("loads the standalone transaction controls under its keyed scope", async () => {
  render(<FinancialTransaction identity="transaction" />);
  expect(await screen.findByLabelText("Internal category")).toBeEnabled();
  expect(screen.getByRole("heading", { name: "Transaction" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Save purpose" })).toBeEnabled();
});

it("parses decimal form input exactly and rejects rounding or scientific notation", () => {
  expect(amountText("-9007199254740993", 2)).toBe("-90071992547409.93");
  expect(amountMinor("-90071992547409.93", 2)).toBe("-9007199254740993");
  expect(amountMinor("0.1", 2)).toBe("10");
  for (const input of ["0.001", "1e3", "NaN", "Infinity", " 1.00", "01.20"])
    expect(() => amountMinor(input, 2)).toThrow();
});

it("rejecting a suggestion never submits an allocation draft", async () => {
  f.post.mockResolvedValue({ response: { status: 422 } });
  const user = userEvent.setup();
  render(
    <TransactionInspector
      identity="transaction"
      catalogue={catalogue}
      onSaved={() => {}}
    />,
  );
  await user.click(
    await screen.findByLabelText("Update allocations with this purpose"),
  );
  await user.clear(screen.getByLabelText("Allocation amount 1 (USD)"));
  await user.type(screen.getByLabelText("Allocation amount 1 (USD)"), "-0.01");
  await user.click(
    screen.getByRole("button", { name: "Reject review suggestion" }),
  );
  await waitFor(() => expect(f.post).toHaveBeenCalledOnce());
  expect(f.post.mock.calls[0][1].body).toMatchObject({
    state: "rejected",
    entries: null,
  });
});

it("sends filters to the server and follows empty-window continuation", async () => {
  const user = userEvent.setup();
  f.get.mockImplementation(
    async (
      path: string,
      options: { params?: { query?: { cursor?: string; search?: string } } },
    ) => {
      if (path.endsWith("/categories")) return ok(catalogue);
      return ok({
        tenant_id: "tenant",
        items: [],
        next_cursor: options.params?.query?.cursor ? null : "cursor-1",
        scanned: 25,
        coverage: "bounded_local_window",
        provider_calls: 0,
      });
    },
  );
  render(<FinancialBrowser />);
  expect(
    await screen.findByText("No matching transactions in this window."),
  ).toBeVisible();
  await user.type(screen.getByLabelText("Merchant search"), "100%_literal");
  await user.click(screen.getByRole("button", { name: "Apply filters" }));
  await waitFor(() =>
    expect(f.get).toHaveBeenCalledWith(
      "/api/v1/financial/transactions",
      expect.objectContaining({
        params: {
          query: expect.objectContaining({ search: "100%_literal", limit: 25 }),
        },
      }),
    ),
  );
  await user.click(await screen.findByRole("button", { name: "Next window" }));
  await waitFor(() =>
    expect(f.get).toHaveBeenCalledWith(
      "/api/v1/financial/transactions",
      expect.objectContaining({
        params: {
          query: expect.objectContaining({
            cursor: "cursor-1",
            search: "100%_literal",
          }),
        },
      }),
    ),
  );
  expect(f.post).not.toHaveBeenCalled();
});

it("keeps a category draft on 409 and sends only its independent revision fence", async () => {
  f.post.mockResolvedValue({ response: { status: 409 } });
  const user = userEvent.setup();
  render(
    <TransactionInspector
      identity="transaction"
      catalogue={catalogue}
      onSaved={() => {}}
    />,
  );
  await user.selectOptions(
    await screen.findByLabelText("Internal category"),
    "expenses.equipment",
  );
  await user.click(screen.getByRole("button", { name: "Save category" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Your draft was kept",
  );
  expect(screen.getByLabelText("Internal category")).toHaveValue(
    "expenses.equipment",
  );
  expect(f.post).toHaveBeenCalledTimes(1);
  const body = f.post.mock.calls[0][1].body;
  expect(Object.keys(body).sort()).toEqual([
    "category_code",
    "category_revision",
    "classification_revision",
    "request_id",
    "source_revision",
  ]);
  expect(body).toMatchObject({
    source_revision: 1,
    category_revision: 0,
    classification_revision: 0,
  });
  await user.click(screen.getByRole("button", { name: "Cancel category" }));
  expect(screen.getByLabelText("Internal category")).toHaveValue(
    "uncategorized",
  );
});

it("retains draft DOM on a verified refresh, warns on changed inputs and clears on denial", async () => {
  const user = userEvent.setup();
  const denied = vi.fn();
  render(
    <TransactionInspector
      identity="transaction"
      catalogue={catalogue}
      onSaved={() => {}}
      onDenied={denied}
    />,
  );
  const category = await screen.findByLabelText("Internal category");
  await user.selectOptions(category, "expenses.equipment");
  let calls = f.get.mock.calls.length;
  act(() => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() => expect(f.get.mock.calls.length).toBe(calls + 2));
  expect(screen.getByLabelText("Internal category")).toBe(category);
  expect(category).toHaveValue("expenses.equipment");
  f.get.mockImplementation(async (path: string) =>
    ok(
      path.endsWith("/history")
        ? { tenant_id: "tenant", items: [], has_more: false, offset: 0 }
        : { ...record(), category_revision: 1 },
    ),
  );
  calls = f.get.mock.calls.length;
  act(() => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() => expect(f.get.mock.calls.length).toBe(calls + 2));
  expect(await screen.findByText(/The loaded inputs changed/)).toBeVisible();
  expect(category).toHaveValue("expenses.equipment");
  f.get.mockResolvedValue({ response: { status: 404 } });
  act(() => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  expect(await screen.findByRole("alert")).toHaveTextContent("unavailable");
  expect(screen.queryByLabelText("Internal category")).not.toBeInTheDocument();
  expect(denied).toHaveBeenCalledOnce();
});

it("submits purpose and exact allocations together; cancel never writes", async () => {
  f.post.mockResolvedValue({ response: { status: 422 } });
  const user = userEvent.setup();
  render(
    <TransactionInspector
      identity="transaction"
      catalogue={catalogue}
      onSaved={() => {}}
    />,
  );
  await user.click(
    await screen.findByLabelText("Update allocations with this purpose"),
  );
  expect(screen.getByLabelText("Allocation amount 1 (USD)")).toHaveValue(
    "-90071992547409.93",
  );
  await user.selectOptions(
    screen.getByLabelText("Transaction purpose"),
    "personal",
  );
  await user.click(screen.getByRole("button", { name: "Save purpose" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("exactly match");
  expect(f.post.mock.calls[0][1].body).toMatchObject({
    input_token: "a".repeat(64),
    review_revision: 0,
    purpose: "personal",
    entries: [{ workspace_id: "source", purpose: "personal", amount: money }],
  });
  await user.click(screen.getByRole("button", { name: "Cancel purpose" }));
  expect(f.post).toHaveBeenCalledTimes(1);
  expect(screen.getByLabelText("Transaction purpose")).toHaveValue("unknown");
});

it("discards late history after a workspace switch", async () => {
  let resolve: (value: unknown) => void = () => {};
  const old = new Promise((done) => {
    resolve = done;
  });
  f.get.mockImplementation(
    (
      path: string,
      options: { params?: { query?: { workspace_id?: string[] } } },
    ) => {
      if (path.endsWith("/categories")) return Promise.resolve(ok(catalogue));
      if (options.params?.query?.workspace_id?.[0] === "source") return old;
      return Promise.resolve(
        ok({
          tenant_id: "tenant",
          items: [],
          next_cursor: null,
          scanned: 0,
          coverage: "bounded_local_window",
          provider_calls: 0,
        }),
      );
    },
  );
  const view = render(<FinancialBrowser />);
  await waitFor(() => expect(f.get).toHaveBeenCalled());
  f.selected = "business";
  view.rerender(<FinancialBrowser />);
  expect(
    await screen.findByText("No matching transactions in this window."),
  ).toBeVisible();
  resolve(
    ok({
      tenant_id: "tenant",
      items: [record()],
      next_cursor: null,
      scanned: 1,
      coverage: "bounded_local_window",
      provider_calls: 0,
    }),
  );
  await waitFor(() =>
    expect(
      within(screen.getByRole("table")).queryByText("Synthetic store"),
    ).not.toBeInTheDocument(),
  );
});
