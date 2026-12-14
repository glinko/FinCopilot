import Link from "next/link";

export default function Privacy() {
  return (
    <main id="main" className="panel legal-page">
      <h1>Development preview privacy</h1>
      <p>
        The preview associates your verified identity with explicit organization
        membership. It records the version of the terms and privacy notice you
        confirm. Organization membership does not reveal other customers’
        accounts or transactions.
      </p>
      <p>
        Contact verification, invitations and account recovery are separate from
        financial-data consent. Use only synthetic records. Privacy and
        permissions settings provide the available consent and data-lifecycle
        controls; no external delivery or production readiness is promised by
        this preview.
      </p>
      <p>
        Version 1. Your joining screen shows the exact version and text for
        confirmation.
      </p>
      <Link href="/login">Back to sign-in</Link>
    </main>
  );
}
