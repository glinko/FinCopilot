"use client";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { TenantScope } from "@/lib/tenant-controller";
import { type Workspace } from "@/lib/workspaces";
import { amountMinor, amountText } from "@/lib/financial";
import { analyticsError } from "@/lib/today-analytics";
import {
  getVerificationMasked,
  subscribeVerificationMask,
} from "@/lib/session-fetch";
import {
  writeFuturePlan,
  type FutureInput,
  type FuturePlan,
  type FutureAccount,
} from "@/lib/future-planning";
import { usePresentationDraft } from "./presentation-provider";

function initialInput(workspace: Workspace): FutureInput {
  const start = new Date().toISOString().slice(0, 10);
  return {
    workspace_id: workspace.id,
    account_ids: [],
    currency: "USD",
    currency_exponent: 2,
    start,
    end_exclusive: new Date(Date.parse(start + "T00:00:00Z") + 7 * 86400000)
      .toISOString()
      .slice(0, 10),
    reserves: null,
    coverage: { accounts: null, obligations: null, essential_spending: null },
  };
}
export function FuturePlanEditor({
  workspace,
  tenant,
  accounts,
  plan,
  proof,
  current,
  saved,
  denied,
}: {
  workspace: Workspace;
  tenant: TenantScope;
  accounts: FutureAccount[];
  plan: FuturePlan | null;
  proof: () => string | null;
  current: () => boolean;
  saved: (value: FuturePlan) => void;
  denied: () => void;
}) {
  const [baseline] = useState(() =>
    structuredClone(plan?.inputs ?? initialInput(workspace)),
  );
  const [baselinePlan] = useState(plan);
  const stale =
    !!baselinePlan &&
    (plan?.revision !== baselinePlan.revision ||
      plan?.current_evidence_revision !==
        baselinePlan.current_evidence_revision);
  const [input, setInput] = useState<FutureInput>(() =>
    structuredClone(baseline),
  );
  const [confirmed, setConfirmed] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [uncertain, setUncertain] = useState(false);
  const [reserveText, setReserveText] = useState<Record<string, string>>({});
  const [id] = useState(() => plan?.id ?? crypto.randomUUID());
  const abort = useRef<AbortController | null>(null),
    alive = useRef(true),
    inputRevision = useRef(0);
  const form = useRef<HTMLFormElement | null>(null);
  const latest = useRef({ input, confirmed, proof, current, stale });
  useLayoutEffect(() => {
    latest.current = { input, confirmed, proof, current, stale };
  });
  useEffect(() => {
    alive.current = true;
    const unsubscribe = subscribeVerificationMask(() => {
      if (getVerificationMasked() && abort.current) {
        abort.current.abort();
        setBusy(false);
        setUncertain(true);
        setError(
          "Access is being verified. The save result is unconfirmed; reload the plan before another save.",
        );
      }
    });
    return () => {
      alive.current = false;
      abort.current?.abort();
      unsubscribe();
    };
  }, []);
  const dirty = JSON.stringify(input) !== JSON.stringify(baseline);
  function discard() {
    update(structuredClone(baseline));
    setReserveText({});
    setError("");
    form.current
      ?.querySelectorAll("input")
      .forEach((element) => element.setCustomValidity(""));
  }
  function update(value: FutureInput) {
    inputRevision.current += 1;
    setInput(value);
    setConfirmed(false);
    setError("");
  }
  async function save() {
    if (
      busy ||
      abort.current ||
      uncertain ||
      latest.current.stale ||
      !form.current?.checkValidity() ||
      !latest.current.confirmed ||
      !latest.current.proof() ||
      !latest.current.current() ||
      getVerificationMasked()
    )
      return false;
    const request = new AbortController();
    abort.current = request;
    const revision = inputRevision.current,
      snapshot = structuredClone(latest.current.input),
      authority = latest.current.proof();
    const valid = () =>
      alive.current &&
      !request.signal.aborted &&
      latest.current.current() &&
      !getVerificationMasked() &&
      !latest.current.stale &&
      inputRevision.current === revision &&
      latest.current.proof() === authority;
    setBusy(true);
    setError("");
    try {
      const value = await writeFuturePlan(
        tenant,
        workspace,
        snapshot,
        baselinePlan,
        id,
        crypto.randomUUID(),
        AbortSignal.any([request.signal, AbortSignal.timeout(12000)]),
        valid,
      );
      if (!valid()) return false;
      saved(value);
      return true;
    } catch (value) {
      if (alive.current) {
        const status =
          value && typeof value === "object" && "status" in value
            ? value.status
            : 503;
        if ([401, 403, 404].includes(Number(status))) denied();
        setUncertain(status !== 422);
        setError(
          `${analyticsError(value)} Your draft was kept.${status === 422 ? " Correct the planning inputs before saving." : " The save result is unconfirmed; reload before another save."}`,
        );
      }
      return false;
    } finally {
      if (abort.current === request) abort.current = null;
      if (alive.current) setBusy(false);
    }
  }
  usePresentationDraft({
    label: "Planning inputs",
    dirty: () =>
      dirty ||
      Object.keys(reserveText).some(
        (key) =>
          reserveText[key] !==
          amountText(
            baseline.reserves?.find((row) => row.id === key)?.amount
              .amount_minor ?? "0",
            2,
          ),
      ),
    proof: () => (!busy && !uncertain && !stale ? proof() : null),
    save,
    discard: () => {
      if (!busy) discard();
    },
  });
  const cash = accounts.filter(
    (account) =>
      ["checking", "savings"].includes(account.account_type) &&
      account.currency === input.currency,
  );
  return (
    <form
      ref={form}
      className="future-editor"
      aria-label={plan ? "Edit planning inputs" : "Create planning inputs"}
      onSubmit={(event) => {
        event.preventDefault();
        void save();
      }}
    >
      <p>
        These are planning assumptions, separate from bank facts. Saving never
        moves money or changes account ownership.
      </p>
      {stale && (
        <p role="alert">
          The saved plan or its source evidence changed. Your draft is
          preserved. Reload current plans and review the new inputs before
          saving.
        </p>
      )}
      <fieldset disabled={busy || uncertain}>
        <legend>Planning window and currency</legend>
        <div className="future-fields">
          <label>
            Start date
            <input
              required
              type="date"
              value={input.start}
              onChange={(event) =>
                update({ ...input, start: event.target.value })
              }
            />
          </label>
          <label>
            End date (excluded)
            <input
              required
              type="date"
              value={input.end_exclusive}
              onChange={(event) =>
                update({ ...input, end_exclusive: event.target.value })
              }
            />
          </label>
          <label>
            Planning currency
            <select
              value={input.currency}
              onChange={(event) =>
                update({
                  ...input,
                  currency: event.target.value as FutureInput["currency"],
                  account_ids: [],
                  reserves: null,
                })
              }
            >
              <option>USD</option>
              <option>EUR</option>
            </select>
          </label>
        </div>
        <p>
          The horizon must be 1–30 days. Changing currency clears selected
          accounts and reserves; amounts are never converted.
        </p>
      </fieldset>
      <fieldset disabled={busy || uncertain}>
        <legend>Selected cash accounts (up to 25)</legend>
        <p>
          Only this workspace is eligible. Credit limits and cash in other
          contexts are excluded. The server checks current access, legal
          ownership and available-cash semantics.
        </p>
        {cash.length ? (
          cash.map((account) => (
            <label className="future-check" key={account.id}>
              <input
                type="checkbox"
                checked={input.account_ids.includes(account.id)}
                onChange={(event) =>
                  update({
                    ...input,
                    account_ids: event.target.checked
                      ? [...input.account_ids, account.id]
                      : input.account_ids.filter((id) => id !== account.id),
                  })
                }
              />
              <span>
                {account.name} · {account.currency} · Ownership:{" "}
                {account.ownership}
              </span>
            </label>
          ))
        ) : (
          <p>
            No checking or savings accounts in this currency were returned. Add
            a permitted source in Accounts first.
          </p>
        )}
        {input.account_ids.some(
          (id) => !cash.some((account) => account.id === id),
        ) && (
          <p role="status">
            The existing plan also selects accounts outside this returned list.
            Their selection is preserved; the server must reverify them.
          </p>
        )}
      </fieldset>
      <fieldset disabled={busy || uncertain}>
        <legend>Reserve assumptions</legend>
        <label>
          Reserve knowledge
          <select
            value={
              input.reserves === null
                ? "unknown"
                : input.reserves?.length
                  ? "defined"
                  : "none"
            }
            onChange={(event) =>
              update({
                ...input,
                reserves:
                  event.target.value === "unknown"
                    ? null
                    : event.target.value === "none"
                      ? []
                      : [
                          {
                            id: crypto.randomUUID(),
                            amount: {
                              amount_minor: "0",
                              currency: input.currency,
                              currency_exponent: 2,
                            },
                            mode: "minimum_floor",
                            purpose: "other",
                            covers: [],
                          },
                        ],
              })
            }
          >
            <option value="unknown">Unknown · withhold estimate</option>
            <option value="none">Explicitly no reserve</option>
            <option value="defined">Defined reserves</option>
          </select>
        </label>
        <p>
          A minimum floor protects cash. An incremental reserve is additional
          protected cash; it must not overlap obligations. Already excluded
          funds require separate source proof and may leave the estimate
          unavailable.
        </p>
        {input.reserves?.map((reserve, index) => (
          <div className="future-reserve" key={reserve.id}>
            <label>
              Reserve {index + 1} amount ({input.currency})
              <input
                aria-label={`Reserve ${index + 1} amount (${input.currency})`}
                required
                inputMode="decimal"
                value={
                  reserveText[reserve.id] ??
                  amountText(reserve.amount.amount_minor, 2)
                }
                key={`${reserve.id}:${input.currency}`}
                onChange={(event) => {
                  setReserveText({
                    ...reserveText,
                    [reserve.id]: event.target.value,
                  });
                  try {
                    const amount_minor = amountMinor(event.target.value, 2);
                    if (amount_minor.startsWith("-"))
                      throw new Error("Negative reserve");
                    update({
                      ...input,
                      reserves: input.reserves!.map((row) =>
                        row.id === reserve.id
                          ? { ...row, amount: { ...row.amount, amount_minor } }
                          : row,
                      ),
                    });
                    event.target.setCustomValidity("");
                  } catch {
                    event.target.setCustomValidity(
                      "Enter a non-negative amount with at most two decimal places.",
                    );
                    setConfirmed(false);
                  }
                }}
              />
            </label>
            <label>
              Reserve {index + 1} treatment
              <select
                value={reserve.mode}
                onChange={(event) =>
                  update({
                    ...input,
                    reserves: input.reserves!.map((row) =>
                      row.id === reserve.id
                        ? {
                            ...row,
                            mode: event.target.value as typeof row.mode,
                          }
                        : row,
                    ),
                  })
                }
              >
                <option value="minimum_floor">Minimum floor</option>
                <option value="incremental">Additional reserve</option>
                <option value="already_excluded">
                  Already excluded from cash
                </option>
              </select>
            </label>
            <label>
              Reserve {index + 1} purpose
              <select
                value={reserve.purpose ?? "other"}
                onChange={(event) =>
                  update({
                    ...input,
                    reserves: input.reserves!.map((row) =>
                      row.id === reserve.id
                        ? {
                            ...row,
                            purpose: event.target.value as typeof row.purpose,
                          }
                        : row,
                    ),
                  })
                }
              >
                {["other", "emergency", "operating", "tax", "goal"].map(
                  (item) => (
                    <option key={item}>{item}</option>
                  ),
                )}
              </select>
            </label>
            {(reserve.covers?.length ?? 0) > 0 && (
              <p>
                Existing linked obligations: {reserve.covers!.length}. These
                links are preserved.
              </p>
            )}
            <button
              type="button"
              onClick={() =>
                update({
                  ...input,
                  reserves: input.reserves!.filter(
                    (row) => row.id !== reserve.id,
                  ),
                })
              }
            >
              Remove reserve {index + 1}
            </button>
          </div>
        ))}
        {input.reserves !== null && (input.reserves?.length ?? 0) < 25 && (
          <button
            type="button"
            onClick={() =>
              update({
                ...input,
                reserves: [
                  ...(input.reserves ?? []),
                  {
                    id: crypto.randomUUID(),
                    amount: {
                      amount_minor: "0",
                      currency: input.currency,
                      currency_exponent: 2,
                    },
                    mode: "minimum_floor",
                    covers: [],
                    purpose: "other",
                  },
                ],
              })
            }
          >
            Add reserve
          </button>
        )}
      </fieldset>
      <fieldset disabled={busy || uncertain}>
        <legend>Coverage confirmations</legend>
        <p>
          Confirm only what you have reviewed. Unknown or incomplete required
          coverage withholds the estimate.
        </p>
        {(
          [
            ["accounts", "Selected cash accounts are complete"],
            ["obligations", "Required obligations are complete"],
            ["essential_spending", "Essential spending is included"],
          ] as const
        ).map(([key, label]) => (
          <label key={key}>
            {label}
            <select
              value={
                input.coverage[key] === null
                  ? "unknown"
                  : String(input.coverage[key])
              }
              onChange={(event) =>
                update({
                  ...input,
                  coverage: {
                    ...input.coverage,
                    [key]:
                      event.target.value === "unknown"
                        ? null
                        : event.target.value === "true",
                  },
                })
              }
            >
              <option value="unknown">Unknown</option>
              <option value="false">Not complete</option>
              <option value="true">I confirm this is complete</option>
            </select>
          </label>
        ))}
      </fieldset>
      <label className="future-check">
        <input
          type="checkbox"
          checked={confirmed}
          disabled={busy || uncertain}
          onChange={(event) => setConfirmed(event.target.checked)}
        />
        <span>I confirm these planning inputs and selected scope.</span>
      </label>
      <div className="future-actions">
        <button
          type="submit"
          disabled={busy || uncertain || stale || !confirmed}
        >
          {busy
            ? "Saving planning inputs…"
            : "Confirm and save planning inputs"}
        </button>
        <button type="button" disabled={busy || uncertain} onClick={discard}>
          Discard input changes
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {uncertain && (
        <p>
          Use Reload current plans to reconcile the result before editing again.
          Nothing will be submitted automatically.
        </p>
      )}
    </form>
  );
}
