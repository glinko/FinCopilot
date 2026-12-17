"use client";
import Link from "next/link";
import { useRef, useState } from "react";
import { useTenant } from "@/components/tenant-provider";
import { useDashboardCatalog } from "@/components/use-dashboard-catalog";
import { tenantQueryKey, type TenantScope } from "@/lib/tenant-controller";
import {
  changeInvitation,
  invitationStatus,
  readInvitations,
} from "@/lib/participant-invitations";
import { WorkspaceError } from "@/lib/workspaces";
import { isolatedCatalog } from "@/lib/dashboard-catalog";
import styles from "../../invitations/invitations.module.css";

export function OrganizationInvitations() {
  const { status, scope, configuration, items } = useTenant();
  if (
    !isolatedCatalog() ||
    status !== "ready" ||
    !scope ||
    configuration?.tenant_id !== scope.tenant ||
    !items.some((t) => t.id === scope.tenant && t.role === "tenant_admin")
  )
    return (
      <p role="alert">
        Participant invitations require an active organization administrator.
      </p>
    );
  return (
    <Manager
      key={JSON.stringify(tenantQueryKey(scope, "invitations"))}
      scope={scope}
      name={configuration.brand.display_name}
    />
  );
}

function Manager({ scope, name }: { scope: TenantScope; name: string }) {
  const { value, saving, retry, store } = useDashboardCatalog(
    scope,
    readInvitations,
  );
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const { controller } = useTenant();
  async function commit(command: Parameters<typeof changeInvitation>[2]) {
    if (!controller.accepts(scope) || saving || !value) return;
    setError("");
    setNotice("");
    const ok = await store(async (signal) => {
      try {
        return await changeInvitation(scope, signal, command);
      } catch (e) {
        if (!signal.aborted && controller.accepts(scope)) {
          setError(
            e instanceof WorkspaceError && e.status === 409
              ? "This invitation or your access changed. Refresh the list before continuing."
              : "The result couldn’t be confirmed. Refresh the list before trying again.",
          );
        }
        throw e;
      }
    });
    if (ok && controller.accepts(scope)) {
      setNotice(
        command.action === "issue"
          ? "Invitation issued."
          : command.action === "resend"
            ? "Invitation replaced."
            : "Invitation canceled.",
      );
      heading.current?.focus();
    }
  }
  return (
    <div className={styles.page}>
      <Link href="/organization" prefetch={false}>
        Organization overview
      </Link>
      <h1 ref={heading} tabIndex={-1}>
        Participant invitations
      </h1>
      <p>{name} · Isolated test delivery only. No email is sent.</p>
      <p role="status">{saving ? "Updating invitations…" : notice}</p>
      {value === undefined ? (
        <p role="status">Checking invitation access…</p>
      ) : !value ? (
        <div>
          <p role="alert">
            {error ||
              "Invitations are unavailable. Check your organization access."}
          </p>
          <button
            onClick={() => {
              setError("");
              setNotice("");
              retry();
            }}
          >
            Refresh invitations
          </button>
        </div>
      ) : (
        <>
          <Issue
            saving={saving}
            issue={(subject) =>
              void commit({ action: "issue", recipient_subject: subject })
            }
          />
          <section aria-labelledby="recent-invitations">
            <h2 id="recent-invitations">Recent invitations</h2>
            <p>
              Up to 50 recent invitations. Only the issuer can resend after the
              waiting period.
            </p>
            {!value.length ? (
              <p>No invitations to show.</p>
            ) : (
              <ol>
                {value.map((i) => (
                  <li key={i.invitation_id}>
                    <div>
                      <strong>{invitationStatus[i.status]}</strong>
                      <small>Invitation {i.invitation_id}</small>
                      <small>
                        Expiry ·{" "}
                        <time dateTime={i.expires_at}>
                          {new Date(i.expires_at).toLocaleString("en-US")}
                        </time>{" "}
                        · Revision {i.revision}
                      </small>
                    </div>
                    {i.status === "pending" && (
                      <div className={styles.actions}>
                        <button
                          disabled={saving || !i.can_resend}
                          onClick={() => {
                            if (
                              window.confirm(
                                "Replace invitation " +
                                  i.invitation_id +
                                  " for " +
                                  name +
                                  "? The previous invitation will stop working.",
                              )
                            )
                              void commit({ action: "resend", invitation: i });
                          }}
                        >
                          Resend invitation
                        </button>
                        <button
                          disabled={saving}
                          onClick={() => {
                            if (
                              window.confirm(
                                "Cancel invitation " +
                                  i.invitation_id +
                                  " for " +
                                  name +
                                  "? The recipient will no longer be able to accept it.",
                              )
                            )
                              void commit({ action: "cancel", invitation: i });
                          }}
                        >
                          Cancel invitation
                        </button>
                      </div>
                    )}
                  </li>
                ))}
              </ol>
            )}
          </section>
        </>
      )}
    </div>
  );
}
function Issue({
  saving,
  issue,
}: {
  saving: boolean;
  issue: (subject: string) => void;
}) {
  const [subject, setSubject] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (!confirmed || saving || !/^[!-~]{1,255}$/.test(subject)) return;
        issue(subject);
        setSubject("");
        setConfirmed(false);
      }}
    >
      <h2>New participant</h2>
      <p>
        Invite a verified test identity for 24 hours. Acceptance adds a
        participant without administrator privileges or financial access.
      </p>
      <label>
        Recipient subject
        <input
          type="text"
          required
          autoComplete="off"
          spellCheck={false}
          maxLength={255}
          pattern="[!-~]+"
          disabled={saving}
          value={subject}
          onChange={(e) => {
            setSubject(e.target.value);
            setConfirmed(false);
          }}
          aria-describedby="subject-hint"
        />
      </label>
      <small id="subject-hint">
        Use the exact identifier from the test identity provider. Spaces are not
        allowed.
      </small>
      <label>
        <input
          type="checkbox"
          checked={confirmed}
          onChange={(e) => setConfirmed(e.target.checked)}
          disabled={saving}
        />{" "}
        I confirm this participant invitation.
      </label>
      <button type="submit" disabled={!confirmed || saving || !subject}>
        Invite participant
      </button>
    </form>
  );
}
