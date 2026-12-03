import Link from "next/link";
import { Button } from "@fincopilot/ui";
import { ShieldCheck } from "lucide-react";
export default function PrivacySettings() {
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">SETTINGS / PRIVACY</span>
          <h1>Privacy & permissions</h1>
          <p>Your choices should always be clear.</p>
        </div>
      </div>
      <section className="panel settings-form">
        <ShieldCheck className="settings-symbol" aria-hidden="true" />
        <span className="badge neutral-badge">No preferences saved</span>
        <h2>Data permissions</h2>
        <p>
          This preview has no connected bank data. These controls are not active
          and do not represent consent.
        </p>
        <label htmlFor="data-sharing">Optional data sharing</label>
        <select
          id="data-sharing"
          disabled
          defaultValue=""
          aria-describedby="privacy-note"
        >
          <option value="">Not configured</option>
        </select>
        <label htmlFor="ai-processing">Financial data for AI</label>
        <select id="ai-processing" disabled defaultValue="">
          <option value="">Not configured</option>
        </select>
        <p id="privacy-note" className="small-note">
          No setting is submitted or stored. No financial data is sent to an AI
          service.
        </p>
        <Button disabled>Save preferences</Button>
        <Link className="text-link" href="/settings">
          Back to Settings
        </Link>
      </section>
    </div>
  );
}
