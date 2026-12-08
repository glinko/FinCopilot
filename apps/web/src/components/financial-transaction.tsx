"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useWorkspaces } from "./workspace-provider";
import { workspaceApi, checkResponse } from "@/lib/workspaces";
import type { CategoryCatalogue } from "@/lib/financial";
import { TransactionInspector } from "./transaction-inspector";

export function FinancialTransaction({ identity }: { identity: string }) {
  const { tenantScope, scope, status } = useWorkspaces();
  if (status !== "ready" || !scope)
    return <p role="status">Transaction scope unavailable or loading.</p>;
  return (
    <ScopedTransaction
      key={JSON.stringify([identity, tenantScope, scope])}
      identity={identity}
    />
  );
}
function ScopedTransaction({ identity }: { identity: string }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [catalogue, setCatalogue] = useState<CategoryCatalogue | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      try {
        const result = await workspaceApi(tenantScope).GET(
          "/api/v1/financial/categories",
          {
            cache: "no-store",
            signal: AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
          },
        );
        if (!result.data) checkResponse(result.response.status);
        if (!abort.signal.aborted && isCurrent()) setCatalogue(result.data!);
      } catch {
        if (!abort.signal.aborted && isCurrent()) setError(true);
      }
    }
    void load();
    return () => abort.abort();
  }, [tenantScope, isCurrent]);
  return (
    <div className="page-content">
      <h1>Transaction</h1>
      <Link href="/transactions">Stored transactions</Link>
      {catalogue ? (
        <TransactionInspector
          identity={identity}
          catalogue={catalogue}
          onSaved={() => {}}
        />
      ) : (
        <p role={error ? "alert" : "status"}>
          {error
            ? "Transaction controls unavailable."
            : "Loading transaction controls…"}
        </p>
      )}
    </div>
  );
}
