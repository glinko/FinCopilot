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
import { useDashboardRead } from "./use-dashboard-read";
import { usePresentationProof } from "./presentation-provider";
import {
  readUnderstandEvidence,
  type UnderstandQuery,
  type UnderstandEvidenceProof,
} from "@/lib/understand";
import { exactMoney } from "@/lib/financial";
import { tenantQueryKey } from "@/lib/tenant-controller";
import type { UnderstandSelection } from "./understand-bars";

export function UnderstandEvidence({
  data,
  query,
  selection,
  onClose,
  onInvalid,
}: {
  data: UnderstandEvidenceProof;
  query: UnderstandQuery;
  selection: UnderstandSelection;
  onClose: () => void;
  onInvalid: () => void;
}) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [offset, setOffset] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const invalidate = useRef(onInvalid);
  useLayoutEffect(() => {
    invalidate.current = onInvalid;
  }, [onInvalid]);
  const idsKey = JSON.stringify(selection.ids.slice(offset, offset + 25)),
    queryKey = JSON.stringify(query),
    reportKey = JSON.stringify([
      data.scope_key,
      data.authority_revision,
      data.source_revision,
    ]);
  const proof = JSON.stringify([
    tenantQueryKey(tenantScope, "understand-evidence"),
    queryKey,
    reportKey,
    idsKey,
  ]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readUnderstandEvidence(
          tenantScope,
          JSON.parse(queryKey),
          {
            scope_key: JSON.parse(reportKey)[0],
            authority_revision: JSON.parse(reportKey)[1],
            source_revision: JSON.parse(reportKey)[2],
          },
          JSON.parse(idsKey),
          signal,
        );
      } catch (error) {
        // Fence the whole report in the same request outcome. Waiting for a
        // passive error effect would first commit an error beside old facts.
        if (!signal.aborted && isCurrent()) invalidate.current();
        throw error;
      }
    },
    [tenantScope, queryKey, reportKey, idsKey, isCurrent],
  );
  const result = useDashboardRead(proof, read, isCurrent);
  usePresentationProof(() =>
    isCurrent() && result.data && !result.busy && !result.error
      ? JSON.stringify([proof, result.data])
      : null,
  );
  useEffect(() => {
    heading.current?.focus();
  }, []);
  return (
    <section
      className="understand-evidence"
      aria-labelledby="understand-evidence-title"
      aria-busy={result.busy}
    >
      <header>
        <h3 id="understand-evidence-title" tabIndex={-1} ref={heading}>
          {selection.label} · Contribution evidence
        </h3>
        <button type="button" onClick={onClose}>
          Close evidence
        </button>
      </header>
      <p>
        Authoritative observed report amount:{" "}
        <strong>
          {selection.amount
            ? exactMoney(
                selection.amount.amount_minor,
                selection.amount.currency,
                selection.amount.currency_exponent,
              )
            : "Unknown"}
        </strong>
        .
      </p>
      <p>
        These current source records explain the report selection. Raw bank
        amounts may differ from economic contributions because of allocations,
        refunds or matched transfers. They are not summed again here.
      </p>
      {result.busy && !result.data && (
        <p role="status">
          Rechecking current source revisions and permissions…
        </p>
      )}
      {result.error && (
        <p role="alert">
          Source evidence changed or became unavailable. Reload the report
          before continuing.
        </p>
      )}
      {result.data && (
        <>
          {result.data.truncated && (
            <p>
              The report covers a bounded observed source window. Additional
              history may exist; this is not a complete history claim.
            </p>
          )}
          <p>
            {offset + 1}–{Math.min(offset + 25, selection.ids.length)} of{" "}
            {selection.ids.length} selected contributing records.
          </p>
          {result.data.items.map((row) => (
            <article key={row.transaction.id}>
              <h4>
                {row.transaction.merchant_name ?? "Unknown merchant"} ·{" "}
                {row.transaction.transaction_date}
              </h4>
              <h5>Bank/source facts</h5>
              <dl>
                <dt>Original source amount</dt>
                <dd>
                  {exactMoney(
                    row.transaction.source_amount.amount_minor,
                    row.transaction.source_amount.currency,
                    row.transaction.source_amount.currency_exponent,
                  )}
                </dd>
                <dt>Normalized amount</dt>
                <dd>
                  {exactMoney(
                    row.transaction.amount.amount_minor,
                    row.transaction.amount.currency,
                    row.transaction.amount.currency_exponent,
                  )}
                </dd>
                <dt>Bank status</dt>
                <dd>{row.transaction.status}</dd>
                <dt>Source revision</dt>
                <dd>{row.transaction.source_revision}</dd>
              </dl>
              <h5>Interpretation & provenance</h5>
              <dl>
                <dt>Category</dt>
                <dd>
                  {row.category.label} ·{" "}
                  {row.category.confirmed
                    ? "Confirmed"
                    : "Suggestion or unknown"}{" "}
                  · {row.category.source}
                </dd>
                <dt>Purpose</dt>
                <dd>
                  {row.purpose.purpose} ·{" "}
                  {row.purpose.confirmed ? "Confirmed" : "Unconfirmed"}
                </dd>
                <dt>Enrichment</dt>
                <dd>
                  {row.enrichment_status} · {row.enrichment_access}
                </dd>
                <dt>Economic type</dt>
                <dd>
                  {row.transaction.classification?.economic_type.replaceAll(
                    "_",
                    " ",
                  ) ?? "Unknown"}
                </dd>
              </dl>
              <Link href={`/transactions/${row.transaction.id}`}>
                Open current transaction details and source history
              </Link>
            </article>
          ))}
          <div className="understand-page-controls">
            <button
              type="button"
              disabled={offset === 0 || result.busy}
              onClick={() => setOffset(Math.max(0, offset - 25))}
            >
              Previous evidence page
            </button>
            <button
              type="button"
              disabled={offset + 25 >= selection.ids.length || result.busy}
              onClick={() => setOffset(offset + 25)}
            >
              Next evidence page
            </button>
          </div>
        </>
      )}
    </section>
  );
}
