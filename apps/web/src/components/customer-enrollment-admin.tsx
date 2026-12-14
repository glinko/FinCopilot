"use client";

// Operate extension: preserve the existing organization settings, native controls,
// typography and responsive participant list. Confirmations stay inline.
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { Button } from "@fincopilot/ui";
import { useTenant } from "./tenant-provider";
import {
  tenantQueryKey,
  type TenantController,
  type TenantScope,
} from "@/lib/tenant-controller";
import {
  customerEnrollmentRequests,
  decideCustomerEnrollment,
  issueCustomerInvitation,
  revokeCustomerInvitation,
  type CustomerInvitation,
  type EnrollmentDecision,
  type EnrollmentReviewItem,
} from "@/lib/customer-enrollment-admin";
import { WorkspaceError } from "@/lib/workspaces";
import styles from "./tenant-members.module.css";

type Draft =
  | {
      kind: "request";
      item: EnrollmentReviewItem;
      decision: EnrollmentDecision;
    }
  | { kind: "invitation"; item: CustomerInvitation };

export function CustomerEnrollmentAdmin() {
  const { scope, status, items, controller } = useTenant();
  if (status !== "ready" || !scope)
    return (
      <section className="panel settings-form">
        <h2>Customer enrollment</h2>
        <p role="status">
          Verify organization access before managing enrollment.
        </p>
      </section>
    );
  if (items.find((item) => item.id === scope.tenant)?.role !== "tenant_admin")
    return (
      <section className="panel settings-form">
        <h2>Customer enrollment</h2>
        <p>
          Enrollment management is available to active organization
          administrators.
        </p>
      </section>
    );
  return (
    <EnrollmentDirectory
      key={JSON.stringify(tenantQueryKey(scope, "customer-enrollment"))}
      scope={scope}
      controller={controller}
    />
  );
}

