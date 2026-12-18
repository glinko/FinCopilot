"use client";

import { useEffect, useRef, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { AccountDiscovery } from "./account-setup";
import { checkResponse, csrfHeaders, workspaceApi } from "@/lib/workspaces";
import { newConnectorIntent } from "@/lib/connectors";
import {
  loadPinnedQuiltt,
  openQuiltt,
  QuilttEmbeddedContextError,
} from "@/lib/quiltt-sdk";

type Attempt = components["schemas"]["SandboxView"];
type Intent = components["schemas"]["SandboxStart"];
type Origin =
  components["schemas"]["SandboxAvailability"]["expected_connectivity_origin"];
const labels: Record<Origin, string> = {
  MOCK: "Mock",
  PLAID: "Plaid",
  MX: "MX",
  FINICITY: "Finicity",
};
type Hint = { connector_id: string; profile_id: string; connection_id: string };

export function QuilttPanel() {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [availability, setAvailability] = useState<{
    scope: typeof tenantScope;
    origin: Origin;
  } | null>(null);
  useEffect(() => {
    const control = new AbortController();
    void workspaceApi(tenantScope)
      .GET("/api/v1/connectors/quiltt", {
        cache: "no-store",
        signal: control.signal,
      })
      .then(({ data }) => {
        if (!control.signal.aborted && isCurrent()) {
          const origin = data?.expected_connectivity_origin;
          setAvailability(
            data?.enabled === true &&
              typeof origin === "string" &&
              Object.hasOwn(labels, origin)
              ? { scope: tenantScope, origin }
              : null,
          );
        }
      })
      .catch(() => {});
    return () => control.abort();
  }, [tenantScope, isCurrent]);
  return availability?.scope === tenantScope ? (
    <QuilttFlow origin={availability.origin} />
  ) : null;
}

function QuilttFlow({ origin }: { origin: Origin }) {
  const { tenantScope, items, selection } = useWorkspaces();
  const workspace = items.find((i) => i.id === selection) ?? items[0];
  return workspace ? (
    <QuilttAttempt
      key={`${tenantScope.tenant}:${tenantScope.sessionGeneration}:${workspace.id}:${origin}`}
      workspace={workspace.id}
      name={workspace.name}
      origin={origin}
    />
  ) : null;
}

function QuilttAttempt({
  workspace,
  name,
  origin,
}: {
  workspace: string;
  name: string;
  origin: Origin;
}) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const provider = labels[origin];
  const [confirmed, setConfirmed] = useState(false);
  const [working, setWorking] = useState(false);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(false);
  const [setupNonce, setSetupNonce] = useState<string | null>(null);
  const intent = useRef<Intent | null>(null);
  const current = useRef<AbortController | null>(null);
  const alive = useRef(true);
  const sdkCleanup = useRef<(() => void) | null>(null);
  const hint = useRef<Hint | null>(null);
  const known = useRef<Attempt | null>(null);
  const api = () => workspaceApi(tenantScope);

  useEffect(() => {
    if (!attempt || attempt.state === "verified") return;
    const timer = window.setTimeout(
      () => {
        sdkCleanup.current?.();
        sdkCleanup.current = null;
        current.current?.abort();
        setWorking(false);
        setFailed(true);
        setMessage("Sandbox attempt expired. Cancel it before starting again.");
      },
      Math.max(0, Date.parse(attempt.expires_at) - Date.now()),
    );
    return () => window.clearTimeout(timer);
  }, [attempt]);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      current.current?.abort();
      sdkCleanup.current?.();
      sdkCleanup.current = null;
      const value = known.current,
        proof = intent.current;
      if (value && value.state !== "verified" && proof) {
        void csrfHeaders(tenantScope)
          .then((headers) =>
            workspaceApi(tenantScope).POST(
              "/api/v1/connectors/quiltt/{attempt_id}/cancel",
              {
                headers,
                body: { nonce: proof.nonce },
                params: { path: { attempt_id: value.id } },
                signal: AbortSignal.timeout(4000),
              },
            ),
          )
          .catch(() => {});
      }
      intent.current = null;
      hint.current = null;
      known.current = null;
    };
  }, [tenantScope]);

  function apply(value: Attempt) {
    if (
      value.workspace_id !== workspace ||
      value.issuer !== "quiltt" ||
      value.environment !== "sandbox" ||
      value.expected_connectivity_origin !== origin
    )
      throw new Error("Connector scope changed");
    known.current = value;
    setAttempt(value);
  }

  async function action(
    kind: "start" | "complete" | "status" | "cancel",
    connection?: string,
  ) {
    if (!isCurrent() || !alive.current) return;
    setWorking(true);
    setFailed(false);
    setMessage("");
    const control = new AbortController();
    current.current = control;
    const signal = AbortSignal.any([
      control.signal,
      AbortSignal.timeout(45000),
    ]);
    try {
      if (kind === "start") {
        if (!confirmed) return;
        // Verify the fixed SDK asset before requesting a real bearer capability.
        const sdk = await loadPinnedQuiltt();
        if (!alive.current || !isCurrent()) return;
        if (!intent.current)
          intent.current = {
            ...newConnectorIntent(workspace),
            consent_version: "sandbox-connect-v1",
            expected_connectivity_origin: origin,
          };
        setRetry(true);
        const { data, response } = await api().POST(
          "/api/v1/connectors/quiltt",
          {
            headers: await csrfHeaders(tenantScope),
            body: intent.current,
            signal,
          },
        );
        if (!data) checkResponse(response.status);
        if (!alive.current || !isCurrent()) {
          if (data) data.session_token = "";
          return;
        }
        const view: Attempt = {
          id: data!.id,
          workspace_id: data!.workspace_id,
          issuer: data!.issuer,
          environment: data!.environment,
          expected_connectivity_origin: data!.expected_connectivity_origin,
          state: data!.state,
          expires_at: data!.expires_at,
          accounts: data!.accounts,
        };
        try {
          apply(view);
        } catch (error) {
          data!.session_token = "";
          throw error;
        }
        hint.current = {
          connector_id: data!.connector_id,
          profile_id: data!.profile_id,
          connection_id: "",
        };
        sdkCleanup.current = openQuiltt(
          sdk,
          data!,
          (id) => {
            if (alive.current && isCurrent()) void action("complete", id);
          },
          () => {
            if (alive.current && isCurrent()) void action("cancel");
          },
          () => {
            if (alive.current && isCurrent()) {
              void action("cancel");
              setFailed(true);
              setMessage("Sandbox connection did not finish.");
            }
          },
        );
        setMessage(
          `Quiltt Sandbox is open. Use synthetic ${provider} data only.`,
        );
        return;
      }
      const value = known.current,
        proof = intent.current;
      if (!value || !proof) throw new Error("Attempt unavailable");
      const options = {
        headers: await csrfHeaders(tenantScope),
        params: { path: { attempt_id: value.id } },
        signal,
      };
      if (kind === "cancel") {
        sdkCleanup.current?.();
        sdkCleanup.current = null;
        const result = await api().POST(
          "/api/v1/connectors/quiltt/{attempt_id}/cancel",
          { ...options, body: { nonce: proof.nonce } },
        );
        if (result.response.status !== 204)
          checkResponse(result.response.status);
        if (!alive.current || !isCurrent()) return;
        known.current = null;
        intent.current = null;
        hint.current = null;
        setAttempt(null);
        setConfirmed(false);
        setRetry(false);
        setMessage(
          "Local attempt cancelled. The server handles session revocation; no financial records were imported.",
        );
        return;
      }
      if (connection && hint.current) hint.current.connection_id = connection;
      const result =
        kind === "complete" && hint.current?.connection_id
          ? await api().POST(
              "/api/v1/connectors/quiltt/{attempt_id}/complete",
              {
                ...options,
                body: { nonce: proof.nonce, issuer: "quiltt", ...hint.current },
              },
            )
          : await api().POST("/api/v1/connectors/quiltt/{attempt_id}/status", {
              ...options,
              body: { nonce: proof.nonce },
            });
      if (!result.data) checkResponse(result.response.status);
      if (!alive.current || !isCurrent()) return;
      apply(result.data!);
      if (result.data!.state === "verified") {
        setSetupNonce(proof.nonce);
        sdkCleanup.current?.();
        sdkCleanup.current = null;
        intent.current = null;
        hint.current = null;
        setMessage(
          `${result.data!.accounts.length} Quiltt Sandbox account identities verified. Financial records have not been imported.`,
        );
      } else
        setMessage(
          "Not verified yet. Retry verification or cancel before the five-minute deadline.",
        );
    } catch (error) {
      sdkCleanup.current?.();
      sdkCleanup.current = null;
      if (alive.current && isCurrent()) {
        setFailed(true);
        setMessage(
          error instanceof QuilttEmbeddedContextError
            ? "Open this page in a full browser such as Chrome to connect through Quiltt."
            : "Sandbox result is unconfirmed. Retry the same request, check status or cancel. No success is assumed.",
        );
      }
    } finally {
      if (alive.current && isCurrent()) setWorking(false);
    }
  }

  return (
    <section
      className="panel connector-panel"
      aria-label="Quiltt Sandbox connection"
    >
      <span className="badge neutral-badge">QUILTT · SANDBOX</span>
      <h2>Connect synthetic data through Quiltt</h2>
      <p>Provider: {provider} via Quiltt. Sandbox synthetic data only.</p>
      <p>
        Workspace: {name}. Read synthetic accounts, balances and transactions
        under financial-data consent. This step verifies account identities
        only. No real bank credentials, payments or financial import.
      </p>
      <label>
        <input
          type="checkbox"
          checked={confirmed}
          disabled={working || retry || !!attempt}
          onChange={(e) => setConfirmed(e.target.checked)}
        />{" "}
        I authorize this {provider} Sandbox attempt through Quiltt
        (sandbox-connect-v1).
      </label>
      <div className="demo-controls">
        {!attempt && (
          <button
            type="button"
            disabled={!confirmed || working}
            onClick={() => void action("start")}
          >
            {working
              ? "Preparing Sandbox…"
              : retry
                ? "Retry same Sandbox request"
                : "Open Quiltt Sandbox"}
          </button>
        )}
        {attempt && attempt.state !== "verified" && (
          <>
            <button
              type="button"
              disabled={working}
              onClick={() => void action("status")}
            >
              Check Sandbox status
            </button>
            <button
              type="button"
              disabled={working}
              onClick={() => void action("complete")}
            >
              Retry verification
            </button>
            <button
              type="button"
              disabled={working}
              onClick={() => void action("cancel")}
            >
              Cancel Sandbox attempt
            </button>
          </>
        )}
      </div>
      {message && <p role={failed ? "alert" : "status"}>{message}</p>}
      {attempt?.state === "verified" && setupNonce && (
        <AccountDiscovery
          attemptId={attempt.id}
          issuer="quiltt"
          nonce={setupNonce}
        />
      )}
    </section>
  );
}
