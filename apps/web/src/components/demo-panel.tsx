"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "@/components/workspace-provider";
import { AccountDesignation } from "./account-setup";
import { TodayOverview } from "./today-overview";
import { TodayAnalytics } from "./today-analytics";
import { ContextDashboard } from "./context-dashboard";
import { buildOwnerDashboardContext } from "@/lib/context-dashboard";
import { todayContext, validateTodayFacts } from "@/lib/today";
import { checkResponse, csrfHeaders, workspaceApi } from "@/lib/workspaces";

type Profile = components["schemas"]["DemoProfile"];
type Account = components["schemas"]["AccountView"];
type Transaction = components["schemas"]["TransactionView"];
type CashSummary = components["schemas"]["CashSummary"];

function exactMoney(amount: string, currency: string, exponent: number) {
  const minor = BigInt(amount);
  const scale = 10n ** BigInt(exponent);
  const absolute = minor < 0n ? -minor : minor;
  const fraction = exponent
    ? `.${String(absolute % scale).padStart(exponent, "0")}`
    : "";
  return `${minor < 0n ? "−" : ""}${absolute / scale}${fraction} ${currency}`;
}

export function DemoPanel({ view }: { view: "today" | "accounts" }) {
  const {
    tenantScope,
    isCurrent,
    reload,
    scope,
    items,
    status: workspaceStatus,
  } = useWorkspaces();
  const overviewWorkspace =
    view === "today" ? todayContext(items, scope, tenantScope.tenant) : null;
  const overviewId = overviewWorkspace?.id;
  const contextResult = useMemo(() => {
    try {
      return {
        context:
          view === "today"
            ? buildOwnerDashboardContext(items, scope, tenantScope.tenant)
            : null,
        error: false,
      };
    } catch {
      return { context: null, error: true };
    }
  }, [view, items, scope, tenantScope.tenant]);
  const ownerContext = contextResult.context;
  const ownerOverview = !!ownerContext;
  const hasOverview =
    !!overviewWorkspace || !!ownerContext || contextResult.error;
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [persona, setPersona] = useState<Profile["key"]>("salaried");
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [summary, setSummary] = useState<CashSummary | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">(
    "loading",
  );
  const [loadedScope, setLoadedScope] = useState<string | null>(null);
  const [working, setWorking] = useState(false);
  const [datasetId, setDatasetId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [paging, setPaging] = useState(false);
  const current = useRef<AbortController | null>(null);
  const workspaceIds = scope?.workspace_ids.join(",") ?? "";
  const mode = scope?.mode;
  const scopeKey = `${tenantScope.tenant}:${tenantScope.sessionGeneration}:${mode}:${workspaceIds}`;
  const displayStatus =
    workspaceStatus === "error" || contextResult.error
      ? "error"
      : workspaceStatus !== "ready" || loadedScope !== scopeKey
        ? "loading"
        : status;
  const denyOverview = useCallback(() => {
    setAccounts([]);
    setTransactions([]);
    setSummary(null);
    setStatus("error");
  }, []);

  const load = useCallback(
    async (nextOffset: number, signal: AbortSignal) => {
      if (workspaceStatus !== "ready" || !mode || contextResult.error) return;
      const api = workspaceApi(tenantScope);
      const options = {
        params: {
          query: {
            mode,
            workspace_id:
              mode === "workspace" ? workspaceIds.split(",") : undefined,
            limit: 20,
            offset: nextOffset,
          },
        },
        cache: "no-store" as const,
        signal: AbortSignal.any([signal, AbortSignal.timeout(8000)]),
      };
      // These reads share one browser-session authority lock. Keep pool slots
      // available for session/tenant verification in every workspace mode.
      const a = await api.GET("/api/v1/accounts", options);
      if (!a.data) checkResponse(a.response.status);
      options.signal.throwIfAborted();
      const t = await api.GET("/api/v1/transactions", options);
      if (!t.data) checkResponse(t.response.status);
      options.signal.throwIfAborted();
      const s =
        nextOffset === 0
          ? await api.GET("/api/v1/summary/cash", {
              params: {
                query: {
                  mode,
                  workspace_id:
                    mode === "workspace" ? workspaceIds.split(",") : undefined,
                },
              },
              cache: "no-store",
              signal: options.signal,
            })
          : null;
      if (s && !s.data) checkResponse(s.response.status);
      if (signal.aborted || !isCurrent()) return;
      if (
        (overviewId || ownerOverview) &&
        (a.data!.some(
          (item) => !workspaceIds.split(",").includes(item.source_workspace_id),
        ) ||
          t.data!.some(
            (item) =>
              !workspaceIds.split(",").includes(item.source_workspace_id),
          ))
      )
        throw new Error("Workspace scope changed");
      if ((overviewId || ownerOverview) && nextOffset === 0 && s?.data)
        validateTodayFacts(
          tenantScope.tenant,
          {
            tenant_id: tenantScope.tenant,
            mode,
            workspace_ids: workspaceIds.split(","),
          },
          a.data,
          t.data,
          s.data,
        );
      if (
        a.data!.some((item) => item.tenant_id !== tenantScope.tenant) ||
        t.data!.some((item) => item.tenant_id !== tenantScope.tenant)
      )
        throw new Error("Tenant scope changed");
      setAccounts((old) => (nextOffset ? [...old, ...a.data!] : a.data!));
      setTransactions((old) => (nextOffset ? [...old, ...t.data!] : t.data!));
      if (s) {
        if (s.data!.tenant_id !== tenantScope.tenant)
          throw new Error("Tenant scope changed");
        setSummary(s.data!);
      }
      setOffset(nextOffset + 20);
      setHasMore(a.data!.length === 20 || t.data!.length === 20);
      setLoadedScope(scopeKey);
      setStatus("ready");
    },
    [
      tenantScope,
      isCurrent,
      workspaceStatus,
      mode,
      workspaceIds,
      scopeKey,
      overviewId,
      contextResult.error,
      ownerOverview,
    ],
  );

  useEffect(() => {
    const controller = new AbortController();
    current.current = controller;
    queueMicrotask(() => {
      if (controller.signal.aborted) return;
      setAccounts([]);
      setTransactions([]);
      setSummary(null);
      setLoadedScope(null);
      setOffset(0);
      setHasMore(false);
      setStatus("loading");
    });
    if (workspaceStatus === "ready" && mode)
      queueMicrotask(() => {
        if (!controller.signal.aborted)
          void load(0, controller.signal).catch(() => {
            if (!controller.signal.aborted && isCurrent()) {
              setLoadedScope(scopeKey);
              setStatus("error");
            }
          });
      });
    return () => controller.abort();
  }, [load, workspaceStatus, mode, isCurrent, scopeKey]);

  useEffect(() => {
    const controller = new AbortController();
    if (workspaceStatus === "ready")
      void workspaceApi(tenantScope)
        .GET("/api/v1/demo/profiles", {
          cache: "no-store",
          signal: controller.signal,
        })
        .then(({ data, response }) => {
          if (!data) checkResponse(response.status);
          if (!controller.signal.aborted && isCurrent()) setProfiles(data!);
        })
        .catch(() => {
          if (!controller.signal.aborted)
            setError("Demo profiles are unavailable.");
        });
    return () => controller.abort();
  }, [workspaceStatus, tenantScope, isCurrent]);

  useEffect(() => {
    const controller = new AbortController();
    if (workspaceStatus === "ready")
      void workspaceApi(tenantScope)
        .GET("/api/v1/demo/current", {
          cache: "no-store",
          signal: controller.signal,
        })
        .then(({ data, response }) => {
          if (!data) checkResponse(response.status);
          if (!controller.signal.aborted && isCurrent())
            setDatasetId(data!.dataset_id);
        })
        .catch(() => {
          if (!controller.signal.aborted && isCurrent())
            setError("Current demo status is unavailable.");
        });
    return () => controller.abort();
  }, [workspaceStatus, tenantScope, isCurrent]);

  async function activate() {
    setWorking(true);
    setError("");
    try {
      const result = await workspaceApi(tenantScope).POST(
        "/api/v1/demo/activate",
        {
          headers: await csrfHeaders(tenantScope),
          body: {
            persona,
            months: 3,
            seed: 1,
            income_minor: 400000,
            expense_minor: 200000,
            reference_date: new Date().toISOString().slice(0, 10),
            version: "synthetic-v1",
            consent_version: "phase0-synthetic-v1",
          },
          signal: AbortSignal.timeout(15000),
        },
      );
      if (!result.data) checkResponse(result.response.status);
      if (isCurrent()) {
        setDatasetId(result.data!.dataset_id);
        await reload(result.data!.workspace_ids[0]);
      }
    } catch {
      if (isCurrent())
        setError("Synthetic demo could not be activated. Retry.");
    } finally {
      setWorking(false);
    }
  }

  async function reset() {
    if (
      !datasetId ||
      !window.confirm("Remove this synthetic dataset from your workspace?")
    )
      return;
    setWorking(true);
    setError("");
    try {
      const result = await workspaceApi(tenantScope).POST(
        "/api/v1/demo/reset",
        {
          headers: await csrfHeaders(tenantScope),
          body: { dataset_id: datasetId },
          signal: AbortSignal.timeout(15000),
        },
      );
      if (result.response.status !== 204) checkResponse(result.response.status);
      if (isCurrent()) {
        setDatasetId(null);
        await reload();
      }
    } catch {
      if (isCurrent())
        setError("Synthetic reset could not be confirmed. Retry.");
    } finally {
      setWorking(false);
    }
  }

  return (
    <>
      {contextResult.error && (
        <section className="panel" role="alert">
          <h2>Dashboard scope unavailable</h2>
          <p>
            Current source permissions or context metadata could not be
            verified. Retry workspaces before continuing.
          </p>
        </section>
      )}
      {ownerContext && (
        <ContextDashboard
          key={`${tenantScope.actor}:${scopeKey}`}
          context={ownerContext}
          state={displayStatus}
          accounts={displayStatus === "ready" ? accounts : []}
          hasMore={hasMore && !paging}
          onAccessLost={denyOverview}
          more={() => {
            const signal = current.current?.signal;
            if (!signal || paging) return;
            setPaging(true);
            void load(offset, signal)
              .catch(() => {
                if (!signal.aborted && isCurrent()) denyOverview();
              })
              .finally(() => setPaging(false));
          }}
          retrySources={() => {
            const signal = current.current?.signal;
            if (!signal || signal.aborted) return;
            setStatus("loading");
            void load(0, signal).catch(() => {
              if (!signal.aborted && isCurrent()) denyOverview();
            });
          }}
        />
      )}
      {overviewWorkspace && (
        <TodayOverview
          context={overviewWorkspace}
          state={displayStatus}
          analytics
          facts={
            displayStatus === "ready" && summary
              ? { accounts, transactions, cash: summary }
              : null
          }
        />
      )}
      {overviewWorkspace &&
        displayStatus === "ready" &&
        (accounts.length > 0 ||
          transactions.length > 0 ||
          !!summary?.groups.length) && (
          <TodayAnalytics
            key={`${tenantScope.actor}:${scopeKey}`}
            context={overviewWorkspace}
            accounts={accounts}
            hasMore={hasMore && !paging}
            onAccessLost={denyOverview}
            more={() => {
              const signal = current.current?.signal;
              if (!signal || paging) return;
              setPaging(true);
              void load(offset, signal)
                .catch(() => {
                  if (!signal.aborted && isCurrent()) denyOverview();
                })
                .finally(() => setPaging(false));
            }}
          />
        )}
      <section
        className="panel demo-panel"
        aria-label="Synthetic financial demo"
      >
        <span className="badge neutral-badge">SYNTHETIC DATA ONLY</span>
        <h2>
          {view === "today" ? "Your demo activity" : "Authorized accounts"}
        </h2>
        <p>
          {hasOverview
            ? "Manage synthetic test records for this workspace. No live bank is connected."
            : "Financial records shown here come from your selected workspace."}
        </p>
        <div className="demo-controls">
          <label htmlFor="demo-persona">Demo persona</label>
          <select
            id="demo-persona"
            value={persona}
            onChange={(event) =>
              setPersona(event.target.value as Profile["key"])
            }
          >
            {profiles.map((profile) => (
              <option key={profile.key} value={profile.key}>
                {profile.label}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={
              working || !profiles.length || workspaceStatus !== "ready"
            }
            onClick={() => void activate()}
          >
            {working ? "Activating…" : "Activate synthetic demo"}
          </button>
          {datasetId && (
            <button
              type="button"
              disabled={working}
              onClick={() => void reset()}
            >
              Reset this dataset
            </button>
          )}
        </div>
        <p className="small-note">
          Synthetic processing consent is requested on activation. Manage
          consent in <Link href="/settings/privacy">Privacy settings</Link>.
        </p>
        {error && <p role="alert">{error}</p>}
        {!hasOverview && displayStatus === "loading" && (
          <p role="status">Loading authorized records…</p>
        )}
        {!hasOverview && displayStatus === "error" && (
          <p role="alert">
            Records are unavailable. Change workspace or retry.
          </p>
        )}
        {!hasOverview &&
          displayStatus === "ready" &&
          !accounts.length &&
          !transactions.length && (
            <p>No synthetic records in this workspace yet.</p>
          )}
        {!hasOverview && displayStatus === "ready" && (
          <>
            {summary && (
              <div aria-label="Known cash balances">
                <h3>Known cash balances</h3>
                {summary.groups.length === 0 && (
                  <p>No cash balance observations are available.</p>
                )}
                <ul>
                  {summary.groups.map((group) => (
                    <li key={`${group.ownership}:${group.currency}`}>
                      {group.ownership} ·{" "}
                      {group.known_current_minor === null
                        ? "Balance unavailable"
                        : exactMoney(
                            group.known_current_minor,
                            group.currency,
                            group.currency_exponent,
                          )}
                      {group.valued_account_count < group.account_count &&
                        ` · partial (${group.valued_account_count}/${group.account_count} accounts)`}
                      {!group.observation_complete &&
                        " · observation time unknown"}
                    </li>
                  ))}
                </ul>
                <p className="small-note">
                  Each currency and ownership is separate. Balances are
                  observations, not spendable cash.
                </p>
              </div>
            )}
            <ul>
              {accounts.map((account) => (
                <li key={account.id}>
                  {account.name} · {account.account_type} · {account.currency}
                  {" · "}
                  <Link href={`/accounts/${account.id}`}>Account details</Link>
                  <p>
                    Legal ownership: {account.ownership}. Source usage:{" "}
                    {account.usage}.
                  </p>
                  <AccountDesignation
                    key={`${scopeKey}:${account.id}`}
                    accountId={account.id}
                  />
                </li>
              ))}
            </ul>
            {view === "today" && (
              <ul>
                {transactions.map((transaction) => (
                  <li key={transaction.id}>
                    {transaction.transaction_date} ·{" "}
                    {transaction.merchant_name ?? "Transaction"} ·{" "}
                    {exactMoney(
                      transaction.amount.amount_minor,
                      transaction.amount.currency,
                      transaction.amount.currency_exponent,
                    )}{" "}
                    · {transaction.status}
                  </li>
                ))}
              </ul>
            )}
            {hasMore && (
              <button
                type="button"
                disabled={paging}
                onClick={() => {
                  if (!current.current) return;
                  setPaging(true);
                  const signal = current.current.signal;
                  void load(offset, signal)
                    .catch(() => {
                      if (!signal.aborted && isCurrent())
                        setError("More records are unavailable. Retry.");
                    })
                    .finally(() => setPaging(false));
                }}
              >
                {paging ? "Loading…" : "Load more"}
              </button>
            )}
          </>
        )}
      </section>
    </>
  );
}