function EnrollmentDirectory({
  scope,
  controller,
}: {
  scope: TenantScope;
  controller: TenantController;
}) {
  const title = useId(),
    emailId = useId(),
    confirmRef = useRef<HTMLInputElement>(null),
    actionTrigger = useRef<HTMLButtonElement>(null);
  const [rows, setRows] = useState<EnrollmentReviewItem[]>([]);
  const [offset, setOffset] = useState(0);
  const [more, setMore] = useState(false);
  const [state, setState] = useState<"loading" | "ready" | "saving" | "error">(
    "loading",
  );
  const [draft, setDraft] = useState<Draft | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [recipient, setRecipient] = useState("");
  const [inviteConfirmed, setInviteConfirmed] = useState(false);
  const [invitation, setInvitation] = useState<CustomerInvitation | null>(null);
  const [invitationUncertain, setInvitationUncertain] = useState(false);
  const [notice, setNotice] = useState("");
  const alive = useRef(false),
    sequence = useRef(0),
    pending = useRef<AbortController | null>(null);
  const current = useCallback(
    (request: number) =>
      alive.current &&
      controller.accepts(scope) &&
      sequence.current === request,
    [controller, scope],
  );
  const load = useCallback(
    async (pageOffset = 0, announcement = "") => {
      if (!controller.accepts(scope)) return;
      pending.current?.abort();
      const abort = new AbortController();
      pending.current = abort;
      const request = ++sequence.current;
      setRows([]);
      setMore(false);
      setDraft(null);
      setConfirmed(false);
      setRecipient("");
      setInviteConfirmed(false);
      setState("loading");
      setNotice(announcement);
      try {
        const page = await customerEnrollmentRequests(
          scope,
          AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
          pageOffset,
        );
        if (!current(request)) return;
        setRows(page.items);
        setMore(page.has_more);
        setOffset(pageOffset);
        setState("ready");
      } catch {
        if (current(request)) {
          setRows([]);
          setState("error");
          setNotice(
            "Enrollment requests could not be verified. Refresh before continuing.",
          );
        }
      }
    },
    [
      controller,
      current,
      scope,
      setDraft,
      setConfirmed,
      setRecipient,
      setInviteConfirmed,
    ],
  );
  useEffect(() => {
    alive.current = true;
    const timer = window.setTimeout(() => void load(), 0),
      requestSequence = sequence;
    return () => {
      alive.current = false;
      ++requestSequence.current;
      pending.current?.abort();
      window.clearTimeout(timer);
    };
  }, [load]);
  useEffect(() => {
    if (draft) confirmRef.current?.focus();
  }, [draft]);

  const select = (value: Draft, trigger: HTMLButtonElement) => {
    if (state !== "ready" || !controller.accepts(scope)) return;
    actionTrigger.current = trigger;
    setDraft(value);
    setConfirmed(false);
    setNotice("");
  };
  const mutate = async (operation: Draft | "issue") => {
    if (
      state !== "ready" ||
      !controller.accepts(scope) ||
      (operation === "issue"
        ? !inviteConfirmed || invitationUncertain || !recipient.trim()
        : !confirmed)
    )
      return;
    const address = recipient.trim();
    setRecipient("");
    setInviteConfirmed(false);
    setDraft(null);
    setConfirmed(false);
    setRows([]);
    setMore(false);
    setNotice("");
    setState("saving");
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    const request = ++sequence.current;
    try {
      const signal = AbortSignal.any([
        abort.signal,
        AbortSignal.timeout(10000),
      ]);
      const result =
        operation === "issue"
          ? await issueCustomerInvitation(scope, address, signal)
          : operation.kind === "invitation"
            ? await revokeCustomerInvitation(scope, operation.item, signal)
            : await decideCustomerEnrollment(
                scope,
                operation.item,
                operation.decision,
                signal,
              );
      if (!current(request)) return;
      await controller.reload();
      if (!current(request)) return;
      if (operation === "issue" || operation.kind === "invitation")
        setInvitation(result as CustomerInvitation);
      await load(
        offset,
        operation === "issue"
          ? "Invitation recorded. Its receipt does not confirm external delivery."
          : operation.kind === "invitation"
            ? "Invitation revoked."
            : "Decision recorded. Approval still requires the customer to complete their own join.",
      );
    } catch (error) {
      if (!current(request)) return;
      if (operation === "issue") {
        setInvitation(null);
        setInvitationUncertain(true);
      }
      setState("error");
      setNotice(
        error instanceof WorkspaceError && error.status === 409
          ? "The request or your access changed. Refresh requests before taking another action."
          : operation === "issue"
            ? "The invitation result could not be confirmed. Do not create it again; verify its state before continuing."
            : "The decision could not be confirmed. Refresh requests before taking another action.",
      );
      await controller.reload();
    }
  };
  if (!controller.accepts(scope))
    return (
      <section className="panel settings-form">
        <h2>Customer enrollment</h2>
        <p role="status">
          Verify organization access before managing enrollment.
        </p>
      </section>
    );
  const busy = state === "loading" || state === "saving";
  const action =
    draft?.kind === "request"
      ? {
          approve: "Approve request",
          reject: "Reject request",
          revoke: "Revoke approval",
        }[draft.decision]
      : "Revoke invitation";
  const delivery = invitation
    ? {
        pending: "Awaiting internal capture",
        sending: "Capture outcome pending",
        captured: "Captured internally",
        rejected: "Capture rejected",
        rate_limited: "Capture rate limited",
        unknown: "Capture outcome unknown",
        unavailable: "Capture unavailable",
      }[invitation.delivery_state]
    : "";
  return (
    <section
      className={`panel settings-form ${styles.directory}`}
      aria-labelledby={title}
      aria-busy={busy}
    >
      <h2 id={title}>Customer enrollment</h2>
      <p>
        Review customer requests and create invitations for this organization.
        Enrollment grants customer membership only.
      </p>
      <p className="small-note">
        Customers confirm their own terms and join. Financial-data access and
        administrator roles remain separate.
      </p>
      {notice && <p role={state === "error" ? "alert" : "status"}>{notice}</p>}
      {state === "loading" && (
        <p role="status">Verifying enrollment requests…</p>
      )}
      {state === "saving" && (
        <p role="status">Recording the action and verifying your access…</p>
      )}
      {state === "ready" && rows.length === 0 && (
        <p>No customer requests are waiting on this page.</p>
      )}
      {rows.length > 0 && (
        <ul
          className={styles.members}
          aria-label="Customer enrollment requests"
        >
          {rows.map((item) => (
            <li key={item.user_id} className={styles.member}>
              <div className={styles.identity}>
                <span className={styles.label}>Customer ID</span>
                <span>{item.user_id}</span>
              </div>
              <dl className={styles.facts}>
                <div>
                  <dt>Status</dt>
                  <dd>
                    {item.state === "approved"
                      ? "Approved · waiting for customer"
                      : item.state === "expired"
                        ? "Expired"
                        : "Awaiting review"}
                  </dd>
                </div>
              </dl>
              <div className={styles.actions}>
                {item.state === "pending" && (
                  <>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={busy}
                      onClick={(event) =>
                        select(
                          { kind: "request", item, decision: "approve" },
                          event.currentTarget,
                        )
                      }
                      aria-label={`Approve request for ${item.user_id}`}
                    >
                      Approve
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={busy}
                      onClick={(event) =>
                        select(
                          { kind: "request", item, decision: "reject" },
                          event.currentTarget,
                        )
                      }
                      aria-label={`Reject request for ${item.user_id}`}
                    >
                      Reject
                    </Button>
                  </>
                )}
                {item.state === "approved" && (
                  <Button
                    type="button"
                    variant="outline"
                    disabled={busy}
                    onClick={(event) =>
                      select(
                        { kind: "request", item, decision: "revoke" },
                        event.currentTarget,
                      )
                    }
                    aria-label={`Revoke approval for ${item.user_id}`}
                  >
                    Revoke approval
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {draft && (
        <fieldset className={styles.editor}>
          <legend>Confirm enrollment action</legend>
          <p>
            {draft.kind === "request"
              ? `Customer ID: ${draft.item.user_id}`
              : `Invitation ID: ${draft.item.invitation_id}`}
          </p>
          <p>
            {draft.kind === "request" && draft.decision === "approve"
              ? "Approve customer-only admission. This does not create a workspace until the customer confirms their join."
              : draft.kind === "request" && draft.decision === "reject"
                ? "Reject this admission request. No membership will be created."
                : draft.kind === "request"
                  ? "Withdraw this approval before the customer joins."
                  : "Revoke this invitation before it is accepted."}
          </p>
          <label className={styles.confirm}>
            <input
              ref={confirmRef}
              type="checkbox"
              checked={confirmed}
              onChange={(event) => setConfirmed(event.target.checked)}
            />
            I confirm this enrollment action.
          </label>
          <div className={styles.actions}>
            <Button
              type="button"
              disabled={!confirmed}
              onClick={() => void mutate(draft)}
            >
              {action}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setDraft(null);
                setConfirmed(false);
                actionTrigger.current?.focus();
              }}
            >
              Cancel
            </Button>
          </div>
        </fieldset>
      )}
      {!busy && (
        <div className={styles.actions}>
          <Button
            type="button"
            variant="outline"
            onClick={() => void load(offset)}
          >
            Refresh requests
          </Button>
          {state === "ready" && offset > 0 && (
            <Button
              type="button"
              variant="outline"
              onClick={() => void load(Math.max(0, offset - 25))}
            >
              Previous requests
            </Button>
          )}
          {state === "ready" && more && offset + 25 <= 10000 && (
            <Button
              type="button"
              variant="outline"
              onClick={() => void load(offset + 25)}
            >
              Next requests
            </Button>
          )}
          {state === "ready" && more && offset + 25 > 10000 && (
            <p>More requests exist beyond this page limit.</p>
          )}
        </div>
      )}
      <h3>Customer invitation</h3>
      <p className="small-note">
        Invitations use the configured internal capture path. No external email
        delivery is confirmed here.
      </p>
      {invitationUncertain && (
        <p role="status">
          Invitation creation remains paused because its previous result is
          unknown.
        </p>
      )}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void mutate("issue");
        }}
      >
        <fieldset
          disabled={state !== "ready" || invitationUncertain}
          className={styles.editor}
        >
          <legend>Create a customer invitation</legend>
          <div className={styles.field}>
            <label htmlFor={emailId}>Recipient email address</label>
            <input
              id={emailId}
              type="email"
              maxLength={254}
              autoComplete="off"
              required
              value={recipient}
              onChange={(event) => {
                setRecipient(event.target.value);
                setInviteConfirmed(false);
              }}
            />
          </div>
          <label className={styles.confirm}>
            <input
              type="checkbox"
              checked={inviteConfirmed}
              onChange={(event) => setInviteConfirmed(event.target.checked)}
            />
            I confirm this customer-only invitation.
          </label>
          <div className={styles.actions}>
            <Button
              type="submit"
              disabled={!inviteConfirmed || !recipient.trim()}
            >
              Create invitation
            </Button>
          </div>
        </fieldset>
      </form>
      {invitation && (
        <div role="status">
          <p>Invitation ID: {invitation.invitation_id}</p>
          <p>
            {invitation.state === "revoked"
              ? "Revoked"
              : invitation.state === "consumed"
                ? "Accepted"
                : invitation.state === "expired"
                  ? "Expired"
                  : "Pending acceptance"}{" "}
            · {delivery}
          </p>
          {invitation.state === "pending" && (
            <Button
              type="button"
              variant="outline"
              disabled={state !== "ready"}
              onClick={(event) =>
                select(
                  { kind: "invitation", item: invitation },
                  event.currentTarget,
                )
              }
            >
              Revoke invitation
            </Button>
          )}
        </div>
      )}
    </section>
  );
}
