"use client";
import { useState, useRef, useEffect } from "react";
import type { components } from "@fincopilot/api-client";
import { useTenant } from "@/components/tenant-provider";
import { type TenantScope } from "@/lib/tenant-controller";
import { workspaceApi, csrfHeaders } from "@/lib/workspaces";
import { exactMoney } from "@/lib/financial";

type Schema = components["schemas"];
type Query = Schema["StaffReadQuery"];
type Row = Schema["StaffRecord"];
type Page = Schema["StaffReadPage"];
type Kind = Query["kind"];

const choices = {
  accounts: {
    label: "Account label",
    account_type: "Type",
    currency: "Currency",
    current: "Current balance",
    available: "Available balance",
    observed_at: "Observed at",
  },
  transactions: {
    merchant: "Merchant",
    date: "Date",
    amount_minor: "Amount",
    status: "Status",
  },
} as const;
function money(value: Schema["MoneyValue"] | undefined | null) {
  return value &&
    /^-?\d+$/.test(value.amount_minor) &&
    value.currency_exponent === 2 &&
    ["USD", "EUR"].includes(value.currency)
    ? exactMoney(value.amount_minor, value.currency, value.currency_exponent)
    : "Unavailable";
}
function describe(row: Row, key: string) {
  switch (key) {
    case "amount_minor":
      return money(
        row.amount_minor && row.currency && row.currency_exponent === 2
          ? {
              amount_minor: row.amount_minor,
              currency: row.currency,
              currency_exponent: row.currency_exponent,
            }
          : null,
      );
    case "current":
    case "available":
      return money(row[key]);
    case "label":
    case "date":
    case "status":
    case "merchant":
    case "account_type":
    case "currency":
    case "observed_at":
      return row[key] || "Unavailable";
  }
}
function Result({ item, query }: { item: Row; query: Query }) {
  return (
    <li>
      <dl>
        {Object.entries(choices[query.kind])
          .filter(([key]) => query.fields.includes(key))
          .map(([key, label]) => (
            <div key={key}>
              <dt>{label}</dt>
              <dd>{describe(item, key)}</dd>
            </div>
          ))}
      </dl>
      <details>
        <summary>Record references</summary>
        <p>Customer · {item.customer_id}</p>
        <p>
          Account · {query.kind === "transactions" ? item.account_id : item.id}
        </p>
        {query.kind === "transactions" && <p>Transaction · {item.id}</p>}
      </details>
    </li>
  );
}
const uuid =
  "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}";
