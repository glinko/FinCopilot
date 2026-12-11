"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "./workspace-provider";
import { workspaceApi, checkResponse, WorkspaceError } from "@/lib/workspaces";
import { financialQuery } from "@/lib/financial";

export function FinancialQuality({ onDenied }: { onDenied?: () => void }) {
  const { tenantScope, scope, status } = useWorkspaces();
  if (status !== "ready" || !scope) return null;
  return (
    <ScopedQuality
      key={JSON.stringify([tenantScope, scope])}
      onDenied={onDenied}
    />
  );
}
function ScopedQuality({ onDenied }: { onDenied?: () => void }) {
  const { tenantScope, scope, isCurrent } = useWorkspaces();
  const [result, setResult] = useState<
    components["schemas"]["QualityEvaluation"] | null
  >(null);
  const [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const denied = useRef(onDenied);
  useLayoutEffect(() => {
    denied.current = onDenied;
  });
  useEffect(() => () => pending.current?.abort(), []);
  return (
    <section
      className="panel financial-quality"
      aria-label="Local data quality"
    >
      <h2>Local data quality</h2>
      <p>
        Choose a period and maximum ages for this evaluation. These are explicit
        evaluation inputs, not a bank update guarantee or adopted product
        policy. Missing coverage and source timestamps remain unknown.
      </p>
      <form
        onSubmit={async (event) => {
          event.preventDefault();
          if (!isCurrent() || busy) return;
          pending.current?.abort();
          const abort = new AbortController();
          pending.current = abort;
          const form = new FormData(event.currentTarget);
          setBusy(true);
          setResult(null);
          setMessage("");
          try {
            const response = await workspaceApi(tenantScope).GET(
              "/api/v1/financial/data-quality",
              {
                cache: "no-store",
                signal: AbortSignal.any([
                  abort.signal,
                  AbortSignal.timeout(20000),
                ]),
                params: {
                  query: {
                    ...financialQuery(scope!),
                    start: String(form.get("start")),
                    end: String(form.get("end")),
                    balance_max_age_hours: Number(form.get("balance_age")),
                    transaction_max_age_hours: Number(
                      form.get("transaction_age"),
                    ),
                    capability: String(form.get("capability")) as
                      | "account_overview"
                      | "spending_breakdown"
                      | "business_expense_review",
                  },
                },
              },
            );
            if (!response.data) checkResponse(response.response.status);
            if (response.data!.tenant_id !== tenantScope.tenant)
              throw new WorkspaceError(404);
            if (!abort.signal.aborted && isCurrent()) setResult(response.data!);
          } catch (error) {
            if (!abort.signal.aborted && isCurrent()) {
              if (
                error instanceof WorkspaceError &&
                [401, 403, 404].includes(error.status)
              )
                denied.current?.();
              setMessage(
                "Quality evaluation unavailable. Check period, inputs and permissions.",
              );
            }
          } finally {
            if (!abort.signal.aborted && isCurrent()) setBusy(false);
          }
        }}
      >
        <fieldset disabled={busy}>
          <legend>Evaluation inputs</legend>
          <label>
            Quality period from
            <input name="start" type="date" required />
          </label>
          <label>
            Quality period through
            <input name="end" type="date" required />
          </label>
          <label>
            Maximum balance age in hours
            <input
              name="balance_age"
              type="number"
              required
              min={1}
              max={8784}
            />
          </label>
          <label>
            Maximum source sync age in hours
            <input
              name="transaction_age"
              type="number"
              required
              min={1}
              max={8784}
            />
          </label>
          <label>
            Readiness capability
            <select name="capability">
              <option value="account_overview">Account overview</option>
              <option value="spending_breakdown">Spending breakdown</option>
              <option value="business_expense_review">
                Business expense review
              </option>
            </select>
          </label>
          <button type="submit">Evaluate local data</button>
        </fieldset>
      </form>
      {busy && <p role="status">Evaluating bounded local evidence…</p>}
      {message && <p role="alert">{message}</p>}
      {result && (
        <div role="status">
          <p>
            Readiness: {result.status}. Evaluated: {result.evaluated_at}. Rule:{" "}
            {result.rule_version}.
          </p>
          <p>
            Accounts truncated: {String(result.accounts_truncated)}; records
            truncated: {String(result.records_truncated)}.{" "}
            {result.warnings.join(", ")}
          </p>
          {result.groups.map((group) => (
            <section key={`${group.currency}:${group.exponent}`}>
              <h3>
                {group.currency}: {group.status}
              </h3>
              <p>
                Period: {group.start}–{group.end}. Policy:{" "}
                {group.policy_version}. Missing:{" "}
                {group.missing_requirements.join(", ") ||
                  "None identified in this sample"}
                .
              </p>
              <ul>
                {group.dimensions.map((d) => (
                  <li key={d.name}>
                    {d.name}: {d.status} {d.reasons.join(", ")}
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </section>
  );
}
