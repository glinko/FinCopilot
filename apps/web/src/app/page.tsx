import Link from "next/link";
import { ArrowRight, Compass, LockKeyhole, Orbit } from "lucide-react";
import { Button } from "@fincopilot/ui";

export default function Landing() {
  return (
    <div className="landing">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="landing-header">
        <Link className="brand" href="/" aria-label="FinCopilot home">
          <span className="brand-mark">
            <Orbit size={23} aria-hidden="true" />
          </span>
          FinCopilot<span className="brand-dot">.</span>
        </Link>
        <span className="badge preview-badge">Development preview</span>
      </header>
      <main id="main" className="landing-main" tabIndex={-1}>
        <span className="eyebrow">A CLEARER FINANCIAL PICTURE</span>
        <h1>
          Understand today.
          <br />
          <span>Plan what’s next.</span>
        </h1>
        <p>
          A thoughtful home for your personal and small-business finances. Start
          by exploring the foundation preview.
        </p>
        <Button asChild>
          <Link href="/today">
            Explore the preview <ArrowRight size={18} aria-hidden="true" />
          </Link>
        </Button>
        <div className="landing-note">
          <LockKeyhole size={15} aria-hidden="true" /> Synthetic only. No bank
          account is connected.
        </div>
        <div className="landing-preview">
          <Compass size={34} strokeWidth={1.5} aria-hidden="true" />
          <div>
            <h2>A foundation for what comes next</h2>
            <p>
              Navigation and settings layouts are ready to explore. Sign-in,
              financial data, insights and AI features are not active yet.
            </p>
          </div>
        </div>
      </main>
      <footer className="landing-footer">
        <span>FinCopilot · Foundation preview</span>
        <Link href="/settings/privacy">Privacy preview</Link>
      </footer>
    </div>
  );
}
