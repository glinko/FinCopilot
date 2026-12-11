"use client";

import Link from "next/link";
import { useCallback, useRef, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { useDashboardRead } from "./use-dashboard-read";
import {
  usePresentationDraft,
  usePresentationProof,
} from "./presentation-provider";
import { FinancialBrowser } from "./financial-browser";
import { exactMoney } from "@/lib/financial";
import { tenantQueryKey } from "@/lib/tenant-controller";
import { qualityReason } from "@/lib/today-analytics";
import {
  defaultUnderstandQuery,
  understandContext,
  readUnderstand,
  readUnderstandTrends,
  understandComparison,
  understandPercent,
  validateUnderstandQuery,
  type UnderstandContext,
  type UnderstandQuery,
  type UnderstandReport,
  type UnderstandTrends,
} from "@/lib/understand";
import { UnderstandEvidence } from "./understand-evidence";
import { UnderstandBars } from "./understand-bars";
import "./understand-dashboard.css";

type S = components["schemas"];
const money = (value: S["MoneyValue"] | null) =>
  value
    ? exactMoney(value.amount_minor, value.currency, value.currency_exponent)
    : "Unknown";
const human = (value: string) => value.replaceAll("_", " ");
type EvidenceSelection = {
  label: string;
  amount: S["MoneyValue"] | null;
  ids: string[];
};

export function UnderstandDashboard() {
  const { items, scope, tenantScope, status } = useWorkspaces();
  if (status !== "ready" || !scope)
    return <p role="status">Verify your workspace before viewing analytics.</p>;
  const context = understandContext(items, scope, tenantScope.tenant);
  if (!context)
    return (
      <section className="panel">
        <h2>Source analytics unavailable</h2>
        <p>
          Owner source access is required for these reports. A shared business
          portion does not grant source access.
        </p>
        <Link href="/business-shares">Open granted business entries</Link>
      </section>
    );
  return (
    <ScopedUnderstand
      key={JSON.stringify([tenantQueryKey(tenantScope, "understand"), scope])}
      context={context}
    />
  );
}

function ScopedUnderstand({ context }: { context: UnderstandContext }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [query, setQuery] = useState(() => defaultUnderstandQuery(context));
  const [draft, setDraft] = useState(query),
    [filterError, setFilterError] = useState("");
  const [tab, setTab] = useState<"reports" | "comparison" | "history">(
    "reports",
  );
  const [denied, setDenied] = useState<UnderstandReport | null>(null);
  const queryKey = JSON.stringify(query),
    proof = JSON.stringify([
      tenantQueryKey(tenantScope, "understand-report"),
      queryKey,
    ]);
  const read = useCallback(
    (signal: AbortSignal) =>
      readUnderstand(tenantScope, JSON.parse(queryKey), signal),
    [tenantScope, queryKey],
  );
  const result = useDashboardRead(proof, read, isCurrent, tab === "reports");
  const data = result.data !== denied ? result.data : null;
  const presentationProof = () =>
    !isCurrent()
      ? null
      : tab !== "reports"
        ? JSON.stringify([proof, tab])
        : !result.busy && data && !result.error
          ? JSON.stringify([proof, data])
          : null;
  usePresentationProof(presentationProof);
  function applyFilters() {
    if (result.busy && data) return false;
    try {
      validateUnderstandQuery(draft);
    } catch {
      setFilterError(
        "Choose valid dates and a supported reporting basis. The end date is excluded.",
      );
      return false;
    }
    setFilterError("");
    setQuery(draft);
    if (JSON.stringify(draft) === queryKey) result.refresh();
    return true;
  }
  usePresentationDraft({
    label: "Understand report filters",
    dirty: () => JSON.stringify(draft) !== queryKey,
    proof: presentationProof,
    save: async () => applyFilters(),
    discard: () => {
      setDraft(query);
      setFilterError("");
    },
  });
  return (
    <div className="understand-dashboard">
      <div className="understand-scope">
        <p>
          <strong>{context.names.join(" · ")}</strong> · {human(context.view)}
        </p>
        <p>
          Source facts and confirmed interpretations stay separate. Currencies
          and ownership contexts are never treated as freely interchangeable
          cash.
        </p>
      </div>
      <nav className="understand-tabs" aria-label="Understand views">
        {(["reports", "comparison", "history"] as const).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={tab === value}
            onClick={() => setTab(value)}
          >
            {value === "reports"
              ? "Reports"
              : value === "comparison"
                ? "Compare periods"
                : "Search stored history"}
          </button>
        ))}
      </nav>
      {tab !== "history" && (
        <form
          className="understand-filters"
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
              onChange={(event) =>
                setDraft({ ...draft, start: event.target.value })
              }
            />
          </label>
          <label>
            End date (excluded)
            <input
              type="date"
              required
              value={draft.end_exclusive}
              onChange={(event) =>
                setDraft({ ...draft, end_exclusive: event.target.value })
              }
            />
          </label>
          <label>
            Currency
            <select
              value={draft.currency ?? ""}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  currency: (event.target.value as "USD" | "EUR") || null,
                })
              }
            >
              <option value="">Separate currencies</option>
              <option value="USD">USD</option>
              <option value="EUR">EUR</option>
            </select>
          </label>
          <label>
            Reporting basis
            <select
              value={draft.basis}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  basis: event.target.value as UnderstandQuery["basis"],
                })
              }
            >
              <option value="account_activity">Source account activity</option>
              <option value="economic_purpose">Economic purpose</option>
            </select>
          </label>
          <label className="understand-checkbox">
            <input
              type="checkbox"
              checked={draft.include_pending}
              onChange={(event) =>
                setDraft({ ...draft, include_pending: event.target.checked })
              }
            />
            Include pending observations
          </label>
          <button type="submit" disabled={!!data && result.busy}>
            Apply report filters
          </button>
          {filterError && <p role="alert">{filterError}</p>}
        </form>
      )}
      {tab === "reports" && (
        <section aria-label="Current financial reports" aria-busy={result.busy}>
          {result.busy && !data && (
            <p role="status">Reading current authorized financial results…</p>
          )}
          {(result.error || (denied === result.data && denied)) && (
            <p role="alert">
              Report evidence is unavailable or changed.{" "}
              <button type="button" onClick={result.refresh}>
                Reload report
              </button>
            </p>
          )}
          {data && (
            <UnderstandReportView
              key={JSON.stringify([proof, data.revision, data.source_revision])}
              data={data}
              query={query}
              onEvidenceInvalid={() => setDenied(data)}
            />
          )}
        </section>
      )}
      {tab === "comparison" && (
        <UnderstandComparison key={queryKey} query={query} />
      )}
      {tab === "history" && (
        <div>
          <p>
            History uses independent server search and pagination. Its raw bank
            amounts are not a substitute for the report&apos;s economic
            contributions.
          </p>
          <FinancialBrowser />
        </div>
      )}
      <p className="understand-footer">
        <Link href="/business-shares">Granted business portions</Link> use their
        separate current grant scope and permitted fields.
      </p>
    </div>
  );
}

