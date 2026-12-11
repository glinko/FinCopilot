"use client";
import Link from "next/link";
import { useCallback, useState } from "react";
import { exactMoney } from "@/lib/financial";
import { tenantQueryKey } from "@/lib/tenant-controller";
import { qualityReason } from "@/lib/today-analytics";
import {
  readFutureInventory,
  readFutureResult,
  type FutureResult,
  type FuturePlan,
} from "@/lib/future-planning";
import { WorkspaceError, type Workspace } from "@/lib/workspaces";
import { useWorkspaces } from "./workspace-provider";
import { useDashboardRead } from "./use-dashboard-read";
import { usePresentationProof } from "./presentation-provider";
import { FuturePlanEditor } from "./future-plan-editor";
import "./future-planning.css";

const money = (
  value: NonNullable<
    FutureResult["liquidity"]["report"]["starting_cash"]
  > | null,
) =>
  value
    ? exactMoney(value.amount_minor, value.currency, value.currency_exponent)
    : "Unknown";
function Reasons({ values }: { values: string[] }) {
  const labels = [...new Set(values.map(qualityReason))];
  return labels.length ? (
    <ul className="future-reasons">
      {labels.map((label) => (
        <li key={label}>{label}</li>
      ))}
    </ul>
  ) : null;
}
export function FutureExplanation({
  value,
  workspace,
}: {
  value: FutureResult;
  workspace: Workspace;
}) {
  const { report } = value.liquidity,
    primary = report.primary;
  const business = workspace.type === "business";
  return (
    <>
      <section
        className="future-section"
        aria-labelledby="future-baseline-title"
      >
        <h3 id="future-baseline-title">
          {business
            ? "Estimated unallocated operating cash"
            : "Safe to Spend · baseline estimate"}
        </h3>
        <p>
          This deterministic planning estimate is not a spending guarantee,
          payment instruction or statistical forecast.
          {business
            ? " Business cash is not personal spending money or distributable profit."
            : " Business cash and credit limits are excluded."}
        </p>
        {report.readiness === "ready" && primary ? (
          <>
            <dl className="future-facts">
              <dt>Primary estimate · excludes every future inflow</dt>
              <dd>{money(primary.estimate)}</dd>
              <dt>Daily average for this horizon</dt>
              <dd>{money(primary.daily_allowance)}</dd>
              <dt>Minimum headroom after protected reserve</dt>
              <dd>
                {money(primary.minimum_headroom)} on{" "}
                {primary.minimum_headroom_date}
              </dd>
              <dt>Reserve shortfall</dt>
              <dd>{money(primary.reserve_shortfall)}</dd>
              <dt>Nominal negative-cash shortfall</dt>
              <dd>{money(primary.nominal_cash_shortfall)}</dd>
              <dt>Ending cash</dt>
              <dd>{money(primary.ending_cash)}</dd>
            </dl>
            <p>
              A zero estimate can coexist with a shortfall. A later paycheck
              never erases an earlier shortfall.
            </p>
          </>
        ) : (
          <div className="future-status" role="status">
            <h4>Estimate unavailable</h4>
            <p>
              Required cash, planning, ownership, coverage or freshness proof is
              missing. Unknown available cash is never replaced with current
              balance or zero.
            </p>
          </div>
        )}
        <Reasons
          values={[
            ...report.missing_requirements,
            ...value.liquidity.metric_readiness.missing_requirements,
            ...value.liquidity.metric_readiness.warnings,
            ...value.liquidity.warnings,
          ]}
        />
        <dl className="future-facts">
          <dt>Starting available cash</dt>
          <dd>{money(report.starting_cash)}</dd>
          <dt>Protected reserve</dt>
          <dd>{money(report.reserve)}</dd>
          <dt>Planning window</dt>
          <dd>
            {report.inputs.start} to {report.inputs.end_exclusive} (end
            excluded)
          </dd>
          <dt>Required outflows included</dt>
          <dd>{report.included_commitments.length}</dd>
          <dt>Selected accounts</dt>
          <dd>
            {report.inputs.account_ids.length}; excluded by the server:{" "}
            {report.excluded_accounts.length}
          </dd>
        </dl>
        <p>
          Only selected authorized cash accounts in {workspace.name} are
          considered. Required outflows use their maximum amount and earliest
          date; overdue outflows apply now. Reflected holds are not subtracted
          twice.
        </p>
      </section>
      <section className="future-section" aria-labelledby="future-income-title">
        <h3 id="future-income-title">Separate conditional result</h3>
        <p>
          Confirmed expected income is optional, dated and uncertain until
          received. This result never replaces the primary estimate above.
        </p>
        {report.conditional ? (
          <>
            <dl className="future-facts">
              <dt>Conditional estimate</dt>
              <dd>{money(report.conditional.estimate)}</dd>
              <dt>Conditional ending cash</dt>
              <dd>{money(report.conditional.ending_cash)}</dd>
              <dt>Conditional reserve shortfall</dt>
              <dd>{money(report.conditional.reserve_shortfall)}</dd>
              <dt>Lowest headroom date</dt>
              <dd>{report.conditional.minimum_headroom_date}</dd>
            </dl>
            <h4>Dated income assumptions</h4>
            {report.conditional.income_assumptions.length ? (
              <ul>
                {report.conditional.income_assumptions.map(
                  ([id, date, amount]) => (
                    <li key={id}>
                      {date} · {money(amount)}
                    </li>
                  ),
                )}
              </ul>
            ) : (
              <p>No future income contributions in this conditional result.</p>
            )}
            <p>
              Confirmed inflows use their minimum amount and latest date.
              Same-day required outflows are considered before income.
            </p>
          </>
        ) : (
          <p>
            No conditional result requested or established. The primary estimate
            still excludes all future income.
          </p>
        )}
        <Reasons values={report.conditional_missing} />
      </section>
      <section
        className="future-section"
        aria-labelledby="future-calendar-title"
      >
        <h3 id="future-calendar-title">Upcoming commitments and income</h3>
        {value.calendar ? (
          <>
            <p>
              Confirmed, overdue, matched, settled and needs-review states come
              from the server. Settled or already reflected payments are not
              deducted a second time. This calendar does not schedule payments
              or send notifications.
            </p>
            {value.calendar.truncated && (
              <p role="status">
                Only a bounded part of this calendar is available. It is not a
                complete commitments list.
              </p>
            )}
            <Reasons values={value.calendar.prepared.missing_requirements} />
            {value.calendar.prepared.calendar.length ? (
              <div
                className="future-table-scroll"
                tabIndex={0}
                role="region"
                aria-label="Commitment calendar table"
              >
                <table>
                  <caption>
                    Current planning occurrences · amounts and dates may be
                    ranges
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Due window</th>
                      <th scope="col">Kind</th>
                      <th scope="col">Amount range</th>
                      <th scope="col">State</th>
                      <th scope="col">Origin</th>
                    </tr>
                  </thead>
                  <tbody>
                    {value.calendar.prepared.calendar.map(
                      ({ occurrence, presentation }) => (
                        <tr key={occurrence.id}>
                          <td>
                            {occurrence.due
                              ? `${occurrence.due.start} to ${occurrence.due.end}`
                              : "Unknown"}
                          </td>
                          <td>{occurrence.kind.replaceAll("_", " ")}</td>
                          <td>
                            {occurrence.amount
                              ? `${money(occurrence.amount.minimum)} to ${money(occurrence.amount.maximum)}`
                              : "Unknown"}
                          </td>
                          <td>{presentation.replaceAll("_", " ")}</td>
                          <td>
                            {occurrence.origin === "recurring"
                              ? "Recurring evidence · confirmation required"
                              : "User-entered planning record"}
                          </td>
                        </tr>
                      ),
                    )}
                  </tbody>
                </table>
              </div>
            ) : (
              <p>
                No calendar entries were returned. This alone does not establish
                complete obligations or zero future expenses.
              </p>
            )}
          </>
        ) : (
          <div className="future-status" role="status">
            <h4>Calendar unavailable</h4>
            <p>
              A trusted reporting calendar or current planning source is
              unavailable. No dates or empty-calendar claim have been inferred.
            </p>
          </div>
        )}
      </section>
      <details className="future-section">
        <summary>Source observations and calculation assumptions</summary>
        <dl className="future-facts">
          <dt>Evaluated at</dt>
          <dd>{value.liquidity.evaluated_at}</dd>
          <dt>Rule version</dt>
          <dd>{report.rule_version}</dd>
          <dt>Source observation times</dt>
          <dd>
            {value.liquidity.balance_observed_at.length ? (
              <ul>
                {value.liquidity.balance_observed_at.map(([id, at]) => (
                  <li key={id}>{at ?? "Unknown observation time"}</li>
                ))}
              </ul>
            ) : (
              "Unknown"
            )}
          </dd>
        </dl>
        <p>
          Timestamps alone do not establish freshness. The server verifies the
          selected metric policy, current source rights and balance semantics
          for every read. Observed history does not make future income certain.
        </p>
        <p>
          Reserve modes, eligible accounts, coverage and dates below are
          explicit assumptions. Changing them requires confirmation and a
          current source revision.
        </p>
      </details>
    </>
  );
}

