import Link from "next/link";

export default function Terms() {
  return (
    <main id="main" className="panel legal-page">
      <h1>Development preview terms</h1>
      <p>
        FinCopilot development preview uses synthetic financial records only. It
        provides financial information and decision support, not banking,
        payments, tax filing or investment execution.
      </p>
      <p>
        Creating an identity does not join an organization. Joining creates only
        customer membership and your own empty workspace. Bank access, data
        processing and human financial review require their separate applicable
        permissions and consent.
      </p>
      <p>
        Version 1. Your joining screen shows the exact version and text for
        confirmation.
      </p>
      <Link href="/login">Back to sign-in</Link>
    </main>
  );
}
