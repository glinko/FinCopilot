"use client";

import Link from "next/link";
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { useWorkspaces } from "./workspace-provider";
import { checkResponse, workspaceApi, WorkspaceError } from "@/lib/workspaces";
import {
  exactMoney,
  financialQuery,
  type FinancialPage,
  type CategoryCatalogue,
} from "@/lib/financial";
import { TransactionInspector } from "./transaction-inspector";
import { usePresentationProof } from "./presentation-provider";
import { usePresentationForm } from "./presentation-form";

type Filters = {
  search?: string;
  category?: string;
  purpose?: "personal" | "business" | "mixed" | "transfer" | "unknown";
  bank_status?: "pending" | "posted" | "removed";
  enrichment_status?:
    | "pending"
    | "partial"
    | "complete"
    | "not_applicable"
    | "unsupported"
    | "failed"
    | "unknown";
  category_state?: "confirmed" | "suggested" | "unknown";
  needs_review?: boolean;
  start?: string;
  end?: string;
  account_id?: string;
};

export function FinancialBrowser({
  review = false,
  accountId,
  onDenied,
  onChanged,
}: {
  review?: boolean;
  accountId?: string;
  onDenied?: () => void;
  onChanged?: (workspaceId: string) => void;
}) {
  const { tenantScope, scope, status } = useWorkspaces();
  if (status !== "ready" || !scope)
    return <p role="status">Financial scope unavailable or loading.</p>;
  const key = JSON.stringify([tenantScope, scope]);
  return (
    <ScopedBrowser
      key={key}
      review={review}
      accountId={accountId}
      onDenied={onDenied}
      onChanged={onChanged}
    />
  );
}