function SelectedFuturePlan({
  workspace,
  plan,
  onReload,
  onInvalidation,
}: {
  workspace: Workspace;
  plan: FuturePlan;
  onReload: () => void;
  onInvalidation: () => void;
}) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [conditional, setConditional] = useState(false);
  const key = JSON.stringify([
    tenantQueryKey(tenantScope, "future-plan"),
    workspace.id,
    plan.id,
    plan.revision,
    plan.current_evidence_revision,
    conditional,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readFutureResult(
          tenantScope,
          workspace,
          plan,
          conditional,
          signal,
        );
      } catch (error) {
        if (!signal.aborted && isCurrent() && error instanceof WorkspaceError)
          onInvalidation();
        throw error;
      }
    },
    [tenantScope, workspace, plan, conditional, isCurrent, onInvalidation],
  );
  const result = useDashboardRead(key, read, isCurrent);
  usePresentationProof(() =>
    result.data && !result.busy && !result.error && isCurrent()
      ? JSON.stringify([key, result.data])
      : null,
  );
  return (
    <div aria-busy={result.busy}>
      <label className="future-check">
        <input
          type="checkbox"
          checked={conditional}
          disabled={result.busy}
          onChange={(event) => setConditional(event.target.checked)}
        />
        <span>Request a separate result using confirmed future income</span>
      </label>
      {result.error ? (
        <div role="alert" className="future-status">
          <h3>Plan unavailable</h3>
          <p>{result.error}</p>
          <button type="button" onClick={onReload}>
            Reload current plans
          </button>
        </div>
      ) : result.data ? (
        <FutureExplanation value={result.data} workspace={workspace} />
      ) : (
        <p role="status">Verifying current plan, cash and source access…</p>
      )}
      {result.data && (
        <button type="button" disabled={result.busy} onClick={result.refresh}>
          Recheck current estimate
        </button>
      )}
    </div>
  );
}
function FutureWorkspace({ workspace }: { workspace: Workspace }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [selected, setSelected] = useState(""),
    [creating, setCreating] = useState(false),
    [edit, setEdit] = useState(false),
    [denial, setDenial] = useState(false);
  const [editorVersion, setEditorVersion] = useState(0);
  const [inventoryReload, setInventoryReload] = useState(0);
  const invalidate = useCallback(() => setDenial(true), []);
  const key = JSON.stringify([
    tenantQueryKey(tenantScope, "future-inventory"),
    workspace.id,
    inventoryReload,
  ]);
  const read = useCallback(
    (signal: AbortSignal) =>
      readFutureInventory(tenantScope, workspace, signal),
    [tenantScope, workspace],
  );
  const result = useDashboardRead(key, read, isCurrent);
  const data = denial ? null : result.data;
  const plan =
    data?.plans.find((row) => row.id === selected) ??
    (!selected ? data?.plans[0] : null) ??
    null;
  const proof = () =>
    data && !result.busy && !result.error && !denial && isCurrent()
      ? JSON.stringify([key, data])
      : null;
  usePresentationProof(proof);
  function reload() {
    setDenial(false);
    setEdit(false);
    setCreating(false);
    setEditorVersion((value) => value + 1);
    // Give explicit recovery a new read proof. The normal same-proof refresh
    // retains healthy data; it must never resurface an inventory denied by a
    // child read, even while the recovery request is still waiting or failing.
    setInventoryReload((value) => value + 1);
  }
  return (
    <div aria-busy={result.busy}>
      <header className="future-workspace-heading">
        <h2>{workspace.name} · planning</h2>
        <button type="button" disabled={result.busy} onClick={reload}>
          Reload current plans
        </button>
      </header>
      <p className="future-scope">
        {workspace.type === "business"
          ? "Operating cash for this business only; never personal spending money or profit."
          : "Personal and household plans never borrow cash from a business context."}{" "}
        Every estimate keeps one workspace, currency and selected cash-account
        set.
      </p>
      {result.error || denial ? (
        <div className="future-status" role="alert">
          <h3>Planning access unavailable</h3>
          <p>
            {result.error ||
              "Current access could not be verified. Previous plans and estimates have been removed."}
          </p>
        </div>
      ) : !data ? (
        <p role="status">
          Loading current planning records and permitted cash accounts…
        </p>
      ) : (
        <>
          {data.accountsLimited && (
            <p role="status">
              The account picker shows the first 100 permitted accounts. A
              selected plan can preserve additional current references; this
              list does not establish complete cash coverage.
            </p>
          )}
          <div className="future-plan-picker">
            {data.plans.length ? (
              <label>
                Saved plan
                <select
                  value={creating ? "" : (plan?.id ?? "")}
                  onChange={(event) => {
                    setSelected(event.target.value);
                    setCreating(false);
                    setEdit(false);
                  }}
                  disabled={result.busy || edit}
                >
                  <option disabled value="">
                    Choose a plan
                  </option>
                  {data.plans.map((row, index) => (
                    <option key={row.id} value={row.id}>
                      Plan {index + 1} · {row.inputs.start}–
                      {row.inputs.end_exclusive} · {row.currency} ·{" "}
                      {row.effective_state.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <p>
                No saved planning inputs. Create a plan with explicit cash
                accounts, dates, reserve and coverage.
              </p>
            )}
            <button
              type="button"
              disabled={result.busy || edit}
              onClick={() => {
                setCreating(true);
                setEdit(true);
                setEditorVersion((value) => value + 1);
              }}
            >
              Create a new plan
            </button>
            {plan && !creating && !edit && (
              <button
                type="button"
                disabled={result.busy}
                onClick={() => setEdit(true)}
              >
                Review or edit plan inputs
              </button>
            )}
            {edit && (
              <button
                type="button"
                onClick={() => {
                  setEdit(false);
                  setCreating(false);
                }}
              >
                Discard and close input editor
              </button>
            )}
          </div>
          {selected && !plan && !creating && (
            <p role="status">
              The selected plan is no longer in the current authorized list.
              Choose a current plan before continuing.
            </p>
          )}
          {plan && !creating && (
            <SelectedFuturePlan
              key={`${plan.id}:${plan.revision}:${plan.current_evidence_revision}`}
              workspace={workspace}
              plan={plan}
              onReload={reload}
              onInvalidation={invalidate}
            />
          )}
          {edit && (
            <section
              className="future-section"
              aria-labelledby="future-edit-title"
            >
              <h3 id="future-edit-title">
                {creating ? "Create planning inputs" : "Review planning inputs"}
              </h3>
              <FuturePlanEditor
                key={`${creating ? "new" : plan?.id}:${editorVersion}`}
                workspace={workspace}
                tenant={tenantScope}
                accounts={data.accounts}
                plan={creating ? null : plan}
                current={isCurrent}
                proof={proof}
                saved={(value) => {
                  setSelected(value.id);
                  setCreating(false);
                  setEdit(false);
                  // A confirmed write supersedes the displayed plan revision.
                  // Recollect under a new proof rather than retaining the old
                  // inventory and estimate while its replacement is loading.
                  setInventoryReload((generation) => generation + 1);
                }}
                denied={() => setDenial(true)}
              />
            </section>
          )}
          <p>
            <Link href="/review">Review transactions and commitments</Link> ·{" "}
            <Link href="/accounts">Manage source accounts</Link>
          </p>
        </>
      )}
    </div>
  );
}
export function FuturePlanning() {
  const { items, scope, status, tenantScope, isCurrent } = useWorkspaces();
  const [selected, setSelected] = useState("");
  const permitted =
    status === "ready" && scope?.tenant_id === tenantScope.tenant && isCurrent()
      ? items.filter(
          (workspace) =>
            scope.workspace_ids.includes(workspace.id) &&
            workspace.tenant_id === tenantScope.tenant &&
            workspace.role === "Owner" &&
            ["personal", "household", "business"].includes(workspace.type),
        )
      : [];
  const selectedWorkspace =
    (scope?.mode === "workspace"
      ? permitted[0]
      : permitted.find((row) => row.id === selected)) ??
    (!selected ? permitted[0] : null);
  const scopeKey = JSON.stringify([
    tenantQueryKey(tenantScope, "future"),
    scope,
  ]);
  return (
    <div className="future-planning">
      {status === "loading" ? (
        <p role="status">Verifying workspace access…</p>
      ) : status === "error" ? (
        <p role="alert">
          Workspace access could not be verified. Retry the workspace selection
          before continuing.
        </p>
      ) : !permitted.length ? (
        <section className="panel">
          <h2>No Owner planning context</h2>
          <p>
            Planning requires current Owner access to one selected workspace and
            its sources. Restricted business contributions do not grant source
            cash or planning access.
          </p>
          <Link href="/business-shares">
            View permitted business contributions
          </Link>
        </section>
      ) : (
        <>
          {scope?.mode === "unified" && (
            <div className="future-context-choice">
              <label>
                Planning workspace
                <select
                  value={selectedWorkspace?.id ?? ""}
                  onChange={(event) => setSelected(event.target.value)}
                >
                  <option disabled value="">
                    Choose a current workspace
                  </option>
                  {permitted.map((row) => (
                    <option value={row.id} key={row.id}>
                      {row.name} · {row.type}
                    </option>
                  ))}
                </select>
              </label>
              <p>
                Unified does not create a combined spendable balance. Choose the
                exact workspace for each plan; business and personal cash remain
                separate.
              </p>
            </div>
          )}
          {selectedWorkspace ? (
            <FutureWorkspace
              key={`${scopeKey}:${selectedWorkspace.id}`}
              workspace={selectedWorkspace}
            />
          ) : (
            <p role="status">
              The previous planning workspace is outside the current selection.
              Choose a current workspace before continuing.
            </p>
          )}
        </>
      )}
    </div>
  );
}
