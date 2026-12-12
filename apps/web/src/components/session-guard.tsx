"use client";
import {
  useEffect,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";
import Link from "next/link";
import { useOptionalTenant } from "@/components/tenant-provider";
import { signalTenantReset, subscribeTenantReset } from "@/lib/tenant-events";
import { browserIdentity } from "@/lib/tenants";
import {
  SESSION_INVALID,
  SESSION_RECHECK,
  SESSION_VERIFIED,
} from "@/lib/session-events";
import { verificationFetch } from "@/lib/verification-fetch";
import {
  beginVerification,
  getVerificationMasked,
  subscribeVerificationMask,
} from "@/lib/session-fetch";

export function SessionGuard({
  children,
  clearOnUnverified = false,
  signInReturn,
}: {
  children: ReactNode;
  clearOnUnverified?: boolean;
  signInReturn?: "/roadmap/";
}) {
  const [identityKey, setIdentityKey] = useState<string | null>(null);
  const [epoch, setEpoch] = useState(0);
  const masked = useSyncExternalStore(
    subscribeVerificationMask,
    getVerificationMasked,
    () => false,
  );
  const valid = identityKey !== null;
  const signInPath =
    signInReturn === "/roadmap/"
      ? "/api/auth/login?return_to=%2Froadmap%2F"
      : "/login";
  useEffect(() => {
    let alive = true;
    let busy = false;
    let generation = 0;
    let verifiedKey: string | null = null;
    let pending: AbortController | null = null;
    function invalidate() {
      ++generation;
      busy = false;
      verifiedKey = null;
      setEpoch((value) => value + 1);
      setIdentityKey(null);
      pending?.abort();
    }
    async function verify() {
      if (busy) return;
      busy = true;
      const request = ++generation;
      const abort = new AbortController();
      pending = abort;
      const admission = beginVerification(abort.signal);
      let timer: number | undefined;
      try {
        await admission.ready;
        if (!alive || request !== generation || abort.signal.aborted) return;
        timer = window.setTimeout(() => {
          if (alive && request === generation) invalidate();
        }, 4000);
        const response = await verificationFetch("/api/auth/session", {
          cache: "no-store",
          signal: abort.signal,
        });
        if (!alive || request !== generation) return;
        if (!response.ok) {
          invalidate();
          if (response.status === 401) window.location.replace(signInPath);
          return;
        }
        const identity = browserIdentity(await response.json());
        if (!alive || request !== generation) return;
        // TenantController owns financial generation/tenant invalidation. The
        // global boundary owns the principal, so an already handled tenant
        // selection must not reset the whole application again on the next poll.
        const key = identity.actor;
        const unchanged = key === verifiedKey;
        verifiedKey = key;
        setIdentityKey(key);
        // A healthy refresh is not an identity change. Scoped descendants still
        // revalidate their grants, but keep their DOM and drafts when unchanged.
        if (unchanged) window.dispatchEvent(new Event(SESSION_VERIFIED));
      } catch {
        if (alive && request === generation) invalidate();
      } finally {
        if (timer !== undefined) window.clearTimeout(timer);
        admission.release();
        if (request === generation) {
          busy = false;
          pending = null;
        }
      }
    }
    function wake() {
      void verify();
    }
    function recheck() {
      invalidate();
      void verify();
    }
    function visibility() {
      if (document.visibilityState === "visible") wake();
    }
    void verify();
    const timer = window.setInterval(() => void verify(), 15000);
    window.addEventListener("focus", wake);
    window.addEventListener("pageshow", wake);
    window.addEventListener(SESSION_INVALID, invalidate);
    window.addEventListener(SESSION_RECHECK, recheck);
    const unsubscribe = subscribeTenantReset(invalidate);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      alive = false;
      ++generation;
      pending?.abort();
      window.clearInterval(timer);
      window.removeEventListener("focus", wake);
      window.removeEventListener("pageshow", wake);
      window.removeEventListener(SESSION_INVALID, invalidate);
      window.removeEventListener(SESSION_RECHECK, recheck);
      unsubscribe();
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [signInPath]);
  return (
    <>
      <div
        key={epoch + ":" + (identityKey ?? "unverified")}
        hidden={!valid}
        inert={!valid || masked}
        aria-hidden={!valid || masked ? true : undefined}
        style={masked ? { visibility: "hidden" } : undefined}
      >
        {clearOnUnverified && !valid ? null : children}
      </div>
      {masked && valid && (
        <div
          role="status"
          aria-live="polite"
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 1000,
            display: "grid",
            placeContent: "center",
            padding: "2rem",
            background: "var(--canvas, #f7f8fb)",
            color: "var(--ink, #16283f)",
          }}
        >
          <p>Verifying access…</p>
          <p>Financial content stays hidden until verification completes.</p>
        </div>
      )}
      {!valid && (
        <main id="main" aria-live="polite">
          <h1>Verifying your session</h1>
          <p>
            Protected content stays hidden until your session can be verified.
          </p>
          <Link href={signInPath} prefetch={false}>
            Return to sign in
          </Link>
        </main>
      )}
    </>
  );
}

export function SignOut() {
  const tenant = useOptionalTenant();
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);
  async function logout() {
    tenant?.clear();
    signalTenantReset();
    window.dispatchEvent(new Event(SESSION_INVALID));
    setPending(true);
    setFailed(false);
    try {
      const session = await fetch("/api/auth/session", {
        cache: "no-store",
        signal: AbortSignal.timeout(4000),
      });
      if (session.status === 401) {
        window.location.replace("/login");
        return;
      }
      if (!session.ok) throw new Error();
      const data = await session.json();
      const response = await fetch("/api/auth/logout", {
        method: "POST",
        headers: { "X-CSRF-Token": data.csrf_token },
        signal: AbortSignal.timeout(4000),
      });
      if (!response.ok) throw new Error();
      const result = await response.json();
      const target = new URL(result.logout_url);
      const review =
        window.location.origin === "https://fincopilot.rootnode.cv";
      if (
        target.origin !==
          (review ? window.location.origin : "http://localhost:18080") ||
        target.pathname !==
          (review
            ? "/identity/realms/fincopilot-review/protocol/openid-connect/logout"
            : "/realms/fincopilot-dev/protocol/openid-connect/logout")
      )
        throw new Error();
      window.location.assign(target.href);
    } catch {
      setFailed(true);
      setPending(false);
    } finally {
      signalTenantReset();
    }
  }
  return (
    <>
      <button
        type="button"
        className="sign-in"
        disabled={pending}
        onClick={() => void logout()}
      >
        {pending ? "Signing out…" : "Sign out"}
      </button>
      {failed && <span role="alert">Sign-out unavailable. Try again.</span>}
    </>
  );
}
