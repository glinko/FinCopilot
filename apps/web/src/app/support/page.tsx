import Link from "next/link";

export default function Support() {
  return (
    <main id="main" className="panel legal-page">
      <h1>Sign-in help</h1>
      <p>
        If sign-in fails, start a new attempt. Passwords and any enabled
        recovery are handled by Keycloak, our identity provider.
      </p>
      <p>
        For an invitation, registration approval or an unavailable organization,
        contact the organization that invited you. Do not send passwords,
        recovery links or bank credentials.
      </p>
      <Link href="/login">Start sign-in again</Link>
    </main>
  );
}
