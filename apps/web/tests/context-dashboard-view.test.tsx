import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ContextDashboard } from "@/components/context-dashboard";
import { GrantedBusinessSummary } from "@/components/granted-business-summary";
import type {
  OwnerDashboardContext,
  OwnerDashboardData,
  RecipientDashboardData,
} from "@/lib/context-dashboard";
import type { TenantScope } from "@/lib/tenant-controller";
import type { BusinessProjection } from "@/lib/business-shares";
import { WorkspaceError } from "@/lib/workspaces";

const reads = vi.hoisted(() => ({ owner: vi.fn(), recipient: vi.fn() }));
vi.mock("@/lib/context-dashboard", async (original) => ({
  ...(await original<typeof import("@/lib/context-dashboard")>()),
  readOwnerDashboard: reads.owner,
  readRecipientDashboard: reads.recipient,
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({ tenantScope: tenant, isCurrent }),
}));
vi.mock("@/components/tenant-provider", () => ({
  useTenant: () => ({ controller }),
}));

const TENANT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const A = "20202020-2020-4020-8020-202020202020";
const B = "30303030-3030-4030-8030-303030303030";
const GRANT_A = "51515151-5151-4151-8151-515151515151";
const GRANT_B = "52525252-5252-4252-8252-525252525252";
const tenant: TenantScope = {
  tenant: TENANT,
  actor: "11111111-1111-4111-8111-111111111111",
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic-view-test",
  sessionGeneration: "a".repeat(64),
};
// Stable identity: an incidental React render must not start a new read.
function isCurrent() {
  return true;
}
const controller = { getSnapshot: () => ({ status: "ready", scope: tenant }) };
const noAction = () => {};
const context = (id: string): OwnerDashboardContext => ({
  kind: "owner",
  view: "business",
  tenantId: TENANT,
  workspaceIds: [id],
  workspaces: [
    {
      id,
      tenant_id: TENANT,
      name: id === A ? "Business A" : "Business B",
      type: "business",
      role: "Owner",
      version: 1,
      created_at: "2026-12-10T10:00:00Z",
      business: null,
    },
  ],
});

// These view-only DTOs deliberately contain only the fields this renderer reads.
// Full response/financial validation is covered by context-dashboard.test.ts.
function ownerView(
  id: string,
  currency: "USD" | "EUR" = "USD",
  spendingAvailable = true,
): OwnerDashboardData {
  const metric = {
    observed: { amount_minor: "55555", currency, currency_exponent: 2 },
    complete: null,
    status: "not_ready",
    missing_requirements: ["metric_policy_required"],
    warnings: [],
  };
  return {
    balances: {
      evaluated_at: "2026-12-10T10:00:00Z",
      accounts_truncated: false,
      report: {
        groups: [],
        accounts: [],
        workspace_groups: [
          {
            workspace_id: id,
            currency,
            cash_current: metric,
            cash_available: metric,
            liabilities: metric,
            net_position: metric,
          },
        ],
      },
    },
    cashflow: {
      income: {
        groups: [
          {
            currency,
            currency_exponent: 2,
            income: metric,
            spending: spendingAvailable
              ? {
                  currency,
                  currency_exponent: 2,
                  observed: {
                    net: {
                      amount_minor: "22222",
                      currency,
                      currency_exponent: 2,
                    },
                    gross: {
                      amount_minor: "25000",
                      currency,
                      currency_exponent: 2,
                    },
                    refunds: {
                      amount_minor: "2778",
                      currency,
                      currency_exponent: 2,
                    },
                    transaction_count: 2,
                  },
                  complete: null,
                  status: "not_ready",
                  coverage: "partial",
                  missing_requirements: ["metric_policy_required"],
                  warnings: [],
                  buckets: [],
                }
              : null,
          },
        ],
      },
      cash: { groups: [] },
    },
  } as unknown as OwnerDashboardData;
}
const row = (id: string): BusinessProjection => ({
  id,
  business_id: A,
  amount_minor: "-15000",
  currency: "USD",
  currency_exponent: 2,
  date: "2026-12-03",
  merchant: "Permitted current page",
  purpose: "business",
});
function recipientView(): RecipientDashboardData {
  return {
    data: {
      status: "ready",
      totals: [
        {
          business_id: A,
          amount_minor: "15000",
          currency: "USD",
          currency_exponent: 2,
          count: 1,
        },
      ],
      groups: [],
      items: [row(GRANT_B)],
    },
  } as unknown as RecipientDashboardData;
}
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((complete, fail) => {
    resolve = complete;
    reject = fail;
  });
  return { promise, resolve, reject };
}
function ownerElement(id: string, onAccessLost: () => void) {
  return (
    <ContextDashboard
      key={id}
      context={context(id)}
      state="ready"
      accounts={[]}
      hasMore={false}
      more={noAction}
      onAccessLost={onAccessLost}
      retrySources={noAction}
    />
  );
}
beforeEach(() => {
  reads.owner.mockReset();
  reads.recipient.mockReset();
});

it("renders canonical spending nested in cashflow without a separate spending envelope", async () => {
  const data = ownerView(A);
  expect(Object.keys(data).sort()).toEqual(["balances", "cashflow"]);
  reads.owner.mockResolvedValue(data);
  render(ownerElement(A, vi.fn()));
  const spending = await screen.findByRole("region", {
    name: "Spending · USD",
  });
  expect(
    within(spending).getByText("222.22 USD", { exact: true }),
  ).toBeVisible();
  expect(
    within(spending).getByText("250.00 USD", { exact: true }),
  ).toBeVisible();
  expect(
    within(spending).getByText("27.78 USD", { exact: true }),
  ).toBeVisible();
  expect(
    within(spending).getByText("Complete value not established", {
      exact: false,
    }),
  ).toBeVisible();
});

