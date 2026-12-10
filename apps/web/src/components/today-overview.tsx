"use client";

import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  CircleHelp,
  Landmark,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { Button } from "@fincopilot/ui";
import { exactMoney } from "@/lib/financial";
import { accountTypeLabel, ownershipLabel, type TodayFacts } from "@/lib/today";
import type { Workspace } from "@/lib/workspaces";
import "./today-overview.css";

export type TodayState = "loading" | "ready" | "error";

/** CLASSIC Personal/Household consumer of the existing verified account preview.
 * A later P2-15 adapter supplies analytics; absent metrics are never fake zeros. */
export function TodayOverview({
  context,
  state,
  facts,
  analytics = false,
}: {
  context: Workspace;
  state: TodayState;
  facts: TodayFacts | null;
  analytics?: boolean;
}) {
  const household = context.type === "household";
  const ready = state === "ready" && facts !== null;
  return (
    <section
      className="today-overview"
      aria-labelledby="today-overview-title"
      aria-busy={state === "loading"}
    >
      <header className="today-overview-heading">
        <div>
          <span className="eyebrow">
            {household ? "AUTHORIZED HOUSEHOLD VIEW" : "PERSONAL OVERVIEW"}
          </span>
          <h2 id="today-overview-title">
            {household ? "Your household, in view." : "Your account snapshot."}
          </h2>
          <p className="today-context-name">{context.name}</p>
        </div>
        <span className="badge neutral-badge">
          <ShieldCheck size={14} aria-hidden="true" /> Read-only source facts
        </span>
      </header>
      <p className="today-scope-note">
        {household
          ? "Only currently authorized household sources are included. Family membership does not open someone else’s accounts; sharing is not enabled here."
          : "Your selected personal workspace. Account ownership, available cash and spending estimates are separate."}
      </p>
      {state === "loading" && (
        <section className="panel today-status" role="status">
          <span className="today-status-mark" aria-hidden="true">
            <Wallet />
          </span>
          <h3>Loading your account snapshot</h3>
          <p>Verifying the selected sources and recorded observations.</p>
        </section>
      )}
      {state === "error" && (
        <section className="panel today-status" role="alert">
          <h3>Snapshot unavailable</h3>
          <p>
            We couldn’t verify the records for this context. Your balances are
            unknown.
          </p>
          <Button asChild variant="outline">
            <Link href="/accounts">
              Check account access <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </Button>
        </section>
      )}
      {ready && (
        <>
          {!facts.accounts.length &&
          !facts.cash.groups.length &&
          !facts.transactions.length ? (
            <section className="panel today-status">
              <span className="today-status-mark" aria-hidden="true">
                <Landmark />
              </span>
              <h3>A clearer picture starts with your accounts</h3>
              <p>
                There are no authorized source records to show in this workspace
                yet. This is a synthetic review environment.
              </p>
              <div className="today-actions">
                <Button asChild>
                  <Link href="/accounts">
                    Open account setup{" "}
                    <ArrowRight size={16} aria-hidden="true" />
                  </Link>
                </Button>
                <Button asChild variant="outline">
                  <Link href="/accounts/manual">Add a manual account</Link>
                </Button>
              </div>
            </section>
          ) : (
            <>
              <section aria-labelledby="today-cash-title">
                <div className="today-section-heading">
                  <h3 id="today-cash-title">Recorded cash balances</h3>
                  <span>By currency and legal ownership</span>
                </div>
                {facts.cash.groups.length ? (
                  <div className="today-cash-grid">
                    {facts.cash.groups.map((group) => (
                      <article
                        className="panel today-cash-card"
                        key={`${group.ownership}:${group.currency}`}
                      >
                        <div className="today-card-top">
                          <span>{ownershipLabel[group.ownership]}</span>
                          <span className="today-currency">
                            {group.currency}
                          </span>
                        </div>
                        <p className="today-money">
                          {group.known_current_minor === null
                            ? "Balance unavailable"
                            : exactMoney(
                                group.known_current_minor,
                                group.currency,
                                group.currency_exponent,
                              )}
                        </p>
                        <p className="today-coverage">
                          {group.valued_account_count} of {group.account_count}{" "}
                          cash accounts have recorded balances
                          {group.valued_account_count < group.account_count
                            ? " · Partial coverage"
                            : ""}
                        </p>
                        <span className="today-quality">
                          <CircleHelp size={14} aria-hidden="true" /> Freshness
                          unverified
                        </span>
                        <p className="today-observation">
                          {group.oldest_observed_at ? (
                            <>
                              Oldest known observation:{" "}
                              <time dateTime={group.oldest_observed_at}>
                                {new Date(group.oldest_observed_at)
                                  .toISOString()
                                  .replace("T", " ")
                                  .slice(0, 16)}{" "}
                                UTC
                              </time>
                            </>
                          ) : (
                            "Observation time unknown"
                          )}
                          {!group.observation_complete &&
                          group.oldest_observed_at
                            ? ". Some observation times are unknown."
                            : ""}
                        </p>
                      </article>
                    ))}
                  </div>
                ) : (
                  <div className="panel today-inline-note">
                    No checking or savings balance observations are available.
                    Debt and credit remain separate.
                  </div>
                )}
                <p className="today-caption">
                  Recorded current balances may be incomplete or out of date.
                  They are not available cash or a spending estimate. Currencies
                  and ownership groups are never combined.
                </p>
              </section>
              <div className="today-details-grid">
                <section
                  className="panel today-details"
                  aria-labelledby="today-accounts-title"
                >
                  <div className="today-section-heading">
                    <h3 id="today-accounts-title">Your source accounts</h3>
                    <Link href="/accounts">
                      Manage accounts{" "}
                      <ArrowUpRight size={14} aria-hidden="true" />
                    </Link>
                  </div>
                  {facts.accounts.length ? (
                    <ul className="today-account-list">
                      {facts.accounts.slice(0, 6).map((account) => (
                        <li key={account.id}>
                          <span
                            className="today-account-icon"
                            aria-hidden="true"
                          >
                            <Landmark size={18} />
                          </span>
                          <div>
                            <Link href={`/accounts/${account.id}`}>
                              {account.name}
                            </Link>
                            <p>
                              {accountTypeLabel(account.account_type)} ·{" "}
                              {account.currency}
                            </p>
                            <p>
                              {
                                ownershipLabel[
                                  account.ownership as keyof typeof ownershipLabel
                                ]
                              }
                            </p>
                          </div>
                          <ArrowUpRight size={15} aria-hidden="true" />
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>No source accounts in this preview page.</p>
                  )}
                  <p className="today-caption">
                    Showing up to six accounts from the first authorized page.
                    Open account details for separate cash, debt and credit
                    observations.
                  </p>
                </section>
                <section
                  className="panel today-details"
                  aria-labelledby="today-activity-title"
                >
                  <div className="today-section-heading">
                    <h3 id="today-activity-title">Recorded activity</h3>
                    <Link href="/transactions">
                      View transactions{" "}
                      <ArrowUpRight size={14} aria-hidden="true" />
                    </Link>
                  </div>
                  {facts.transactions.length ? (
                    <ul className="today-activity-list">
                      {facts.transactions.slice(0, 5).map((transaction) => (
                        <li key={transaction.id}>
                          <div>
                            <strong>
                              {transaction.merchant_name?.trim() ||
                                "Transaction"}
                            </strong>
                            <p>
                              <time dateTime={transaction.transaction_date}>
                                {transaction.transaction_date}
                              </time>{" "}
                              · {transaction.status}
                            </p>
                          </div>
                          <span className="today-record-money">
                            {exactMoney(
                              transaction.amount.amount_minor,
                              transaction.amount.currency,
                              transaction.amount.currency_exponent,
                            )}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>
                      No transaction records in this preview page. This does not
                      establish complete history.
                    </p>
                  )}
                  <p className="today-caption">
                    A limited source preview. Transfers, refunds and repayments
                    are not interpreted here as income or spending.
                  </p>
                </section>
              </div>
            </>
          )}
          {!analytics && (
            <section
              className="today-next"
              aria-label="Additional financial views"
            >
              <article className="panel today-unavailable">
                <span className="eyebrow">PLANNING ESTIMATE</span>
                <h3>Safe to Spend</h3>
                <p>Not available in this preview yet.</p>
                <span className="today-caption">
                  A recorded balance is not a spending allowance.
                </span>
              </article>
              <article className="panel today-unavailable">
                <span className="eyebrow">FINANCIAL ANALYTICS</span>
                <h3>Income, spending & insights</h3>
                <p>Not available in this preview yet.</p>
                <span className="today-caption">
                  No totals are inferred from a limited transaction page.
                </span>
              </article>
            </section>
          )}
        </>
      )}
    </section>
  );
}
