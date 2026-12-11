"use client";
import Link from "next/link";
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import type { TenantScope } from "@/lib/tenant-controller";
import { type Workspace } from "@/lib/workspaces";
import {
  amountMinor,
  amountText,
  exactMoney,
  type FinancialPage,
} from "@/lib/financial";
import { analyticsError } from "@/lib/today-analytics";
import {
  readFutureInventory,
  type FuturePlan,
  type FutureCalendar,
  type FutureAccount,
} from "@/lib/future-planning";
import {
  readCommitments,
  readCommitmentSeries,
  readSettlementChoices,
  writeOccurrence,
  settleOccurrence,
  type ReviewOccurrence,
  type OccurrenceInput,
  type ReviewSeries,
} from "@/lib/review-commitments";
import {
  getVerificationMasked,
  subscribeVerificationMask,
} from "@/lib/session-fetch";
import {
  usePresentationDraft,
  usePresentationProof,
} from "./presentation-provider";
import "./review-commitments.css";

export function ReviewCommitments({
  tenant,
  workspace,
  current,
  denied,
}: {
  tenant: TenantScope;
  workspace: Workspace;
  current: () => boolean;
  denied: () => void;
}) {
  const [inventory, setInventory] = useState<{
      plans: FuturePlan[];
      accounts: FutureAccount[];
      accountsLimited: boolean;
    } | null>(null),
    [selected, setSelected] = useState("");
  const [value, setValue] = useState<{
      plan: FuturePlan;
      calendar: FutureCalendar | null;
    } | null>(null),
    [status, setStatus] = useState("loading"),
    [error, setError] = useState("");
  const [epoch, setEpoch] = useState(0),
    [editor, setEditor] = useState<{
      id: string;
      occurrence: ReviewOccurrence | null;
      settlement: boolean;
    } | null>(null);
  const [notice, setNotice] = useState("");
  const sequence = useRef(0),
    alive = useRef(true),
    latest = useRef({ current, denied });
  useLayoutEffect(() => {
    latest.current = { current, denied };
  });
  const valid = useCallback(
    () => alive.current && latest.current.current() && !getVerificationMasked(),
    [],
  );
  const invalidate = useCallback(() => {
    ++sequence.current;
    setInventory(null);
    setValue(null);
    setEditor(null);
    setStatus("error");
    latest.current.denied();
  }, []);
  const reload = useCallback(() => {
    setInventory(null);
    setValue(null);
    setStatus("loading");
    setError("");
    setEpoch((x) => x + 1);
  }, []);
  useEffect(() => {
    const counter = sequence;
    alive.current = true;
    return () => {
      alive.current = false;
      ++counter.current;
    };
  }, []);
  useEffect(() => {
    const abort = new AbortController(),
      count = ++sequence.current;
    const guard = () =>
      !abort.signal.aborted && valid() && sequence.current === count;
    const timer = setTimeout(() => {
      setStatus("loading");
      setValue(null);
      setInventory(null);
      void (async () => {
        try {
          const inventory = await readFutureInventory(
            tenant,
            workspace,
            AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
          );
          if (!guard()) return;
          const plan = inventory.plans.find((p) => p.id === selected);
          if (selected && !plan)
            throw new Error(
              "The selected plan is no longer available. Choose a current plan.",
            );
          const next = plan
            ? await readCommitments(
                tenant,
                workspace,
                plan,
                AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
              )
            : null;
          if (!guard()) return;
          setInventory(inventory);
          setValue(next);
          setStatus("ready");
        } catch (reason) {
          if (!guard()) return;
          setInventory(null);
          setValue(null);
          setStatus("error");
          setError(analyticsError(reason));
          if (
            reason &&
            typeof reason === "object" &&
            "status" in reason &&
            [401, 403, 404].includes(Number(reason.status))
          )
            invalidate();
        }
      })();
    }, 0);
    const focus = () => {
      abort.abort();
      reload();
    };
    const changed = (event: Event) => {
      const detail = (event as CustomEvent).detail;
      if (
        detail?.tenant_id === tenant.tenant &&
        detail?.workspace_id === workspace.id
      )
        focus();
    };
    window.addEventListener("focus", focus);
    window.addEventListener("fincopilot:review-changed", changed);
    const unmask = subscribeVerificationMask(() => {
      if (getVerificationMasked()) {
        abort.abort();
        ++sequence.current;
        setInventory(null);
        setValue(null);
        setStatus("loading");
      } else reload();
    });
    return () => {
      clearTimeout(timer);
      abort.abort();
      window.removeEventListener("focus", focus);
      window.removeEventListener("fincopilot:review-changed", changed);
      unmask();
    };
  }, [tenant, workspace, selected, epoch, valid, reload, invalidate]);
  const proof =
    status === "ready" && inventory && current() && !getVerificationMasked()
      ? JSON.stringify([
          tenant,
          workspace.id,
          epoch,
          inventory.plans.map((p) => [
            p.id,
            p.revision,
            p.current_evidence_revision,
          ]),
          value?.calendar?.items.map((o) => [
            o.id,
            o.revision,
            o.current_evidence_revision,
          ]),
        ])
      : null;
  const proofRef = useRef(proof);
  useLayoutEffect(() => {
    proofRef.current = proof;
  });
  usePresentationProof(proof);
  const saved = () => {
    setEditor(null);
    setNotice(
      "Commitment decision saved. The calendar is being reloaded; analytics use the current decision on their next read.",
    );
    reload();
    window.dispatchEvent(
      new CustomEvent("fincopilot:review-changed", {
        detail: { tenant_id: tenant.tenant, workspace_id: workspace.id },
      }),
    );
  };
  const plan = value?.plan ?? null;
  const calendarEntries = new Map(
    value?.calendar?.prepared.calendar.map((entry, index) => [
      entry.occurrence.id,
      { index, presentation: entry.presentation },
    ]) ?? [],
  );
  const calendarRows =
    value?.calendar?.items
      .slice()
      .sort(
        (a, b) =>
          (calendarEntries.get(a.id)?.index ?? 100) -
          (calendarEntries.get(b.id)?.index ?? 100),
      ) ?? [];
  return (
    <section
      className="panel review-commitments"
      aria-labelledby="review-commitments-title"
    >
      <h3 id="review-commitments-title">Upcoming commitments</h3>
      <p>
        Review dated planning records for this workspace. A recurring pattern is
        a suggestion; it becomes a commitment only after your confirmation. No
        payment or reminder is sent.
      </p>
      <p>
        <Link href="/future">Open Future to create or adjust a plan</Link>
      </p>
      {notice && <p role="status">{notice}</p>}
      {status === "loading" && (
        <p role="status">Loading current plans and commitments…</p>
      )}
      {status === "error" && (
        <div role="alert">
          <p>{error || "Commitments unavailable for the current access."}</p>
          <button
            type="button"
            onClick={() => {
              setSelected("");
              reload();
            }}
          >
            Reload commitments
          </button>
        </div>
      )}
      {inventory && status === "ready" && (
        <>
          {!inventory.plans.length ? (
            <p>
              No saved plan in this workspace. Create one in Future before
              adding commitments.
            </p>
          ) : (
            <label>
              Commitment plan
              <select
                value={selected}
                disabled={!!editor}
                onChange={(e) => {
                  setValue(null);
                  setSelected(e.target.value);
                }}
              >
                <option value="">Choose a plan</option>
                {inventory.plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.inputs.start}–{p.inputs.end_exclusive} · {p.currency} ·{" "}
                    {p.effective_state.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            </label>
          )}
          {inventory.accountsLimited && (
            <p>
              Account choices are limited to the first 100 authorized accounts.
            </p>
          )}
        </>
      )}
      {value && plan && (
        <>
          <p>
            Plan dates: {plan.inputs.start} to {plan.inputs.end_exclusive} (end
            exclusive). {plan.currency}; currencies remain separate.
          </p>
          {plan.effective_state !== "confirmed" && (
            <p role="alert">
              This plan needs review in Future. Commitment changes are
              unavailable until its scope is confirmed.
            </p>
          )}
          {value.calendar === null ? (
            <p role="status">
              Calendar unavailable. The server could not establish a trusted
              reporting calendar; this does not mean there are no commitments.
            </p>
          ) : (
            <>
              {value.calendar.truncated && (
                <p role="status">
                  Partial calendar: the first 100 records are shown. Remaining
                  obligations are unknown.
                </p>
              )}
              {value.calendar.prepared.readiness !== "ready" && (
                <p role="status">
                  Planning inputs are incomplete:{" "}
                  {value.calendar.prepared.missing_requirements
                    .join(", ")
                    .replaceAll("_", " ")}
                  . Missing amounts or dates remain unknown.
                </p>
              )}
              {!value.calendar.items.length ? (
                <p>No recorded commitments in this bounded calendar.</p>
              ) : (
                <ul className="review-record-list">
                  {calendarRows.map((o) => (
                    <li key={o.id}>
                      <h4>
                        {o.kind.replaceAll("_", " ")} ·{" "}
                        {o.effective_state.replaceAll("_", " ")}
                      </h4>
                      <p>
                        Calendar:{" "}
                        {calendarEntries
                          .get(o.id)
                          ?.presentation.replaceAll("_", " ") ??
                          "Not included in the current server calendar; this record is not shown as upcoming."}
                      </p>
                      <p>
                        {o.due
                          ? `${o.due.start}–${o.due.end}`
                          : "Due date unknown"}{" "}
                        ·{" "}
                        {o.amount
                          ? `${exactMoney(o.amount.minimum.amount_minor, o.amount.minimum.currency, 2)} to ${exactMoney(o.amount.maximum.amount_minor, o.amount.maximum.currency, 2)}`
                          : "Amount unknown"}
                      </p>
                      <p>
                        {o.origin === "recurring"
                          ? "From a confirmed recurring series"
                          : "Manually recorded"}
                        {o.reason ? ` · ${o.reason.replaceAll("_", " ")}` : ""}
                      </p>
                      {o.settlement && (
                        <p>
                          Payment {o.settlement.status}; cash reflection
                          unverified. The server determines its treatment in the
                          planning estimate.
                        </p>
                      )}
                      <div className="review-actions">
                        <button
                          type="button"
                          disabled={
                            !!editor || plan.effective_state !== "confirmed"
                          }
                          onClick={() =>
                            setEditor({
                              id: o.id,
                              occurrence: o,
                              settlement: false,
                            })
                          }
                        >
                          Edit commitment
                        </button>
                        <button
                          type="button"
                          disabled={
                            !!editor || plan.effective_state !== "confirmed"
                          }
                          onClick={() =>
                            setEditor({
                              id: o.id,
                              occurrence: o,
                              settlement: true,
                            })
                          }
                        >
                          Review payment link
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
          {!editor && (
            <button
              type="button"
              disabled={plan.effective_state !== "confirmed"}
              onClick={() =>
                setEditor({
                  id: crypto.randomUUID(),
                  occurrence: null,
                  settlement: false,
                })
              }
            >
              Add commitment
            </button>
          )}
        </>
      )}
      {editor && (
        <CommitmentEditor
          key={editor.id + String(editor.settlement)}
          tenant={tenant}
          workspace={workspace}
          plan={plan}
          accounts={inventory?.accounts ?? []}
          initialPlan={plan}
          occurrence={editor.occurrence}
          id={editor.id}
          settlement={editor.settlement}
          current={valid}
          proof={() => proofRef.current}
          saved={saved}
          denied={invalidate}
          close={(refresh = false) => {
            setEditor(null);
            if (refresh) reload();
          }}
        />
      )}
    </section>
  );
}

function CommitmentEditor({
  tenant,
  workspace,
  plan,
  initialPlan,
  accounts,
  occurrence,
  id,
  settlement,
  current,
  proof,
  saved,
  denied,
  close,
}: {
  tenant: TenantScope;
  workspace: Workspace;
  plan: FuturePlan | null;
  initialPlan: FuturePlan | null;
  accounts: FutureAccount[];
  occurrence: ReviewOccurrence | null;
  id: string;
  settlement: boolean;
  current: () => boolean;
  proof: () => string | null;
  saved: () => void;
  denied: () => void;
  close: (refresh?: boolean) => void;
}) {
  const [baseline] = useState(initialPlan);
  const [input, setInput] = useState<OccurrenceInput>(() => ({
    id,
    account_id: occurrence?.account_id ?? initialPlan?.account_ids[0] ?? "",
    kind: occurrence?.kind ?? "bill",
    origin: occurrence?.origin ?? "manual",
    series_id: occurrence?.series_id ?? null,
    state: occurrence?.state ?? "confirmed",
    amount: occurrence?.amount ?? null,
    due: occurrence?.due ?? null,
  }));
  const [minimum, setMinimum] = useState(
      occurrence?.amount
        ? amountText(occurrence.amount.minimum.amount_minor, 2)
        : "",
    ),
    [maximum, setMaximum] = useState(
      occurrence?.amount
        ? amountText(occurrence.amount.maximum.amount_minor, 2)
        : "",
    );
  const [start, setStart] = useState(occurrence?.due?.start ?? ""),
    [end, setEnd] = useState(occurrence?.due?.end ?? "");
  const [confirmed, setConfirmed] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [uncertain, setUncertain] = useState(false),
    [dirty, setDirty] = useState(false);
  const [series, setSeries] = useState<ReviewSeries[] | null>(null),
    [seriesLimited, setSeriesLimited] = useState(false),
    [choices, setChoices] = useState<FinancialPage | null>(null),
    [choice, setChoice] = useState(""),
    [pickerError, setPickerError] = useState("");
  const request = useRef<AbortController | null>(null),
    alive = useRef(true),
    version = useRef(0),
    form = useRef<HTMLFormElement | null>(null);
  const latest = useRef({ plan, current, proof });
  useLayoutEffect(() => {
    latest.current = { plan, current, proof };
  });
  const stale =
    !baseline ||
    !plan ||
    baseline.id !== plan.id ||
    baseline.revision !== plan.revision ||
    baseline.current_evidence_revision !== plan.current_evidence_revision;
  const staleRef = useRef(stale);
  useLayoutEffect(() => {
    staleRef.current = stale;
  });
  useEffect(() => {
    alive.current = true;
    const unsub = subscribeVerificationMask(() => {
      if (getVerificationMasked() && request.current) {
        request.current.abort();
        setUncertain(true);
        setBusy(false);
        setError(
          "Access is being verified. The save result is unconfirmed; reload before another save.",
        );
      }
    });
    return () => {
      alive.current = false;
      request.current?.abort();
      unsub();
    };
  }, []);
  const loadChoices = useCallback(
    async (cursor?: string) => {
      if (!baseline || !current()) return;
      const abort = new AbortController();
      try {
        setPickerError("");
        const next = await readSettlementChoices(
          tenant,
          workspace,
          baseline,
          AbortSignal.any([abort.signal, AbortSignal.timeout(12000)]),
          cursor,
        );
        if (alive.current && current()) setChoices(next);
      } catch (reason) {
        if (alive.current) {
          setChoices(null);
          setPickerError(analyticsError(reason));
          if (
            reason &&
            typeof reason === "object" &&
            "status" in reason &&
            [401, 403, 404].includes(Number(reason.status))
          )
            denied();
        }
      }
    },
    [baseline, current, tenant, workspace, denied],
  );
  useEffect(() => {
    const abort = new AbortController();
    const timer = setTimeout(() => {
      if (settlement) {
        void loadChoices();
        return;
      }
      if (baseline)
        void readCommitmentSeries(
          tenant,
          workspace,
          baseline,
          AbortSignal.any([abort.signal, AbortSignal.timeout(12000)]),
        )
          .then((page) => {
            if (!abort.signal.aborted && alive.current && current()) {
              setSeries(
                page.items.filter(
                  (s) =>
                    s.state === "confirmed" &&
                    s.effective_state === "confirmed",
                ),
              );
              setSeriesLimited(!!page.next_cursor);
            }
          })
          .catch((reason) => {
            if (!abort.signal.aborted && alive.current) {
              setPickerError(analyticsError(reason));
              if (
                reason &&
                typeof reason === "object" &&
                "status" in reason &&
                [401, 403, 404].includes(Number(reason.status))
              )
                denied();
            }
          });
    }, 0);
    return () => {
      clearTimeout(timer);
      abort.abort();
    };
  }, [baseline, settlement, tenant, workspace, current, denied, loadChoices]);
  function change() {
    version.current++;
    setDirty(true);
    setConfirmed(false);
    setError("");
  }
  function data(): OccurrenceInput {
    if (!baseline) throw new Error("Current plan required");
    if (
      (minimum === "") !== (maximum === "") ||
      (start === "") !== (end === "")
    )
      throw new Error("Provide both range bounds or leave both unknown.");
    const money = (value: string) => ({
      amount_minor: amountMinor(value, 2),
      currency: baseline.inputs.currency,
      currency_exponent: 2 as const,
    });
    return {
      ...input,
      amount:
        minimum === ""
          ? null
          : { minimum: money(minimum), maximum: money(maximum) },
      due: start === "" ? null : { start, end },
    };
  }
  async function save() {
    if (
      request.current ||
      busy ||
      uncertain ||
      staleRef.current ||
      !baseline ||
      !latest.current.current() ||
      getVerificationMasked() ||
      !latest.current.proof() ||
      !confirmed ||
      !form.current?.reportValidity()
    )
      return false;
    const abort = new AbortController(),
      proofValue = latest.current.proof(),
      revision = version.current;
    request.current = abort;
    setBusy(true);
    setError("");
    const valid = () =>
      alive.current &&
      !abort.signal.aborted &&
      !getVerificationMasked() &&
      !staleRef.current &&
      latest.current.current() &&
      latest.current.proof() === proofValue &&
      version.current === revision;
    let sent = false;
    try {
      const signal = AbortSignal.any([
        abort.signal,
        AbortSignal.timeout(12000),
      ]);
      if (settlement) {
        if (!occurrence) throw new Error("Current commitment required");
        const selected =
          choice === "clear"
            ? null
            : choices?.items.find((row) => row.transaction.id === choice);
        if (selected === undefined)
          throw new Error(
            "Choose a current stored transaction or explicitly remove the link.",
          );
        sent = true;
        await settleOccurrence(
          tenant,
          workspace,
          baseline,
          occurrence,
          selected,
          crypto.randomUUID(),
          signal,
          valid,
        );
      } else {
        const value = data();
        sent = true;
        await writeOccurrence(
          tenant,
          workspace,
          baseline,
          value,
          occurrence,
          crypto.randomUUID(),
          signal,
          valid,
        );
      }
      if (!valid()) return false;
      setDirty(false);
      saved();
      return true;
    } catch (reason) {
      if (alive.current) {
        const code =
          reason && typeof reason === "object" && "status" in reason
            ? Number(reason.status)
            : null;
        if (code && [401, 403, 404].includes(code)) denied();
        setUncertain(sent && code !== 422);
        setError(
          `${analyticsError(reason)} Your draft was kept.${sent && code !== 422 ? " The save result is unconfirmed. Close this draft and reload before another save." : " Check the amount, dates and selected record before saving."}`,
        );
      }
      return false;
    } finally {
      if (request.current === abort) request.current = null;
      if (alive.current) setBusy(false);
    }
  }
  usePresentationDraft({
    label: settlement ? "Commitment payment link" : "Commitment details",
    dirty: () => dirty,
    proof: () => (!staleRef.current && current() ? proof() : null),
    save,
    discard: () => {
      setDirty(false);
      close(uncertain);
    },
  });
  const moneyPattern = "(?:0|[1-9][0-9]*)(?:\\.[0-9]{1,2})?";
  return (
    <form
      className="review-commitment-editor"
      ref={form}
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
    >
      <h3>
        {settlement
          ? "Review payment link"
          : occurrence
            ? "Edit commitment"
            : "Add commitment"}
      </h3>
      <p>
        {settlement
          ? "Select the exact stored transaction. Similar dates or amounts do not prove a match. Pending links are not settled; the server checks each current source version."
          : "These are planning inputs, separate from bank facts. Unknown amounts or dates make the plan incomplete."}
      </p>
      {stale && (
        <p role="alert">
          The plan or access changed. Your draft is preserved; close it and
          reload before saving.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {pickerError && (
        <p role="status">Some choices are unavailable. {pickerError}</p>
      )}
      <fieldset
        disabled={busy || uncertain || stale}
        onChange={(e) => {
          if (!(
            e.target instanceof HTMLInputElement && e.target.type === "checkbox"
          ))
            change();
        }}
      >
        {settlement ? (
          <>
            <label>
              Stored payment
              <select
                required
                value={choice}
                onChange={(e) => setChoice(e.target.value)}
              >
                <option value="">Choose a transaction</option>
                {occurrence?.settlement_id && (
                  <option value="clear">Remove payment link</option>
                )}
                {choices?.items.map((row) => (
                  <option key={row.transaction.id} value={row.transaction.id}>
                    {row.transaction.transaction_date} ·{" "}
                    {row.transaction.merchant_name ?? "Stored transaction"} ·{" "}
                    {exactMoney(
                      row.transaction.amount.amount_minor,
                      row.transaction.amount.currency,
                      row.transaction.amount.currency_exponent,
                    )}{" "}
                    · {row.transaction.status}
                  </option>
                ))}
              </select>
            </label>
            <p>
              Up to 25 authorized stored transactions per page. Other pages may
              contain more choices.
            </p>
            {choices?.next_cursor && (
              <button
                type="button"
                disabled={!!choice}
                onClick={() =>
                  void loadChoices(choices.next_cursor ?? undefined)
                }
              >
                Next transaction choices
              </button>
            )}
          </>
        ) : (
          <>
            <label>
              Commitment kind
              <select
                value={input.kind}
                onChange={(e) =>
                  setInput({
                    ...input,
                    kind: e.target.value as OccurrenceInput["kind"],
                  })
                }
              >
                {[
                  "bill",
                  "essential_spending",
                  "debt_payment",
                  "expected_income",
                ].map((k) => (
                  <option key={k} value={k}>
                    {k.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Commitment account
              <select
                value={input.account_id}
                required
                onChange={(e) =>
                  setInput({
                    ...input,
                    account_id: e.target.value,
                    origin: "manual",
                    series_id: null,
                  })
                }
              >
                {accounts
                  .filter((a) => baseline?.account_ids.includes(a.id))
                  .map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name} · {a.currency}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Planning record status
              <select
                value={input.state}
                onChange={(e) =>
                  setInput({
                    ...input,
                    state: e.target.value as OccurrenceInput["state"],
                  })
                }
              >
                <option value="confirmed">Confirmed</option>
                <option value="dismissed">Dismissed</option>
              </select>
            </label>
            <label>
              Origin
              <select
                value={input.series_id ?? "manual"}
                onChange={(e) =>
                  setInput({
                    ...input,
                    origin:
                      e.target.value === "manual" ? "manual" : "recurring",
                    series_id:
                      e.target.value === "manual" ? null : e.target.value,
                  })
                }
              >
                <option value="manual">Manual planning record</option>
                {input.series_id &&
                  !series?.some((s) => s.id === input.series_id) && (
                    <option value={input.series_id}>
                      Previously selected recurring series · revalidation
                      required
                    </option>
                  )}
                {series
                  ?.filter(
                    (s) =>
                      s.account_id === input.account_id &&
                      "merchant" in s.candidate,
                  )
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      {"merchant" in s.candidate
                        ? s.candidate.merchant
                        : "Evidence unavailable"}{" "}
                      ·{" "}
                      {"cadence" in s.candidate
                        ? s.candidate.cadence
                        : "unknown"}
                    </option>
                  ))}
              </select>
            </label>
            {seriesLimited && (
              <p>
                Recurring choices are limited to the first 25 records. Candidate
                series are never confirmed automatically.
              </p>
            )}
            <div className="review-form-grid">
              <label>
                Minimum amount ({baseline?.currency})
                <input
                  inputMode="decimal"
                  pattern={moneyPattern}
                  value={minimum}
                  onChange={(e) => setMinimum(e.target.value)}
                />
              </label>
              <label>
                Maximum amount ({baseline?.currency})
                <input
                  inputMode="decimal"
                  pattern={moneyPattern}
                  value={maximum}
                  onChange={(e) => setMaximum(e.target.value)}
                />
              </label>
              <label>
                Earliest due date
                <input
                  type="date"
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                />
              </label>
              <label>
                Latest due date
                <input
                  type="date"
                  value={end}
                  onChange={(e) => setEnd(e.target.value)}
                />
              </label>
            </div>
            {occurrence?.settlement_id && (
              <p role="alert">
                Editing commitment details removes its payment link. Review and
                relink the payment afterwards if appropriate.
              </p>
            )}
            {input.kind === "expected_income" && (
              <p>
                Expected income remains conditional and never increases the
                primary estimate.
              </p>
            )}
          </>
        )}
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
            onClick={(e) => e.stopPropagation()}
          />
          I confirm this{" "}
          {settlement ? "payment-link decision" : "planning decision"} for this
          workspace.
        </label>
        <button type="submit" disabled={!confirmed || !current() || !proof()}>
          Save {settlement ? "payment link" : "commitment"}
        </button>
      </fieldset>
      <button
        type="button"
        disabled={busy}
        onClick={() => {
          if (!dirty || window.confirm("Discard this commitment draft?"))
            close(uncertain);
        }}
      >
        Close draft
      </button>
    </form>
  );
}
