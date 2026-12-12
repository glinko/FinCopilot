"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useWorkspaces } from "@/components/workspace-provider";
import { listConsents, revokeConsent, type Consent } from "@/lib/privacy";
import { tenantQueryKey } from "@/lib/tenant-controller";
import { PrivacyLifecycle } from "@/components/privacy-lifecycle";
import { DataAndAccess } from "@/components/data-and-access";

export default function PrivacySettings() {
  const { tenantScope } = useWorkspaces();
  const key = JSON.stringify(tenantQueryKey(tenantScope, "consents"));
  return <ScopedPermissions key={key} />;
}

function ScopedPermissions() {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [items, setItems] = useState<Consent[]>([]);
  const [status, setStatus] = useState<
    "loading" | "ready" | "error" | "saving"
  >("loading");
  const [message, setMessage] = useState("");
  const [hasMore, setHasMore] = useState(false);
  const sequence = useRef(0);
  const alive = useRef(false);
  const pending = useRef<AbortController | null>(null);
  const offset = useRef(0);
  const load = useCallback(
    async (more = false) => {
      pending.current?.abort();
      const abort = new AbortController();
      pending.current = abort;
      const request = ++sequence.current;
      try {
        const page = await listConsents(
          tenantScope,
          abort.signal,
          more ? offset.current : 0,
        );
        if (!alive.current || !isCurrent() || request !== sequence.current)
          return;
        setItems((previous) =>
          more ? [...previous, ...page.items] : page.items,
        );
        offset.current = page.offset + page.items.length;
        setHasMore(page.has_more && offset.current <= 10000);
        setStatus("ready");
      } catch {
        if (!alive.current || !isCurrent() || request !== sequence.current)
          return;
        setItems([]);
        setHasMore(false);
        setStatus("error");
      }
    },
    [tenantScope, isCurrent],
  );
  useEffect(() => {
    alive.current = true;
    void load();
    const requestSequence = sequence;
    const wake = () => {
      setStatus("loading");
      void load();
    };
    window.addEventListener("focus", wake);
    return () => {
      alive.current = false;
      ++requestSequence.current;
      pending.current?.abort();
      window.removeEventListener("focus", wake);
    };
  }, [load]);
  const revoke = async (id: string) => {
    if (!isCurrent() || status !== "ready") return;
    pending.current?.abort();
    ++sequence.current;
    setItems([]);
    setHasMore(false);
    setMessage("");
    setStatus("saving");
    try {
      await revokeConsent(tenantScope, id);
      if (!alive.current || !isCurrent()) return;
      setMessage("Permission revoked");
      await load();
    } catch {
      if (alive.current && isCurrent()) setStatus("error");
    }
  };
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">SETTINGS / PRIVACY</span>
          <h1>Privacy &amp; permissions</h1>
          <p>Review your explicit synthetic processing permissions.</p>
        </div>
      </div>
      <DataAndAccess />
      <section className="panel settings-form">
        <h2>Scoped permissions</h2>
        <p>
          Revocation blocks the corresponding application use. Provider
          disconnection, deletion and backup retention are separate actions.
        </p>
        {message && <p role="status">{message}</p>}
        {(status === "loading" || status === "saving") && (
          <p role="status">
            {status === "saving"
              ? "Revoking permission…"
              : "Loading permissions…"}
          </p>
        )}
        {status === "error" && (
          <div role="alert">
            Permissions unavailable.{" "}
            <button onClick={() => void load()}>Retry permissions</button>
          </div>
        )}
        {status === "ready" && !items.length && <p>No scoped permissions</p>}
        {status === "ready" && (
          <ul>
            {items.map((row) => (
              <li key={row.id}>
                <strong>
                  {row.purpose === "financial_data"
                    ? "Financial data processing"
                    : "Synthetic background task"}
                </strong>
                <p>Workspace reference: {row.workspace_id}</p>
                <p>Policy: {row.policy_version}</p>
                <p>
                  {row.revoked_at ? "Revoked" : "Active"} · Granted{" "}
                  {row.granted_at}
                </p>
                {!row.revoked_at && (
                  <button onClick={() => void revoke(row.id)}>
                    Revoke permission
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        {status === "ready" && hasMore && (
          <button onClick={() => void load(true)}>Load more permissions</button>
        )}
        <label htmlFor="ai-processing">Financial data for AI</label>
        <select id="ai-processing" disabled defaultValue="">
          <option value="">Not enabled</option>
        </select>
        <p className="small-note">
          No financial data is sent to an AI service. These synthetic
          permissions do not connect a real bank.
        </p>
        <Link className="text-link" href="/settings">
          Back to Settings
        </Link>
      </section>
      <PrivacyLifecycle />
    </div>
  );
}