it("keeps null nested spending unavailable instead of showing a zero", async () => {
  reads.owner.mockResolvedValue(ownerView(A, "USD", false));
  render(ownerElement(A, vi.fn()));
  const spending = await screen.findByRole("region", {
    name: "Spending · USD",
  });
  expect(
    within(spending).getByText(
      "Spending is unavailable for this currency. A complete zero-spending period is not established.",
      { exact: true },
    ),
  ).toBeVisible();
  expect(
    within(spending).queryByText("0.00 USD", { exact: true }),
  ).not.toBeInTheDocument();
  expect(within(spending).queryByRole("article")).not.toBeInTheDocument();
});

it("a late denial from an unmounted Business A read cannot clear Business B", async () => {
  const previous = deferred<OwnerDashboardData>();
  const denied = vi.fn();
  reads.owner
    .mockReturnValueOnce(previous.promise)
    .mockResolvedValue(ownerView(B));
  const view = render(ownerElement(A, denied));
  await waitFor(() => expect(reads.owner).toHaveBeenCalledTimes(1));
  const oldSignal: AbortSignal = reads.owner.mock.calls[0][2];
  view.rerender(ownerElement(B, denied));
  await screen.findByRole("heading", { name: "Business B · USD" });
  expect(screen.getAllByText("555.55 USD")[0]).toBeVisible();
  expect(oldSignal.aborted).toBe(true);
  // The fake transport ignores abort and still produces the old HTTP denial.
  await act(async () => previous.reject(new WorkspaceError(404)));
  expect(denied).not.toHaveBeenCalled();
  expect(
    screen.getByRole("heading", { name: "Business B · USD" }),
  ).toBeVisible();
  expect(screen.getAllByText("555.55 USD")[0]).toBeVisible();
});

it("a late denial for old filters cannot clear the new currency report", async () => {
  const previous = deferred<OwnerDashboardData>();
  const denied = vi.fn();
  reads.owner
    .mockReturnValueOnce(previous.promise)
    .mockResolvedValue(ownerView(A, "EUR"));
  render(ownerElement(A, denied));
  await waitFor(() => expect(reads.owner).toHaveBeenCalledTimes(1));
  const oldSignal: AbortSignal = reads.owner.mock.calls[0][2];
  const user = userEvent.setup();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Reporting currency" }),
    "EUR",
  );
  await user.click(
    screen.getByRole("button", { name: "Apply report selection" }),
  );
  await screen.findByRole("heading", { name: "Business A · EUR" });
  expect(reads.owner.mock.calls[1][1].currency).toBe("EUR");
  expect(oldSignal.aborted).toBe(true);
  await act(async () => previous.reject(new WorkspaceError(404)));
  expect(denied).not.toHaveBeenCalled();
  expect(screen.getAllByText("555.55 EUR")[0]).toBeVisible();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("a late denial for the previous granted page cannot clear its replacement", async () => {
  const previous = deferred<RecipientDashboardData>();
  const denied = vi.fn();
  reads.recipient
    .mockReturnValueOnce(previous.promise)
    .mockResolvedValue(recipientView());
  const view = render(
    <GrantedBusinessSummary
      tenant={tenant}
      businessId={A}
      rows={[row(GRANT_A)]}
      onAccessLost={denied}
    />,
  );
  await waitFor(() => expect(reads.recipient).toHaveBeenCalledTimes(1));
  const oldSignal: AbortSignal = reads.recipient.mock.calls[0][3];
  view.rerender(
    <GrantedBusinessSummary
      tenant={tenant}
      businessId={A}
      rows={[row(GRANT_B)]}
      onAccessLost={denied}
    />,
  );
  await screen.findByText("150.00 USD", { exact: true });
  expect(reads.recipient.mock.calls[1][2]).toEqual([GRANT_B]);
  expect(oldSignal.aborted).toBe(true);
  await act(async () => previous.reject(new WorkspaceError(404)));
  expect(denied).not.toHaveBeenCalled();
  expect(screen.getByText("150.00 USD", { exact: true })).toBeVisible();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("retains editable filter drafts while a verified report refresh completes before applying them", async () => {
  const refresh = deferred<OwnerDashboardData>();
  reads.owner
    .mockResolvedValueOnce(ownerView(A))
    .mockReturnValueOnce(refresh.promise)
    .mockResolvedValue(ownerView(A, "EUR"));
  render(ownerElement(A, vi.fn()));
  await screen.findByRole("heading", { name: "Business A · USD" });
  const user = userEvent.setup();
  await user.click(
    screen.getByRole("button", { name: "Reload current dashboard" }),
  );
  await waitFor(() => expect(reads.owner).toHaveBeenCalledTimes(2));
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Reporting currency" }),
    "EUR",
  );
  const apply = screen.getByRole("button", { name: "Apply report selection" });
  expect(apply).toBeDisabled();
  await user.click(apply);
  expect(reads.owner).toHaveBeenCalledTimes(2);
  expect(
    screen.getByRole("combobox", { name: "Reporting currency" }),
  ).toHaveValue("EUR");
  await act(async () => refresh.resolve(ownerView(A)));
  await waitFor(() => expect(apply).toBeEnabled());
  await user.click(apply);
  await screen.findByRole("heading", { name: "Business A · EUR" });
  expect(reads.owner.mock.calls[2][1].currency).toBe("EUR");
});
