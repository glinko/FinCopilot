"use client";

import type { ReactNode } from "react";
import {
  builtIn,
  readLayout,
  type Preset,
  type Widget,
} from "@/lib/dashboard-catalog";
import { useDashboardCatalog } from "./use-dashboard-catalog";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { AccountDesignation } from "./account-setup";
import {
  usePresentationProof,
  usePresentationDraft,
} from "./presentation-provider";
import { exactMoney } from "@/lib/financial";
import { SESSION_VERIFIED } from "@/lib/session-events";
import {
  analyticsError,
  dateOnly,
  qualityReason,
  readTodayAnalytics,
  readTodayLiquidity,
  todayPresentationView,
  type TodayAnalyticsData,
  type TodayQuery,
  type Liquidity,
  type Money,
} from "@/lib/today-analytics";
import { WorkspaceError, type Workspace } from "@/lib/workspaces";
import "./today-overview.css";

type Account = components["schemas"]["AccountView"];
const money = (value: Money | null) =>
  value
    ? exactMoney(value.amount_minor, value.currency, value.currency_exponent)
    : "Unknown";
const titles: Record<string, string> = {
  recurring_price_increase: "Recurring payment amount changed",
  recurring_payment_discovered: "A recurring payment may need review",
  category_spend_increase: "Observed category spending increased",
  data_quality_issue: "Financial data needs review",
  upcoming_confirmed_commitment: "Confirmed upcoming commitment",
  unusual_transaction: "An observed purchase differs from prior activity",
  income_pattern_changed: "Usual income timing differs",
  unresolved_money_movement: "Money movement needs review",
  account_usage_mismatch: "Account usage may need review",
  potential_cash_shortfall: "Known commitments may exceed protected cash",
};
function Reasons({ values }: { values: readonly string[] }) {
  const labels = [...new Set(values.map(qualityReason))];
  return labels.length ? (
    <ul className="today-reasons">
      {labels.map((label) => (
        <li key={label}>{label}</li>
      ))}
    </ul>
  ) : null;
}
export function DashboardMetric({
  title,
  observed,
  complete,
  status,
  reasons = [],
}: {
  title: string;
  observed: Money | null;
  complete: Money | null;
  status: string;
  reasons?: readonly string[];
}) {
  return (
    <article className="today-metric" aria-label={title}>
      <h4>{title}</h4>
      <p className="today-money">{money(complete)}</p>
      <p>
        {complete
          ? "Qualified complete value"
          : "Complete value not established"}{" "}
        · {status.replaceAll("_", " ")}
      </p>
      {observed && (
        <p className="today-observed">
          Observed subtotal: <strong>{money(observed)}</strong>
        </p>
      )}
      <Reasons values={reasons} />
    </article>
  );
}

