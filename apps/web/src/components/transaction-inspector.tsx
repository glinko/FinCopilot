"use client";

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { SESSION_VERIFIED } from "@/lib/session-events";
import { usePresentationProof } from "./presentation-provider";
import { usePresentationForm } from "./presentation-form";
import {
  checkResponse,
  csrfHeaders,
  workspaceApi,
  WorkspaceError,
} from "@/lib/workspaces";
import {
  amountText,
  amountMinor,
  exactMoney,
  financialMessage,
  financialQuery,
  type BankHistory,
  type CategoryCatalogue,
  type FinancialRecord,
} from "@/lib/financial";

type PurposeWrite = components["schemas"]["PurposeConfirmation"];
type CategoryWrite = components["schemas"]["CategoryConfirmation"];
type Part = components["schemas"]["AllocationEntry"];
type DraftPart = {
  workspace_id: string;
  purpose: NonNullable<Part["purpose"]>;
  amountText: string;
};

export function TransactionInspector({
  identity,
  catalogue,
  onSaved,
  onDenied,
}: {
  identity: string;
  catalogue: CategoryCatalogue;
  onSaved: (record: FinancialRecord) => void;
  onDenied?: () => void;
}) {
  const workspace = useWorkspaces();
  // Callers key this inspector by the complete semantic tenant/workspace scope.
  const { tenantScope, scope, isCurrent } = useRef(workspace).current;
  const [value, setValue] = useState<FinancialRecord | null>(null);
  const [history, setHistory] = useState<BankHistory | null>(null);
  const [offset, setOffset] = useState(0);
  const [message, setMessage] = useState("");
  const [version, setVersion] = useState(0);
  const [stale, setStale] = useState(false);
  const loaded = useRef<FinancialRecord | null>(null);
  const pending = useRef<AbortController | null>(null);
  const callbacks = useRef({ onSaved, onDenied });
  useLayoutEffect(() => {
    callbacks.current = { onSaved, onDenied };
  });
  const denied = useCallback(() => {
    if (!isCurrent()) return;
    loaded.current = null;
    setValue(null);
    setHistory(null);
    callbacks.current.onDenied?.();
  }, [isCurrent]);
  usePresentationProof(() =>
    value && !stale && isCurrent()
      ? JSON.stringify([
          tenantScope,
          scope,
          identity,
          value.transaction.source_revision,
          value.transaction.classification_revision,
          value.transaction.allocation_revision,
          value.category_revision,
          value.purpose.input_token,
          value.purpose.review_revision,
        ])
      : null,
  );
  const reload = useCallback(async () => {
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    try {
      const api = workspaceApi(tenantScope),
        options = {
          cache: "no-store" as const,
          signal: AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
        };
      const [current, past] = await Promise.all([
        api.GET("/api/v1/financial/transactions/{identity}", {
          ...options,
          params: { path: { identity }, query: financialQuery(scope!) },
        }),
        api.GET("/api/v1/financial/transactions/{identity}/history", {
          ...options,
          params: {
            path: { identity },
            query: { ...financialQuery(scope!), offset, limit: 25 },
          },
        }),
      ]);
      if (!current.data) checkResponse(current.response.status);
      if (!past.data) checkResponse(past.response.status);
      if (
        current.data!.transaction.tenant_id !== tenantScope.tenant ||
        current.data!.transaction.id !== identity ||
        past.data!.tenant_id !== tenantScope.tenant ||
        past.data!.items.some(
          (row) => row.id !== identity || row.tenant_id !== tenantScope.tenant,
        )
      )
        throw new WorkspaceError(404);
      if (abort.signal.aborted || !isCurrent()) return;
      if (!loaded.current) {
        loaded.current = current.data!;
        setValue(current.data!);
        setStale(false);
      } else {
        const signature = (row: FinancialRecord) =>
          JSON.stringify([
            row.transaction.source_revision,
            row.transaction.classification_revision,
            row.transaction.allocation_revision,
            row.category_revision,
            row.category,
            row.purpose.input_token,
            row.purpose.review_revision,
            row.enrichment_access,
            row.enrichment_status,
          ]);
        if (signature(loaded.current) !== signature(current.data!))
          setStale(true);
      }
      setHistory(past.data!);
    } catch (error) {
      if (!abort.signal.aborted && isCurrent()) {
        loaded.current = null;
        setValue(null);
        setHistory(null);
        setMessage(
          "Transaction unavailable for the current source, workspace and permissions.",
        );
        if (
          error instanceof WorkspaceError &&
          [401, 403, 404].includes(error.status)
        )
          denied();
      }
    }
  }, [tenantScope, scope, isCurrent, identity, offset, denied]);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      void reload();
    }, 0);
    const verify = () => {
      void reload();
    };
    window.addEventListener("focus", verify);
    window.addEventListener(SESSION_VERIFIED, verify);
    return () => {
      window.clearTimeout(timer);
      pending.current?.abort();
      window.removeEventListener("focus", verify);
      window.removeEventListener(SESSION_VERIFIED, verify);
    };
  }, [reload]);
  const saved = (record: FinancialRecord) => {
    if (isCurrent()) {
      loaded.current = record;
      setStale(false);
      setValue(record);
      callbacks.current.onSaved(record);
    }
  };
  if (!value)
    return (
      <section aria-label="Transaction details">
        <p role={message ? "alert" : "status"}>
          {message || "Loading transaction…"}
        </p>
      </section>
    );
  const tx = value.transaction;
  return (
    <section aria-label="Transaction details" className="financial-details">
      {stale && (
        <p role="status">
          The loaded inputs changed. Your draft was kept. Reload current facts
          before saving again.
        </p>
      )}
      <h3>{tx.merchant_name ?? "Unknown merchant"}</h3>
      <p>
        Bank amount:{" "}
        {exactMoney(
          tx.amount.amount_minor,
          tx.amount.currency,
          tx.amount.currency_exponent,
        )}{" "}
        · {tx.status} · source revision {tx.source_revision}
      </p>
      <p>
        Source amount:{" "}
        {exactMoney(
          tx.source_amount.amount_minor,
          tx.source_amount.currency,
          tx.source_amount.currency_exponent,
        )}{" "}
        · source convention: {tx.source_sign}. Bank facts are read-only.
      </p>
      <p>
        Original bank category: {tx.provider_category ?? "Unknown"}. Effective
        category: {value.category.label} ({value.category.source};{" "}
        {value.category.state}). Source alignment:{" "}
        {value.category.source_alignment}.
      </p>
      <p>
        Purpose: {value.purpose.purpose} ·{" "}
        {value.purpose.confirmed ? "confirmed" : "unconfirmed"}.{" "}
        {value.purpose.needs_review ? "Needs review." : ""}{" "}
        {value.purpose.reasons.join(", ")}
      </p>
      <p>
        Allocation is analytical attribution. It does not grant access or
        establish tax deductibility.
      </p>
      <button
        onClick={() => {
          setValue(null);
          loaded.current = null;
          setVersion((v) => v + 1);
          setHistory(null);
          setMessage("");
          void reload();
        }}
      >
        Discard drafts and reload transaction
      </button>
      <CategoryEditor
        key={`${version}:category:${tx.source_revision}:${tx.classification_revision}:${value.category_revision}`}
        initial={value}
        catalogue={catalogue}
        saved={saved}
        denied={denied}
      />
      <PurposeEditor
        key={`${version}:purpose:${tx.source_revision}:${tx.classification_revision}:${tx.allocation_revision}:${value.purpose.review_revision}`}
        initial={value}
        saved={saved}
        denied={denied}
      />
      {history && (
        <section aria-label="Bank revision history">
          <h4>Bank revision history</h4>
          <ul>
            {history.items.map((row) => (
              <li key={row.source_revision}>
                Revision {row.source_revision} · {row.transaction_date} ·{" "}
                {row.status} ·{" "}
                {exactMoney(
                  row.amount.amount_minor,
                  row.amount.currency,
                  row.amount.currency_exponent,
                )}{" "}
                · {row.merchant_name ?? "Unknown merchant"}
              </li>
            ))}
          </ul>
          <button disabled={!offset} onClick={() => setOffset(0)}>
            Latest revisions
          </button>{" "}
          <button
            disabled={
              !history.has_more || offset + history.items.length > 10000
            }
            onClick={() => setOffset(offset + history.items.length)}
          >
            Older revisions
          </button>
        </section>
      )}
    </section>
  );
}

