"use client";

import Link from "next/link";
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  amountMinor,
  amountText,
  exactMoney,
  financialMessage,
} from "@/lib/financial";
import { tenantQueryKey, type TenantScope } from "@/lib/tenant-controller";
import { qualityReason } from "@/lib/today-analytics";
import {
  getVerificationMasked,
  subscribeVerificationMask,
} from "@/lib/session-fetch";
import { WorkspaceError, type Workspace } from "@/lib/workspaces";
import {
  defaultReviewQuery,
  validateReviewQuery,
  readReviewSeries,
  readReviewSeriesDetail,
  refreshReviewSeries,
  writeReviewSeries,
  reviewCadences,
  readReviewRelationships,
  writeReviewRelationship,
  readReviewTransactions,
  proposeReviewRelationship,
  type ReviewQuery,
  type ReviewSeries,
  type ReviewSeriesDecision,
  type ReviewRelationship,
} from "@/lib/review-inbox";
import { FinancialBrowser } from "./financial-browser";
import { FinancialQuality } from "./financial-quality";
import { useWorkspaces } from "./workspace-provider";
import { useDashboardRead } from "./use-dashboard-read";
import {
  usePresentationProof,
  usePresentationDraft,
} from "./presentation-provider";
import { usePresentationForm } from "./presentation-form";
import { ReviewCommitments } from "./review-commitments";
import "./review-inbox.css";