/** Both presentations reuse these exact server DTOs. No totals or estimates here. */
export function TodayMetricCards({ data }: { data: TodayAnalyticsData }) {
  return (
    <>
      <section
        className="panel today-details"
        aria-labelledby="today-qualified-balances"
      >
        <h3 id="today-qualified-balances">Cash, debt & coverage</h3>
        <p className="today-caption">
          Current observations, available cash, liabilities and net position are
          separate server metrics. A credit limit is never a cash reserve.
        </p>
        {data.balances.report.groups.length ? (
          data.balances.report.groups.map((group, index) => (
            <div
              key={`${group.currency}:${index}`}
              className="today-metric-group"
            >
              <h4>{group.currency} · Selected authorized context</h4>
              <div className="today-metrics-grid">
                {[
                  ["Recorded current cash", group.cash_current],
                  ["Available cash", group.cash_available],
                  ["Liabilities", group.liabilities],
                  ["Net position", group.net_position],
                ].map(([label, raw]) => {
                  const value = raw as typeof group.cash_current;
                  return (
                    <DashboardMetric
                      key={String(label)}
                      title={String(label)}
                      observed={value.observed}
                      complete={value.complete}
                      status={value.status}
                      reasons={[
                        ...value.missing_requirements,
                        ...value.warnings,
                      ]}
                    />
                  );
                })}
              </div>
              <p className="today-caption">
                Coverage is reported per metric; missing or out-of-date values
                remain unknown.{" "}
                {data.balances.accounts_truncated
                  ? "The source account collection is truncated."
                  : ""}
              </p>
            </div>
          ))
        ) : (
          <p>
            No authorized balance groups for this selection. Available cash is
            unknown.
          </p>
        )}
        <details>
          <summary>Observation and coverage details</summary>
          {data.balances.report.accounts.map((account) => (
            <div key={account.account_id} className="today-evidence-row">
              <Link href={`/accounts/${account.account_id}`}>
                Open source account
              </Link>
              <p>
                {account.account_type.replaceAll("_", " ")} · {account.currency}{" "}
                · Recorded: {money(account.latest?.current ?? null)} · Available
                observation: {money(account.latest?.available ?? null)}
              </p>
              <p>
                Source observation: {account.latest?.observed_at ?? "Unknown"}.
                This timestamp alone does not establish freshness.
              </p>
              <Reasons values={account.warnings} />
            </div>
          ))}
        </details>
      </section>
      <section
        className="panel today-details"
        aria-labelledby="today-period-metrics"
      >
        <h3 id="today-period-metrics">Income, spending & cash movement</h3>
        <p className="today-caption">
          Observed subsets are shown separately from complete values. Cash
          movement is not income; transfers and repayments keep their server
          classification. Currencies are never combined.
        </p>
        {data.cashflow.income.groups.map((group) => (
          <div className="today-metric-group" key={group.currency}>
            <h4>{group.currency}</h4>
            <div className="today-metrics-grid">
              <DashboardMetric
                title="Income"
                {...group.income}
                reasons={[
                  ...group.income.missing_requirements,
                  ...group.income.warnings,
                ]}
              />
              <DashboardMetric
                title="Economic surplus"
                {...group.economic_surplus}
                reasons={[
                  ...group.economic_surplus.missing_requirements,
                  ...group.economic_surplus.warnings,
                ]}
              />
            </div>
          </div>
        ))}
        {data.spending.report.groups.map((group) => (
          <div className="today-metric-group" key={group.currency}>
            <DashboardMetric
              title={`Spending · ${group.currency}`}
              observed={group.observed?.net ?? null}
              complete={group.complete?.net ?? null}
              status={group.status}
              reasons={[...group.missing_requirements, ...group.warnings]}
            />
            <p className="today-caption">
              Coverage: {group.coverage.replaceAll("_", " ")}. Pending and
              unresolved activity are separate from confirmed spending.
            </p>
            {group.observed && (
              <p>
                Observed purchases: {group.observed.purchase_count}; refunds:{" "}
                {group.observed.refund_count}.{" "}
                <Link href="/transactions">Review source transactions</Link>
              </p>
            )}
          </div>
        ))}
        {data.cashflow.cash.groups.map((group) => (
          <div className="today-metric-group" key={group.currency}>
            <div className="today-metrics-grid">
              <DashboardMetric
                title={`Cash inflows · ${group.currency}`}
                {...group.inflows}
                reasons={group.inflows.missing_requirements}
              />
              <DashboardMetric
                title={`Cash outflows · ${group.currency}`}
                {...group.outflows}
                reasons={group.outflows.missing_requirements}
              />
              <DashboardMetric
                title={`Net cash movement · ${group.currency}`}
                {...group.net}
                reasons={group.net.missing_requirements}
              />
            </div>
          </div>
        ))}
        {!data.spending.report.groups.length &&
          !data.cashflow.income.groups.length && (
            <p>
              No qualified activity for these dates. This does not establish a
              complete zero-income or zero-spending period.
            </p>
          )}
      </section>
    </>
  );
}