function ScopedBrowser({
  review,
  accountId,
  onDenied,
  onChanged,
}: {
  review: boolean;
  accountId?: string;
  onDenied?: () => void;
  onChanged?: (workspaceId: string) => void;
}) {
  const { tenantScope, scope, isCurrent } = useWorkspaces();
  const [filters, setFilters] = useState<Filters>({
    needs_review: review ? true : undefined,
    account_id: accountId,
  });
  const [page, setPage] = useState<FinancialPage | null>(null);
  const [catalogue, setCatalogue] = useState<CategoryCatalogue | null>(null);
  const [cursor, setCursor] = useState<string | undefined>();
  const [selected, setSelected] = useState<string | null>(null);
  const [status, setStatus] = useState("loading");
  const request = useRef(0);
  const pending = useRef<AbortController | null>(null);
  const callbacks = useRef({ onDenied, onChanged });
  useLayoutEffect(() => {
    callbacks.current = { onDenied, onChanged };
  });
  const denied = useCallback(() => {
    if (!isCurrent()) return;
    pending.current?.abort();
    ++request.current;
    setPage(null);
    setSelected(null);
    setStatus("error");
    callbacks.current.onDenied?.();
  }, [isCurrent]);
  const proof =
    status === "ready" && page && isCurrent()
      ? JSON.stringify([
          tenantScope,
          scope,
          filters,
          cursor,
          page.items.map((row) => [
            row.transaction.id,
            row.transaction.source_revision,
            row.transaction.classification_revision,
            row.transaction.allocation_revision,
            row.category_revision,
            row.purpose.input_token,
          ]),
        ])
      : null;
  usePresentationProof(proof);
  const { bindForm, complete: completeFilterDraft } = usePresentationForm({
    label: "History filters",
    proof: () => proof,
  });
  const load = useCallback(async () => {
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    const sequence = ++request.current;
    try {
      const api = workspaceApi(tenantScope);
      const options = {
        cache: "no-store" as const,
        signal: AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
      };
      const [result, categories] = await Promise.all([
        api.GET("/api/v1/financial/transactions", {
          ...options,
          params: {
            query: { ...financialQuery(scope!), ...filters, cursor, limit: 25 },
          },
        }),
        api.GET("/api/v1/financial/categories", options),
      ]);
      if (!result.data) checkResponse(result.response.status);
      if (!categories.data) checkResponse(categories.response.status);
      if (
        result.data!.tenant_id !== tenantScope.tenant ||
        result.data!.items.some(
          (row) => row.transaction.tenant_id !== tenantScope.tenant,
        )
      )
        throw new WorkspaceError(404);
      if (abort.signal.aborted || !isCurrent() || sequence !== request.current)
        return;
      setPage(result.data!);
      setCatalogue(categories.data!);
      setStatus("ready");
    } catch (error) {
      if (abort.signal.aborted || !isCurrent() || sequence !== request.current)
        return;
      setPage(null);
      setSelected(null);
      setStatus("error");
      if (
        error instanceof WorkspaceError &&
        [401, 403, 404].includes(error.status)
      )
        denied();
    }
  }, [tenantScope, scope, isCurrent, filters, cursor, denied]);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    const focus = () => {
      setStatus("loading");
      setPage(null);
      void load();
    };
    window.addEventListener("focus", focus);
    const counter = request;
    return () => {
      window.clearTimeout(timer);
      ++counter.current;
      pending.current?.abort();
      window.removeEventListener("focus", focus);
    };
  }, [load]);
  return (
    <section
      className="panel financial-browser"
      aria-label={review ? "Transaction review" : "Stored transactions"}
    >
      <h2>{review ? "Transaction review" : "Stored transactions"}</h2>
      <p>
        Local authorized history. Opening or filtering this view does not
        contact a bank or enrichment provider. Bank history coverage may be
        partial or unknown.
      </p>
      <nav aria-label="Financial navigation">
        <Link href="/accounts">Accounts</Link>
        {" · "}
        <Link href="/transactions">Transactions</Link>
        {" · "}
        <Link href="/review">Review</Link>
        {" · "}
        <Link href="/connections">Connections</Link>
        {" · "}
        <Link href="/accounts/manual">Manual accounts &amp; CSV</Link>
        {" · "}
        <Link href="/settings/privacy">Privacy &amp; permissions</Link>
      </nav>
      <form
        ref={bindForm}
        className="financial-filters"
        onSubmit={(event) => {
          event.preventDefault();
          const values = new FormData(event.currentTarget);
          completeFilterDraft(true);
          setSelected(null);
          setStatus("loading");
          setPage(null);
          setCursor(undefined);
          setFilters({
            account_id: accountId,
            needs_review: review ? true : undefined,
            search: String(values.get("search") || ""),
            category: String(values.get("category") || "") || undefined,
            purpose:
              (String(values.get("purpose") || "") as Filters["purpose"]) ||
              undefined,
            bank_status:
              (String(
                values.get("bank_status") || "",
              ) as Filters["bank_status"]) || undefined,
            enrichment_status:
              (String(
                values.get("enrichment_status") || "",
              ) as Filters["enrichment_status"]) || undefined,
            category_state:
              (String(
                values.get("category_state") || "",
              ) as Filters["category_state"]) || undefined,
            start: String(values.get("start") || "") || undefined,
            end: String(values.get("end") || "") || undefined,
          });
        }}
      >
        <label>
          Merchant search
          <input name="search" maxLength={100} type="search" />
        </label>
        <label>
          Category
          <select name="category">
            <option value="">All categories</option>
            {catalogue?.categories
              .filter((c) => c.code !== "activity")
              .map((c) => (
                <option key={c.code} value={c.code}>
                  {c.label}
                </option>
              ))}
          </select>
        </label>
        <label>
          Purpose
          <select name="purpose">
            <option value="">All purposes</option>
            {["personal", "business", "mixed", "transfer", "unknown"].map(
              (s) => (
                <option key={s}>{s}</option>
              ),
            )}
          </select>
        </label>
        <label>
          Bank status
          <select name="bank_status">
            <option value="">All bank states</option>
            {["pending", "posted", "removed"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Category evidence
          <select name="category_state">
            <option value="">All evidence</option>
            {["confirmed", "suggested", "unknown"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Enrichment status
          <select name="enrichment_status">
            <option value="">All enrichment states</option>
            {[
              "pending",
              "partial",
              "complete",
              "not_applicable",
              "unsupported",
              "failed",
              "unknown",
            ].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          From
          <input name="start" type="date" />
        </label>
        <label>
          Through
          <input name="end" type="date" />
        </label>
        <button type="submit">Apply filters</button>
      </form>
      {status === "loading" && <p role="status">Loading local history…</p>}
      {status === "error" && (
        <p role="alert">
          History unavailable. Check your permissions or retry.{" "}
          <button onClick={() => void load()}>Retry history</button>
        </p>
      )}
      {page && (
        <>
          <p role="status">
            Scanned {page.scanned} authorized records in this local window.{" "}
            {page.next_cursor
              ? "More windows are available."
              : "End of the current local scan; bank completeness is not established."}
          </p>
          {!page.items.length && (
            <p>No matching transactions in this window.</p>
          )}
          <div
            className="financial-table"
            role="region"
            aria-label={
              review ? "Transaction review table" : "Stored transactions table"
            }
            tabIndex={0}
          >
            <table>
              <caption>
                {review
                  ? "Review candidates in this window"
                  : "Transactions in this window"}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Date</th>
                  <th scope="col">Merchant</th>
                  <th scope="col">Amount</th>
                  <th scope="col">Bank status</th>
                  <th scope="col">Category / purpose</th>
                  <th scope="col">Action</th>
                </tr>
              </thead>
              <tbody>
                {page.items.map((row) => (
                  <tr key={row.transaction.id}>
                    <td>{row.transaction.transaction_date}</td>
                    <td>
                      {row.transaction.merchant_name ?? "Unknown merchant"}
                    </td>
                    <td>
                      {exactMoney(
                        row.transaction.amount.amount_minor,
                        row.transaction.amount.currency,
                        row.transaction.amount.currency_exponent,
                      )}
                    </td>
                    <td>
                      {row.transaction.status} · enrichment:{" "}
                      {row.enrichment_status ?? "unknown"}
                    </td>
                    <td>
                      {row.category.label} ·{" "}
                      {row.category.confirmed
                        ? "confirmed"
                        : "suggestion or unknown"}{" "}
                      · {row.purpose.purpose}
                      {row.purpose.needs_review || row.category.needs_review
                        ? " · needs review"
                        : ""}
                    </td>
                    <td>
                      <button
                        aria-expanded={selected === row.transaction.id}
                        onClick={() => setSelected(row.transaction.id)}
                      >
                        Review {row.transaction.merchant_name ?? "transaction"}
                      </button>
                      {" · "}
                      <Link href={`/transactions/${row.transaction.id}`}>
                        Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <button
            disabled={!cursor}
            onClick={() => {
              setStatus("loading");
              setPage(null);
              setCursor(undefined);
              setSelected(null);
            }}
          >
            First window
          </button>{" "}
          <button
            disabled={!page.next_cursor}
            onClick={() => {
              setStatus("loading");
              setPage(null);
              setCursor(page.next_cursor ?? undefined);
              setSelected(null);
            }}
          >
            Next window
          </button>
        </>
      )}
      {selected && catalogue && (
        <TransactionInspector
          key={selected}
          identity={selected}
          catalogue={catalogue}
          onDenied={denied}
          onSaved={(record) => {
            if (!isCurrent()) return;
            if (
              record.transaction.tenant_id !== tenantScope.tenant ||
              !scope!.workspace_ids.includes(
                record.transaction.source_workspace_id,
              )
            ) {
              denied();
              return;
            }
            callbacks.current.onChanged?.(
              record.transaction.source_workspace_id,
            );
            void load();
          }}
        />
      )}
    </section>
  );
}
