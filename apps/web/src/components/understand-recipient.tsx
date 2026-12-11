"use client";
import Link from "next/link";
import { useState } from "react";
import type { RecipientDashboardData } from "@/lib/context-dashboard";
import { exactMoney } from "@/lib/financial";
import { UnderstandBars } from "./understand-bars";
import "./understand-dashboard.css";

/** Presentation only over the recipient's exact minimized current summary DTO. */
export function UnderstandRecipientChart({
  data,
}: {
  data: RecipientDashboardData["data"];
}) {
  const [selected, setSelected] = useState<string[] | null>(null);
  if (data.status !== "ready") return null;
  return (
    <div className="understand-recipient">
      <h3>Granted portions by date and merchant</h3>
      <p>
        Chart values and the table below use this same current grant revision.
        Only the selected granted portions contribute.
      </p>
      {[...new Set(data.groups.map((group) => group.currency))].map(
        (currency) => (
          <UnderstandBars
            key={currency}
            label={`Granted portions chart · ${currency}`}
            rows={data.groups
              .filter((group) => group.currency === currency)
              .map((group, index) => ({
                key: `${currency}:${index}`,
                label: `${group.date} · ${group.merchant ?? "Unknown merchant"}`,
                amount: group,
                ids: data.items
                  .filter(
                    (item) =>
                      item.currency === group.currency &&
                      item.date === group.date &&
                      item.merchant === group.merchant,
                  )
                  .map((item) => item.id),
              }))}
            onSelect={(selection) => setSelected(selection.ids)}
          />
        ),
      )}
      {selected && (
        <section aria-label="Selected granted contribution evidence">
          <h4>Permitted contribution evidence</h4>
          <p>
            Bank accounts, original amounts, personal remainders and categories
            are outside this granted view.
          </p>
          <ul>
            {data.items
              .filter((item) => selected.includes(item.id))
              .map((item) => (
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
          <button type="button" onClick={() => setSelected(null)}>
            Close granted evidence
          </button>
        </section>
      )}
    </div>
  );
}
