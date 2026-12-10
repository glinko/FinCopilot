"use client";

import { useEffect, useRef, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { checkResponse, csrfHeaders, workspaceApi } from "@/lib/workspaces";
import { usePresentationDraft } from "./presentation-provider";

type Designation = components["schemas"]["DesignationWrite"]["designation"];
type Current = components["schemas"]["DesignationView"];
type Result = components["schemas"]["DiscoveryResult"];

export function AccountDesignation({ accountId }: { accountId: string }) {
  const { items, tenantScope, isCurrent } = useWorkspaces();
  const [loaded, setLoaded] = useState(false);
  const [revision, setRevision] = useState(0);
  const [designation, setDesignation] = useState<Designation>("unknown");
  const [target, setTarget] = useState("");
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState("");
  const control = useRef<AbortController | null>(null);
  const confirmed = useRef<{ designation: Designation; target: string } | null>(
    null,
  );
  usePresentationDraft({
    label: "Account usage",
    dirty: () =>
      loaded &&
      !!confirmed.current &&
      (designation !== confirmed.current.designation ||
        target !== confirmed.current.target),
    proof: () =>
      isCurrent() && loaded
        ? JSON.stringify([tenantScope, accountId, revision])
        : null,
    save: () => run(true),
    discard: () => {
      if (confirmed.current) {
        setDesignation(confirmed.current.designation);
        setTarget(confirmed.current.target);
        setMessage("");
      }
    },
  });
  useEffect(() => () => control.current?.abort(), []);
  function apply(value: Current | null) {
    if (
      value &&
      (value.account_id !== accountId || value.tenant_id !== tenantScope.tenant)
    )
      throw new Error("Account scope changed");
    setRevision(value?.revision ?? 0);
    setDesignation(value?.designation ?? "unknown");
    setTarget(value?.target_workspace_id ?? "");
    confirmed.current = {
      designation: value?.designation ?? "unknown",
      target: value?.target_workspace_id ?? "",
    };
    setLoaded(true);
  }
  async function run(save: boolean): Promise<boolean> {
    if (working || !isCurrent()) return false;
    if (
      save &&
      (designation === "business" || designation === "household") &&
      !items.some(
        (item) =>
          item.id === target &&
          item.role === "Owner" &&
          item.type === designation,
      )
    ) {
      setMessage(
        "Choose an owned target workspace before saving account usage.",
      );
      return false;
    }
    const request = new AbortController();
    control.current = request;
    setWorking(true);
    setMessage("");
    try {
      const signal = AbortSignal.any([
        request.signal,
        AbortSignal.timeout(10000),
      ]);
      const options = { params: { path: { account_id: accountId } }, signal };
      const result = save
        ? await workspaceApi(tenantScope).POST(
            "/api/v1/accounts/{account_id}/designation",
            {
              ...options,
              headers: await csrfHeaders(tenantScope),
              body: {
                expected_revision: revision,
                designation,
                target_workspace_id:
                  designation === "business" || designation === "household"
                    ? target
                    : null,
              },
            },
          )
        : await workspaceApi(tenantScope).GET(
            "/api/v1/accounts/{account_id}/designation",
            {
              ...options,
              cache: "no-store",
            },
          );
      if (!result.response.ok) checkResponse(result.response.status);
      if (save && !result.data)
        throw new Error("Account usage save unconfirmed");
      if (request.signal.aborted || !isCurrent()) return false;
      apply(result.data ?? null);
      if (save)
        setMessage(
          "Account usage saved. Ownership and access permissions are unchanged.",
        );
      return true;
    } catch {
      if (!request.signal.aborted && isCurrent()) {
        setLoaded(false);
        setMessage(
          "Account setup could not be confirmed. Reload its current usage before retrying.",
        );
      }
      return false;
    } finally {
      if (!request.signal.aborted && isCurrent()) setWorking(false);
    }
  }
  const needsTarget = designation === "business" || designation === "household";
  const targets = items.filter(
    (item) => item.role === "Owner" && item.type === designation,
  );
  return (
    <fieldset disabled={working}>
      <legend>Account usage</legend>
      <p>
        Usage is separate from legal ownership, transaction purpose and access.
        Selecting a workspace grants no access to its members.
      </p>
      {!loaded ? (
        <button type="button" onClick={() => void run(false)}>
          Edit account usage
        </button>
      ) : (
        <>
          <label>
            Usage{" "}
            <select
              value={designation}
              onChange={(event) => {
                setDesignation(event.target.value as Designation);
                setTarget("");
              }}
            >
              <option value="unknown">Unknown</option>
              <option value="personal">Personal</option>
              <option value="household">Household</option>
              <option value="business">Business</option>
              <option value="mixed">Mixed use</option>
            </select>
          </label>
          {needsTarget && (
            <label>
              Target workspace{" "}
              <select
                value={target}
                onChange={(event) => setTarget(event.target.value)}
              >
                <option value="">Select an owned workspace</option>
                {targets.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          <button
            type="button"
            disabled={needsTarget && !target}
            onClick={() => void run(true)}
          >
            Save account usage
          </button>
        </>
      )}
      {message && <p role="status">{message}</p>}
    </fieldset>
  );
}

export function AccountDiscovery({
  attemptId,
  issuer,
  nonce,
}: {
  attemptId: string;
  issuer: "mock" | "quiltt";
  nonce: string;
}) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [result, setResult] = useState<Result | null>(null);
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState("");
  const control = useRef<AbortController | null>(null);
  useEffect(() => () => control.current?.abort(), []);
  async function run() {
    if (working || !isCurrent()) return;
    const request = new AbortController();
    control.current = request;
    setWorking(true);
    setMessage("");
    try {
      const response = await workspaceApi(tenantScope).POST(
        "/api/v1/account-discovery/{attempt_id}",
        {
          headers: await csrfHeaders(tenantScope),
          params: { path: { attempt_id: attemptId } },
          body: { issuer, nonce },
          signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
        },
      );
      if (!response.data) checkResponse(response.response.status);
      if (request.signal.aborted || !isCurrent()) return;
      setResult(response.data!);
      setMessage(
        "Verified account inventory processed. Balances and transactions have not been imported.",
      );
    } catch {
      if (!request.signal.aborted && isCurrent())
        setMessage(
          "Account discovery is unconfirmed. Retry the same verified attempt before it expires.",
        );
    } finally {
      if (!request.signal.aborted && isCurrent()) setWorking(false);
    }
  }
  return (
    <section aria-label="Verified account setup">
      {!result && (
        <button type="button" disabled={working} onClick={() => void run()}>
          Set up verified accounts
        </button>
      )}
      {message && <p role="status">{message}</p>}
      {result?.items.map((item, index) => (
        <div key={item.stage_id}>
          <h3>Connected account {index + 1}</h3>
          {item.account_id ? (
            <AccountDesignation accountId={item.account_id} />
          ) : (
            <p>
              Needs review: currency metadata is missing or unsupported. No
              currency or financial values were assumed.
            </p>
          )}
        </div>
      ))}
    </section>
  );
}
