"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { createApiClient, type components } from "@fincopilot/api-client";
import { publicBrand, validBrandSlug } from "@/lib/public-brand";
import { browserIdentity } from "@/lib/tenants";
import { verificationFetch } from "@/lib/verification-fetch";

type Entry = components["schemas"]["BrowserEntry"];
type Document = {
  kind: "terms" | "privacy";
  version: number;
  digest: string;
  content: string;
};
type Documents = { terms: Document; privacy: Document };
type Enrollment = {
  request_id: string;
  revision: number;
  policy_revision: number;
  state: string;
  workspace_id: string | null;
};

export function BrandedContinue({ slug }: { slug: string }) {
  return <BoundContinue key={slug} slug={slug} />;
}

function BoundContinue({ slug }: { slug: string }) {
  const router = useRouter();
  const [entry, setEntry] = useState<Entry | null>(null);
  const [documents, setDocuments] = useState<Documents | null>(null);
  const [enrollment, setEnrollment] = useState<Enrollment | null>(null);
  const [failed, setFailed] = useState(false);
  const [signedOut, setSignedOut] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [epoch, refresh] = useState(0);
  const [hasInvitation, setHasInvitation] = useState(false);
  const invitation = useRef<string | null>(null);
  const requestId = useRef<string | null>(null);
  const requestBasis = useRef<string | null>(null);
  const api = () =>
    createApiClient({
      baseUrl: window.location.origin,
      fetch: verificationFetch,
    });
  useEffect(() => {
    requestId.current = null;
    requestBasis.current = null;
    // Invitation capabilities are never sent by GET or retained in browser storage.
    const fragment = new URLSearchParams(window.location.hash.slice(1));
    const values = fragment.getAll("invitation");
    if (values.length === 1 && /^[a-f0-9]{64}$/.test(values[0]))
      invitation.current = values[0];
    if (window.location.hash)
      window.history.replaceState(null, "", window.location.pathname);
    // Keep the in-memory value across React's development effect replay. The
    // keyed component cannot reuse it for another slug; unmount releases it for
    // GC. No browser storage or URL copy is retained.
  }, [slug]);
  useEffect(() => {
    let current = true;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    void (async () => {
      try {
        if (!validBrandSlug(slug)) throw new Error();
        const result = await api().GET("/api/auth/entry", {
          cache: "no-store",
          signal: controller.signal,
        });
        if (result.response.status === 401) {
          if (current) setSignedOut(true);
          return;
        }
        if (!result.data) throw new Error();
        publicBrand(result.data.brand, slug);
        if (!/^[a-f0-9]{64}$/.test(result.data.session_generation))
          throw new Error();
        let docs: Documents | null = null,
          status: Enrollment | null = null;
        if (!result.data.tenant && result.data.contact_verified) {
          const response = await verificationFetch(
            "/api/v1/customer-enrollment/documents",
            { cache: "no-store", signal: controller.signal },
          );
          if (!response.ok) throw new Error();
          docs = await response.json();
          for (const kind of ["terms", "privacy"] as const) {
            const doc = docs?.[kind];
            if (
              !doc ||
              doc.kind !== kind ||
              doc.version !== 2 ||
              !/^[a-f0-9]{64}$/.test(doc.digest) ||
              typeof doc.content !== "string" ||
              doc.content.length > 5000
            )
              throw new Error();
          }
          const pending = await verificationFetch(
            "/api/v1/customer-enrollment/status",
            {
              cache: "no-store",
              signal: controller.signal,
              headers: {
                "X-Session-Generation": result.data.session_generation,
              },
            },
          );
          if (!pending.ok) throw new Error();
          status = await pending.json();
          if (
            status !== null &&
            (!status ||
              !Number.isSafeInteger(status.revision) ||
              status.revision < 1 ||
              !Number.isSafeInteger(status.policy_revision) ||
              status.policy_revision < 1 ||
              !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(
                status.request_id,
              ) ||
              ![
                "pending",
                "approved",
                "rejected",
                "joining",
                "completed",
                "revoked",
                "expired",
              ].includes(status.state))
          )
            throw new Error();
        }
        if (current) {
          setHasInvitation(invitation.current !== null);
          setDocuments(docs);
          setEnrollment(status);
          setEntry(result.data);
        }
      } catch {
        if (current) setFailed(true);
      } finally {
        clearTimeout(timer);
      }
    })();
    return () => {
      current = false;
      controller.abort();
      clearTimeout(timer);
    };
  }, [slug, epoch]);

  function retryAccess() {
    setEntry(null);
    setFailed(false);
    setSignedOut(false);
    setConfirmed(false);
    refresh((e) => e + 1);
  }

  const renewal = !!(
    entry &&
    enrollment &&
    (["expired", "rejected"].includes(enrollment.state) ||
      (["pending", "approved"].includes(enrollment.state) &&
        enrollment.policy_revision !== entry.brand.policy_revision))
  );

  async function proceed(join: boolean) {
    if (!entry || busy) return;
    setBusy(true);
    setFailed(false);
    try {
      const signal = AbortSignal.timeout(15000);
      const session = await api().GET("/api/auth/session", {
        cache: "no-store",
        signal,
      });
      if (
        !session.data ||
        browserIdentity(session.data).generation !== entry.session_generation
      )
        throw new Error();
      if (join) {
        if (
          !confirmed ||
          !documents ||
          entry.tenant ||
          entry.brand.enrollment_mode === "closed" ||
          (enrollment && enrollment.state !== "approved" && !renewal)
        )
          throw new Error();
        const basis = `${entry.brand.policy_revision}/${enrollment?.request_id ?? "new"}/${enrollment?.revision ?? 0}`;
        if (requestBasis.current !== basis) {
          requestId.current = renewal
            ? crypto.randomUUID()
            : (enrollment?.request_id ?? crypto.randomUUID());
          requestBasis.current = basis;
        }
        const descriptor = (doc: Document) => ({
          kind: doc.kind,
          version: doc.version,
          digest: doc.digest,
        });
        const response = await verificationFetch(
          "/api/v1/customer-enrollment/join",
          {
            method: "POST",
            cache: "no-store",
            signal,
            headers: {
              "Content-Type": "application/json",
              "X-CSRF-Token": session.data.csrf_token,
              "X-Session-Generation": entry.session_generation,
            },
            body: JSON.stringify({
              request_id: requestId.current,
              expected_revision: enrollment?.revision ?? 0,
              confirmed: true,
              terms: descriptor(documents.terms),
              privacy: descriptor(documents.privacy),
              invitation_token: invitation.current,
            }),
          },
        );
        if (!response.ok) throw new Error();
        invitation.current = null;
        retryAccess();
      } else {
        if (!entry.tenant) throw new Error();
        const selected = await api().POST("/api/auth/tenant", {
          body: {
            tenant_id: entry.tenant.tenant_id,
            session_generation: entry.session_generation,
          },
          headers: { "X-CSRF-Token": session.data.csrf_token },
          cache: "no-store",
          signal,
        });
        if (
          !selected.data ||
          browserIdentity(selected.data).active?.tenant_id !==
            entry.tenant.tenant_id
        )
          throw new Error();
        router.push("/today");
      }
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }
  const signIn = validBrandSlug(slug) ? `/t/${slug}/login` : "/login";
  return (
    <div className="auth-page">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <main id="main" className="panel auth-card" tabIndex={-1}>
        <h1>{entry?.brand.display_name ?? "Continue to your organization"}</h1>
        {signedOut ? (
          <>
            <p>
              Sign in to continue. If you opened an invitation, reopen its
              original link after signing in.
            </p>
            <Link href={signIn}>Sign in</Link>
          </>
        ) : !entry ? (
          <>
            <p role="status">
              {failed
                ? "We couldn’t verify this entry. Retry or start a fresh sign-in."
                : "Checking your sign-in and organization access…"}
            </p>
          </>
        ) : entry.tenant ? (
          <>
            <p>
              Your membership is verified. Continue to your own authorized
              workspace.
            </p>
            <button disabled={busy} onClick={() => void proceed(false)}>
              Continue to Today
            </button>
          </>
        ) : !entry.contact_verified ? (
          <>
            <p>
              Verify your email with the identity provider, then sign in again
              before joining. Account creation alone does not grant organization
              access.
            </p>
            <Link href={`/t/${slug}/verify`}>Email verification</Link>
          </>
        ) : (
          <>
            <p>
              You are signed in. Joining creates customer membership and your
              own empty workspace; it does not connect a bank or expose another
              customer’s finances.
            </p>
            {enrollment && (
              <p role="status">
                {
                  (
                    {
                      pending:
                        "Your request is waiting for organization approval.",
                      approved:
                        "Your request is approved. Confirm below to finish joining.",
                      rejected:
                        "Your request was declined. Contact the organization.",
                      revoked:
                        "This request is no longer available. Contact the organization.",
                      expired:
                        "Your request expired. Ask the organization for a new invitation.",
                      joining:
                        "Joining has not been confirmed yet. Refresh to check its outcome.",
                      completed:
                        "Your membership was created. Refresh to verify your current access.",
                    } as Record<string, string>
                  )[enrollment.state]
                }
              </p>
            )}
            {renewal && (
              <p>
                Your previous request is no longer current. You can confirm the
                current terms and submit a new request.
              </p>
            )}
            {entry.brand.enrollment_mode === "closed" ? (
              <p>Registration is closed. Existing members may still sign in.</p>
            ) : (
              ([undefined, "approved"].includes(enrollment?.state) ||
                renewal) &&
              documents && (
                <>
                  {entry.brand.enrollment_mode === "invite_only" &&
                  !hasInvitation ? (
                    <p>
                      Reopen your invitation’s original link in this signed-in
                      browser to continue.
                    </p>
                  ) : (
                    <>
                      <details>
                        <summary>Terms for this preview</summary>
                        <p>{documents.terms.content}</p>
                      </details>
                      <details>
                        <summary>Privacy notice for this preview</summary>
                        <p>{documents.privacy.content}</p>
                      </details>
                      <label>
                        <input
                          type="checkbox"
                          checked={confirmed}
                          onChange={(e) => setConfirmed(e.target.checked)}
                        />{" "}
                        I confirm these terms and privacy notice, and want to
                        join this organization.
                      </label>
                      <button
                        disabled={!confirmed || busy}
                        onClick={() => void proceed(true)}
                      >
                        {renewal
                          ? "Submit a new request"
                          : entry.brand.enrollment_mode ===
                                "approval_required" && !enrollment
                            ? "Request to join"
                            : "Join organization"}
                      </button>
                    </>
                  )}
                </>
              )
            )}
          </>
        )}
        {failed && entry && (
          <p role="alert">
            The action could not be confirmed. Refresh to check the outcome
            before trying again.
          </p>
        )}
        <nav className="entry-options" aria-label="Entry recovery">
          <button disabled={busy} onClick={retryAccess}>
            Refresh access
          </button>
          <Link href={signIn}>Start a new sign-in</Link>
        </nav>
      </main>
    </div>
  );
}
