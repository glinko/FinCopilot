"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { AccountDesignation } from "./account-setup";
import { FinancialBrowser } from "./financial-browser";
import { checkResponse, workspaceApi } from "@/lib/workspaces";
import { exactMoney, financialQuery } from "@/lib/financial";

export function FinancialAccount({ identity }: { identity: string }) {
  const { tenantScope, scope, status } = useWorkspaces();
  if (status !== "ready" || !scope)
    return <p role="status">Account scope unavailable or loading.</p>;
  return (
    <ScopedAccount
      key={JSON.stringify([identity, tenantScope, scope])}
      identity={identity}
    />
  );
}

function ScopedAccount({ identity }: { identity: string }) {
  const { tenantScope, scope, isCurrent } = useWorkspaces();
  const [account, setAccount] = useState<
    components["schemas"]["AccountView"] | null
  >(null);
  const [balances, setBalances] = useState<
    components["schemas"]["BalanceView"][]
  >([]);
  const [offset, setOffset] = useState(0),
    [status, setStatus] = useState("loading");
  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      setAccount(null);
      setBalances([]);
      setStatus("loading");
      try {
        const api = workspaceApi(tenantScope),
          options = {
            cache: "no-store" as const,
            signal: AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
          };
        const [current, history] = await Promise.all([
          api.GET("/api/v1/accounts/{account_id}", {
            ...options,
            params: {
              path: { account_id: identity },
              query: financialQuery(scope!),
            },
          }),
          api.GET("/api/v1/accounts/{account_id}/balances", {
            ...options,
            params: {
              path: { account_id: identity },
              query: { ...financialQuery(scope!), limit: 25, offset },
            },
          }),
        ]);
        if (!current.data) checkResponse(current.response.status);
        if (!history.data) checkResponse(history.response.status);
        if (
          current.data!.tenant_id !== tenantScope.tenant ||
          current.data!.id !== identity ||
          history.data!.some(
            (row) =>
              row.tenant_id !== tenantScope.tenant ||
              row.account_id !== identity,
          )
        )
          throw new Error("Invalid scope");
        if (abort.signal.aborted || !isCurrent()) return;
        setAccount(current.data!);
        setBalances(history.data!);
        setStatus("ready");
      } catch {
        if (!abort.signal.aborted && isCurrent()) setStatus("error");
      }
    }
    void load();
    const focus = () => void load();
    window.addEventListener("focus", focus);
    return () => {
      abort.abort();
      window.removeEventListener("focus", focus);
    };
  }, [identity, tenantScope, scope, isCurrent, offset]);
  return (
    <div className="page-content">
      <h1>Account details</h1>
      <Link href="/accounts">All accounts</Link>
      {status !== "ready" && (
        <p role={status === "error" ? "alert" : "status"}>
          {status === "error"
            ? "Account unavailable under current permissions."
            : "Loading account…"}
        </p>
      )}
      {account && (
        <section className="panel">
          <h2>{account.name}</h2>
          <p>
            {account.account_type} · {account.provider} · legal ownership:{" "}
            {account.ownership} · source usage: {account.usage}
          </p>
          <AccountDesignation accountId={identity} />
          <h3>Balance observations</h3>
          <p>
            Cash, debt and available credit are distinct. Unknown values are not
            zero; local retrieval time is not a bank observation time.
          </p>
          {!balances.length && (
            <p>No authorized balance observations in this window.</p>
          )}
          <ul>
            {balances.map((row) => (
              <li key={row.id}>
                {row.balance_kind} · current:{" "}
                {row.current
                  ? exactMoney(
                      row.current.amount_minor,
                      row.current.currency,
                      row.current.currency_exponent,
                    )
                  : "Unknown"}{" "}
                · available:{" "}
                {row.available
                  ? exactMoney(
                      row.available.amount_minor,
                      row.available.currency,
                      row.available.currency_exponent,
                    )
                  : "Unknown"}{" "}
                · observed: {row.observed_at ?? "Unknown"} · retrieved:{" "}
                {row.retrieved_at ?? "Unknown"} ·{" "}
                {row.source_current ? "selected source" : "historical source"}
              </li>
            ))}
          </ul>
          <button disabled={!offset} onClick={() => setOffset(0)}>
            First balance window
          </button>{" "}
          <button
            disabled={balances.length !== 25 || offset + 25 > 10000}
            onClick={() => setOffset(offset + 25)}
          >
            Next balance window
          </button>
        </section>
      )}
      {account && <FinancialBrowser accountId={identity} />}
    </div>
  );
}
