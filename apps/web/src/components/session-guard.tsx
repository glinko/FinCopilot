"use client";
import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { useOptionalTenant } from "@/components/tenant-provider";
import { signalTenantReset } from "@/lib/tenant-events";

export function SessionGuard({
  children,
  clearOnUnverified = false,
  signInReturn,
}: {
  children: ReactNode;
  clearOnUnverified?: boolean;
  signInReturn?: "/roadmap/";
}) {
  const [valid, setValid] = useState(false);
  const signInPath = signInReturn === "/roadmap/" ? "/api/auth/login?return_to=%2Froadmap%2F" : "/login";
  useEffect(() => {
    let alive = true;
    let busy = false;
    async function verify() {
      if (busy) return;
      busy = true;
      try {
        const response = await fetch("/api/auth/session", {
          cache: "no-store",
          signal: AbortSignal.timeout(4000),
        });
        if (!alive) return;
        setValid(response.ok);
        if (response.status === 401) window.location.replace(signInPath);
      } catch {
        if (alive) setValid(false);
      } finally {
        busy = false;
      }
    }
    function wake() {
      setValid(false);
      void verify();
    }
    function visibility() {
      if (document.visibilityState === "visible") wake();
    }
    void verify();
    const timer = window.setInterval(() => void verify(), 15000);
    window.addEventListener("focus", wake);
    window.addEventListener("pageshow", wake);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      alive = false;
      window.clearInterval(timer);
      window.removeEventListener("focus", wake);
      window.removeEventListener("pageshow", wake);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [signInPath]);
  return (
    <>
      <div hidden={!valid} inert={!valid}>
        {clearOnUnverified && !valid ? null : children}
      </div>
      {!valid && (
        <main id="main" aria-live="polite">
          <h1>Verifying your session</h1>
          <p>
            Protected content stays hidden until your session can be verified.
          </p>
          <Link href={signInPath}>Return to sign in</Link>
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
