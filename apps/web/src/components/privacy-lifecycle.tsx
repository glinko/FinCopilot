"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useWorkspaces } from "./workspace-provider";
import {
  authorizePrivacy,
  dispatchPrivacy,
  downloadPrivacy,
  privacyAction,
  privacyJobs,
  submitPrivacy,
  type PrivacyAction,
  type PrivacyJob,
  type ReadyPrivacyAction,
} from "@/lib/privacy-lifecycle";

const stageLabels = {
  processing: "Processing access",
  local: "Application data",
  external: "Provider data",
  backup: "Backup copies",
};
const stateLabels = {
  pending: "Pending",
  running: "In progress",
  confirmed: "Verified",
  not_applicable: "Not applicable",
  manual_action: "Further action required",
  failed: "Needs attention",
};

export function PrivacyLifecycle() {
  const { tenantScope, items, isCurrent } = useWorkspaces();
  const [rows, setRows] = useState<PrivacyJob[]>([]);
  const [ready, setReady] = useState<ReadyPrivacyAction | null>(null);
  const [status, setStatus] = useState<
    "loading" | "ready" | "working" | "error"
  >("loading");
  const [message, setMessage] = useState("");
  const [workspace, setWorkspace] = useState("");
  const [projection, setProjection] = useState("");
  const [scopeKind, setScopeKind] = useState<
    "workspace" | "business_projection"
  >("workspace");
  const [kind, setKind] = useState<"export" | "delete">("export");
  const [confirmed, setConfirmed] = useState(false);
  const [next, setNext] = useState<number | null>(null);
  const alive = useRef(false),
    sequence = useRef(0),
    pending = useRef<AbortController | null>(null);

  const current = useCallback(
    (request: number) =>
      alive.current && isCurrent() && sequence.current === request,
    [isCurrent],
  );
  const load = useCallback(
    async (offset = 0) => {
      pending.current?.abort();
      const abort = new AbortController();
      pending.current = abort;
      const request = ++sequence.current;
      try {
        const [page, action] = await Promise.all([
          privacyJobs(
            tenantScope,
            AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
            offset,
          ),
          privacyAction(
            tenantScope,
            AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
          ),
        ]);
        if (!current(request)) return;
        setRows((previous) =>
          offset ? [...previous, ...page.items] : page.items,
        );
        setNext(page.next_offset ?? null);
        setReady(action);
        setStatus("ready");
      } catch {
        if (!current(request)) return;
        setRows([]);
        setReady(null);
        setNext(null);
        setStatus("error");
      }
    },
    [tenantScope, current],
  );

  useEffect(() => {
    alive.current = true;
    const requestSequence = sequence;
    const timer = window.setTimeout(() => {
      const selected = new URLSearchParams(window.location.search).get(
        "projection",
      );
      if (selected && /^[a-f0-9-]{36}$/i.test(selected)) {
        setProjection(selected);
        setScopeKind("business_projection");
      }
      void load();
    }, 0);
    const refresh = () => {
      setRows([]);
      setReady(null);
      void load();
    };
    window.addEventListener("focus", refresh);
    return () => {
      alive.current = false;
      ++requestSequence.current;
      pending.current?.abort();
      window.clearTimeout(timer);
      window.removeEventListener("focus", refresh);
    };
  }, [load]);

  const authorize = async () => {
    if (!isCurrent() || !confirmed || status !== "ready") return;
    const scope: PrivacyAction["scope"] =
      scopeKind === "workspace"
        ? { kind: "workspace", workspace_id: workspace || items[0]?.id || "" }
        : { kind: "business_projection", projection_id: projection.trim() };
    const action: PrivacyAction = {
      kind: scopeKind === "business_projection" ? "export" : kind,
      scope,
      request_id: crypto.randomUUID(),
    };
    pending.current?.abort();
    setStatus("working");
    setReady(null);
    setMessage("");
    const request = ++sequence.current;
    try {
      const location = await authorizePrivacy(tenantScope, action);
      if (current(request)) window.location.assign(location);
    } catch {
      if (current(request)) {
        setStatus("error");
        setMessage(
          "The action was not authorized. Check the selected scope and current permission.",
        );
      }
    }
  };

  const perform = async (job?: PrivacyJob, download = false) => {
    if (!isCurrent() || status !== "ready" || (!job && !ready)) return;
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    const request = ++sequence.current;
    setStatus("working");
    setMessage("");
    try {
      if (job && download) {
        const blob = await downloadPrivacy(
          tenantScope,
          job.id,
          AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
        );
        if (!current(request)) return;
        const url = URL.createObjectURL(blob),
          link = document.createElement("a");
        link.href = url;
        link.download = "financial-export-" + job.id + ".jsonl";
        link.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      } else if (job) await dispatchPrivacy(tenantScope, job.id);
      else await submitPrivacy(tenantScope, ready!.action);
      if (!current(request)) return;
      setMessage(
        download
          ? "Export downloaded. Keep your copy private."
          : "Request recorded. Check each stage below; pending stages are not completed deletion.",
      );
      setReady(null);
      setConfirmed(false);
      await load();
    } catch {
      if (current(request)) {
        setRows([]);
        setReady(null);
        setStatus("error");
        setMessage(
          "Privacy action unavailable. Refresh to check the committed status before retrying.",
        );
      }
    }
  };

  return (
    <section
      className="panel settings-form"
      aria-label="Privacy data lifecycle"
    >
      <h2>Export or erase synthetic data</h2>
      <p>
        Choose one source workspace you own, or export one business entry
        already shared with you. Exported amounts retain their currency. A
        shared entry contains only its permitted business portion.
      </p>
      <p>
        Erasure stops processing and removes eligible application data. Provider
        deletion and backup confirmation have separate stages and can require
        further action. This does not delete your identity or organization.
      </p>
      <label htmlFor="privacy-scope">Data scope</label>
      <select
        id="privacy-scope"
        value={scopeKind}
        onChange={(event) => {
          setScopeKind(event.target.value as typeof scopeKind);
          setConfirmed(false);
        }}
        disabled={status !== "ready"}
      >
        <option value="workspace">One owned source workspace</option>
        <option value="business_projection">
          One permitted business entry
        </option>
      </select>
      {scopeKind === "workspace" ? (
        <>
          <label htmlFor="privacy-workspace">Source workspace</label>
          <select
            id="privacy-workspace"
            value={workspace || items[0]?.id || ""}
            onChange={(event) => {
              setWorkspace(event.target.value);
              setConfirmed(false);
            }}
            disabled={status !== "ready"}
          >
            {!items.length && <option value="">No owned workspace</option>}
            {items.map((row) => (
              <option key={row.id} value={row.id}>
                {row.name}
              </option>
            ))}
          </select>
          <label htmlFor="privacy-kind">Action</label>
          <select
            id="privacy-kind"
            value={kind}
            onChange={(event) => {
              setKind(event.target.value as typeof kind);
              setConfirmed(false);
            }}
            disabled={status !== "ready"}
          >
            <option value="export">Export permitted data</option>
            <option value="delete">Erase workspace financial data</option>
          </select>
        </>
      ) : (
        <>
          <label htmlFor="privacy-projection">Permitted entry reference</label>
          <input
            id="privacy-projection"
            value={projection}
            maxLength={36}
            autoComplete="off"
            onChange={(event) => {
              setProjection(event.target.value);
              setConfirmed(false);
            }}
            disabled={status !== "ready"}
          />
          <p>
            Export only. A recipient cannot erase the source account or its
            history.
          </p>
        </>
      )}
      <label>
        <input
          type="checkbox"
          checked={confirmed}
          onChange={(event) => setConfirmed(event.target.checked)}
          disabled={status !== "ready"}
        />
        I confirm this selected scope and action. Erasure cannot be undone.
      </label>
      <button
        onClick={() => void authorize()}
        disabled={
          status !== "ready" ||
          !confirmed ||
          (scopeKind === "workspace"
            ? !items.length
            : !/^[a-f0-9-]{36}$/i.test(projection))
        }
      >
        Reauthenticate for selected action
      </button>
      {ready && status === "ready" && (
        <aside aria-label="Reauthenticated privacy action">
          <h3>Confirm the reauthenticated action</h3>
          <p>
            {ready.action.kind === "delete"
              ? "Erase financial data"
              : "Export permitted data"}{" "}
            ·{" "}
            {ready.action.scope.kind === "workspace"
              ? ready.action.scope.workspace_id
              : ready.action.scope.projection_id}
          </p>
          <p>
            Authorization expires at {ready.expires_at}. It can create this
            request once.
          </p>
          <button onClick={() => void perform()}>
            Create {ready.action.kind === "delete" ? "erasure" : "export"}{" "}
            request
          </button>
        </aside>
      )}
      {message && <p role="status">{message}</p>}
      {status === "loading" && <p role="status">Loading privacy requests…</p>}
      {status === "working" && <p role="status">Checking privacy action…</p>}
      {status === "error" && (
        <p role="alert">
          Privacy lifecycle unavailable.{" "}
          <button onClick={() => void load()}>Refresh privacy requests</button>
        </p>
      )}
      {status === "ready" && (
        <>
          <button onClick={() => void load()}>Refresh privacy requests</button>
          <ul>
            {rows.map((row) => (
              <li key={row.id} aria-label="Privacy request">
                <h3>
                  {row.kind === "delete"
                    ? "Financial data erasure"
                    : "Permitted data export"}
                </h3>
                <p>
                  Status: {row.status.replaceAll("_", " ")} · Request: {row.id}
                </p>
                <p>
                  Scope:{" "}
                  {row.scope.kind === "workspace"
                    ? row.scope.workspace_id
                    : row.scope.projection_id}
                </p>
                {row.expires_at && <p>Artifact expires: {row.expires_at}</p>}
                <ul>
                  {row.stages.map((stage) => (
                    <li key={stage.name}>
                      {stageLabels[stage.name]}: {stateLabels[stage.state]}
                    </li>
                  ))}
                </ul>
                {row.kind === "export" && row.status === "ready" && (
                  <button onClick={() => void perform(row, true)}>
                    Download private export
                  </button>
                )}
                {["queued", "running"].includes(row.status) && (
                  <button onClick={() => void perform(row)}>
                    Retry request delivery
                  </button>
                )}
              </li>
            ))}
          </ul>
          {!rows.length && <p>No currently permitted privacy requests.</p>}
          {next !== null && (
            <button onClick={() => void load(next)}>
              Load more privacy requests
            </button>
          )}
        </>
      )}
    </section>
  );
}
