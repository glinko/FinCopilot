"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { checkResponse, csrfHeaders, workspaceApi } from "@/lib/workspaces";
import { newConnectorIntent } from "@/lib/connectors";
import { loadPinnedQuiltt, openQuiltt } from "@/lib/quiltt-sdk";

type View = components["schemas"]["LifecycleView"];
type Proof = components["schemas"]["RepairStart"];
type Sandbox = components["schemas"]["SandboxRepairLaunch"];
type Mock = components["schemas"]["MockRepairView"];

export function ConnectionsPanel() {
  const { tenantScope, selection, status, items } = useWorkspaces();
  const workspaceVersions = items
    .map((item) => `${item.id}:${item.role}:${item.version}`)
    .join(",");
  return status === "ready" ? (
    <ConnectionList
      key={`${tenantScope.tenant}:${tenantScope.actor}:${tenantScope.tenantVersion}:${tenantScope.membershipVersion}:${tenantScope.sessionGeneration}:${selection}:${workspaceVersions}`}
    />
  ) : null;
}

function ConnectionList() {
  const { tenantScope, selection, isCurrent } = useWorkspaces();
  const pinned = useRef({ tenantScope, selection, isCurrent });
  const [rows, setRows] = useState<View[]>([]);
  const [message, setMessage] = useState("");
  const [more, setMore] = useState(false);
  const [working, setWorking] = useState(true);
  const control = useRef<AbortController | null>(null);
  const load = useCallback(async (offset = 0) => {
    const { tenantScope, selection, isCurrent } = pinned.current;
    control.current?.abort();
    const request = new AbortController();
    control.current = request;
    setWorking(true);
    setMessage("");
    try {
      const result = await workspaceApi(tenantScope).GET(
        "/api/v1/connections",
        {
          params: {
            query: {
              limit: 50,
              offset,
              workspace_id: selection === "unified" ? undefined : selection,
            },
          },
          cache: "no-store",
          signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
        },
      );
      if (!result.data) checkResponse(result.response.status);
      if (request.signal.aborted || !isCurrent()) return;
      if (result.data!.some((row) => row.tenant_id !== tenantScope.tenant))
        throw new Error("Source scope changed");
      setRows((old) =>
        offset
          ? [...old, ...result.data!].filter(
              (row, i, all) => all.findIndex((r) => r.id === row.id) === i,
            )
          : result.data!,
      );
      setMore(result.data!.length === 50);
    } catch {
      if (!request.signal.aborted && isCurrent()) {
        setRows([]);
        setMessage("Connection access could not be confirmed.");
      }
    } finally {
      if (!request.signal.aborted && isCurrent()) setWorking(false);
    }
  }, []);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => {
      window.clearTimeout(timer);
      control.current?.abort();
    };
  }, [load]);
  return (
    <section className="panel" aria-label="Connection lifecycle">
      <h2>Your synthetic connections</h2>
      <p>
        Connection health, permission, history coverage and enrichment are
        separate.
      </p>
      <button type="button" disabled={working} onClick={() => void load()}>
        Reload connections
      </button>
      {working && !rows.length && (
        <p role="status">Checking connection access…</p>
      )}
      {message && <p role="alert">{message}</p>}
      {!working && !rows.length && !message && (
        <p>
          No connections in this authorized view. Set up verified accounts
          first.
        </p>
      )}
      {rows.map((row, index) => (
        <ConnectionCard key={row.id} initial={row} index={index + 1} />
      ))}
      {more && (
        <button
          type="button"
          disabled={working}
          onClick={() => void load(rows.length)}
        >
          More connections
        </button>
      )}
    </section>
  );
}

