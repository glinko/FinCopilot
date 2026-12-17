"use client";
import { InvitationSummary } from "./invitation-summary";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { useTenant } from "./tenant-provider";
import { useDashboardCatalog } from "./use-dashboard-catalog";
import { organizationOverview } from "@/lib/organization-overview";
import { isolatedCatalog } from "@/lib/dashboard-catalog";
import styles from "./organization-overview.module.css";

const members = "/settings/organization/";
const roleName = (role: "tenant_user" | "tenant_admin") =>
  role === "tenant_admin" ? "Administrator" : "Participant";
const state = (active: boolean) => (active ? "Active" : "Inactive");

export function OrganizationOverview() {
  const { scope, configuration, items, status, controller } = useTenant();
  const admin =
    status === "ready" &&
    scope &&
    configuration?.tenant_id === scope.tenant &&
    items.some(
      (item) => item.id === scope.tenant && item.role === "tenant_admin",
    );
  const { value, retry } = useDashboardCatalog(
    admin ? scope : null,
    organizationOverview,
  );
  if (!isolatedCatalog())
    return <p>Organization administration is unavailable here.</p>;
  if (!admin || !scope || !configuration)
    return (
      <p role="alert">Only an active administrator can open this overview.</p>
    );
  if (value === undefined)
    return <p role="status">Checking administrator access…</p>;
  if (!value || !controller.accepts(scope))
    return (
      <div className={styles.overview}>
        <p role="alert">
          We couldn’t verify the organization overview. Check your access and
          try again.
        </p>
        <button type="button" onClick={retry}>
          Retry overview
        </button>
      </div>
    );
  const { directory, activity, presets } = value;
  const active = directory.items.filter((member) => member.active);
  const { brand } = configuration;
  return (
    <div className={styles.overview}>
      <header>
        <p>Organization administration</p>
        <h1>{brand.display_name}</h1>
        <dl className={styles.summary}>
          <div>
            <dt>Active participants</dt>
            <dd>{active.length}</dd>
          </div>
          <div>
            <dt>Active administrators</dt>
            <dd>
              {active.filter((member) => member.role === "tenant_admin").length}
            </dd>
          </div>
        </dl>
        <p>
          {directory.has_more
            ? "Counts cover only the first 25 participants."
            : "Counts cover the selected organization."}{" "}
          At least one administrator must remain active.
        </p>
      </header>
      <section aria-labelledby="directory-preview">
        <div className={styles.heading}>
          <h2 id="directory-preview">Participants</h2>
          <Link prefetch={false} href={members + "#participants-title"}>
            Manage participants <ArrowUpRight size={16} aria-hidden />
          </Link>
        </div>
        {directory.items.length === 0 ? (
          <p>No participants to display.</p>
        ) : (
          <>
            <ul>
              {directory.items.slice(0, 3).map((person) => (
                <li key={person.user_id}>
                  <span>
                    {person.user_id === scope.actor ? "You" : person.user_id}
                  </span>
                  <span>{roleName(person.role)}</span>
                  <strong>{state(person.active)}</strong>
                </li>
              ))}
            </ul>
            {directory.items.length > 3 && (
              <p>
                Showing the first three participants. Open the directory for the
                full list.
              </p>
            )}
          </>
        )}
      </section>
      <div className={styles.columns}>
        <section aria-labelledby="invitations-heading">
          <h2 id="invitations-heading">Invitations</h2>
          <InvitationSummary scope={scope} />
          <Link prefetch={false} href={members + "#enrollment"}>
            Customer enrollment <ArrowUpRight size={16} aria-hidden />
          </Link>
        </section>
        <section aria-labelledby="settings-heading">
          <h2 id="settings-heading">Organization settings</h2>
          <dl>
            <dt>Display name</dt>
            <dd>{brand.display_name}</dd>
            <dt>Logo</dt>
            <dd>{brand.logo_asset === "orbit" ? "Orbit" : "Default"}</dd>
          </dl>
          <p>Revision {configuration.settings_version}</p>
          <Link href="/organization/settings/" prefetch={false}>
            Edit settings and view history{" "}
            <ArrowUpRight size={16} aria-hidden />
          </Link>
          {presets && (
            <Link prefetch={false} href="/dashboard-presets/">
              Dashboard presets <ArrowUpRight size={16} aria-hidden />
            </Link>
          )}
        </section>
      </div>
      <section aria-labelledby="activity-heading">
        <h2 id="activity-heading">Administrative activity</h2>
        <p>
          {activity.has_more
            ? "Five latest membership changes."
            : "Membership changes only."}
        </p>
        {activity.items.length === 0 ? (
          <p>No membership changes recorded.</p>
        ) : (
          <ol>
            {activity.items.map((change) => (
              <li key={change.id}>
                <div>
                  <time dateTime={change.recorded_at}>
                    {new Date(change.recorded_at).toLocaleString("en-US", {
                      dateStyle: "medium",
                      timeStyle: "short",
                      timeZone: "UTC",
                    })}{" "}
                    UTC
                  </time>
                  <div>Participant · {change.user_id}</div>
                  <div>
                    Changed by{" "}
                    {change.actor_id === scope.actor ? "you" : change.actor_id}
                  </div>
                </div>
                <div>
                  {roleName(change.previous_role)} (
                  {state(change.previous_active)}) to {roleName(change.role)} (
                  {state(change.active)})
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
