"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useWorkspaces } from "./workspace-provider";
import { AnalysisPermissionChoice } from "./analysis-permission-choice";
import { tenantQueryKey } from "@/lib/tenant-controller";
import {
  analysisAccess,
  analysisAudit,
  withdrawAnalysis,
  type AnalysisAudit,
} from "@/lib/data-and-access";
import styles from "./data-and-access.module.css";

const agreementLabels = {
  accepted: "Accepted",
  refused: "Refused",
  withdrawn: "Withdrawn",
  quarantined: "Suspended after recovery",
};
const auditLabels: Record<string, string> = {
  "agreement.accept": "Human review permission accepted",
  "agreement.refuse": "Human review permission refused",
  "agreement.withdraw": "Human review permission withdrawn",
  source_rights: "Source review rights changed",
  delegation: "Staff review scope changed",
  "read.accounts": "Account review",
  "read.transactions": "Transaction review",
  "read.statistics": "Statistics review",
};

export function DataAndAccess() {
  const { tenantScope } = useWorkspaces();
  return (
    <AccessDetails
      key={JSON.stringify(tenantQueryKey(tenantScope, "data-access"))}
    />
  );
}

function AccessDetails() {
  const { tenantScope, isCurrent, items = [], hasMore, more } = useWorkspaces();
  const [access, setAccess] = useState<Awaited<
    ReturnType<typeof analysisAccess>
  > | null>(null);
  const [audit, setAudit] = useState<AnalysisAudit["items"]>([]);
  const [next, setNext] = useState<number | null>(null);
  const [status, setStatus] = useState<
    "loading" | "ready" | "saving" | "error"
  >("loading");
  const [confirmed, setConfirmed] = useState(false);
  const [message, setMessage] = useState("");
  const alive = useRef(false),
    sequence = useRef(0),
    pending = useRef<AbortController | null>(null);
  const current = useCallback(
    (request: number) =>
      alive.current && isCurrent() && sequence.current === request,
    [isCurrent],
  );
  const clear = useCallback(() => {
    setAccess(null);
    setAudit([]);
    setNext(null);
    setConfirmed(false);
  }, []);
  const load = useCallback(
    async (offset = 0) => {
      pending.current?.abort();
      const abort = new AbortController();
      pending.current = abort;
      const request = ++sequence.current;
      clear();
      setStatus("loading");
      setMessage("");
      try {
        const signal = AbortSignal.any([
          abort.signal,
          AbortSignal.timeout(10000),
        ]);
        const [fresh, page] = await Promise.all([
          analysisAccess(tenantScope, signal),
          analysisAudit(tenantScope, signal, offset),
        ]);
        if (!current(request)) return;
        setAccess(fresh);
        setAudit(page.items);
        setNext(page.next_offset);
        setStatus("ready");
      } catch {
        if (current(request)) {
          clear();
          setStatus("error");
        }
      }
    },
    [tenantScope, current, clear],
  );
  useEffect(() => {
    alive.current = true;
    const requestSequence = sequence;
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    const refresh = () => {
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

  const withdraw = async () => {
    const agreement = access?.authority.agreement;
    if (
      !isCurrent() ||
      status !== "ready" ||
      !confirmed ||
      !access ||
      agreement?.state !== "accepted"
    )
      return;
    const document = access.document;
    pending.current?.abort();
    const request = ++sequence.current;
    clear();
    setStatus("saving");
    setMessage("");
    try {
      await withdrawAnalysis(tenantScope, document, agreement);
      if (!current(request)) return;
      await load();
    } catch {
      if (current(request)) {
        clear();
        setStatus("error");
        setMessage(
          "Withdrawal could not be confirmed. Refresh access information before trying again.",
        );
      }
    }
  };
  const agreement = access?.authority.agreement,
    rights = access?.authority.source_rights;
  return (
    <section
      className={`panel settings-form ${styles.access}`}
      aria-label="Data and access"
    >
      <h2>Data and access</h2>
      <p>
        Human review permission, financial processing and organization
        membership are separate. Your choices here apply to your own data in the
        selected organization.
      </p>
      <p>Organization reference: {tenantScope.tenant}</p>
      {status === "loading" && <p role="status">Loading access information…</p>}
      {status === "saving" && (
        <p role="status">Withdrawing human review permission…</p>
      )}
      {status === "error" && (
        <div role="alert">
          Access information unavailable. {message}
          <button onClick={() => void load()}>
            Refresh access information
          </button>
        </div>
      )}
      {status === "ready" && access && (
        <>
          <h3>Identified human review</h3>
          <p>
            Tenant administrators and authorized Account Reviewers and
            Transaction Analysts can review eligible accounts and transactions
            only within current role, agreement, source rights, fields and
            dates. Statistics-only access does not grant identified account or
            transaction access.
          </p>
          <p>
            Bank connection approval, marketing preferences, login and
            organization membership do not grant this review permission.
          </p>
          <details>
            <summary>Read the current Sandbox review terms</summary>
            <p>{access.document.content}</p>
            <p>
              Document: {access.document.document_id} · Version:{" "}
              {access.document.document_version}
            </p>
            <p>Content fingerprint: {access.document.document_digest}</p>
            <p>Purpose: {access.document.purpose}</p>
          </details>
          {agreement ? (
            <>
              <p>
                <strong>
                  Human review permission: {agreementLabels[agreement.state]}
                </strong>
              </p>
              <p>
                Recorded {agreement.recorded_at} · Revision {agreement.revision}{" "}
                · Recorded document version {agreement.document_version}
              </p>
              <p>
                Review period: {agreement.start} up to, excluding,{" "}
                {agreement.end_exclusive}.
              </p>
              <details>
                <summary>Review scope and permitted fields</summary>
                <p>
                  Workspace references: {agreement.workspace_ids.join(", ")}
                </p>
                <p>
                  Account references:{" "}
                  {agreement.account_ids.length
                    ? agreement.account_ids.join(", ")
                    : "No accounts in the recorded scope"}
                </p>
                <p>Fields: {agreement.fields.join(", ")}</p>
                <p>
                  {agreement.later_sources
                    ? "Later sources may be covered within this recorded workspace and period scope, subject to current rights."
                    : "The recorded agreement does not automatically cover later accounts."}
                </p>
              </details>
            </>
          ) : (
            <p>
              No human review agreement is recorded for you in this
              organization. Membership does not create one.
            </p>
          )}
          <AnalysisPermissionChoice
            key={JSON.stringify([
              access.document.document_id,
              access.document.document_version,
              access.document.document_digest,
              access.authority.agreement?.revision ?? 0,
              items.map((item) => [
                item.id,
                item.tenant_id,
                item.role,
                item.version,
              ]),
            ])}
            scope={tenantScope}
            document={access.document}
            agreement={agreement ?? null}
            workspaces={items}
            isCurrent={isCurrent}
            onRecorded={() => void load()}
            onUnknown={() => {
              clear();
              setStatus("error");
              setMessage(
                "Your decision could not be confirmed. Refresh access information before making another decision.",
              );
            }}
          />
          {hasMore && (
            <button type="button" onClick={() => void more()}>
              Load more owned workspaces
            </button>
          )}
          <h3>Source review rights</h3>
          {rights ? (
            <>
              <p>
                Synthetic Mock source review rights:{" "}
                {rights.active ? "Recorded as active" : "Inactive"} · Revision{" "}
                {rights.revision}
              </p>
              <p>
                Source rights period: {rights.start} up to, excluding,{" "}
                {rights.end_exclusive}.
              </p>
              <details>
                <summary>Source rights scope</summary>
                <p>Workspace references: {rights.workspace_ids.join(", ")}</p>
                <p>
                  Purpose: {rights.purpose}. Provider: Mock. Environment:
                  synthetic.
                </p>
              </details>
            </>
          ) : (
            <p>No synthetic source review rights are recorded.</p>
          )}
          <p>
            Recorded acceptance or active source rights alone do not establish
            current staff access. Every review also requires current role,
            source, processing consent and scope checks.
          </p>
          {agreement?.state === "accepted" && (
            <>
              <h3>Withdraw human review permission</h3>
              <p>
                Withdrawal prevents further staff review under this agreement.
                It preserves your independently authorized Owner access. It does
                not erase financial data, recall information already released,
                disconnect a provider or change another person’s permissions.
              </p>
              <label>
                <input
                  type="checkbox"
                  checked={confirmed}
                  onChange={(event) => setConfirmed(event.target.checked)}
                />
                I confirm withdrawal of my human review permission in this
                organization.
              </label>
              <button disabled={!confirmed} onClick={() => void withdraw()}>
                Withdraw human review permission
              </button>
            </>
          )}
          {agreement?.state === "withdrawn" && (
            <p role="status">
              Human review permission withdrawn. Financial data erasure and
              provider disconnection remain separate actions.
            </p>
          )}
          <h3>Review activity concerning your data</h3>
          {audit.length ? (
            <ul>
              {audit.map((item) => (
                <li key={item.id}>
                  <strong>
                    {auditLabels[item.action] ?? "Analysis activity"}
                  </strong>
                  <p>
                    {item.outcome === "allowed" ? "Allowed" : "Denied"} ·{" "}
                    {item.recorded_at}
                  </p>
                  <p>
                    Actor reference: {item.actor_id}
                    {item.revision !== null
                      ? ` · Authority revision ${item.revision}`
                      : ""}
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <p>
              No activity concerning your data on this page. This is not a
              guarantee that nobody has reviewed your data.
            </p>
          )}
          {next !== null && (
            <button onClick={() => void load(next)}>Next activity page</button>
          )}
          <button onClick={() => void load()}>
            Refresh access information
          </button>
        </>
      )}
      <h3>Separate data and account actions</h3>
      <dl>
        <dt>Financial processing permission</dt>
        <dd>
          Review or revoke scoped processing permissions below. Withdrawal stops
          the corresponding use; it does not erase stored data.
        </dd>
        <dt>Provider disconnection</dt>
        <dd>
          Manage the selected source connection in{" "}
          <Link href="/connections">Connections</Link>. Local disconnection,
          provider authorization and provider data deletion have separate
          outcomes.
        </dd>
        <dt>Financial data erasure and export</dt>
        <dd>
          Use the scoped requests below. Application data, provider data and
          backup copies have separate verified stages. Pending stages are not
          completed deletion.
        </dd>
        <dt>Organization membership</dt>
        <dd>
          Membership suspension is separate from financial erasure. Permanent
          membership removal and financial ownership transfer are not offered
          here.
        </dd>
        <dt>Global identity</dt>
        <dd>
          Deleting your global account is not offered here. A scoped financial
          erasure request does not delete your identity or another
          organization’s data.
        </dd>
      </dl>
    </section>
  );
}