function ConnectionCard({ initial, index }: { initial: View; index: number }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [override, setView] = useState<View | null>(null);
  const view =
    override && override.revision >= initial.revision ? override : initial;
  const pinned = useRef({ tenantScope, connection: initial.id });
  const [message, setMessage] = useState("");
  const [working, setWorking] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [attempt, setAttempt] = useState<Mock | Sandbox | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const ready = !view.next_action_at || Date.parse(view.next_action_at) <= now;
  const intent = useRef<Proof | null>(null);
  const known = useRef<Mock | Sandbox | null>(null);
  const actionIntent = useRef<{
    kind: string;
    request_id: string;
    expected_revision: number;
  } | null>(null);
  const control = useRef<AbortController | null>(null);
  const sdkCleanup = useRef<(() => void) | null>(null);
  useEffect(() => {
    if (!attempt) return;
    const timer = window.setTimeout(
      () => {
        sdkCleanup.current?.();
        sdkCleanup.current = null;
        control.current?.abort();
        setWorking(false);
        setMessage(
          "Repair attempt expired. Cancel it before starting a new attempt.",
        );
      },
      Math.max(0, Date.parse(attempt.expires_at) - Date.now()),
    );
    return () => window.clearTimeout(timer);
  }, [attempt]);
  useEffect(() => {
    const delay = Math.max(
      0,
      Date.parse(view.next_action_at ?? "") - Date.now(),
    );
    const timer = window.setTimeout(
      () => setNow(Date.now()),
      Number.isFinite(delay) ? delay : 0,
    );
    return () => window.clearTimeout(timer);
  }, [view.next_action_at]);
  useEffect(
    () => () => {
      control.current?.abort();
      sdkCleanup.current?.();
      const value = known.current,
        proof = intent.current;
      const { tenantScope, connection } = pinned.current;
      if (value && proof)
        void csrfHeaders(tenantScope)
          .then((headers) =>
            workspaceApi(tenantScope).POST(
              "/api/v1/connections/{connection_id}/repair/{attempt_id}/cancel",
              {
                headers,
                params: {
                  path: { connection_id: connection, attempt_id: value.id },
                },
                body: { nonce: proof.nonce },
                signal: AbortSignal.timeout(4000),
              },
            ),
          )
          .catch(() => {});
      intent.current = null;
      known.current = null;
    },
    [],
  );
  async function reload(signal: AbortSignal) {
    const result = await workspaceApi(tenantScope).GET(
      "/api/v1/connections/{connection_id}",
      {
        params: { path: { connection_id: view.id } },
        cache: "no-store",
        signal,
      },
    );
    if (!result.data) checkResponse(result.response.status);
    if (isCurrent() && !signal.aborted) {
      if (
        result.data!.id !== view.id ||
        result.data!.tenant_id !== tenantScope.tenant
      )
        throw new Error("Source changed");
      setView(result.data!);
    }
  }
  async function run(
    kind: "check" | "disconnect" | "refresh" | "repair" | "complete" | "cancel",
    callbackId?: string,
  ) {
    if (working || !isCurrent()) return;
    const request = new AbortController();
    control.current = request;
    const signal = AbortSignal.any([
      request.signal,
      AbortSignal.timeout(45000),
    ]);
    setWorking(true);
    setMessage("");
    try {
      const api = workspaceApi(tenantScope),
        headers = await csrfHeaders(tenantScope);
      const params = { path: { connection_id: view.id } };
      if (kind === "repair") {
        if (!confirmed) return;
        const sdk =
          view.provider === "quiltt" ? await loadPinnedQuiltt() : null;
        if (!intent.current) {
          const fresh = newConnectorIntent(view.workspace_id);
          intent.current = {
            request_id: fresh.request_id,
            nonce: fresh.nonce,
            confirmed: true,
            expected_revision: view.revision,
            consent_version:
              view.provider === "quiltt"
                ? "sandbox-repair-v1"
                : "lifecycle-synthetic-v1",
          };
        }
        const result = await api.POST(
          "/api/v1/connections/{connection_id}/repair",
          { params, headers, body: intent.current, signal },
        );
        if (!result.data) checkResponse(result.response.status);
        if (!isCurrent() || signal.aborted) {
          if (result.data && "session_token" in result.data)
            result.data.session_token = "";
          return;
        }
        if (result.data!.connection_id !== view.id) {
          if ("session_token" in result.data!) result.data!.session_token = "";
          throw new Error("Repair source changed");
        }
        if (result.data!.state === "verified") {
          // An exact retry can return the committed result of a lost response.
          intent.current = null;
          known.current = null;
          setAttempt(null);
          setConfirmed(false);
          await reload(signal);
          setMessage(
            "Repair was already verified. History and enrichment remain independently assessed.",
          );
          return;
        }
        if (result.data!.state === "cancelled")
          throw new Error("Repair was cancelled");
        const stored =
          "session_token" in result.data!
            ? { ...result.data!, session_token: "" }
            : result.data!;
        known.current = stored;
        setAttempt(stored);
        await reload(signal);
        if (!isCurrent() || signal.aborted) {
          if ("session_token" in result.data!) result.data!.session_token = "";
          return;
        }
        if ("session_token" in result.data!) {
          const launch = result.data as Sandbox;
          sdkCleanup.current = openQuiltt(
            sdk!,
            launch,
            (id) => {
              void run("complete", id);
            },
            () => {
              void run("cancel");
            },
            () => {
              void run("cancel");
            },
            launch.source_connection_id,
          );
        }
        setMessage(
          "Repair is open. No new data or successful repair is assumed.",
        );
      } else if (kind === "complete" || kind === "cancel") {
        const value = known.current,
          proof = intent.current;
        if (!value || !proof) throw new Error("No repair intent");
        const options = {
          params: { path: { connection_id: view.id, attempt_id: value.id } },
          headers,
          signal,
        };
        if (kind === "cancel") {
          const result = await api.POST(
            "/api/v1/connections/{connection_id}/repair/{attempt_id}/cancel",
            { ...options, body: { nonce: proof.nonce } },
          );
          if (result.response.status !== 204)
            checkResponse(result.response.status);
          setMessage(
            "Repair cancelled. Historical data and the source Profile were retained.",
          );
        } else {
          const sandbox = "source_connection_id" in value;
          const result = await api.POST(
            "/api/v1/connections/{connection_id}/repair/{attempt_id}/complete",
            {
              ...options,
              body: sandbox
                ? {
                    nonce: proof.nonce,
                    issuer: "quiltt",
                    connector_id: value.connector_id,
                    profile_id: value.profile_id,
                    connection_id: callbackId ?? value.source_connection_id,
                  }
                : { nonce: proof.nonce },
            },
          );
          if (!result.data) checkResponse(result.response.status);
          setMessage(
            "Repair verified by the server. History and enrichment remain independently assessed.",
          );
        }
        sdkCleanup.current?.();
        sdkCleanup.current = null;
        intent.current = null;
        known.current = null;
        setAttempt(null);
        setConfirmed(false);
        await reload(signal);
      } else {
        if (!actionIntent.current || actionIntent.current.kind !== kind)
          actionIntent.current = {
            kind,
            request_id: crypto.randomUUID(),
            expected_revision: view.revision,
          };
        const body = {
          request_id: actionIntent.current.request_id,
          expected_revision: actionIntent.current.expected_revision,
        };
        const result =
          kind === "check"
            ? await api.POST("/api/v1/connections/{connection_id}/check", {
                params,
                headers,
                signal,
              })
            : kind === "disconnect"
              ? await api.POST(
                  "/api/v1/connections/{connection_id}/disconnect",
                  { params, headers, body, signal },
                )
              : await api.POST("/api/v1/connections/{connection_id}/refresh", {
                  params,
                  headers,
                  body,
                  signal,
                });
        if (!result.data) checkResponse(result.response.status);
        actionIntent.current = null;
        if (kind === "disconnect") {
          sdkCleanup.current?.();
          sdkCleanup.current = null;
          known.current = null;
          intent.current = null;
          setAttempt(null);
          setConfirmed(false);
        }
        setMessage(
          kind === "refresh"
            ? "Refresh is unavailable. No new bank data was requested."
            : kind === "disconnect"
              ? "Application acquisition stopped. History is retained; upstream authorization is unconfirmed."
              : "Provider connectivity checked. History and enrichment were not inferred.",
        );
        await reload(signal);
      }
    } catch {
      if (isCurrent())
        setMessage(
          "The result is unconfirmed. Reload status before retrying; no success is assumed.",
        );
    } finally {
      if (isCurrent()) setWorking(false);
    }
  }
  return (
    <article aria-label={`Connection ${index}`}>
      <h3>
        Connection {index} Ã‚Â· {view.provider} / {view.environment}
      </h3>
      <p>
        Application acquisition:{" "}
        {view.acquisition_enabled ? "enabled" : "paused"}. Provider
        connectivity: {view.connectivity}.
      </p>
      <p>
        Upstream authorization: {view.authorization}. History coverage:{" "}
        {view.coverage}. Enrichment: {view.enrichment}.
      </p>
      <p>
        Provider observation:{" "}
        {view.provider_observed_at
          ? new Date(view.provider_observed_at).toLocaleString()
          : "unknown"}
        .
      </p>
      <div className="demo-controls">
        {(view.provider === "mock" ||
          (view.provider === "quiltt" && view.repair_available)) && (
          <button
            disabled={working || !!attempt}
            onClick={() => void run("check")}
          >
            Check provider status
          </button>
        )}
        <button disabled={working} onClick={() => void run("disconnect")}>
          Disconnect in this app
        </button>
        <button
          disabled={working || !ready || !!attempt}
          onClick={() => void run("refresh")}
        >
          Request bank refresh
        </button>
      </div>
      <p>
        Disconnecting does not delete history or confirm revocation at the bank.
      </p>
      {!ready && (
        <p>
          Repair and refresh cooldown ends at{" "}
          {new Date(view.next_action_at!).toLocaleTimeString()}.
        </p>
      )}
      {!attempt ? (
        <>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={working}
              onChange={(event) => setConfirmed(event.target.checked)}
            />{" "}
            I authorize repair of this synthetic connection.
          </label>
          <button
            disabled={working || !ready || !confirmed || !view.repair_available}
            onClick={() => void run("repair")}
          >
            Repair connection
          </button>
          {!view.repair_available && (
            <p>Sandbox repair is not configured for this source.</p>
          )}
        </>
      ) : (
        <>
          {!("source_connection_id" in attempt) && (
            <button disabled={working} onClick={() => void run("complete")}>
              Verify Mock repair
            </button>
          )}
          <button disabled={working} onClick={() => void run("cancel")}>
            Cancel repair
          </button>
        </>
      )}
      {message && <p role="status">{message}</p>}
    </article>
  );
}