function CategoryEditor({
  initial,
  catalogue,
  saved,
  denied,
}: {
  initial: FinancialRecord;
  catalogue: CategoryCatalogue;
  saved: (value: FinancialRecord) => void;
  denied: () => void;
}) {
  const { tenantScope, scope, isCurrent } = useWorkspaces();
  const [category, setCategory] = useState(initial.category.code);
  const [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  const control = useRef<AbortController | null>(null);
  useEffect(() => () => control.current?.abort(), []);
  const { bindForm, complete: completeDraft } = usePresentationForm({
    label: "Transaction category",
    proof: () =>
      isCurrent()
        ? JSON.stringify([
            tenantScope,
            scope,
            initial.transaction.id,
            initial.transaction.source_revision,
            initial.transaction.classification_revision,
            initial.category_revision,
          ])
        : null,
    discard: () => {
      setCategory(initial.category.code);
      setMessage("");
    },
  });
  return (
    <form
      ref={bindForm}
      onSubmit={async (event) => {
        event.preventDefault();
        if (busy || !isCurrent() || initial.category_revision === null) {
          completeDraft(false);
          return;
        }
        const abort = new AbortController();
        control.current = abort;
        setBusy(true);
        setMessage("");
        const body: CategoryWrite = {
          source_revision: initial.transaction.source_revision,
          classification_revision: initial.transaction.classification_revision,
          category_revision: initial.category_revision,
          category_code: category,
          request_id: crypto.randomUUID(),
        };
        try {
          const result = await workspaceApi(tenantScope).POST(
            "/api/v1/financial/transactions/{identity}/category",
            {
              params: {
                path: { identity: initial.transaction.id },
                query: financialQuery(scope!),
              },
              body,
              headers: await csrfHeaders(tenantScope),
              signal: AbortSignal.any([
                abort.signal,
                AbortSignal.timeout(15000),
              ]),
            },
          );
          if (!isCurrent() || abort.signal.aborted) return;
          if (!result.data) {
            if ([401, 403, 404].includes(result.response.status)) denied();
            setMessage(financialMessage(result.response.status));
            return;
          }
          if (
            result.data.transaction.tenant_id !== tenantScope.tenant ||
            result.data.transaction.id !== initial.transaction.id
          )
            throw new WorkspaceError(404);
          completeDraft(true);
          saved(result.data);
        } catch (error) {
          if (isCurrent() && !abort.signal.aborted) {
            if (
              error instanceof WorkspaceError &&
              [401, 403, 404].includes(error.status)
            )
              denied();
            setMessage(
              "Save unconfirmed. Reload current data before saving again.",
            );
          }
        } finally {
          completeDraft(false);
          if (isCurrent() && !abort.signal.aborted) setBusy(false);
        }
      }}
    >
      <fieldset disabled={busy || initial.category_revision === null}>
        <legend>Confirm category</legend>
        <label>
          Internal category
          <select
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            {catalogue.categories
              .filter((c) => c.code !== "activity")
              .map((c) => (
                <option key={c.code} value={c.code}>
                  {c.label}
                </option>
              ))}
          </select>
        </label>
        <button type="submit">Save category</button>{" "}
        <button
          type="button"
          onClick={() => {
            setCategory(initial.category.code);
            setMessage("");
          }}
        >
          Cancel category
        </button>
      </fieldset>
      {initial.category_revision === null && (
        <p>
          Category evidence is unavailable under current enrichment permissions.
          Bank facts remain visible.
        </p>
      )}
      {message && <p role="alert">{message}</p>}
    </form>
  );
}

function PurposeEditor({
  initial,
  saved,
  denied,
}: {
  initial: FinancialRecord;
  saved: (value: FinancialRecord) => void;
  denied: () => void;
}) {
  const { tenantScope, scope, items, isCurrent } = useWorkspaces();
  const defaults = (): DraftPart[] =>
    initial.transaction.active_allocations?.entries.map((p) => ({
      workspace_id: p.workspace_id,
      purpose: p.purpose ?? "unknown",
      amountText:
        p.amount.currency === initial.transaction.amount.currency &&
        p.amount.currency_exponent ===
          initial.transaction.amount.currency_exponent
          ? amountText(p.amount.amount_minor, p.amount.currency_exponent)
          : "",
    })) ?? [
      {
        workspace_id: initial.transaction.source_workspace_id,
        amountText: amountText(
          initial.transaction.amount.amount_minor,
          initial.transaction.amount.currency_exponent,
        ),
        purpose: "personal",
      },
    ];
  const [purpose, setPurpose] = useState(
    initial.purpose.purpose as PurposeWrite["purpose"],
  );
  const [replace, setReplace] = useState(false),
    [parts, setParts] = useState<DraftPart[]>(defaults);
  const [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  const control = useRef<AbortController | null>(null);
  useEffect(() => () => control.current?.abort(), []);
  const { bindForm, complete: completeDraft } = usePresentationForm({
    label: "Transaction purpose and allocations",
    proof: () =>
      isCurrent()
        ? JSON.stringify([
            tenantScope,
            scope,
            initial.transaction.id,
            initial.transaction.source_revision,
            initial.transaction.classification_revision,
            initial.transaction.allocation_revision,
            initial.purpose.input_token,
            initial.purpose.review_revision,
          ])
        : null,
    discard: () => {
      setPurpose(initial.purpose.purpose as PurposeWrite["purpose"]);
      setParts(defaults());
      setReplace(false);
      setMessage("");
    },
  });
  const change = (index: number, patch: Partial<DraftPart>) =>
    setParts((values) =>
      values.map((p, i) => (i === index ? { ...p, ...patch } : p)),
    );
  async function submit(state: "confirmed" | "rejected") {
    if (busy || !isCurrent()) {
      completeDraft(false);
      return;
    }
    let entries: Part[] | null = null;
    if (state === "confirmed" && replace) {
      try {
        entries = parts.map((p) => ({
          workspace_id: p.workspace_id,
          purpose: p.purpose,
          amount: {
            ...initial.transaction.amount,
            amount_minor: amountMinor(
              p.amountText,
              initial.transaction.amount.currency_exponent,
            ),
          },
        }));
      } catch {
        completeDraft(false);
        setMessage("Enter signed amounts with at most two decimal places.");
        return;
      }
    }
    const abort = new AbortController();
    control.current = abort;
    setBusy(true);
    setMessage("");
    const body: PurposeWrite = {
      input_token: initial.purpose.input_token,
      review_revision: initial.purpose.review_revision,
      purpose,
      state,
      request_id: crypto.randomUUID(),
      entries,
    };
    try {
      const result = await workspaceApi(tenantScope).POST(
        "/api/v1/financial/transactions/{identity}/purpose",
        {
          params: {
            path: { identity: initial.transaction.id },
            query: financialQuery(scope!),
          },
          body,
          headers: await csrfHeaders(tenantScope),
          signal: AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
        },
      );
      if (!isCurrent() || abort.signal.aborted) return;
      if (!result.data) {
        if ([401, 403, 404].includes(result.response.status)) denied();
        setMessage(financialMessage(result.response.status));
        return;
      }
      if (
        result.data.transaction.tenant_id !== tenantScope.tenant ||
        result.data.transaction.id !== initial.transaction.id
      )
        throw new WorkspaceError(404);
      completeDraft(true);
      saved(result.data);
    } catch (error) {
      if (isCurrent() && !abort.signal.aborted) {
        if (
          error instanceof WorkspaceError &&
          [401, 403, 404].includes(error.status)
        )
          denied();
        setMessage(
          "Save unconfirmed. Reload current data before saving again.",
        );
      }
    } finally {
      completeDraft(false);
      if (isCurrent() && !abort.signal.aborted) setBusy(false);
    }
  }
  return (
    <form
      ref={bindForm}
      onSubmit={(event) => {
        event.preventDefault();
        void submit("confirmed");
      }}
    >
      <fieldset disabled={busy}>
        <legend>Purpose and allocations</legend>
        <label>
          Transaction purpose
          <select
            value={purpose}
            onChange={(event) =>
              setPurpose(event.target.value as PurposeWrite["purpose"])
            }
          >
            {["personal", "business", "mixed", "transfer", "unknown"].map(
              (s) => (
                <option key={s}>{s}</option>
              ),
            )}
          </select>
        </label>
        <label>
          <input
            type="checkbox"
            checked={replace}
            onChange={(event) => setReplace(event.target.checked)}
          />
          Update allocations with this purpose
        </label>
        {replace && (
          <>
            <p>
              Enter signed amounts in {initial.transaction.amount.currency}. All
              parts must sum exactly to{" "}
              {exactMoney(
                initial.transaction.amount.amount_minor,
                initial.transaction.amount.currency,
                initial.transaction.amount.currency_exponent,
              )}
              . Business and mixed purposes require explicit business
              allocations.
            </p>
            {parts.map((part, index) => (
              <fieldset key={index}>
                <legend>Allocation {index + 1}</legend>
                <label>
                  Workspace {index + 1}
                  <select
                    value={part.workspace_id}
                    onChange={(event) =>
                      change(index, { workspace_id: event.target.value })
                    }
                  >
                    <option value="">Select workspace</option>
                    {items.map((w) => (
                      <option key={w.id} value={w.id}>
                        {w.name} ({w.type})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Allocation amount {index + 1} (
                  {initial.transaction.amount.currency})
                  <input
                    required
                    inputMode="decimal"
                    pattern="-?(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?"
                    maxLength={24}
                    value={part.amountText}
                    onChange={(event) =>
                      change(index, {
                        amountText: event.target.value,
                      })
                    }
                  />
                </label>
                <label>
                  Allocation purpose {index + 1}
                  <select
                    value={part.purpose}
                    onChange={(event) =>
                      change(index, {
                        purpose: event.target.value as DraftPart["purpose"],
                      })
                    }
                  >
                    {["personal", "business", "unknown"].map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  disabled={parts.length <= 1}
                  onClick={() => setParts(parts.filter((_, i) => i !== index))}
                >
                  Remove allocation {index + 1}
                </button>
              </fieldset>
            ))}
            <button
              type="button"
              disabled={parts.length >= 100}
              onClick={() =>
                setParts([
                  ...parts,
                  {
                    workspace_id: "",
                    amountText: "0.00",
                    purpose: "unknown",
                  },
                ])
              }
            >
              Add allocation
            </button>
          </>
        )}
        <button type="submit">Save purpose</button>{" "}
        <button type="button" onClick={() => void submit("rejected")}>
          Reject review suggestion
        </button>{" "}
        <button
          type="button"
          onClick={() => {
            setPurpose(initial.purpose.purpose as PurposeWrite["purpose"]);
            setParts(defaults());
            setReplace(false);
            setMessage("");
          }}
        >
          Cancel purpose
        </button>
      </fieldset>
      {message && <p role="alert">{message}</p>}
    </form>
  );
}
