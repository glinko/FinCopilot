"use client";

import { useEffect, useState, type CSSProperties } from "react";
import Link from "next/link";
import {
  publicBrand,
  validBrandSlug,
  type EntryStage,
  type PublicBrand,
} from "@/lib/public-brand";

const labels = {
  login: "Sign in",
  register: "Create your account",
  verify: "Verify your email",
  reset: "Recover your account",
  error: "Start sign-in again",
};

export function BrandedEntry({
  slug,
  stage,
}: {
  slug: string;
  stage: EntryStage;
}) {
  const [result, setResult] = useState<{
    key: string;
    brand: PublicBrand | null;
    failed: boolean;
  } | null>(null);
  const [attempt, retry] = useState(0);
  const key = `${slug}:${attempt}`;
  const brand = result?.key === key ? result.brand : null;
  const failed = result?.key === key && result.failed;
  useEffect(() => {
    let current = true;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    void (async () => {
      try {
        if (!validBrandSlug(slug)) throw new Error();
        const response = await fetch(`/api/v1/public/tenants/${slug}`, {
          cache: "no-store",
          credentials: "omit",
          signal: controller.signal,
        });
        if (!response.ok) throw new Error();
        const value = publicBrand(await response.json(), slug);
        if (current) setResult({ key, brand: value, failed: false });
      } catch {
        if (current) setResult({ key, brand: null, failed: true });
      } finally {
        clearTimeout(timer);
      }
    })();
    return () => {
      current = false;
      controller.abort();
      clearTimeout(timer);
    };
  }, [slug, key]);
  const path = validBrandSlug(slug) ? `/t/${slug}` : "/login";
  const usable = brand?.methods.some(
    (method) =>
      method.method === "username_password" && method.state === "verified",
  );
  const registration = stage === "register";
  const closed = registration && brand?.enrollment_mode === "closed";
  const style = brand
    ? ({
        "--entry-accent": brand.accent_color,
        "--entry-canvas": brand.canvas_color,
        "--entry-text": brand.text_color,
      } as CSSProperties)
    : undefined;
  return (
    <div className="auth-page branded-entry" style={style}>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Link className="brand" href={brand ? `${path}/login` : "/login"}>
        {/* Immutable owned asset; no publisher-controlled URL or mutable icon package. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/brand/orbit-v1.svg" width="30" height="30" alt="" />
        {brand?.display_name ?? "FinCopilot"}
      </Link>
      <main
        id="main"
        className="panel auth-card"
        tabIndex={-1}
        aria-busy={!brand && !failed}
      >
        {!brand ? (
          <>
            <h1>
              {failed
                ? "Organization entry unavailable"
                : "Checking organization entry…"}
            </h1>
            <p role="status">
              {failed
                ? "We couldn’t load a published sign-in page. Retry, or use the general sign-in page."
                : "Checking the current sign-in options."}
            </p>
            {failed && (
              <button type="button" onClick={() => retry((a) => a + 1)}>
                Retry
              </button>
            )}
            <Link className="text-link" href="/login">
              General sign-in
            </Link>
          </>
        ) : (
          <>
            <h1>{closed ? "Registration is closed" : labels[stage]}</h1>
            {stage === "error" && (
              <p role="status">
                Your sign-in attempt could not be completed, or the
                organization’s settings changed. Start a new attempt.
              </p>
            )}
            {closed ? (
              <p>
                Existing members can still sign in. Ask your organization about
                joining.
              </p>
            ) : (
              <>
                <p>
                  {stage === "verify"
                    ? "Email verification is completed on the identity provider’s page. Sign in there to resume any required verification."
                    : stage === "reset"
                      ? "Continue to the identity provider and use its recovery option if available. If recovery is unavailable, contact your organization."
                      : "Continue to Keycloak, our identity provider. Your password is entered on its page."}
                </p>
                {registration && (
                  <p>
                    Creating an account does not join this organization. Joining
                    requires a separate confirmation and the organization’s
                    current policy.
                  </p>
                )}
                {usable ? (
                  <a
                    className="text-link"
                    href={`/api/auth/login?tenant=${slug}${registration ? "&mode=register" : ""}`}
                  >
                    {registration
                      ? "Create account with Keycloak"
                      : "Continue with Keycloak"}
                  </a>
                ) : (
                  <p role="status">
                    No sign-in method is available. Contact your organization.
                  </p>
                )}
              </>
            )}
            <nav aria-label="Account options" className="entry-options">
              <Link href={`${path}/login`}>Sign in</Link>
              {brand.enrollment_mode !== "closed" && (
                <Link href={`${path}/register`}>Create account</Link>
              )}
              <Link href={`${path}/verify`}>Email verification</Link>
              <Link href={`${path}/reset`}>Account recovery</Link>
            </nav>
            <nav
              aria-label="Organization information"
              className="entry-options"
            >
              <Link href={brand.terms_path}>Terms</Link>
              <Link href={brand.privacy_path}>Privacy</Link>
              <Link href={brand.support_path}>Help</Link>
            </nav>
          </>
        )}
      </main>
      <p className="small-note">Development preview · Synthetic data only</p>
    </div>
  );
}