const human = (value: string) => value.replaceAll("_", " ");
type Context = {
  tenant: TenantScope;
  workspace: Workspace;
  query: ReviewQuery;
  current: () => boolean;
  denied: () => void;
};
type Proof = () => string | null;
function notifyReviewChanged(context: Context) {
  window.dispatchEvent(
    new CustomEvent("fincopilot:review-changed", {
      detail: {
        tenant_id: context.tenant.tenant,
        workspace_id: context.workspace.id,
      },
    }),
  );
}
function useReviewChangeNotice(context: Context) {
  const [changed, setChanged] = useState(false);
  useEffect(() => {
    const change = (event: Event) => {
      const detail = (
        event as CustomEvent<{ tenant_id: string; workspace_id: string }>
      ).detail;
      if (
        detail?.tenant_id === context.tenant.tenant &&
        detail.workspace_id === context.workspace.id
      )
        setChanged(true);
    };
    window.addEventListener("fincopilot:review-changed", change);
    return () =>
      window.removeEventListener("fincopilot:review-changed", change);
  }, [context]);
  return { changed, clear: () => setChanged(false) };
}
/** One submitted operation only. An unconfirmed response never becomes a retry. */
function useReviewAction(
  current: () => boolean,
  denied: () => void,
  proof: Proof,
) {
  const [busy, setBusy] = useState(false),
    [blocked, setBlocked] = useState(false),
    [error, setError] = useState("");
  const pending = useRef<AbortController | null>(null),
    alive = useRef(true);
  const latest = useRef({ current, denied, proof });
  useLayoutEffect(() => {
    latest.current = { current, denied, proof };
  });
  useEffect(() => {
    alive.current = true;
    const unsubscribe = subscribeVerificationMask(() => {
      if (getVerificationMasked() && pending.current) {
        pending.current.abort();
        setBusy(false);
        setBlocked(true);
        setError(
          "Access is being verified. The result is unconfirmed; reload current records before another save.",
        );
      }
    });
    return () => {
      alive.current = false;
      pending.current?.abort();
      unsubscribe();
    };
  }, []);
  async function run<T>(
    operation: (signal: AbortSignal, valid: () => boolean) => Promise<T>,
  ): Promise<T | null> {
    if (
      pending.current ||
      blocked ||
      !latest.current.current() ||
      !latest.current.proof() ||
      getVerificationMasked()
    )
      return null;
    const abort = new AbortController(),
      authority = latest.current.proof();
    pending.current = abort;
    setBusy(true);
    setError("");
    const valid = () =>
      alive.current &&
      !abort.signal.aborted &&
      latest.current.current() &&
      !getVerificationMasked() &&
      authority === latest.current.proof();
    try {
      const result = await operation(
        AbortSignal.any([abort.signal, AbortSignal.timeout(12000)]),
        valid,
      );
      if (!valid()) {
        if (alive.current) setBlocked(true);
        return null;
      }
      return result;
    } catch (failure) {
      if (alive.current && latest.current.current()) {
        const code = failure instanceof WorkspaceError ? failure.status : 0;
        if (code === 403 || code === 404) latest.current.denied();
        setBlocked(code !== 422);
        setError(
          code === 422
            ? "Check the decision, exact amount and date range. Your draft was kept."
            : financialMessage(code),
        );
      }
      return null;
    } finally {
      if (pending.current === abort) pending.current = null;
      if (alive.current) setBusy(false);
    }
  }
  return {
    busy,
    blocked,
    error,
    run,
    reset: () => {
      setBlocked(false);
      setError("");
    },
    invalid: (message: string) => setError(message),
  };
}
function ReviewNotes({ values }: { values: string[] }) {
  return values.length ? (
    <ul className="review-notes">
      {[...new Set(values)].map((value) => (
        <li key={value}>{qualityReason(value)}</li>
      ))}
    </ul>
  ) : null;
}
function SeriesDecision({
  row,
  context,
  proof,
  saved,
  refreshed,
}: {
  row: ReviewSeries;
  context: Context;
  proof: Proof;
  saved: () => void;
  refreshed: boolean;
}) {
  const candidate = "merchant" in row.candidate ? row.candidate : null;
  const [state, setState] = useState<ReviewSeriesDecision["state"]>(
    row.state === "inferred" ||
      row.state === "needs_review" ||
      row.state === "possibly_inactive"
      ? !candidate ||
        (candidate.delivery === "captured_requires_refresh" && !refreshed)
        ? "dismissed"
        : "confirmed"
      : row.state,
  );
  const [cadence, setCadence] = useState(row.override.cadence ?? "");
  const [amount, setAmount] = useState(
    row.override.amount_minor ? amountText(row.override.amount_minor, 2) : "",
  );
  const [start, setStart] = useState(row.override.expected_start ?? ""),
    [end, setEnd] = useState(row.override.expected_end ?? "");
  const [confirmed, setConfirmed] = useState(false);
  const form = useRef<HTMLFormElement | null>(null);
  const action = useReviewAction(context.current, context.denied, proof);
  const { bindForm, complete } = usePresentationForm({
    label: "Recurring series decision",
    proof: () => (action.blocked ? null : proof()),
  });
  const captured =
    !candidate ||
    (candidate.delivery === "captured_requires_refresh" && !refreshed);
  async function save() {
    if (
      !confirmed ||
      !form.current?.reportValidity() ||
      (captured && state === "confirmed")
    )
      return;
    let minor: string | null;
    try {
      minor = amount ? amountMinor(amount, 2) : null;
    } catch {
      action.invalid(
        "Enter an exact positive amount with at most two decimal places.",
      );
      return;
    }
    const decision: Omit<
      ReviewSeriesDecision,
      "expected_revision" | "evidence_revision" | "request_id"
    > = {
      state,
      confirmed: true,
      cadence: (cadence || null) as ReviewSeriesDecision["cadence"],
      amount_minor: minor,
      expected_start: start || null,
      expected_end: end || null,
    };
    if (
      (decision.amount_minor &&
        !/^[1-9][0-9]{0,18}$/.test(decision.amount_minor)) ||
      !!start !== !!end ||
      (start && start > end)
    ) {
      action.invalid(
        "Choose a positive amount and a complete valid expected date window. Your draft was kept.",
      );
      return;
    }
    const result = await action.run((signal, valid) =>
      writeReviewSeries(
        context.tenant,
        context.query,
        row,
        decision,
        crypto.randomUUID(),
        signal,
        valid,
      ),
    );
    complete(!!result);
    if (result) {
      notifyReviewChanged(context);
      saved();
    }
  }
  return (
    <form
      ref={(node) => {
        form.current = node;
        bindForm(node);
      }}
      className="review-editor"
      onChange={() => setConfirmed(false)}
      onSubmit={(event) => {
        event.preventDefault();
        void save();
      }}
    >
      <fieldset disabled={action.busy || action.blocked || !proof()}>
        <legend>Review recurring pattern</legend>
        {captured && (
          <p role="status">
            The stored evidence needs a local refresh before this pattern can be
            confirmed. You can still pause, dismiss or end it explicitly.
          </p>
        )}
        <div className="review-fields">
          <label>
            Recurring decision
            <select
              value={state}
              onChange={(event) =>
                setState(event.target.value as ReviewSeriesDecision["state"])
              }
            >
              <option value="confirmed" disabled={captured}>
                Confirm recurring pattern
              </option>
              <option value="paused">Pause</option>
              <option value="dismissed">Dismiss suggestion</option>
              <option value="ended">Mark ended</option>
            </select>
          </label>
          <label>
            Cadence override
            <select
              value={cadence}
              disabled={!candidate}
              onChange={(event) =>
                setCadence(event.target.value as typeof cadence)
              }
            >
              <option value="">Keep current evidence</option>
              {reviewCadences.map((value) => (
                <option key={value} value={value}>
                  {human(value)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Amount override (
            {candidate?.typical_amount.currency ??
              "stored currency unavailable"}
            )
            <input
              disabled={!candidate}
              inputMode="decimal"
              pattern="(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?"
              maxLength={22}
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
            />
          </label>
          <label>
            Expected window start
            <input
              type="date"
              disabled={!candidate}
              required={!!end}
              value={start}
              onChange={(event) => setStart(event.target.value)}
            />
          </label>
          <label>
            Expected window end
            <input
              type="date"
              disabled={!candidate}
              min={start || undefined}
              required={!!start}
              value={end}
              onChange={(event) => setEnd(event.target.value)}
            />
          </label>
        </div>
        <label className="review-check">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(event) => {
              event.stopPropagation();
              setConfirmed(event.target.checked);
            }}
          />
          I confirm this recurring decision. It does not create or pay a bill.
        </label>
        <button type="submit" disabled={!confirmed}>
          Save recurring decision
        </button>
      </fieldset>
      {action.error && <p role="alert">{action.error}</p>}
    </form>
  );
}
function SeriesDetails({
  id,
  context,
  saved,
  fresh,
  parentProof,
}: {
  id: string;
  context: Context;
  saved: () => void;
  fresh: ReviewSeries | null;
  parentProof: Proof;
}) {
  const key = JSON.stringify([
    tenantQueryKey(context.tenant, "review-series-detail"),
    context.query,
    id,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readReviewSeriesDetail(
          context.tenant,
          context.query,
          id,
          signal,
        );
      } catch (error) {
        if (
          !signal.aborted &&
          error instanceof WorkspaceError &&
          [403, 404].includes(error.status)
        )
          context.denied();
        throw error;
      }
    },
    [context, id],
  );
  const result = useDashboardRead(key, read, context.current);
  const proof = () =>
    result.data &&
    !result.busy &&
    !result.error &&
    context.current() &&
    parentProof()
      ? JSON.stringify([key, result.data])
      : null;
  usePresentationProof(proof);
  if (result.error)
    return (
      <p role="alert">
        {result.error} <button onClick={saved}>Reload recurring records</button>
      </p>
    );
  if (!result.data)
    return (
      <p role="status">
        Verifying current recurring evidence and decision history…
      </p>
    );
  const { series, history } = result.data,
    candidate = "merchant" in series.candidate ? series.candidate : null;
  // SQL deliberately labels later reads captured. Only the response of this
  // explicit detector refresh proves a current detection, and only while the
  // same source and review revisions still match a separately verified read.
  const refreshed =
    !!fresh &&
    fresh.id === series.id &&
    fresh.revision === series.revision &&
    fresh.current_evidence_revision === series.current_evidence_revision &&
    fresh.evidence_revision === series.evidence_revision &&
    fresh.evidence_revision === fresh.current_evidence_revision &&
    "merchant" in fresh.candidate;
  return (
    <section
      className="review-details"
      aria-label="Recurring evidence and decision"
    >
      <h4>{candidate?.merchant ?? "Stored recurring pattern"}</h4>
      {candidate ? (
        <>
          <dl className="review-facts">
            <dt>Current decision</dt>
            <dd>{human(series.effective_state)}</dd>
            <dt>Evidence</dt>
            <dd>
              {human(candidate.evidence_level)} ·{" "}
              {candidate.variable
                ? "variable amount"
                : "stable observed amount"}
            </dd>
            <dt>Observed amount range</dt>
            <dd>
              {exactMoney(
                candidate.min_amount.amount_minor,
                candidate.min_amount.currency,
                2,
              )}{" "}
              to{" "}
              {exactMoney(
                candidate.max_amount.amount_minor,
                candidate.max_amount.currency,
                2,
              )}
            </dd>
            <dt>Cadence</dt>
            <dd>{human(candidate.cadence)}</dd>
            <dt>Last observed</dt>
            <dd>{candidate.last_observed_date}</dd>
            <dt>Next expected window</dt>
            <dd>
              {candidate.next_expected
                ? `${candidate.next_expected.start} to ${candidate.next_expected.end_inclusive}`
                : "Unknown"}
            </dd>
            <dt>Observed history window</dt>
            <dd>
              {candidate.period.start} to {candidate.period.end_exclusive} (end
              excluded)
            </dd>
          </dl>
          <ReviewNotes
            values={[...candidate.warnings, ...candidate.missing_requirements]}
          />
          <details>
            <summary>Observed transactions and source revisions</summary>
            <ul>
              {candidate.transaction_ids.map((id, index) => (
                <li key={id}>
                  <Link href={`/transactions/${id}`}>
                    Source transaction {index + 1}
                  </Link>{" "}
                  · revision {candidate.source_revisions[index]}
                </li>
              ))}
            </ul>
          </details>
        </>
      ) : (
        <p role="status">
          Stored evidence is incompatible with the current source. Refresh
          before making another decision.
        </p>
      )}
      <SeriesDecision
        key={`${series.id}:${series.revision}:${series.current_evidence_revision}:${refreshed}`}
        row={series}
        context={context}
        proof={proof}
        saved={saved}
        refreshed={refreshed}
      />
      <details>
        <summary>Recurring decision history</summary>
        <p>
          Coverage: {human(history.coverage)}. Showing at most 25 revisions.
        </p>
        <ul>
          {history.items.map((item) => (
            <li key={item.revision}>
              Revision {item.revision} · {human(item.state ?? "unknown")} ·{" "}
              {item.recorded_at ?? item.updated_at ?? "Time unknown"}
            </li>
          ))}
        </ul>
        {history.next_revision !== null && (
          <p>More decision history exists; this is a bounded history window.</p>
        )}
      </details>
    </section>
  );
}
export function ReviewRecurring({ context }: { context: Context }) {
  const [cursor, setCursor] = useState<string | null>(null),
    [selected, setSelected] = useState(""),
    [generation, setGeneration] = useState(0);
  const [refreshNotice, setRefreshNotice] = useState("");
  const [fresh, setFresh] = useState<ReviewSeries[]>([]);
  const notice = useReviewChangeNotice(context);
  useEffect(() => {
    if (notice.changed) queueMicrotask(() => setFresh([]));
  }, [notice.changed]);
  const key = JSON.stringify([
    tenantQueryKey(context.tenant, "review-series"),
    context.query,
    cursor,
    generation,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readReviewSeries(
          context.tenant,
          context.query,
          cursor,
          signal,
        );
      } catch (error) {
        if (
          !signal.aborted &&
          error instanceof WorkspaceError &&
          [403, 404].includes(error.status)
        )
          context.denied();
        throw error;
      }
    },
    [context, cursor],
  );
  const result = useDashboardRead(key, read, context.current);
  const proof = () =>
    result.data &&
    !result.busy &&
    !result.error &&
    context.current() &&
    !notice.changed
      ? JSON.stringify([key, result.data])
      : null;
  usePresentationProof(proof);
  const action = useReviewAction(context.current, context.denied, proof);
  const reload = () => {
    setSelected("");
    setGeneration((value) => value + 1);
    action.reset();
    notice.clear();
  };
  return (
    <section
      id="review-recurring"
      className="review-section"
      aria-labelledby="review-recurring-title"
    >
      <h3 id="review-recurring-title">Recurring patterns</h3>
      <p>
        Inferred patterns are suggestions. Confirmation does not establish a
        complete bill schedule. This review uses selected stored account
        activity only; opening it never contacts a provider.
      </p>
      {notice.changed && (
        <p role="status">
          Review data changed. Your draft was kept; reload current recurring
          records before another decision.{" "}
          <button onClick={reload}>Reload current recurring records</button>
        </p>
      )}
      {result.error ? (
        <p role="alert">
          {result.error}{" "}
          <button onClick={reload}>Retry recurring patterns</button>
        </p>
      ) : !result.data ? (
        <p role="status">Loading stored recurring patterns…</p>
      ) : (
        <>
          <p>
            {result.data.next_cursor
              ? "More stored patterns are available."
              : "End of this stored window; recurring coverage is not established."}
          </p>
          {!result.data.items.length && (
            <p>
              No stored recurring patterns for this currency in this window. You
              can explicitly refresh local evidence below.
            </p>
          )}
          <ul className="review-records">
            {result.data.items.map((row) => (
              <li key={row.id}>
                <div>
                  <strong>
                    {"merchant" in row.candidate
                      ? row.candidate.merchant
                      : "Stored recurring pattern"}
                  </strong>
                  <p>
                    {human(row.effective_state)} ·{" "}
                    {"cadence" in row.candidate
                      ? human(row.candidate.cadence)
                      : "Evidence refresh required"}
                  </p>
                </div>
                <button
                  aria-expanded={selected === row.id}
                  onClick={() => setSelected(row.id)}
                >
                  Review pattern{" "}
                  {"merchant" in row.candidate
                    ? row.candidate.merchant
                    : "details"}
                </button>
              </li>
            ))}
          </ul>
          <div className="review-actions">
            <button
              disabled={!cursor}
              onClick={() => {
                setCursor(null);
                setSelected("");
              }}
            >
              First patterns window
            </button>
            <button
              disabled={!result.data.next_cursor}
              onClick={() => {
                setCursor(result.data!.next_cursor);
                setSelected("");
              }}
            >
              Next patterns window
            </button>
          </div>
          <button
            disabled={action.busy || action.blocked}
            onClick={() => {
              void action
                .run((signal) =>
                  refreshReviewSeries(context.tenant, context.query, signal),
                )
                .then((value) => {
                  if (value) {
                    setFresh(value.items);
                    notifyReviewChanged(context);
                    setRefreshNotice(
                      value.truncated
                        ? "Local evidence refreshed for a bounded subset. Additional sources may be unavailable."
                        : "Local recurring evidence refreshed. Suggestions still require your decision.",
                    );
                    setCursor(null);
                    reload();
                  }
                });
            }}
          >
            Refresh local recurring evidence
          </button>
          {refreshNotice && <p role="status">{refreshNotice}</p>}
          {action.error && (
            <p role="alert">
              {action.error}{" "}
              <button onClick={reload}>Reload recurring records</button>
            </p>
          )}
          {selected && (
            <SeriesDetails
              key={`${selected}:${generation}`}
              id={selected}
              context={context}
              saved={reload}
              fresh={fresh.find((row) => row.id === selected) ?? null}
              parentProof={proof}
            />
          )}
        </>
      )}
    </section>
  );
}
function RelationshipDecision({
  row,
  context,
  proof,
  saved,
}: {
  row: ReviewRelationship;
  context: Context;
  proof: Proof;
  saved: () => void;
}) {
  const [state, setState] = useState<"confirmed" | "rejected">(
    row.state === "confirmed" ? "confirmed" : "rejected",
  );
  const [amount, setAmount] = useState(amountText(row.matched_amount_minor, 2)),
    [confirmed, setConfirmed] = useState(false);
  const action = useReviewAction(context.current, context.denied, proof);
  const { bindForm, complete } = usePresentationForm({
    label: "Transaction relationship decision",
    proof: () => (action.blocked ? null : proof()),
  });
  return (
    <form
      ref={bindForm}
      className="review-editor"
      onChange={() => setConfirmed(false)}
      onSubmit={(event) => {
        event.preventDefault();
        if (!confirmed) return;
        let minor: string;
        try {
          minor = amountMinor(amount, 2);
          if (!/^[1-9][0-9]{0,18}$/.test(minor)) throw new Error("amount");
        } catch {
          action.invalid(
            "Enter an exact positive matched amount. Your draft was kept.",
          );
          return;
        }
        void action
          .run((signal, valid) =>
            writeReviewRelationship(
              context.tenant,
              context.query,
              row,
              state,
              minor,
              crypto.randomUUID(),
              signal,
              valid,
            ),
          )
          .then((value) => {
            complete(!!value);
            if (value) {
              notifyReviewChanged(context);
              saved();
            }
          });
      }}
    >
      <fieldset disabled={action.busy || action.blocked || !proof()}>
        <legend>Decide this relationship</legend>
        <div className="review-fields">
          <label>
            Relationship decision
            <select
              value={state}
              onChange={(event) => setState(event.target.value as typeof state)}
            >
              <option value="rejected">Reject suggestion</option>
              <option value="confirmed">Confirm relationship</option>
            </select>
          </label>
          <label>
            Matched amount ({row.currency})
            <input
              required
              inputMode="decimal"
              pattern="(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?"
              maxLength={22}
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
            />
          </label>
        </div>
        <label className="review-check">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(event) => {
              event.stopPropagation();
              setConfirmed(event.target.checked);
            }}
          />
          I reviewed the source facts and confirm this decision.
        </label>
        <button disabled={!confirmed} type="submit">
          Save relationship decision
        </button>
      </fieldset>
      {action.error && <p role="alert">{action.error}</p>}
    </form>
  );
}
function RelationshipProposal({
  context,
  proof,
  saved,
}: {
  context: Context;
  proof: Proof;
  saved: () => void;
}) {
  const key = JSON.stringify([
    tenantQueryKey(context.tenant, "relationship-source-picker"),
    context.query,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readReviewTransactions(
          context.tenant,
          context.query,
          signal,
        );
      } catch (error) {
        if (
          !signal.aborted &&
          error instanceof WorkspaceError &&
          [401, 403, 404].includes(error.status)
        )
          context.denied();
        throw error;
      }
    },
    [context],
  );
  const result = useDashboardRead(key, read, context.current);
  const [source, setSource] = useState(""),
    [target, setTarget] = useState(""),
    [kind, setKind] = useState<ReviewRelationship["kind"]>("internal_transfer"),
    [amount, setAmount] = useState(""),
    [confirmed, setConfirmed] = useState(false);
  const action = useReviewAction(context.current, context.denied, proof);
  const { bindForm, complete } = usePresentationForm({
    label: "Propose transaction relationship",
    proof: () =>
      action.blocked || result.error || !result.data ? null : proof(),
  });
  const label = (id: string) => {
    const tx = result.data?.find(
      (row) => row.transaction.id === id,
    )?.transaction;
    return tx
      ? `${tx.transaction_date} · ${tx.merchant_name ?? "Unknown merchant"} · ${exactMoney(tx.amount.amount_minor, tx.amount.currency, 2)}`
      : "";
  };
  if (result.error)
    return (
      <p role="alert">
        Source transaction picker unavailable. Reload this workspace to verify
        current access.
      </p>
    );
  if (!result.data) return <p role="status">Verifying transaction choices…</p>;
  return (
    <form
      ref={bindForm}
      className="review-editor"
      onChange={() => setConfirmed(false)}
      onSubmit={(event) => {
        event.preventDefault();
        if (!confirmed) return;
        let minor: string;
        try {
          minor = amountMinor(amount, 2);
          if (!/^[1-9][0-9]{0,18}$/.test(minor)) throw new Error("amount");
        } catch {
          action.invalid(
            "Enter an exact positive matched amount. Your draft was kept.",
          );
          return;
        }
        if (
          !result.data?.some((row) => row.transaction.id === source) ||
          (target &&
            (!result.data.some((row) => row.transaction.id === target) ||
              target === source))
        ) {
          action.invalid(
            "Choose distinct transactions from the current permitted source list.",
          );
          return;
        }
        void action
          .run((signal, valid) =>
            proposeReviewRelationship(
              context.tenant,
              context.query,
              source,
              target || null,
              kind,
              minor,
              crypto.randomUUID(),
              signal,
              valid,
            ),
          )
          .then((value) => {
            complete(!!value);
            if (value) {
              notifyReviewChanged(context);
              saved();
            }
          });
      }}
    >
      <fieldset
        disabled={action.busy || action.blocked || !proof() || result.busy}
      >
        <legend>Suggest a relationship from stored transactions</legend>
        <p>
          The first 25 permitted stored rows form this picker; it is not
          complete history. Equal amounts, dates or merchants do not confirm a
          relationship. An existing decision for the same pair is preserved.
        </p>
        <div className="review-fields">
          <label>
            Relationship type
            <select
              value={kind}
              onChange={(event) => setKind(event.target.value as typeof kind)}
            >
              {[
                "internal_transfer",
                "credit_card_payment",
                "refund",
                "reversal",
                "financing",
                "owner_transfer_candidate",
                "reimbursement_candidate",
              ].map((value) => (
                <option key={value} value={value}>
                  {human(value)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Source transaction
            <select
              required
              value={source}
              onChange={(event) => setSource(event.target.value)}
            >
              <option value="">Choose source transaction</option>
              {result.data.map((row) => (
                <option key={row.transaction.id} value={row.transaction.id}>
                  {label(row.transaction.id)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Related transaction
            <select
              value={target}
              onChange={(event) => setTarget(event.target.value)}
            >
              <option value="">No verified counterpart selected</option>
              {result.data
                .filter((row) => row.transaction.id !== source)
                .map((row) => (
                  <option key={row.transaction.id} value={row.transaction.id}>
                    {label(row.transaction.id)}
                  </option>
                ))}
            </select>
          </label>
          <label>
            Proposed matched amount ({context.query.currency})
            <input
              required
              inputMode="decimal"
              pattern="(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?"
              maxLength={22}
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
            />
          </label>
        </div>
        <label className="review-check">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(event) => {
              event.stopPropagation();
              setConfirmed(event.target.checked);
            }}
          />
          Create a suggestion only. It still needs a separate review decision.
        </label>
        <button type="submit" disabled={!confirmed}>
          Create relationship suggestion
        </button>
      </fieldset>
      {action.error && <p role="alert">{action.error}</p>}
    </form>
  );
}
export function ReviewRelationships({ context }: { context: Context }) {
  const notice = useReviewChangeNotice(context);
  const [cursor, setCursor] = useState<string | null>(null),
    [selected, setSelected] = useState(""),
    [generation, setGeneration] = useState(0),
    [proposal, setProposal] = useState(false);
  const key = JSON.stringify([
    tenantQueryKey(context.tenant, "review-relationships"),
    context.query,
    cursor,
    generation,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readReviewRelationships(
          context.tenant,
          context.query,
          cursor,
          signal,
        );
      } catch (error) {
        if (
          !signal.aborted &&
          error instanceof WorkspaceError &&
          [403, 404].includes(error.status)
        )
          context.denied();
        throw error;
      }
    },
    [context, cursor],
  );
  const result = useDashboardRead(key, read, context.current);
  const proof = () =>
    result.data &&
    !result.busy &&
    !result.error &&
    context.current() &&
    !notice.changed
      ? JSON.stringify([key, result.data])
      : null;
  usePresentationProof(proof);
  const reload = () => {
    setSelected("");
    setProposal(false);
    setGeneration((value) => value + 1);
    notice.clear();
  };
  const row = result.data?.items.find((item) => item.id === selected);
  return (
    <section
      id="review-relationships"
      className="review-section"
      aria-labelledby="review-relationships-title"
    >
      <h3 id="review-relationships-title">Transaction relationships</h3>
      <p>
        Review transfer, repayment and refund evidence. Suggestions never change
        bank facts or silently establish ownership, income or tax treatment.
        Rejected suggestions remain protected until evidence materially changes.
      </p>
      {notice.changed && (
        <p role="status">
          Review data changed. Your draft was kept; reload current relationship
          records before another decision.{" "}
          <button onClick={reload}>Reload current relationship records</button>
        </p>
      )}
      {result.error ? (
        <p role="alert">
          {result.error} <button onClick={reload}>Retry relationships</button>
        </p>
      ) : !result.data ? (
        <p role="status">Loading current relationship candidates…</p>
      ) : (
        <>
          {!result.data.items.length && (
            <p>
              No stored relationships in this window. This does not prove that
              no transfers or refunds exist.
            </p>
          )}
          <ul className="review-records">
            {result.data.items.map((item, index) => (
              <li key={item.id}>
                <div>
                  <strong>{human(item.kind)}</strong>
                  <p>
                    {human(item.state)} ·{" "}
                    {exactMoney(item.matched_amount_minor, item.currency, 2)} ·
                    revision {item.revision}
                  </p>
                </div>
                <button
                  aria-expanded={selected === item.id}
                  onClick={() => setSelected(item.id)}
                >
                  Review relationship {index + 1}
                </button>
              </li>
            ))}
          </ul>
          <div className="review-actions">
            <button
              disabled={!cursor}
              onClick={() => {
                setCursor(null);
                setSelected("");
              }}
            >
              First relationships window
            </button>
            <button
              disabled={!result.data.next_cursor}
              onClick={() => {
                setCursor(result.data!.next_cursor);
                setSelected("");
              }}
            >
              Next relationships window
            </button>
            <button onClick={() => setProposal(true)} disabled={proposal}>
              Suggest a relationship
            </button>
          </div>
          <p>
            {result.data.next_cursor
              ? "More authorized relationships are available."
              : "End of this bounded local window; complete source coverage is not established."}
          </p>
          {row && (
            <section
              className="review-details"
              aria-label="Relationship evidence and decision"
            >
              <h4>
                {human(row.kind)} · {human(row.state)}
              </h4>
              <p>
                <Link href={`/transactions/${row.source_id}`}>
                  Read source transaction
                </Link>{" "}
                · source revision {row.source_revision}
                {row.target_id && (
                  <>
                    {" "}
                    ·{" "}
                    <Link href={`/transactions/${row.target_id}`}>
                      Read related transaction
                    </Link>{" "}
                    · source revision {row.target_revision}
                  </>
                )}
              </p>
              <ReviewNotes values={row.evidence_codes} />
              <p>
                Current evidence is{" "}
                {row.evidence_revision === row.current_evidence_revision
                  ? "aligned with this stored decision"
                  : "changed; review required"}
                . No heuristic match is auto-confirmed.
              </p>
              <RelationshipDecision
                key={`${row.id}:${row.revision}:${row.current_evidence_revision}`}
                row={row}
                context={context}
                proof={proof}
                saved={reload}
              />
            </section>
          )}
          {proposal && (
            <RelationshipProposal
              context={context}
              proof={proof}
              saved={reload}
            />
          )}
        </>
      )}
    </section>
  );
}
function ReviewWorkspace({
  workspace,
  onDenied: denied,
  current: isCurrent,
}: {
  workspace: Workspace;
  onDenied: () => void;
  current: () => boolean;
}) {
  const { tenantScope } = useWorkspaces();
  const [query, setQuery] = useState(() => defaultReviewQuery(workspace)),
    [draft, setDraft] = useState(query);
  const [error, setError] = useState(""),
    [generation, setGeneration] = useState(0);
  const queryKey = JSON.stringify(query);
  const context = useMemo(
    () => ({
      tenant: tenantScope,
      workspace,
      query,
      current: isCurrent,
      denied,
    }),
    [tenantScope, workspace, query, isCurrent, denied],
  );
  const proof = () =>
    isCurrent()
      ? JSON.stringify([
          tenantQueryKey(tenantScope, "review"),
          query,
          generation,
        ])
      : null;
  usePresentationProof(proof);
  function apply() {
    try {
      validateReviewQuery(draft, workspace);
    } catch {
      setError("Choose valid dates and currency. The end date is excluded.");
      return false;
    }
    setError("");
    setQuery(draft);
    setGeneration((value) => value + 1);
    return true;
  }
  usePresentationDraft({
    label: "Review evidence window",
    dirty: () => JSON.stringify(draft) !== JSON.stringify(query),
    proof,
    save: async () => apply(),
    discard: () => {
      setDraft(query);
      setError("");
    },
  });
  return (
    <div className="review-workspace">
      <h2>{workspace.name} · review</h2>
      <p>
        Decisions stay within one current Owner workspace. Allocation never
        grants access, and business purpose alone never establishes tax
        deductibility.
      </p>
      <>
        <form
          className="review-fields review-window"
          onSubmit={(event) => {
            event.preventDefault();
            apply();
          }}
        >
          <label>
            Evidence start date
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
            Evidence end date (excluded)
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
            Evidence currency
            <select
              value={draft.currency ?? "USD"}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  currency: event.target.value as "USD" | "EUR",
                })
              }
            >
              <option value="USD">USD</option>
              <option value="EUR">EUR</option>
            </select>
          </label>
          <button type="submit">Apply evidence window</button>
        </form>
        {error && <p role="alert">{error}</p>}
        <ReviewRelationships
          key={`relationships:${queryKey}:${generation}`}
          context={context}
        />
        <ReviewRecurring
          key={`recurring:${queryKey}:${generation}`}
          context={context}
        />
        <div id="review-commitments" className="review-section">
          <ReviewCommitments
            key={`commitments:${generation}`}
            tenant={tenantScope}
            workspace={workspace}
            current={isCurrent}
            denied={denied}
          />
        </div>
      </>
    </div>
  );
}
function ReviewScope({
  workspace,
  permitted,
  unified,
  choose,
  tenant,
  scopeKey,
  workspaceIds,
  current: sourceCurrent,
}: {
  workspace: Workspace | null | undefined;
  permitted: Workspace[];
  unified: boolean;
  choose: (id: string) => void;
  tenant: TenantScope;
  scopeKey: string;
  workspaceIds: string[];
  current: () => boolean;
}) {
  const [denial, setDenial] = useState(false),
    [generation, setGeneration] = useState(0);
  const alive = useRef(true),
    deniedNow = useRef(false),
    epoch = useRef(0),
    activeWorkspace = useRef(workspace?.id);
  useLayoutEffect(() => {
    activeWorkspace.current = workspace?.id;
  }, [workspace?.id]);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  // A denial invalidates siblings immediately, before React unmounts them.
  // Recovery gets a new run identity so an old response or callback cannot
  // restore or mask a fresh view with the same tenant/workspace selection.
  const current = useCallback(
    () =>
      alive.current &&
      !deniedNow.current &&
      epoch.current === generation &&
      sourceCurrent(),
    [generation, sourceCurrent],
  );
  const denied = useCallback(() => {
    if (!current()) return;
    deniedNow.current = true;
    setDenial(true);
  }, [current]);
  const workspaceDenied = useCallback(() => {
    if (activeWorkspace.current === workspace?.id) denied();
  }, [workspace?.id, denied]);
  const changed = useCallback(
    (workspaceId: string) => {
      if (!current() || !workspaceIds.includes(workspaceId)) return;
      window.dispatchEvent(
        new CustomEvent("fincopilot:review-changed", {
          detail: { tenant_id: tenant.tenant, workspace_id: workspaceId },
        }),
      );
    },
    [current, workspaceIds, tenant.tenant],
  );
  usePresentationProof(() =>
    current() ? JSON.stringify([scopeKey, generation, workspace?.id]) : null,
  );
  if (denial)
    return (
      <section role="alert" className="review-unavailable">
        <h2>Review access unavailable</h2>
        <p>
          Current source or workspace access could not be verified. Previous
          transaction rows, review details and planning records have been
          removed.
        </p>
        <button
          onClick={() => {
            epoch.current += 1;
            deniedNow.current = false;
            setGeneration(epoch.current);
            setDenial(false);
          }}
        >
          Reload current review
        </button>
      </section>
    );
  return (
    <>
      <nav aria-label="Review sections" className="review-sections">
        <a href="#review-transactions">Transactions</a>
        <a href="#review-relationships">Relationships</a>
        <a href="#review-recurring">Recurring patterns</a>
        <a href="#review-commitments">Commitments</a>
      </nav>
      <section
        id="review-transactions"
        aria-label="Transaction classification and allocations"
      >
        <p>
          Transaction review follows the selected global financial scope.
          Relationships, recurring patterns and commitments below use one
          explicitly selected Owner workspace.
        </p>
        <FinancialBrowser
          key={`${scopeKey}:${generation}`}
          review
          onDenied={denied}
          onChanged={changed}
        />
      </section>
      {unified && (
        <label className="review-workspace-choice">
          Review workspace
          <select
            value={workspace?.id ?? ""}
            onChange={(event) => choose(event.target.value)}
          >
            {permitted.map((row) => (
              <option key={row.id} value={row.id}>
                {row.name} · {row.type}
              </option>
            ))}
          </select>
          <span>
            Unified does not combine permission or ownership. Review one exact
            workspace at a time.
          </span>
        </label>
      )}
      {workspace ? (
        <ReviewWorkspace
          key={`${scopeKey}:${generation}:${workspace.id}`}
          workspace={workspace}
          onDenied={workspaceDenied}
          current={current}
        />
      ) : (
        <p role="status">
          The previous workspace is outside the current selection. Choose a
          current review workspace.
        </p>
      )}
      <FinancialQuality onDenied={denied} />
    </>
  );
}
export function ReviewInbox() {
  const { items, scope, tenantScope, status, isCurrent } = useWorkspaces();
  const [selected, setSelected] = useState("");
  const permitted =
    status === "ready" && scope?.tenant_id === tenantScope.tenant && isCurrent()
      ? items.filter(
          (row) =>
            row.tenant_id === tenantScope.tenant &&
            scope.workspace_ids.includes(row.id) &&
            row.role === "Owner" &&
            ["personal", "household", "business"].includes(row.type),
        )
      : [];
  const workspace =
    (scope?.mode === "workspace"
      ? permitted[0]
      : permitted.find((row) => row.id === selected)) ??
    (!selected ? permitted[0] : null);
  const key = JSON.stringify([
    tenantQueryKey(tenantScope, "review-inbox"),
    scope,
  ]);
  return (
    <div className="review-inbox">
      {status === "loading" ? (
        <p role="status">Verifying workspace access…</p>
      ) : status === "error" ? (
        <p role="alert">
          Workspace access could not be verified. Retry the workspace selection.
        </p>
      ) : !permitted.length ? (
        <section className="panel">
          <h2>No Owner review context</h2>
          <p>
            Review requires current Owner source access. A granted business
            portion does not expose the original account or authorize source
            decisions.
          </p>
          <Link href="/business-shares">Open granted business entries</Link>
        </section>
      ) : (
        <ReviewScope
          key={key}
          scopeKey={key}
          tenant={tenantScope}
          workspaceIds={scope!.workspace_ids}
          workspace={workspace}
          permitted={permitted}
          unified={scope?.mode === "unified"}
          choose={setSelected}
          current={isCurrent}
        />
      )}
    </div>
  );
}