export function TodayLiquidityCard({ value }: { value: Liquidity }) {
  const ready =
    value.report.readiness === "ready" && value.report.primary !== null;
  return (
    <div>
      <p className="today-caption">
        Planning dates: {value.report.inputs.start} to{" "}
        {value.report.inputs.end_exclusive} (end excluded). This is a planning
        estimate, not permission to spend or an overdraft prediction.
      </p>
      <p className="today-money">
        {ready ? money(value.report.primary!.estimate) : "Estimate unavailable"}
      </p>
      <p>
        {ready
          ? "Primary estimate · excludes all future income"
          : "Required cash, planning or freshness proof is missing"}
      </p>
      <Reasons
        values={[
          ...value.report.missing_requirements,
          ...value.metric_readiness.missing_requirements,
          ...value.warnings,
        ]}
      />
      {ready && (
        <dl className="today-plan-facts">
          <dt>Reserve shortfall</dt>
          <dd>{money(value.report.primary!.reserve_shortfall)}</dd>
          <dt>Ending cash</dt>
          <dd>{money(value.report.primary!.ending_cash)}</dd>
          <dt>Protected reserve</dt>
          <dd>{money(value.report.reserve)}</dd>
        </dl>
      )}
      {value.report.conditional && (
        <details className="today-conditional">
          <summary>
            Conditional scenario — includes confirmed future income
          </summary>
          <p>
            This separate scenario depends on the following dated assumptions.
            It never replaces the primary estimate.
          </p>
          <p>
            Conditional estimate:{" "}
            <strong>{money(value.report.conditional.estimate)}</strong>
          </p>
          <p>
            Conditional ending cash:{" "}
            {money(value.report.conditional.ending_cash)}
          </p>
          <ul>
            {value.report.conditional.income_assumptions.map(
              ([id, date, amount]) => (
                <li key={id}>
                  {date}: {money(amount)}
                </li>
              ),
            )}
          </ul>
        </details>
      )}
      <Reasons values={value.report.conditional_missing} />
    </div>
  );
}

function defaultQuery(context: Workspace): TodayQuery {
  const now = new Date(),
    end = new Date(
      Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1),
    );
  return {
    view: context.type === "household" ? "household" : "personal",
    workspace_ids: [context.id],
    account_ids: null,
    start: `${now.getUTCFullYear()}-${String(now.getUTCMonth() + 1).padStart(2, "0")}-01`,
    end_exclusive: end.toISOString().slice(0, 10),
    currency: null,
    basis: "account_activity",
    include_pending: false,
  };
}

type AnalyticsProps = {
  context: Workspace;
  accounts: Account[];
  more: () => void;
  hasMore: boolean;
  onAccessLost: () => void;
};

export function TodayAnalytics(props: AnalyticsProps) {
  const { tenantScope } = useWorkspaces();
  const { enabled, value, retry } = useDashboardCatalog(
    tenantScope,
    readLayout,
  );
  if (!enabled)
    return <CurrentAnalytics {...props} layout={builtIn} revision={0} />;
  if (value === undefined)
    return <p role="status">Checking dashboard settings…</p>;
  if (!value)
    return (
      <p role="alert">
        Dashboard settings unavailable.{" "}
        <button type="button" onClick={retry}>
          Retry dashboard
        </button>
      </p>
    );
  if (!value.analytics_enabled || !value.effective)
    return (
      <p role="status">Analytics are unavailable for this organization.</p>
    );
  return (
    <>
      {value.fallback && (
        <p role="status">
          Showing the default dashboard for this organization.
        </p>
      )}
      <CurrentAnalytics
        {...props}
        layout={value.effective}
        revision={value.revision}
      />
    </>
  );
}

export function DashboardWidgets({
  layout,
  ...content
}: { layout: Preset } & Record<Widget, ReactNode>) {
  return layout.widgets.map(({ key, visible }) =>
    visible ? (
      <div key={key} data-widget={key}>
        {content[key]}
      </div>
    ) : null,
  );
}

