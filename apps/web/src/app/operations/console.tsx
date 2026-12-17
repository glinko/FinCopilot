"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Activity, RefreshCw } from "lucide-react";
import {
  snapshot,
  submitIncident,
  type Snapshot,
  type IncidentChange,
  type Status,
} from "./client";
import { IncidentPanel } from "./incident";
import "./operations.css";

const dependencies = [
  ["database", "Database"],
  ["cache", "Cache"],
  ["identity", "Identity"],
  ["privacy", "Privacy checks"],
  ["worker", "Worker"],
  ["broker", "Message broker"],
] as const;
const labels = {
  ready: "Ready",
  unavailable: "Unavailable",
  unknown: "Unknown",
  stale: "Stale",
};
function Health({ status }: { status: Status }) {
  return (
    <>
      <dl>
        {dependencies.map(([id, name]) => (
          <div key={id}>
            <dt>{name}</dt>
            <dd data-state={status[id]}>{labels[status[id]]}</dd>
          </div>
        ))}
      </dl>
      <p>
        Checks older than 60 seconds are stale. This API process cannot verify
        the worker or broker.
      </p>
    </>
  );
}
function message(error: unknown, write: boolean) {
  switch (error instanceof Error && error.message) {
    case "conflict":
      return "The incident changed. Refresh status and review the latest revision before continuing.";
    case "changed":
      return "Your session changed. Refresh status to check access again.";
    case "denied":
      return "Incident access is unavailable.";
    default:
      return write
        ? "Update unconfirmed. Refresh status and check the incident history before trying again."
        : "Access could not be verified. Refresh status to try again.";
  }
}
type Action = {
  target?: string;
  change?: IncidentChange;
  background?: boolean;
  key?: string;
};
export function OperationsConsole() {
  const [data, setData] = useState<Snapshot>();
  const [failure, setFailure] = useState("");
  const [notice, setNotice] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const controller = useRef<AbortController | null>(null);
  const unresolved = useRef(false);

  async function refresh({ key, target, change, background }: Action = {}) {
    if (unresolved.current && background) return;
    controller.current?.abort();
    const ticket = new AbortController();
    controller.current = ticket;
    const signal = AbortSignal.any([ticket.signal, AbortSignal.timeout(12000)]);
    if (!background) {
      setData(undefined);
      setFailure("");
      setNotice(change ? "Updating incident…" : "Checking access…");
    }
    try {
      if (change && key) {
        unresolved.current = true;
        await submitIncident(signal, key, change);
      }
      const next = await snapshot(signal, key, target);
      if (ticket.signal.aborted) return;
      unresolved.current = false;
      setData(next);
      if (!background) setNotice(change ? "Incident updated." : "");
    } catch (error) {
      if (ticket.signal.aborted) return;
      setData(undefined);
      setNotice("");
      setFailure(message(error, !!change));
    }
    if (!background && !ticket.signal.aborted) heading.current?.focus();
  }

  useEffect(() => {
    function hide() {
      controller.current?.abort();
      setData(undefined);
      setNotice("");
      if (unresolved.current) setFailure(message(null, true));
    }
    function wake() {
      if (!document.hidden && !unresolved.current) void refresh();
    }
    function visibility() {
      if (document.hidden) hide();
      else wake();
    }
    const start = setTimeout(wake, 0);
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", wake);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      clearTimeout(start);
      controller.current?.abort();
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", wake);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, []);
  useEffect(() => {
    if (!data) return;
    const timer = setInterval(() => {
      if (!document.hidden)
        void refresh({ key: data.key, target: data.target, background: true });
    }, 15000);
    return () => clearInterval(timer);
  }, [data]);

  const status = data?.status;
  const queue = data?.queue;
  const tenant = data?.tenant;
  const granted = typeof status === "object" || typeof queue === "object";
  return (
    <main className="ops-console">
      <header>
        <Link href="/">FinCopilot</Link>
        <span>Development · Synthetic data</span>
      </header>
      <div className="ops-line">
        <h1 ref={heading} tabIndex={-1}>
          System operations
        </h1>
        <button
          type="button"
          className="ops-primary"
          disabled={!failure && !data}
          onClick={() => void refresh({ key: data?.key, target: data?.target })}
        >
          <RefreshCw size={16} aria-hidden />
          Refresh status
        </button>
      </div>
      <div role="status">{notice}</div>
      {failure && <p role="alert">{failure}</p>}
      {data && (
        <>
          <div className="ops-grid">
            <section aria-labelledby="ops-health">
              <h2 id="ops-health">
                <Activity size={20} aria-hidden />
                Service health
              </h2>
              {typeof status === "object" ? (
                <Health status={status} />
              ) : (
                <p>
                  {status === "denied"
                    ? "Service health access is unavailable."
                    : "Service health could not be verified."}
                </p>
              )}
            </section>
            <section aria-labelledby="ops-incidents">
              <h2 id="ops-incidents">Incidents</h2>
              {typeof queue === "object" ? (
                <IncidentPanel
                  queue={queue}
                  send={(change) =>
                    void refresh({ change, key: data.key, target: data.target })
                  }
                />
              ) : (
                <p>
                  {queue === "denied"
                    ? "Incident access is unavailable."
                    : "Incident records could not be verified."}
                </p>
              )}
            </section>
            {typeof status === "object" && (
              <section aria-labelledby="ops-usage">
                <h2 id="ops-usage">Usage</h2>
                <p>
                  {status.process_budget_denials === "observed"
                    ? "This API process has blocked at least one provider request under its budget policy."
                    : "No budget decision has been verified by this API process."}
                </p>
                <p>
                  Measured calls, estimated costs and invoices are unavailable
                  here. A blocked attempt does not confirm a billable call.
                </p>
              </section>
            )}
            {typeof status === "object" && (
              <section aria-labelledby="ops-tenant">
                <h2 id="ops-tenant">Tenant operations</h2>
                <p>Check one organization with separate authorization.</p>
                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    const value = new FormData(event.currentTarget).get(
                      "reference",
                    );
                    if (
                      typeof value === "string" &&
                      /^[a-f\d]{8}-[a-f\d]{4}-[a-f\d]{4}-[a-f\d]{4}-[a-f\d]{12}$/i.test(
                        value,
                      )
                    )
                      void refresh({ key: data.key, target: value });
                  }}
                >
                  <label>
                    Organization reference
                    <input
                      name="reference"
                      required
                      autoComplete="off"
                      spellCheck={false}
                      maxLength={36}
                      pattern="[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}"
                      title="Enter a UUID with hyphens"
                    />
                  </label>
                  <button>Check organization</button>
                </form>
                {tenant &&
                  (typeof tenant === "string" ? (
                    <p role="alert">
                      {tenant === "denied"
                        ? "Organization access is unavailable."
                        : "The organization could not be verified."}
                    </p>
                  ) : (
                    <div aria-live="polite">
                      <h3>{tenant.display_name}</h3>
                      <dl>
                        <div>
                          <dt>Lifecycle status</dt>
                          <dd>{tenant.status}</dd>
                        </div>
                        <div>
                          <dt>Technical condition</dt>
                          <dd>{tenant.technical_condition}</dd>
                        </div>
                      </dl>
                    </div>
                  ))}
              </section>
            )}
          </div>
          {granted && (
            <section aria-labelledby="ops-guides">
              <h2 id="ops-guides">Runbooks</h2>
              {typeof status === "object" && (
                <details>
                  <summary>Check a service interruption</summary>
                  <p>
                    Refresh status and identify which dependency is unavailable.
                    Ask the environment owner to verify the latest readiness
                    check. Report the affected service and observation time
                    without customer information. Leave unknown states open
                    until verified.
                  </p>
                </details>
              )}
              {typeof queue === "object" && (
                <details>
                  <summary>Review a restore</summary>
                  <p>
                    Keep access restricted during recovery. Ask the platform
                    owner to reconcile permissions and review quarantined
                    grants. Refresh the incident and resolve it only when the
                    check clears. Verify service health independently.
                  </p>
                </details>
              )}
            </section>
          )}
        </>
      )}
    </main>
  );
}
