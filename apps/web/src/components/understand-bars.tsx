"use client";
import type { components } from "@fincopilot/api-client";
import { exactMoney } from "@/lib/financial";
import { understandBarWidth } from "@/lib/understand";

type Money = components["schemas"]["MoneyValue"];
export type UnderstandSelection = {
  label: string;
  amount: Money | null;
  ids: string[];
};
export function UnderstandBars({
  rows,
  label,
  onSelect,
}: {
  rows: { key: string; label: string; amount: Money; ids: string[] }[];
  label: string;
  onSelect?: (selection: UnderstandSelection) => void;
}) {
  const maximum = rows
    .reduce((max, row) => {
      const value = BigInt(row.amount.amount_minor),
        absolute = value < 0n ? -value : value;
      return absolute > max ? absolute : max;
    }, 0n)
    .toString();
  return (
    <div className="understand-bars" role="group" aria-label={label}>
      {rows.map((row) => (
        <div className="understand-bar-row" key={row.key}>
          <div className="understand-bar-label">
            {onSelect ? (
              <button
                type="button"
                disabled={!row.ids.length}
                onClick={() =>
                  onSelect({
                    label: row.label,
                    amount: row.amount,
                    ids: row.ids,
                  })
                }
              >
                {row.label}
              </button>
            ) : (
              <span>{row.label}</span>
            )}
            <strong>
              {exactMoney(
                row.amount.amount_minor,
                row.amount.currency,
                row.amount.currency_exponent,
              )}
            </strong>
          </div>
          <div className="understand-bar-track" aria-hidden="true">
            <span
              className={
                BigInt(row.amount.amount_minor) < 0n
                  ? "understand-bar-negative"
                  : ""
              }
              style={{
                width: understandBarWidth(row.amount.amount_minor, maximum),
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
