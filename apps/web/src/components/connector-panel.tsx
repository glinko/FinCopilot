"use client";

import { useEffect, useRef, useState } from "react";
import { useWorkspaces } from "./workspace-provider";
import { AccountDiscovery } from "./account-setup";
import {
  connectorAction,
  newConnectorIntent,
  startConnector,
  type ConnectorAttempt,
  type ConnectorIntent,
} from "@/lib/connectors";
import type { TenantScope } from "@/lib/tenant-controller";
import type { Workspace } from "@/lib/workspaces";

export function ConnectorPanel() {
  const { items, selection, status, tenantScope, isCurrent } = useWorkspaces();
  const owned = items.filter((item) => item.role === "Owner");
  return (
    <section
      className="panel connector-panel"
      aria-label="Connect synthetic accounts"
    >
      <span className="badge neutral-badge">MOCK · SYNTHETIC ONLY</span>
      <h2>Try an account connection</h2>
      <p>
        Use the local demo bank to test connecting. No bank login or real bank
        access is used.
      </p>
      {status !== "ready" ? (
        <p role="status">Workspace access is being checked.</p>
      ) : !owned.length ? (
        <p>Create an owned workspace before connecting.</p>
      ) : (
        <ConnectorFlow
          key={`${tenantScope.tenant}:${tenantScope.sessionGeneration}:${selection}`}
          items={owned}
          selected={selection}
          scope={tenantScope}
          isCurrent={isCurrent}
        />
      )}
    </section>
  );
}

function ConnectorFlow({
  items,
  selected,
  scope,
  isCurrent,
}: {
  items: Workspace[];
  selected: string;
  scope: TenantScope;
  isCurrent: () => boolean;
}) {
  const [workspace, setWorkspace] = useState(
    items.find((i) => i.id === selected)?.id ?? items[0].id,
  );
  const [confirmed, setConfirmed] = useState(false);
  const [attempt, setAttempt] = useState<ConnectorAttempt | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState("");
  const [expired, setExpired] = useState(false);
  const intent = useRef<ConnectorIntent | null>(null);
  const alive = useRef(true);
  const controller = useRef<AbortController | null>(null);
  const dialog = useRef<HTMLDialogElement | null>(null);
  const outcome = useRef<HTMLParagraphElement | null>(null);
  const open = attempt?.state === "open";
  const [pending, setPending] = useState(false);
  const [setupNonce, setSetupNonce] = useState<string | null>(null);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      controller.current?.abort();
      intent.current = null;
    };
  }, []);
  useEffect(() => {
    if (open && !dialog.current?.open) dialog.current?.showModal();
  }, [open]);
  useEffect(() => {
    if (notice) outcome.current?.focus();
  }, [notice]);
  useEffect(() => {
    if (!open || !attempt) return;
    const timer = window.setTimeout(
      () => setExpired(true),
      Math.max(0, Date.parse(attempt.expires_at) - Date.now()),
    );
    return () => window.clearTimeout(timer);
  }, [open, attempt]);

  async function run(action: "start" | "complete" | "status" | "cancel") {
    if (busy || !isCurrent()) return;
    const control = new AbortController();
    controller.current = control;
    setBusy(true);
    setProblem("");
    setNotice("");
    try {
      if (!intent.current) {
        if (action !== "start" || !confirmed) return;
        intent.current = newConnectorIntent(workspace);
        setPending(true);
      }
      const signal = AbortSignal.any([
        control.signal,
        AbortSignal.timeout(10000),
      ]);
      const result =
        action === "start"
          ? await startConnector(scope, intent.current, signal)
          : await connectorAction(
              scope,
              attempt!,
              intent.current.nonce,
              action,
              signal,
            );
      if (!alive.current || !isCurrent()) return;
      setAttempt(result);
      if (!result || result.state === "cancelled") {
        intent.current = null;
        setPending(false);
        setConfirmed(false);
        setExpired(false);
        setNotice("Connection cancelled. No accounts were imported.");
      } else if (result.state === "verified") {
        setSetupNonce(intent.current.nonce);
        intent.current = null;
        setPending(false);
        setNotice(
          `${result.accounts.length} synthetic account identities verified. Financial records have not been imported.`,
        );
      }
    } catch {
      if (alive.current && isCurrent())
        setProblem(
          "The result could not be confirmed. Check status or retry the same request. Access may have changed.",
        );
    } finally {
      if (alive.current && isCurrent()) setBusy(false);
    }
  }

  return (
    <div className="demo-controls">
      <label htmlFor="connector-workspace">Connection workspace</label>
      <select
        id="connector-workspace"
        value={workspace}
        disabled={busy || pending || !!attempt}
        onChange={(event) => {
          setWorkspace(event.target.value);
          setConfirmed(false);
        }}
      >
        {items.map((item) => (
          <option key={item.id} value={item.id}>
            {item.name}
          </option>
        ))}
      </select>
      <p>
        Permissions: authorize read access to synthetic accounts, balances and
        transactions in this workspace under financial-data consent
        (phase0-synthetic-v1). This step verifies connection and account
        identities only; it imports no records. No payments or enrichment.
      </p>
      <label>
        <input
          type="checkbox"
          checked={confirmed}
          disabled={busy || pending || !!attempt}
          onChange={(event) => setConfirmed(event.target.checked)}
        />{" "}
        I authorize this synthetic connection attempt.
      </label>
      {!attempt && (
        <button
          type="button"
          disabled={busy || (!confirmed && !pending)}
          onClick={() => void run("start")}
        >
          {busy
            ? "Starting connection…"
            : pending
              ? "Retry same request"
              : "Connect demo bank"}
        </button>
      )}
      {problem && !open && <p role="alert">{problem}</p>}
      {notice && (
        <p ref={outcome} tabIndex={-1} role="status">
          {notice}
        </p>
      )}
      {attempt?.state === "verified" && setupNonce && (
        <AccountDiscovery
          attemptId={attempt.id}
          issuer="mock"
          nonce={setupNonce}
        />
      )}
      {open && (
        <dialog
          ref={dialog}
          aria-labelledby="connector-title"
          aria-describedby="connector-permissions"
          onCancel={(event) => {
            event.preventDefault();
            if (!busy) void run("cancel");
          }}
        >
          <h2 id="connector-title">Local demo bank</h2>
          <p id="connector-permissions">
            Mock · Synthetic only. Verify two demo account identities. Do not
            enter bank credentials.
          </p>
          {expired && (
            <p role="alert">This attempt expired. Cancel it and start again.</p>
          )}
          {problem && <p role="alert">{problem}</p>}
          {busy && <p role="status">Confirming connection status…</p>}
          <button
            type="button"
            disabled={busy || expired}
            onClick={() => void run("complete")}
          >
            Verify demo accounts
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void run("status")}
          >
            Check status
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void run("cancel")}
          >
            Cancel connection
          </button>
        </dialog>
      )}
    </div>
  );
}