function Reasons({ values }: { values: string[] }) {
  return values.length ? (
    <ul className="understand-reasons">
      {[...new Set(values)].map((value) => (
        <li key={value}>{qualityReason(value)}</li>
      ))}
    </ul>
  ) : null;
}

export function UnderstandReportView({
  data,
  query,
  onEvidenceInvalid,
}: {
  data: UnderstandReport;
  query: UnderstandQuery;
  onEvidenceInvalid: () => void;
}) {
  const [dimension, setDimension] = useState<
    "category" | "merchant" | "period"
  >("category");
  const [selection, updateSelection] = useState<EvidenceSelection | null>(null);
  const trigger = useRef<HTMLElement | null>(null);
  const setSelection = (next: EvidenceSelection | null) => {
    if (next && document.activeElement instanceof HTMLElement)
      trigger.current = document.activeElement;
    updateSelection(next);
    if (!next) trigger.current?.focus();
  };
  return (
    <div className="understand-report">
      <header>
        <h2>Income, spending & cash flow</h2>
        <p>
          {query.start} to {query.end_exclusive} (excluded) ·{" "}
          {human(query.basis)}
        </p>
        <p className="small-note">
          Evaluated {data.evaluated_at}. Charts and tables below share one
          server result and revision.
        </p>
      </header>
      {!data.income.groups.length && !data.cash.groups.length && (
        <p>
          No observations in this authorized reporting window. Complete totals
          have not been established.
        </p>
      )}
      <label className="understand-dimension">
        Spending breakdown
        <select
          value={dimension}
          onChange={(event) => {
            setDimension(event.target.value as typeof dimension);
            setSelection(null);
          }}
        >
          <option value="category">Category</option>
          <option value="merchant">Merchant</option>
          <option value="period">Period</option>
        </select>
      </label>
      {data.income.groups.map((group) => {
        const spending = group.spending;
        const buckets =
          spending?.buckets.filter(
            (bucket) => bucket.dimension === dimension,
          ) ?? [];
        return (
          <section
            className="understand-currency"
            key={group.currency}
            aria-label={`Income and spending · ${group.currency}`}
          >
            <h3>{group.currency} · Income & spending</h3>
            <div className="understand-total-line">
              <Metric
                title="Income"
                value={group.income}
                onSelect={setSelection}
              />
              <div>
                <h4>Net spending</h4>
                <p>
                  <strong>{money(spending?.complete?.net ?? null)}</strong> ·
                  Qualified complete value
                </p>
                <p>
                  Observed subtotal: {money(spending?.observed?.net ?? null)}
                </p>
                <p>
                  {spending ? human(spending.coverage) : "Spending unavailable"}
                </p>
              </div>
              <Metric
                title="Economic surplus"
                value={group.economic_surplus}
                onSelect={setSelection}
              />
            </div>
            <Reasons
              values={[
                ...group.missing_requirements,
                ...group.warnings,
                ...(spending?.missing_requirements ?? []),
                ...(spending?.warnings ?? []),
              ]}
            />
            <h4>Observed spending by {dimension}</h4>
            <p>
              Net of verified refunds. Negative values represent net refunds.
              These are observations, not proof of complete history.
            </p>
            {buckets.length ? (
              <>
                <UnderstandBars
                  rows={buckets.map((bucket, index) => ({
                    key: `${bucket.key}:${index}`,
                    label: bucket.key,
                    amount: bucket.amounts.net,
                    ids: bucket.amounts.transaction_ids,
                  }))}
                  label={`Observed ${dimension} spending · ${group.currency}`}
                  onSelect={setSelection}
                />
                <div
                  className="understand-table-wrap"
                  tabIndex={0}
                  role="region"
                  aria-label={`${dimension} spending table · ${group.currency}`}
                >
                  <table>
                    <caption>
                      Exact {dimension} spending values · {group.currency}
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">{human(dimension)}</th>
                        <th scope="col">Gross purchases</th>
                        <th scope="col">Refunds</th>
                        <th scope="col">Net</th>
                        <th scope="col">Transactions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {buckets.map((bucket, index) => (
                        <tr key={`${bucket.key}:${index}`}>
                          <th scope="row">
                            <button
                              type="button"
                              disabled={!bucket.amounts.transaction_ids.length}
                              onClick={() =>
                                setSelection({
                                  label: bucket.key,
                                  amount: bucket.amounts.net,
                                  ids: bucket.amounts.transaction_ids,
                                })
                              }
                            >
                              {bucket.key}
                            </button>
                          </th>
                          <td>{money(bucket.amounts.gross)}</td>
                          <td>{money(bucket.amounts.refunds)}</td>
                          <td>{money(bucket.amounts.net)}</td>
                          <td>{bucket.amounts.transaction_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <p>
                No classified spending buckets in this observed subset.
                Unclassified activity may still exist.
              </p>
            )}
            {(spending?.unresolved || group.unresolved) && (
              <p>
                Unresolved activity is separate; it has not been silently
                classified as spending or income.
              </p>
            )}
            {spending?.pending && (
              <p>
                Pending activity is provisional and may change before posting.
              </p>
            )}
            <h4>Income sources</h4>
            {group.sources.length ? (
              <>
                <UnderstandBars
                  rows={group.sources.map((source) => ({
                    key: source.key,
                    label: source.merchant ?? human(source.kind),
                    amount: source.amount,
                    ids: source.transaction_ids,
                  }))}
                  label={`Observed income sources · ${group.currency}`}
                  onSelect={setSelection}
                />
                <div
                  className="understand-table-wrap"
                  tabIndex={0}
                  role="region"
                  aria-label={`Income sources table · ${group.currency}`}
                >
                  <table>
                    <caption>
                      Exact observed income sources · {group.currency}
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">Source</th>
                        <th scope="col">Kind</th>
                        <th scope="col">Amount</th>
                        <th scope="col">Transactions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {group.sources.map((source) => (
                        <tr key={source.key}>
                          <th scope="row">
                            <button
                              type="button"
                              onClick={() =>
                                setSelection({
                                  label: source.merchant ?? human(source.kind),
                                  amount: source.amount,
                                  ids: source.transaction_ids,
                                })
                              }
                            >
                              {source.merchant ?? "Unknown merchant"}
                            </button>
                          </th>
                          <td>{human(source.kind)}</td>
                          <td>{money(source.amount)}</td>
                          <td>{source.transaction_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <p>No verified income source observations in this window.</p>
            )}
          </section>
        );
      })}
      {data.cash.groups.map((group) => (
        <section
          key={group.currency}
          className="understand-currency"
          aria-label={`Cash movement · ${group.currency}`}
        >
          <h3>{group.currency} · Cash movement</h3>
          <p>
            Cash movement includes financing separately. It is not income,
            profit or spendable cash.
          </p>
          <div className="understand-total-line">
            <Metric
              title="Cash inflows"
              value={group.inflows}
              onSelect={setSelection}
            />
            <Metric
              title="Cash outflows"
              value={group.outflows}
              onSelect={setSelection}
            />
            <Metric
              title="Net cash movement"
              value={group.net}
              onSelect={setSelection}
            />
          </div>
          <Reasons
            values={[...group.missing_requirements, ...group.warnings]}
          />
          <UnderstandBars
            rows={group.periods.map((bucket) => ({
              key: bucket.key,
              label: bucket.key,
              amount: bucket.net,
              ids: bucket.transaction_ids,
            }))}
            label={`Observed net cash movement by period · ${group.currency}`}
            onSelect={setSelection}
          />
          <div
            className="understand-table-wrap"
            tabIndex={0}
            role="region"
            aria-label={`Cash movement table · ${group.currency}`}
          >
            <table>
              <caption>Exact observed cash movement · {group.currency}</caption>
              <thead>
                <tr>
                  <th scope="col">Period</th>
                  <th scope="col">Inflows</th>
                  <th scope="col">Outflows</th>
                  <th scope="col">Net</th>
                  <th scope="col">Financing inflows</th>
                  <th scope="col">Financing outflows</th>
                </tr>
              </thead>
              <tbody>
                {group.periods.map((bucket) => (
                  <tr key={bucket.key}>
                    <th scope="row">
                      <button
                        type="button"
                        disabled={!bucket.transaction_ids.length}
                        onClick={() =>
                          setSelection({
                            label: `Cash movement · ${bucket.key}`,
                            amount: bucket.net,
                            ids: bucket.transaction_ids,
                          })
                        }
                      >
                        {bucket.key}
                      </button>
                    </th>
                    <td>{money(bucket.inflows)}</td>
                    <td>{money(bucket.outflows)}</td>
                    <td>{money(bucket.net)}</td>
                    <td>{money(bucket.financing_inflows)}</td>
                    <td>{money(bucket.financing_outflows)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Observed cross-context transfer legs:{" "}
            {money(group.cross_context_transfers.observed)}. Confirmed internal
            transfers are treated by the shared server engine.
          </p>
        </section>
      ))}
      {selection && (
        <UnderstandEvidence
          key={JSON.stringify([data.source_revision, selection])}
          data={data}
          query={query}
          selection={selection}
          onClose={() => setSelection(null)}
          onInvalid={onEvidenceInvalid}
        />
      )}
    </div>
  );
}

function Metric({
  title,
  value,
  onSelect,
}: {
  title: string;
  value: S["MetricValueView"];
  onSelect: (selection: EvidenceSelection) => void;
}) {
  return (
    <div>
      <h4>{title}</h4>
      <p>
        <strong>{money(value.complete)}</strong> · Qualified complete value
      </p>
      <p>Observed subtotal: {money(value.observed)}</p>
      <p>{human(value.status)}</p>
      <Reasons values={[...value.missing_requirements, ...value.warnings]} />
      {value.transaction_ids.length > 0 && (
        <button
          type="button"
          onClick={() =>
            onSelect({
              label: title,
              amount: value.observed,
              ids: value.transaction_ids,
            })
          }
        >
          View {title.toLowerCase()} evidence
        </button>
      )}
    </div>
  );
}

function UnderstandComparison({ query }: { query: UnderstandQuery }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [mode, setMode] = useState<"previous_period" | "month_to_date">(
    "previous_period",
  );
  const [appliedMode, setAppliedMode] = useState(mode);
  const [request, setRequest] = useState(() =>
    understandComparison(query, "previous_period"),
  );
  const [denied, setDenied] = useState<UnderstandTrends | null>(null);
  const [selected, setSelected] = useState<{
    revision: string;
    frame: "current" | "previous";
    selection: EvidenceSelection;
  } | null>(null);
  const trigger = useRef<HTMLElement | null>(null);
  const requestKey = JSON.stringify(request),
    proof = JSON.stringify([
      tenantQueryKey(tenantScope, "understand-trends"),
      requestKey,
    ]);
  const read = useCallback(
    (signal: AbortSignal) =>
      readUnderstandTrends(tenantScope, JSON.parse(requestKey), signal),
    [tenantScope, requestKey],
  );
  const result = useDashboardRead(proof, read, isCurrent);
  const data = result.data !== denied ? result.data : null;
  const activeSelection =
    selected?.revision === data?.revision ? selected : null;
  const presentationProof = () =>
    data && !result.busy && !result.error && isCurrent()
      ? JSON.stringify([proof, data, activeSelection])
      : null;
  usePresentationProof(presentationProof);
  function applyComparison() {
    if (result.busy || !isCurrent()) return false;
    const next = understandComparison(query, mode);
    setSelected(null);
    setAppliedMode(mode);
    setRequest(next);
    if (requestKey === JSON.stringify(next)) result.refresh();
    return true;
  }
  function evidenceButton(
    metric: S["MetricComparisonView"],
    label: string,
    frame: "current" | "previous",
  ) {
    const ids = frame === "current" ? metric.current_ids : metric.previous_ids;
    return (
      <button
        type="button"
        disabled={!ids.length}
        onClick={() => {
          if (!data) return;
          if (document.activeElement instanceof HTMLElement)
            trigger.current = document.activeElement;
          setSelected({
            revision: data.revision,
            frame,
            selection: {
              label: `${frame === "current" ? "Current" : "Previous"} ${label}`,
              amount:
                frame === "current"
                  ? metric.current_observed
                  : metric.previous_observed,
              ids,
            },
          });
        }}
      >
        View {frame} {label} evidence
      </button>
    );
  }
  usePresentationDraft({
    label: "Comparison period",
    dirty: () => mode !== appliedMode,
    proof: presentationProof,
    save: async () => applyComparison(),
    discard: () => setMode(appliedMode),
  });
  return (
    <section
      className="understand-comparison"
      aria-labelledby="understand-compare-title"
      aria-busy={result.busy}
    >
      <h2 id="understand-compare-title">Compare observed periods</h2>
      <p>
        Missing history or changed sources can make a comparison unavailable. An
        undefined percentage is not zero growth.
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          applyComparison();
        }}
      >
        <label>
          Comparison
          <select
            value={mode}
            onChange={(event) => setMode(event.target.value as typeof mode)}
          >
            <option value="previous_period">
              Previous equal-length period
            </option>
            <option value="month_to_date">
              Month to date · equal common elapsed days
            </option>
          </select>
        </label>
        <button type="submit" disabled={result.busy}>
          Compare periods
        </button>
      </form>
      {result.busy && !data && (
        <p role="status">
          Reading both currently authorized reporting windows…
        </p>
      )}
      {(result.error || (denied && denied === result.data)) && (
        <p role="alert">
          Comparison unavailable or its evidence changed. {result.error}{" "}
          <button type="button" onClick={result.refresh}>
            Retry comparison
          </button>
        </p>
      )}
      {data && (
        <>
          <p>
            Current: {data.report.periods.current.start} to{" "}
            {data.report.periods.current.end_exclusive} (excluded). Previous:{" "}
            {data.report.periods.previous.start} to{" "}
            {data.report.periods.previous.end_exclusive} (excluded).
          </p>
          {appliedMode === "month_to_date" && (
            <p>
              Uses the common elapsed calendar days; a shorter previous month
              can clip the current window. Exact compared dates are shown above.
            </p>
          )}
          <Reasons
            values={[...data.report.warnings, ...data.report.periods.warnings]}
          />
          {data.report.groups.map((group) => (
            <div key={group.currency}>
              <h3>{group.currency}</h3>
              <Reasons values={group.warnings} />
              <div
                className="understand-table-wrap"
                tabIndex={0}
                role="region"
                aria-label={`Period comparison table · ${group.currency}`}
              >
                <table>
                  <caption>Period changes · {group.currency}</caption>
                  <thead>
                    <tr>
                      <th scope="col">Metric</th>
                      <th scope="col">Current observed</th>
                      <th scope="col">Previous observed</th>
                      <th scope="col">Observed change</th>
                      <th scope="col">Qualified change</th>
                      <th scope="col">Relative change</th>
                      <th scope="col">Comparison</th>
                    </tr>
                  </thead>
                  <tbody>
                    {group.metrics.map((metric) => (
                      <tr key={metric.metric_id}>
                        <th scope="row">{human(metric.metric_id)}</th>
                        <td>
                          {money(metric.current_observed)}
                          <br />
                          {evidenceButton(
                            metric,
                            human(metric.metric_id),
                            "current",
                          )}
                        </td>
                        <td>
                          {money(metric.previous_observed)}
                          <br />
                          {evidenceButton(
                            metric,
                            human(metric.metric_id),
                            "previous",
                          )}
                        </td>
                        <td>{money(metric.observed_change)}</td>
                        <td>{money(metric.absolute_change)}</td>
                        <td>{understandPercent(metric.relative_change)}</td>
                        <td>
                          {metric.comparable ? "Comparable" : "Not comparable"}
                          <Reasons values={metric.warnings} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {group.contributors.length > 0 && (
                <details>
                  <summary>
                    Merchant and category contributions to changes
                  </summary>
                  <ul>
                    {group.contributors.map((entry, index) => (
                      <li key={`${entry.dimension}:${entry.key}:${index}`}>
                        {human(entry.dimension)} · {entry.key}: observed change{" "}
                        {money(entry.change.observed_change)};{" "}
                        {entry.change.comparable
                          ? `qualified change ${money(entry.change.absolute_change)}`
                          : "not comparable"}
                        .<Reasons values={entry.change.warnings} />
                        <p>
                          Current observed:{" "}
                          {money(entry.change.current_observed)}. Previous
                          observed: {money(entry.change.previous_observed)}.
                        </p>
                        {evidenceButton(
                          entry.change,
                          `${human(entry.dimension)} ${entry.key}`,
                          "current",
                        )}{" "}
                        {evidenceButton(
                          entry.change,
                          `${human(entry.dimension)} ${entry.key}`,
                          "previous",
                        )}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          ))}
          <p className="small-note">
            Percentages truncate to two decimal places. Undefined includes zero
            or unavailable previous baselines. Observed changes alone do not
            establish a trend.
          </p>
          {activeSelection && (
            <UnderstandEvidence
              key={JSON.stringify([data.revision, activeSelection])}
              data={{
                scope_key:
                  activeSelection.frame === "current"
                    ? data.scope_key
                    : data.previous_scope_key,
                authority_revision: data.authority_revision,
                source_revision:
                  activeSelection.frame === "current"
                    ? data.current_source_revision
                    : data.previous_source_revision,
              }}
              query={
                activeSelection.frame === "current"
                  ? request.query
                  : data.previous_query
              }
              selection={activeSelection.selection}
              onInvalid={() => setDenied(data)}
              onClose={() => {
                setSelected(null);
                trigger.current?.focus();
              }}
            />
          )}
        </>
      )}
    </section>
  );
}