export function Records({ scope, kind }: { scope: TenantScope; kind: Kind }) {
  const { controller } = useTenant();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ query: Query; page: Page } | null>(
    null,
  );
  const current = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const accounts = kind === "accounts";
  function reset() {
    current.current?.abort();
    current.current = null;
    setResult(null);
    setBusy(false);
    setMessage("");
  }
  useEffect(() => {
    if (!result) return;
    const timer = setTimeout(() => {
      setResult(null);
      setMessage("Results expired. Search again to verify access.");
    }, 30000);
    return () => clearTimeout(timer);
  }, [result]);
  useEffect(() => () => current.current?.abort(), []);
  async function load(query: Query) {
    reset();
    const ticket = new AbortController();
    current.current = ticket;
    const live = () => !ticket.signal.aborted && controller.accepts(scope);
    if (!live()) return;
    setBusy(true);
    try {
      const signal = AbortSignal.any([
        ticket.signal,
        AbortSignal.timeout(15000),
      ]);
      const headers = await csrfHeaders(scope);
      if (!live()) return;
      const { data, response } = await workspaceApi(scope).POST(
        accounts
          ? "/api/v1/staff-analysis/accounts/query"
          : "/api/v1/staff-analysis/transactions/query",
        { body: query, headers, signal, cache: "no-store" },
      );
      if (!live()) return;
      if ([401, 403, 404].includes(response.status)) {
        setMessage(
          "Access could not be verified for this selection. Check the organization and authorized scope.",
        );
        return;
      }
      if (
        !data ||
        data.coverage !== "authorized_selected_scope" ||
        data.purpose !== "customer_financial_analysis" ||
        data.statistics.length ||
        !data.revision ||
        data.items.length > query.limit ||
        !Number.isSafeInteger(data.total_count) ||
        data.total_count < data.items.length ||
        data.items.some(
          (row) =>
            (query.customer_id && row.customer_id !== query.customer_id) ||
            (query.account_id &&
              (accounts ? row.id : row.account_id) !== query.account_id) ||
            (accounts ? !!row.account_id : !row.account_id),
        )
      )
        throw new Error("Invalid scope");
      setResult({ page: data, query });
    } catch {
      if (live())
        setMessage("Records are unavailable. Check access and try again.");
    } finally {
      if (live()) {
        setBusy(false);
        heading.current?.focus();
      }
    }
  }

  return (
    <>
      <h1>{accounts ? "Account review" : "Transaction analysis"}</h1>
      <p>
        Identified customer data for financial analysis. Each search checks your
        role, customer agreement, source permissions and selected fields.
        Results clear after 30 seconds.
      </p>
      <form
        autoComplete="off"
        onChange={reset}
        onSubmit={(event) => {
          event.preventDefault();
          reset();
          const form = new FormData(event.currentTarget);
          const field = (key: string) => String(form.get(key) ?? "").trim();
          const fields = form.getAll("fields").map(String);
          if (fields.includes("amount_minor"))
            fields.push("currency", "currency_exponent");
          const start = field("start"),
            end_exclusive = field("end");
          const search = field("search");
          if (
            !fields.length ||
            end_exclusive <= start ||
            Date.parse(end_exclusive) - Date.parse(start) > 3660 * 86400000
          ) {
            setMessage(
              "Select at least one field and a period of 1 to 3,660 days.",
            );
            return;
          }
          if (search && !fields.includes(accounts ? "label" : "merchant")) {
            setMessage("Select the search field under Requested fields.");
            return;
          }
          void load({
            kind,
            start,
            end_exclusive,
            fields,
            search: search || null,
            account_id: field("account").toLowerCase() || null,
            customer_id: field("customer").toLowerCase() || null,
            limit: 25,
            offset: 0,
          });
        }}
      >
        <div className="staff-filters">
          <label>
            From
            <input type="date" name="start" required />
          </label>
          <label>
            Before
            <input type="date" name="end" required />
          </label>
          <label>
            {accounts ? "Account label" : "Merchant"}
            <input name="search" maxLength={100} type="search" />
          </label>
        </div>
        <details>
          <summary>Customer and account filters</summary>
          <div className="staff-filters">
            <label>
              Customer reference
              <input name="customer" pattern={uuid} maxLength={36} />
            </label>
            <label>
              Account reference
              <input name="account" pattern={uuid} maxLength={36} />
            </label>
          </div>
        </details>
        <fieldset>
          <legend>Requested fields</legend>
          <div>
            {Object.entries(choices[kind]).map(([key, label]) => (
              <label key={key}>
                <input
                  type="checkbox"
                  name="fields"
                  value={key}
                  defaultChecked
                />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
        <button disabled={busy} type="submit">
          Search {kind}
        </button>
      </form>
      <h2 ref={heading} tabIndex={-1}>
        Results
      </h2>
      <div role="status">
        {busy ? "Verifying access and loading records…" : message}
      </div>
      {result && (
        <>
          {result.page.items.length === 0 ? (
            <p>
              No matching records in the authorized selection. Try a shorter
              period or fewer fields.
            </p>
          ) : (
            <>
              <p>
                {result.query.offset + 1}–
                {result.query.offset + result.page.items.length} of{" "}
                {result.page.total_count} authorized matches
              </p>
              {accounts && (
                <p>
                  Balances are observations in the selected UTC period. They do
                  not establish ownership, usage or spendable funds.
                </p>
              )}
              <ul>
                {result.page.items.map((item) => (
                  <Result key={item.id} item={item} query={result.query} />
                ))}
              </ul>
            </>
          )}
          {result.query.offset > 0 && (
            <button
              onClick={() =>
                void load({
                  ...result.query,
                  offset: Math.max(0, result.query.offset - result.query.limit),
                })
              }
            >
              Previous page
            </button>
          )}
          {result.page.next_offset !== null &&
            (result.page.next_offset > 10000 ? (
              <p>Narrow your filters to see more results.</p>
            ) : (
              <button
                onClick={() =>
                  void load({
                    ...result.query,
                    offset: result.page.next_offset!,
                  })
                }
              >
                Next page
              </button>
            ))}
        </>
      )}
    </>
  );
}