function CurrentAnalytics({
  context,
  accounts,
  more,
  hasMore,
  onAccessLost,
  layout,
  revision,
}: AnalyticsProps & { layout: Preset; revision: number }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [query, setQuery] = useState(() => defaultQuery(context));
  const [draft, setDraft] = useState(query);
  const [data, setData] = useState<TodayAnalyticsData | null>(null),
    [busy, setBusy] = useState(true),
    [error, setError] = useState("");
  const [plan, setPlan] = useState(""),
    [conditional, setConditional] = useState(false),
    [liquidity, setLiquidity] = useState<{
      key: string;
      value: Liquidity;
    } | null>(null),
    [planError, setPlanError] = useState(""),
    [planBusy, setPlanBusy] = useState(false);
  const [generation, setGeneration] = useState(0);
  const live = useRef(0),
    request = useRef<AbortController | null>(null);
  const refreshing = useRef(false);
  const queryKey = JSON.stringify(query);
  const [loadedKey, setLoadedKey] = useState("");
  const view =
    loadedKey === queryKey && data
      ? todayPresentationView(
          data,
          query,
          tenantScope,
          typeof window === "undefined"
            ? "/today"
            : window.location.pathname +
                window.location.search +
                window.location.hash,
        )
      : null;
  const current = view?.data ?? null;
  // A calculation belongs to the exact authorized source and saved-plan revision
  // that produced it. A refreshed response must never revive an older estimate.
  const liquidityKey =
    view &&
    layout.widgets.some((w) => w.key === "safe_to_spend" && w.visible) &&
    plan &&
    view.data.plans.some((value) => value.id === plan)
      ? JSON.stringify([
          view.authorityKey,
          view.dataRevision,
          plan,
          conditional,
        ])
      : "";
  const currentLiquidity =
    liquidityKey && liquidity?.key === liquidityKey ? liquidity.value : null;
  const refresh = useCallback(() => {
    if (refreshing.current) return;
    refreshing.current = true;
    setGeneration((v) => v + 1);
  }, []);
  useEffect(() => {
    const controller = new AbortController(),
      version = ++live.current;
    request.current?.abort();
    request.current = controller;
    refreshing.current = true;
    queueMicrotask(() => {
      if (!controller.signal.aborted) {
        setBusy(true);
        setError("");
        setPlanError("");
      }
    });
    void readTodayAnalytics(
      tenantScope,
      JSON.parse(queryKey),
      AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
    )
      .then((value) => {
        if (
          !controller.signal.aborted &&
          isCurrent() &&
          version === live.current
        ) {
          setData(value);
          setLoadedKey(queryKey);
          setPlan((id) => (value.plans.some((p) => p.id === id) ? id : ""));
        }
      })
      .catch((reason: unknown) => {
        if (
          !controller.signal.aborted &&
          isCurrent() &&
          version === live.current
        ) {
          setData(null);
          setError(analyticsError(reason));
          setPlan("");
          if (
            reason instanceof WorkspaceError &&
            [401, 403, 404].includes(reason.status)
          )
            onAccessLost();
        }
      })
      .finally(() => {
        if (version === live.current) {
          refreshing.current = false;
          if (!controller.signal.aborted) setBusy(false);
        }
      });
    return () => {
      controller.abort();
      if (request.current === controller) refreshing.current = false;
    };
  }, [tenantScope, isCurrent, queryKey, generation, onAccessLost]);
  useEffect(() => {
    window.addEventListener("focus", refresh);
    window.addEventListener(SESSION_VERIFIED, refresh);
    return () => {
      window.removeEventListener("focus", refresh);
      window.removeEventListener(SESSION_VERIFIED, refresh);
    };
  }, [refresh]);
  useEffect(() => {
    const controller = new AbortController();
    if (liquidityKey) {
      queueMicrotask(() => {
        if (!controller.signal.aborted) {
          setPlanBusy(true);
          setPlanError("");
        }
      });
      void readTodayLiquidity(
        tenantScope,
        JSON.parse(queryKey),
        plan,
        conditional,
        AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
      )
        .then((value) => {
          if (!controller.signal.aborted && isCurrent())
            setLiquidity({ key: liquidityKey, value });
        })
        .catch((reason: unknown) => {
          if (!controller.signal.aborted && isCurrent()) {
            setLiquidity(null);
            setPlanError(analyticsError(reason));
          }
        })
        .finally(() => {
          if (!controller.signal.aborted) setPlanBusy(false);
        });
    } else {
      queueMicrotask(() => {
        if (!controller.signal.aborted) {
          setLiquidity(null);
          setPlanBusy(false);
          setPlanError("");
        }
      });
    }
    return () => controller.abort();
  }, [
    plan,
    conditional,
    tenantScope,
    isCurrent,
    queryKey,
    current,
    liquidityKey,
  ]);

  const presentationProof = () =>
    view &&
    isCurrent() &&
    !busy &&
    !error &&
    (!liquidityKey || (!planBusy && !planError && currentLiquidity))
      ? JSON.stringify([
          view.authorityKey,
          view.dataRevision,
          revision,
          layout,
          queryKey,
          liquidityKey,
          currentLiquidity,
        ])
      : null;
  usePresentationProof(presentationProof);
  usePresentationDraft({
    label: "Financial report filters",
    dirty: () => JSON.stringify(draft) !== queryKey,
    proof: presentationProof,
    save: async () => applyFilters(),
    discard: () => setDraft(query),
  });
  function applyFilters() {
    if (
      !dateOnly(draft.start) ||
      !dateOnly(draft.end_exclusive) ||
      draft.start >= draft.end_exclusive ||
      (draft.account_ids && !draft.account_ids.length)
    ) {
      setError(
        "Choose valid date-only bounds and at least one account, or all authorized accounts.",
      );
      return false;
    }
    setQuery(draft);
    setPlan("");
    setLiquidity(null);
    refresh();
    return true;
  }
  function apply(event: React.FormEvent) {
    event.preventDefault();
    applyFilters();
  }
  return (
    <section
      className="today-analytics"
      data-density={layout.density}
      aria-labelledby="today-analytics-title"
    >
      <header className="today-section-heading">
        <h2 id="today-analytics-title">Your qualified financial picture</h2>
        <span role="status" className="today-refresh-status">
          {busy
            ? "Updating analytics…"
            : current
              ? "Current server response"
              : "Analytics unavailable"}
        </span>
      </header>
      <form className="panel today-filters" onSubmit={apply}>
        <div className="today-filter-fields">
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
              <option value="USD">USD</option>
              <option value="EUR">EUR</option>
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
        </div>
        <details>
          <summary>Account selection and usage</summary>
          <label>
            <input
              type="checkbox"
              checked={
                draft.account_ids === null || draft.account_ids === undefined
              }
              onChange={(e) =>
                setDraft({
                  ...draft,
                  account_ids: e.target.checked ? null : [],
                })
              }
            />{" "}
            All currently authorized accounts in this workspace
          </label>
          {draft.account_ids && (
            <fieldset>
              <legend>Select source accounts</legend>
              {accounts.map((account) => (
                <label key={account.id}>
                  <input
                    type="checkbox"
                    checked={draft.account_ids!.includes(account.id)}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        account_ids: e.target.checked
                          ? [...draft.account_ids!, account.id]
                          : draft.account_ids!.filter(
                              (id) => id !== account.id,
                            ),
                      })
                    }
                  />
                  {account.name} · {account.currency}
                </label>
              ))}
              {hasMore && (
                <button type="button" onClick={more}>
                  Load more source accounts
                </button>
              )}
            </fieldset>
          )}
          <p className="today-caption">
            Selection limits reporting. Usage is separate from legal ownership
            and access. No permission or family sharing is created.
          </p>
          {accounts.slice(0, 6).map((account) => (
            <details key={account.id}>
              <summary>{account.name} · Account usage</summary>
              <AccountDesignation accountId={account.id} />
            </details>
          ))}
          <Link href="/accounts">Manage all source accounts</Link>
        </details>
        <p className="today-caption">
          These filters apply to analytics below. The source snapshot above
          remains workspace-wide.
        </p>
        <div className="today-actions">
          <button type="submit">Apply report selection</button>
          <button type="button" disabled={busy} onClick={refresh}>
            Reload current analytics
          </button>
        </div>
      </form>
      {error && (
        <p role="alert" className="panel today-inline-note">
          {error}
        </p>
      )}
      {!current && busy && (
        <p>
          Loading current source-qualified results. Unknown values are never
          displayed as zero.
        </p>
      )}
      {current && (
        <>
          <p className="today-caption">
            Applied dates: {query.start} to {query.end_exclusive} (end
            excluded). {query.basis.replaceAll("_", " ")} · Evaluated{" "}
            <time dateTime={current.balances.evaluated_at}>
              {current.balances.evaluated_at}
            </time>
            . Evaluation time is not proof of source freshness.
          </p>
          <DashboardWidgets
            layout={layout}
            financial_metrics={<TodayMetricCards data={current} />}
            safe_to_spend={
              <section
                className="panel today-details"
                aria-labelledby="today-planning-title"
              >
                <h3 id="today-planning-title">Safe to Spend</h3>
                <p className="today-caption">
                  Select an existing confirmed plan. Current balances and credit
                  limits never substitute for verified available cash.
                </p>
                {current.plans.length ? (
                  <>
                    <label>
                      Saved plan
                      <select
                        value={plan}
                        onChange={(e) => {
                          setPlan(e.target.value);
                          setLiquidity(null);
                        }}
                      >
                        <option value="">Select a plan</option>
                        {current.plans.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.inputs.start} to {p.inputs.end_exclusive} ·{" "}
                            {p.currency} ·{" "}
                            {p.effective_state.replaceAll("_", " ")}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      <input
                        type="checkbox"
                        checked={conditional}
                        onChange={(e) => {
                          setConditional(e.target.checked);
                          setLiquidity(null);
                        }}
                      />{" "}
                      Also request the separate confirmed-income scenario
                    </label>
                  </>
                ) : (
                  <p>
                    No authorized plan matches this account and currency
                    selection. Estimate unavailable; it is not zero.
                  </p>
                )}
                <p role="status" className="today-refresh-status">
                  {planBusy ? "Checking current plan and cash evidence…" : ""}
                </p>
                {planError && <p role="alert">{planError}</p>}
                {currentLiquidity && (
                  <TodayLiquidityCard value={currentLiquidity} />
                )}
              </section>
            }
            insights={
              <section
                className="panel today-details"
                aria-labelledby="today-insights-title"
              >
                <h3 id="today-insights-title">Insights & review</h3>
                <p className="today-caption">
                  Saved observations only. Reading this screen does not refresh,
                  accept or dismiss a financial decision. Captured or
                  invalidated numeric content is withheld.
                </p>
                {current.insights.items.length ? (
                  <ul className="today-insight-list">
                    {current.insights.items.map((item) => (
                      <li key={item.id}>
                        <h4>
                          {titles[item.rule_id] ??
                            "Financial observation needs review"}
                        </h4>
                        <p>
                          {item.content
                            ? "Current authorized insight"
                            : "Captured insight · refresh required before using its facts"}{" "}
                          · {item.effective_state}
                        </p>
                        <p>
                          Observed period: {item.period_start} to{" "}
                          {item.period_end_exclusive} (end excluded).
                        </p>
                        <Link href="/review">Open review inbox</Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>
                    No saved insights for this selection. This is not a
                    financial-health assessment.
                  </p>
                )}
                {current.insights.next_cursor && (
                  <p>
                    Only the first saved insight page is shown; use Review for
                    more.
                  </p>
                )}
              </section>
            }
          />
        </>
      )}
    </section>
  );
}
