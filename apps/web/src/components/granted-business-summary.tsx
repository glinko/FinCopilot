"use client";
import Link from "next/link";
import { useCallback } from "react";
import { useTenant } from "./tenant-provider";
import { useDashboardRead } from "./use-dashboard-read";
import { usePresentationProof } from "./presentation-provider";
import { readRecipientDashboard } from "@/lib/context-dashboard";
import { tenantQueryKey, type TenantScope } from "@/lib/tenant-controller";
import { WorkspaceError } from "@/lib/workspaces";
import { exactMoney } from "@/lib/financial";
import type { BusinessProjection } from "@/lib/business-shares";
import "./context-dashboard.css";
import { UnderstandRecipientChart } from "./understand-recipient";

/** This consumer has no Owner source/account/balance/category read path. */
export function GrantedBusinessSummary({
  tenant,
  businessId,
  rows,
  onAccessLost,
}: {
  tenant: TenantScope;
  businessId: string;
  rows: BusinessProjection[];
  onAccessLost: () => void;
}) {
  const { controller } = useTenant();
  const selection = JSON.stringify(rows.map((row) => row.id));
  const proof = JSON.stringify([
    tenantQueryKey(tenant, "granted-summary"),
    businessId,
    rows,
  ]);
  const current = useCallback(() => {
    const snapshot = controller.getSnapshot();
    return (
      snapshot.status === "ready" &&
      snapshot.scope !== null &&
      JSON.stringify(tenantQueryKey(snapshot.scope, "granted-summary")) ===
        JSON.stringify(tenantQueryKey(tenant, "granted-summary"))
    );
  }, [controller, tenant]);
  const read = useCallback(
    async (signal: AbortSignal) => {
      try {
        return await readRecipientDashboard(
          tenant,
          businessId,
          JSON.parse(selection),
          signal,
        );
      } catch (error) {
        if (
          !signal.aborted &&
          current() &&
          error instanceof WorkspaceError &&
          [401, 403, 404].includes(error.status)
        )
          onAccessLost();
        throw error;
      }
    },
    [tenant, businessId, selection, onAccessLost, current],
  );
  const result = useDashboardRead(proof, read, current, rows.length > 0);
  const data = result.data?.data;
  usePresentationProof(() =>
    current() && !result.busy && !result.error
      ? JSON.stringify([proof, result.data])
      : rows.length === 0 && current()
        ? proof
        : null,
  );
  return (
    <section
      className="granted-business-summary"
      aria-labelledby="granted-business-title"
      aria-busy={rows.length > 0 && result.busy}
    >
      <h2 id="granted-business-title">Granted business activity</h2>
      <p>Selected granted portions on this page. This is a partial view.</p>
      {!rows.length ? (
        <p>
          No currently granted portions on this page. This does not establish
          whole-business spending.
        </p>
      ) : (
        <>
          {result.busy && !data && (
            <p role="status">Checking current contributions and grants…</p>
          )}
          {result.error && (
            <p role="alert">
              Granted totals are unavailable. {result.error}{" "}
              <button onClick={result.refresh}>Retry granted totals</button>
            </p>
          )}
          {data?.status === "withheld" && (
            <div className="context-status" role="status">
              <h3>Granted total withheld</h3>
              <p>
                {data.reason === "unproven_overlap"
                  ? "Overlapping portions need verified contribution evidence before a total can be shown."
                  : "Current contribution evidence could not be verified. No total is shown."}
              </p>
            </div>
          )}
          {data?.status === "ready" && (
            <>
              <UnderstandRecipientChart key={data.revision} data={data} />
              <h3>Granted expense portions</h3>
              <div className="granted-totals">
                {data.totals.map((total) => (
                  <article
                    aria-label={`Granted portions · ${total.currency}`}
                    key={total.currency}
                  >
                    <h4>{total.currency}</h4>
                    <p className="today-money">
                      {exactMoney(
                        total.amount_minor,
                        total.currency,
                        total.currency_exponent,
                      )}
                    </p>
                    <p>
                      {total.count} verified contribution
                      {total.count === 1 ? "" : "s"}
                    </p>
                  </article>
                ))}
              </div>
              <p className="small-note">
                Verified duplicates are counted once. Uncertain overlap
                withholds totals. The summary does not establish complete bank
                history or tax deductibility.
              </p>
              <div className="context-table-wrap">
                <table>
                  <caption>Granted activity by date and merchant</caption>
                  <thead>
                    <tr>
                      <th scope="col">Date</th>
                      <th scope="col">Merchant</th>
                      <th scope="col">Granted amount</th>
                      <th scope="col">Contributions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.groups.map((group, index) => (
                      <tr key={`${group.currency}:${group.date}:${index}`}>
                        <th scope="row">{group.date}</th>
                        <td>{group.merchant ?? "Unknown merchant"}</td>
                        <td>
                          {exactMoney(
                            group.amount_minor,
                            group.currency,
                            group.currency_exponent,
                          )}
                        </td>
                        <td>{group.count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <details>
                <summary>View permitted contribution evidence</summary>
                <p>
                  These entries use the same current selection and revision as
                  this summary. Each link rechecks its grant.
                </p>
                <ul>
                  {data.items.map((item) => (
                    <li key={item.id}>
                      <Link href={`/business-shares/${item.id}`}>
                        {item.date} · {item.merchant ?? "Unknown merchant"} ·{" "}
                        {exactMoney(
                          item.amount_minor,
                          item.currency,
                          item.currency_exponent,
                        )}
                      </Link>
                    </li>
                  ))}
                </ul>
              </details>
            </>
          )}
        </>
      )}
    </section>
  );
}
