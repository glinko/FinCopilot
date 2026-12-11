"use client";
import { useCallback, useState } from "react";
import Link from "next/link";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { AccountDesignation } from "./account-setup";
import { DashboardMetric } from "./today-analytics";
import { useDashboardRead } from "./use-dashboard-read";
import {
  usePresentationProof,
  usePresentationDraft,
} from "./presentation-provider";
import {
  defaultOwnerDashboardQuery,
  readOwnerDashboard,
  type OwnerDashboardContext,
} from "@/lib/context-dashboard";
import {
  dateOnly,
  qualityReason,
  type TodayQuery,
} from "@/lib/today-analytics";
import { tenantQueryKey } from "@/lib/tenant-controller";
import { WorkspaceError } from "@/lib/workspaces";
import { exactMoney } from "@/lib/financial";
import { accountTypeLabel, ownershipLabel } from "@/lib/today";
import "./context-dashboard.css";

type Account = components["schemas"]["AccountView"];
const money = (value: components["schemas"]["MoneyValue"]) =>
  exactMoney(value.amount_minor, value.currency, value.currency_exponent);
export function ContextDashboard({
  context,
  state,
  accounts,
  hasMore,
  more,
  onAccessLost,
  retrySources,
}: {
  context: OwnerDashboardContext;
  state: "loading" | "ready" | "error";
  accounts: Account[];
  hasMore: boolean;
  more: () => void;
  onAccessLost: () => void;
  retrySources: () => void;
}) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [query, setQuery] = useState<TodayQuery>(() =>
    defaultOwnerDashboardQuery(context),
  );
  const [draft, setDraft] = useState(query),
    [filterError, setFilterError] = useState("");
  const queryKey = JSON.stringify(query);
  const proof = JSON.stringify([
    tenantQueryKey(tenantScope, "context-dashboard"),
    queryKey,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readOwnerDashboard(
          tenantScope,
          JSON.parse(queryKey),
          signal,
        );
      } catch (error) {
        if (
          !signal.aborted &&
          isCurrent() &&
          error instanceof WorkspaceError &&
          [401, 403, 404].includes(error.status)
        )
          onAccessLost();
        throw error;
      }
    },
    [tenantScope, queryKey, onAccessLost, isCurrent],
  );
  const result = useDashboardRead(proof, read, isCurrent, state === "ready");
  const data = state === "ready" ? result.data : null;
  const spendingGroups =
    data?.cashflow.income.groups.flatMap((group) =>
      group.spending ? [group.spending] : [],
    ) ?? [];
  const unified = context.view === "unified";
  const names = new Map(context.workspaces.map((row) => [row.id, row.name]));
  const title = unified
    ? "Unified financial overview"
    : "Business cash & activity";
  const presentationProof = () =>
    data && isCurrent() && !result.busy && !result.error
      ? JSON.stringify([proof, data])
      : null;
  usePresentationProof(presentationProof);
  function applyFilters() {
    // Keep a verified report's background refresh serialized. Draft filters
    // remain editable; the first/error read can still be narrowed or corrected.
    if (result.busy && data) return false;
    if (
      !dateOnly(draft.start) ||
      !dateOnly(draft.end_exclusive) ||
      draft.start >= draft.end_exclusive
    ) {
      setFilterError(
        "Choose valid date-only bounds; the end date is excluded.",
      );
      return false;
    }
    setFilterError("");
    setQuery(draft);
    if (JSON.stringify(draft) === queryKey) result.refresh();
    return true;
  }
  usePresentationDraft({
    label: "Business report filters",
    dirty: () => JSON.stringify(draft) !== queryKey,
    proof: presentationProof,
    save: async () => applyFilters(),
    discard: () => {
      setDraft(query);
      setFilterError("");
    },
  });
  return (
    <section
      className="context-dashboard"
      aria-labelledby="context-dashboard-title"
      aria-busy={result.busy && state !== "error"}
    >
      <header className="context-dashboard-heading">
        <div>
          <h2 id="context-dashboard-title">{title}</h2>
          <p>
            {unified
              ? "Authorized contexts, with ownership and currencies kept separate."
              : context.workspaces[0]?.name}
          </p>
        </div>
        <span className="badge neutral-badge">
          {unified ? "Owner view" : "Selected business sources"}
        </span>
      </header>
      <p className="context-scope-note">
        {unified
          ? "Business funds remain separate from personal spending money. Combined activity is not permission to move cash between contexts."
          : "This report covers the selected source accounts. Personal-source allocations are not included automatically. Cash activity does not establish profit or tax treatment."}
      </p>
      <form
        className="context-filters"
        onSubmit={(event) => {
          event.preventDefault();
          applyFilters();
        }}
      >
        <label>
          Start date
          <input
            type="date"
            required
            value={draft.start}
            onChange={(e) => setDraft({ ...draft, start: e.target.value })}
          />
        </label>
        <label>
          End date (excluded)
          <input
            type="date"
            required
            value={draft.end_exclusive}
            onChange={(e) =>
              setDraft({ ...draft, end_exclusive: e.target.value })
            }
          />
        </label>
        <label>
          Reporting currency
          <select
            value={draft.currency ?? "all"}
            onChange={(e) =>
              setDraft({
                ...draft,
                currency:
                  e.target.value === "all"
                    ? null
                    : (e.target.value as "USD" | "EUR"),
              })
            }
          >
            <option value="all">All currencies · separate</option>
            <option>USD</option>
            <option>EUR</option>
          </select>
        </label>
        <label>
          Reporting basis
          <select
            value={draft.basis}
            onChange={(e) =>
              setDraft({
                ...draft,
                basis: e.target.value as TodayQuery["basis"],
              })
            }
          >
            <option value="account_activity">Account activity</option>
            <option value="economic_purpose">Economic purpose</option>
          </select>
        </label>
        <button type="submit" disabled={result.busy && !!data}>
          Apply report selection
        </button>
        <button
          type="button"
          disabled={result.busy && state !== "error"}
          onClick={() =>
            state === "error" ? retrySources() : result.refresh()
          }
        >
          Reload current dashboard
        </button>
      </form>
      {filterError && <p role="alert">{filterError}</p>}
      {state === "error" || result.error ? (
        <div className="context-status" role="alert">
          <h3>Dashboard unavailable</h3>
          <p>
            {state === "error"
              ? "Source access could not be verified. Retry before continuing."
              : result.error}
          </p>
        </div>
      ) : result.busy && !data ? (
        <p role="status">Verifying dashboard scope and observations…</p>
      ) : null}
      {data && (
        <>
          <p role="status" className="small-note">
            {result.busy ? "Updating dashboard…" : "Current server response"}
          </p>
          <section aria-labelledby="context-balances-title">
            <h3 id="context-balances-title">Balances by financial context</h3>
            <p>
              Recorded cash, available observations, liabilities and net
              position are separate. Missing valuation stays unknown.
            </p>
            {!data.balances.report.workspace_groups.length && (
              <p>
                No authorized balance observations for this selection. A
                complete zero balance is not established.
              </p>
            )}
            {data.balances.report.workspace_groups.map((group) => (
              <section
                key={`${group.workspace_id}:${group.currency}`}
                className="context-balance-record"
                aria-label={`${names.get(group.workspace_id ?? "") ?? "Financial context"} · ${group.currency}`}
              >
                <h4>
                  {names.get(group.workspace_id ?? "") ?? "Financial context"} ·{" "}
                  {group.currency}
                </h4>
                <div className="context-metrics">
                  {(
                    [
                      ["Recorded current cash", group.cash_current],
                      ["Available cash observations", group.cash_available],
                      ["Liabilities", group.liabilities],
                      ["Net position", group.net_position],
                    ] as const
                  ).map(([title, metric]) => (
                    <DashboardMetric
                      key={title}
                      title={title}
                      observed={metric.observed}
                      complete={metric.complete}
                      status={metric.status}
                      reasons={[
                        ...metric.missing_requirements,
                        ...metric.warnings,
                      ]}
                    />
                  ))}
                </div>
              </section>
            ))}
            {data.balances.accounts_truncated && (
              <p className="context-scope-note">
                The server account collection is truncated; completeness is not
                established.
              </p>
            )}
          </section>
          <section aria-labelledby="context-activity-title">
            <h3 id="context-activity-title">
              {unified
                ? "Observed activity across contexts"
                : "Selected-source spending & income"}
            </h3>
            <p>
              Backend reports use the selected basis and current canonical
              evidence. Refunds, financing, transfers and unresolved activity
              are not new income or duplicate expenses.
            </p>
            {spendingGroups.map((group) => (
              <section
                className="context-activity-record"
                key={group.currency}
                aria-label={`Spending · ${group.currency}`}
              >
                <div className="context-metrics">
                  <DashboardMetric
                    title={`Spending · ${group.currency}`}
                    observed={group.observed?.net ?? null}
                    complete={group.complete?.net ?? null}
                    status={group.status}
                    reasons={[...group.missing_requirements, ...group.warnings]}
                  />
                  <div>
                    <p>Coverage: {group.coverage.replaceAll("_", " ")}</p>
                    {group.observed && (
                      <dl className="context-observed">
                        <dt>Observed purchases</dt>
                        <dd>{money(group.observed.gross)}</dd>
                        <dt>Observed refunds</dt>
                        <dd>{money(group.observed.refunds)}</dd>
                        <dt>Current source transactions</dt>
                        <dd>{group.observed.transaction_count}</dd>
                      </dl>
                    )}
                  </div>
                </div>
                {group.buckets.some(
                  (bucket) => bucket.dimension === "purpose",
                ) && (
                  <div className="context-table-wrap">
                    <table>
                      <caption>
                        Observed purpose allocations · {group.currency}
                      </caption>
                      <thead>
                        <tr>
                          <th scope="col">Purpose</th>
                          <th scope="col">Attributed context</th>
                          <th scope="col">Net amount</th>
                          <th scope="col">Allocations</th>
                        </tr>
                      </thead>
                      <tbody>
                        {group.buckets
                          .filter((bucket) => bucket.dimension === "purpose")
                          .map((bucket) => (
                            <tr key={bucket.key}>
                              <th scope="row">
                                {(bucket.purpose ?? "Unconfirmed").replaceAll(
                                  "_",
                                  " ",
                                )}
                              </th>
                              <td>
                                {bucket.workspace_id
                                  ? (names.get(bucket.workspace_id) ??
                                    "Attributed context")
                                  : "Not specified"}
                              </td>
                              <td>{money(bucket.amounts.net)}</td>
                              <td>{bucket.amounts.allocation_count}</td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            ))}
            {data.cashflow.income.groups
              .filter((group) => group.spending === null)
              .map((group) => (
                <section
                  className="context-activity-record"
                  key={group.currency}
                  aria-label={`Spending · ${group.currency}`}
                >
                  <h4>Spending · {group.currency}</h4>
                  <p>
                    Spending is unavailable for this currency. A complete
                    zero-spending period is not established.
                  </p>
                </section>
              ))}
            {data.cashflow.income.groups.map((group) => (
              <div
                className="context-metrics context-activity-record"
                key={group.currency}
              >
                <DashboardMetric
                  title={`Income · ${group.currency}`}
                  {...group.income}
                  reasons={[
                    ...group.income.missing_requirements,
                    ...group.income.warnings,
                  ]}
                />
              </div>
            ))}
            {data.cashflow.cash.groups.map((group) => (
              <section
                className="context-activity-record"
                key={group.currency}
                aria-label={`Cash movement · ${group.currency}`}
              >
                <h4>Cash movement · {group.currency}</h4>
                <div className="context-metrics">
                  {(
                    [
                      ["Cash inflows", group.inflows],
                      ["Cash outflows", group.outflows],
                      ["Net cash movement", group.net],
                      ["Financing inflows", group.financing_inflows],
                      ["Financing outflows", group.financing_outflows],
                      [
                        "Cross-context transfers",
                        group.cross_context_transfers,
                      ],
                    ] as const
                  ).map(([title, metric]) => (
                    <DashboardMetric
                      key={title}
                      title={title}
                      {...metric}
                      reasons={[
                        ...metric.missing_requirements,
                        ...metric.warnings,
                      ]}
                    />
                  ))}
                </div>
                {group.transfer_activity && (
                  <p className="small-note">
                    Transfer activity is tracked separately from spending and
                    income.
                  </p>
                )}
                {group.unresolved && (
                  <p className="small-note">
                    Unresolved movements remain separate; review their source
                    evidence.
                  </p>
                )}
              </section>
            ))}
            {!data.cashflow.income.groups.length &&
              !data.cashflow.cash.groups.length && (
                <p>
                  No qualified activity for these dates. A complete zero-income
                  or zero-spending period is not established.
                </p>
              )}
            <Link href="/transactions">Review source transactions</Link>
          </section>
          <details className="context-sources">
            <summary>Source accounts and ownership</summary>
            <p>
              Legal ownership comes from each account record, not its financial
              context. Only the current bounded source page is shown.
            </p>
            {accounts.map((account) => (
              <article key={account.id}>
                <h4>{account.name}</h4>
                <p>
                  {names.get(account.source_workspace_id) ??
                    "Financial context"}{" "}
                  · {accountTypeLabel(account.account_type)} ·{" "}
                  {account.currency}
                </p>
                <p>
                  {ownershipLabel[
                    account.ownership as keyof typeof ownershipLabel
                  ] ?? "Ownership unconfirmed"}
                  . Source usage: {account.usage}.
                </p>
                <Link href={`/accounts/${account.id}`}>Account details</Link>
                <AccountDesignation accountId={account.id} />
              </article>
            ))}
            {!accounts.length && <p>No source accounts in the current page.</p>}
            {hasMore && (
              <button type="button" onClick={more}>
                Load more sources
              </button>
            )}
            <Link href="/accounts">Manage source accounts</Link>
          </details>
          <details>
            <summary>Coverage and current evidence</summary>
            <p>
              Balance observations were evaluated at{" "}
              {data.balances.evaluated_at}. A timestamp alone does not establish
              freshness.
            </p>
            {data.balances.report.groups
              .flatMap((group) => group.warnings)
              .map((warning, index) => (
                <p key={`${warning}:${index}`}>{qualityReason(warning)}</p>
              ))}
          </details>
        </>
      )}
    </section>
  );
}
