"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useWorkspaces } from "./workspace-provider";
import { exactMoney } from "@/lib/financial";
import {
  confirmManual,
  createManual,
  manualAccounts,
  previewManual,
  type CsvMapping,
  type CsvPreview,
  type CsvRequest,
  type ManualAccount,
} from "@/lib/manual-import";

const MAX_BYTES = 131072;

export function ManualImport() {
  const { tenantScope, scope, status } = useWorkspaces();
  if (
    status !== "ready" ||
    !scope ||
    scope.mode !== "workspace" ||
    scope.workspace_ids.length !== 1
  )
    return (
      <p role="status">Select one owned workspace to use a manual source.</p>
    );
  return (
    <ScopedManual
      key={JSON.stringify([tenantScope, scope])}
      workspace={scope.workspace_ids[0]}
    />
  );
}

function ScopedManual({ workspace }: { workspace: string }) {
  const { tenantScope, isCurrent } = useWorkspaces();
  const [accounts, setAccounts] = useState<ManualAccount[]>([]);
  const [account, setAccount] = useState("");
  const [name, setName] = useState("");
  const [currency, setCurrency] = useState<"USD" | "EUR">("USD");
  const [accountType, setAccountType] = useState<
    "checking" | "savings" | "credit_card" | "loan" | "other"
  >("other");
  const [content, setContent] = useState("");
  const [sign, setSign] = useState<CsvMapping["sign"] | "">("");
  const [mapping, setMapping] = useState<Omit<CsvMapping, "sign">>({
    delimiter: ",",
    date_format: "%Y-%m-%d",
    decimal_separator: ".",
    date_column: "date",
    description_column: "description",
    amount_column: "amount",
    currency_column: null,
    source_id_column: null,
  });
  const [preview, setPreview] = useState<CsvPreview | null>(null);
  const [acknowledged, setAcknowledged] = useState(false);
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState("");
  const controller = useRef<AbortController | null>(null);
  const file = useRef<HTMLInputElement | null>(null);
  const version = useRef(0);
  const accountsRevision = useRef(0);
  const creation = useRef<string | null>(null);
  const confirmation = useRef<string | null>(null);
  const invalidatePending = useCallback(() => {
    version.current++;
  }, []);
  useEffect(() => {
    const abort = new AbortController();
    const revision = accountsRevision.current;
    manualAccounts(tenantScope, workspace, abort.signal)
      .then((rows) => {
        if (
          !abort.signal.aborted &&
          isCurrent() &&
          accountsRevision.current === revision
        ) {
          setAccounts(rows);
          setAccount(rows[0]?.id ?? "");
        }
      })
      .catch(() => {
        if (
          !abort.signal.aborted &&
          isCurrent() &&
          accountsRevision.current === revision
        )
          setMessage(
            "Manual accounts are unavailable. Check workspace permissions and financial-data consent.",
          );
      });
    return () => {
      abort.abort();
      controller.current?.abort();
      invalidatePending();
    };
  }, [tenantScope, workspace, isCurrent, invalidatePending]);

  function changed() {
    version.current++;
    setPreview(null);
    setAcknowledged(false);
    confirmation.current = null;
    setMessage("");
  }
  function clear() {
    const submitted = working;
    controller.current?.abort();
    changed();
    setContent("");
    setWorking(false);
    if (file.current) file.current.value = "";
    setMessage(
      submitted
        ? "Draft cleared. A submitted import may have completed; review the account before another import."
        : "Draft cleared. No temporary upload was stored.",
    );
  }
  async function run(kind: "create" | "preview" | "confirm") {
    if (working || !isCurrent()) return;
    const abort = new AbortController(),
      current = version.current;
    controller.current = abort;
    setWorking(true);
    setMessage("");
    const signal = AbortSignal.any([abort.signal, AbortSignal.timeout(20000)]);
    try {
      if (kind === "create") {
        creation.current ??= crypto.randomUUID();
        const row = await createManual(
          tenantScope,
          {
            workspace_id: workspace,
            request_id: creation.current,
            name,
            currency,
            account_type: accountType,
            ownership: "unknown",
            usage: "unknown",
          },
          signal,
        );
        if (abort.signal.aborted || !isCurrent() || version.current !== current)
          return;
        // A previous list snapshot cannot replace a source just created here.
        accountsRevision.current++;
        changed();
        setAccounts((rows) => [
          ...rows.filter((value) => value.id !== row.id),
          row,
        ]);
        setAccount(row.id);
        setName("");
        creation.current = null;
        setMessage(
          "Manual source created. Its balance and bank history remain unknown.",
        );
      } else {
        if (
          !sign ||
          !account ||
          !content ||
          new TextEncoder().encode(content).length > MAX_BYTES
        )
          throw new Error("Invalid CSV draft");
        const body: CsvRequest = {
          account_id: account,
          csv_text: content,
          mapping: { ...mapping, sign },
        };
        if (kind === "preview") {
          const value = await previewManual(tenantScope, body, signal);
          if (
            abort.signal.aborted ||
            !isCurrent() ||
            version.current !== current
          )
            return;
          confirmation.current = crypto.randomUUID();
          setPreview(value);
          setAcknowledged(false);
          setMessage(
            value.issues.length
              ? "Resolve the listed validation issues before importing."
              : "Review every row. The preview has not imported transactions.",
          );
        } else {
          if (
            !preview ||
            preview.issues.length ||
            !confirmation.current ||
            (preview.requires_acknowledgment.length > 0 && !acknowledged)
          )
            return;
          const value = await confirmManual(
            tenantScope,
            {
              ...body,
              request_id: confirmation.current,
              preview_digest: preview.digest,
              confirmed: true,
              acknowledged_rows: acknowledged
                ? preview.requires_acknowledgment
                : [],
            },
            signal,
          );
          if (
            abort.signal.aborted ||
            !isCurrent() ||
            version.current !== current
          )
            return;
          changed();
          setContent("");
          if (file.current) file.current.value = "";
          setMessage(
            `Import confirmed: ${value.created} new transactions, ${value.unchanged} already imported. Your temporary draft was cleared.`,
          );
        }
      }
    } catch {
      if (!abort.signal.aborted && isCurrent() && version.current === current)
        setMessage(
          kind === "confirm"
            ? "Import is unconfirmed. Keep this draft and retry the same confirmation, or review current data if the preview changed."
            : "Request could not be confirmed. Check the format, current Owner permissions and financial-data consent.",
        );
    } finally {
      if (!abort.signal.aborted && isCurrent()) setWorking(false);
    }
  }
  return (
    <section aria-label="Manual accounts and CSV import">
      <h1>Manual accounts and CSV import</h1>
      <p>
        Synthetic data only. Manual source facts stay separate from
        bank-provider records. Importing transactions does not establish a
        balance or complete bank history.
      </p>
      <p>
        Use only date, description, amount, optional currency and transaction
        ID. Do not upload credentials, SSN, bank/card numbers or other sensitive
        fields.
      </p>
      <p>
        <Link href="/settings/privacy">Review financial-data consent</Link>
        {" · "}
        <Link href="/accounts">Accounts</Link>
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void run("create");
        }}
      >
        <fieldset disabled={working}>
          <legend>Create a manual account</legend>
          <label>
            Account name
            <input
              required
              maxLength={100}
              value={name}
              onChange={(event) => {
                setName(event.target.value);
                creation.current = null;
              }}
            />
          </label>
          <label>
            Account currency
            <select
              value={currency}
              onChange={(event) => {
                setCurrency(event.target.value as "USD" | "EUR");
                creation.current = null;
              }}
            >
              <option>USD</option>
              <option>EUR</option>
            </select>
          </label>
          <label>
            Account type
            <select
              value={accountType}
              onChange={(event) => {
                setAccountType(event.target.value as typeof accountType);
                creation.current = null;
              }}
            >
              <option value="other">Other / unspecified</option>
              <option value="checking">Checking</option>
              <option value="savings">Savings</option>
              <option value="credit_card">Credit card</option>
              <option value="loan">Loan</option>
            </select>
          </label>
          <button type="submit" disabled={!name.trim()}>
            Create manual account
          </button>
        </fieldset>
      </form>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void run("preview");
        }}
      >
        <fieldset disabled={working}>
          <legend>Upload and map a CSV</legend>
          <label>
            Manual account
            <select
              required
              value={account}
              onChange={(event) => {
                changed();
                setAccount(event.target.value);
              }}
            >
              <option value="">Select a manual account</option>
              {accounts.map((row) => (
                <option key={row.id} value={row.id}>
                  {row.name} ({row.currency})
                </option>
              ))}
            </select>
          </label>
          <label>
            CSV file
            <input
              ref={file}
              type="file"
              accept=".csv,text/csv"
              onChange={async (event) => {
                changed();
                const selected = event.target.files?.[0],
                  current = version.current;
                setContent("");
                if (!selected) return;
                if (selected.size > MAX_BYTES) {
                  setMessage("CSV exceeds the 128 KiB limit.");
                  return;
                }
                try {
                  const value = new TextDecoder("utf-8", {
                    fatal: true,
                  }).decode(await selected.arrayBuffer());
                  if (version.current === current && isCurrent())
                    setContent(value);
                } catch {
                  if (version.current === current && isCurrent())
                    setMessage(
                      "The CSV file could not be read. No upload was stored.",
                    );
                }
              }}
            />
          </label>
          <label>
            CSV draft
            <textarea
              aria-label="CSV draft"
              maxLength={MAX_BYTES}
              value={content}
              onChange={(event) => {
                changed();
                setContent(event.target.value);
              }}
            />
          </label>
          <p>
            Up to 100 rows and 20 columns. No rounding, thousands separators or
            automatic date/sign guessing. CSV text stays in memory and is
            cleared on cancel or successful import.
          </p>
          <label>
            Delimiter
            <select
              value={mapping.delimiter}
              onChange={(event) => {
                changed();
                setMapping({
                  ...mapping,
                  delimiter: event.target.value as CsvMapping["delimiter"],
                });
              }}
            >
              <option value=",">Comma</option>
              <option value=";">Semicolon</option>
              <option value={"\t"}>Tab</option>
            </select>
          </label>
          <label>
            Date format
            <select
              value={mapping.date_format}
              onChange={(event) => {
                changed();
                setMapping({
                  ...mapping,
                  date_format: event.target.value as CsvMapping["date_format"],
                });
              }}
            >
              <option value="%Y-%m-%d">YYYY-MM-DD</option>
              <option value="%m/%d/%Y">MM/DD/YYYY</option>
              <option value="%d/%m/%Y">DD/MM/YYYY</option>
            </select>
          </label>
          <label>
            Decimal separator
            <select
              value={mapping.decimal_separator}
              onChange={(event) => {
                changed();
                setMapping({
                  ...mapping,
                  decimal_separator: event.target
                    .value as CsvMapping["decimal_separator"],
                });
              }}
            >
              <option value=".">Dot</option>
              <option value=",">Comma</option>
            </select>
          </label>
          <label>
            Amount sign convention
            <select
              required
              value={sign}
              onChange={(event) => {
                changed();
                setSign(event.target.value as CsvMapping["sign"]);
              }}
            >
              <option value="">Choose explicitly</option>
              <option value="debit_negative">Spending is negative</option>
              <option value="debit_positive">Spending is positive</option>
            </select>
          </label>
          {(
            [
              "date_column",
              "description_column",
              "amount_column",
              "currency_column",
              "source_id_column",
            ] as const
          ).map((column) => (
            <label key={column}>
              {column.replaceAll("_", " ")}
              <input
                required={
                  !(
                    ["currency_column", "source_id_column"] as string[]
                  ).includes(column)
                }
                maxLength={64}
                value={mapping[column] ?? ""}
                onChange={(event) => {
                  changed();
                  setMapping({
                    ...mapping,
                    [column]: event.target.value || null,
                  });
                }}
              />
            </label>
          ))}
          <button type="submit" disabled={!account || !content || !sign}>
            Preview CSV
          </button>
        </fieldset>
      </form>
      {preview && (
        <section aria-label="Import preview">
          <h2>Preview: manual source</h2>
          <ul>
            {preview.issues.map((issue, index) => (
              <li key={index}>
                Row {issue.row ?? "file"}: {issue.reason.replaceAll("_", " ")}
              </li>
            ))}
          </ul>
          <table>
            <thead>
              <tr>
                <th>Row</th>
                <th>Date</th>
                <th>Description</th>
                <th>Amount</th>
                <th>Review</th>
              </tr>
            </thead>
            <tbody>
              {preview.rows.map((row) => (
                <tr key={row.row}>
                  <td>{row.row}</td>
                  <td>{row.date}</td>
                  <td>{row.description}</td>
                  <td>{exactMoney(row.amount_minor, row.currency, 2)}</td>
                  <td>
                    {row.already_imported
                      ? "Already imported"
                      : row.repeated_in_file ||
                          (row.possible_duplicates?.length ?? 0)
                        ? "Possible duplicate — review before keeping"
                        : "New manual fact"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {preview.requires_acknowledgment.length > 0 && (
            <label>
              <input
                type="checkbox"
                checked={acknowledged}
                disabled={working}
                onChange={(event) => setAcknowledged(event.target.checked)}
              />
              I reviewed possible duplicate rows{" "}
              {preview.requires_acknowledgment.join(", ")} and want to keep each
              new purchase separately.
            </label>
          )}
          <button
            type="button"
            disabled={
              working ||
              preview.issues.length > 0 ||
              (preview.requires_acknowledgment.length > 0 && !acknowledged)
            }
            onClick={() => void run("confirm")}
          >
            Confirm import
          </button>
        </section>
      )}
      <button type="button" onClick={clear}>
        Cancel and clear draft
      </button>
      {message && <p role="status">{message}</p>}
    </section>
  );
}
