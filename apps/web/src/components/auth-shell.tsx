import Link from "next/link";
import { LockKeyhole, Orbit } from "lucide-react";
export function AuthShell({
  register = false,
  authRetry = false,
}: {
  register?: boolean;
  authRetry?: boolean;
}) {
  return (
    <div className="auth-page">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Link className="brand" href="/">
        <span className="brand-mark">
          <Orbit size={23} aria-hidden="true" />
        </span>
        FinCopilot.
      </Link>
      <main id="main" className="panel auth-card" tabIndex={-1}>
        <span className="badge preview-badge">Development preview</span>
        <LockKeyhole className="auth-icon" size={32} aria-hidden="true" />
        <h1>
          {register
            ? "Your next chapter starts here."
            : "A clearer picture awaits."}
        </h1>
        {authRetry && !register && (
          <p role="status">
            We couldn’t finish signing you in. Start sign-in again. If you just
            registered, sign in to continue.
          </p>
        )}
        <p>
          Continue to our identity provider to{" "}
          {register ? "create your development account" : "sign in"}. Your
          password is entered on the provider’s page.
        </p>
        <a
          className="text-link"
          href={register ? "/api/auth/login?mode=register" : "/api/auth/login"}
        >
          {register
            ? "Create an account with Keycloak"
            : "Sign in with Keycloak"}
        </a>
        <Link className="text-link" href="/">
          About FinCopilot
        </Link>
        <div className="auth-divider" />
        <Link
          className="small-note text-link"
          href={register ? "/login" : "/register"}
        >
          {register
            ? "Already have an account? Sign in"
            : "Create a development account"}
        </Link>
      </main>
      <span className="small-note">Synthetic only · No bank connection</span>
    </div>
  );
}
