import Link from "next/link";
import { ArrowRight, LockKeyhole, Wallet } from "lucide-react";
import { Button } from "@fincopilot/ui";
import type { Section } from "@/lib/navigation";
import { DemoPanel } from "./demo-panel";
import { ConnectorPanel } from "./connector-panel";
import { QuilttPanel } from "./quiltt-panel";
import { ConnectionsPanel } from "./connections-panel";
import { FinancialBrowser } from "./financial-browser";
import { FinancialQuality } from "./financial-quality";

export function SectionPage({ section }: { section: Section }) {
  const today = section.href === "/today";
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">{section.eyebrow}</span>
          <h1>{today ? "Your money, in focus." : section.label}</h1>
          <p>
            {today
              ? "A little clarity for the decisions ahead."
              : section.description}
          </p>
        </div>
        <span className="page-step">SYNTHETIC DEMO</span>
      </div>
      {today ? (
        <>
          <section className="welcome-card">
            <div className="welcome-copy">
              <span className="badge welcome-badge">A fresh start</span>
              <h2>
                A clearer picture starts
                <br className="desktop-break" /> with your accounts.
              </h2>
              <p>
                Bring your financial life into one place, then explore it at
                your own pace. Try the synthetic connection flow in Accounts.
              </p>
              <Button asChild>
                <Link href="/accounts">
                  <Wallet size={17} aria-hidden="true" />
                  Try a demo connection
                </Link>
              </Button>
              <span className="connection-note">
                <LockKeyhole size={13} aria-hidden="true" /> Unavailable in this
                preview for real banks
              </span>
            </div>
            <div className="welcome-art" aria-hidden="true">
              <div className="art-orbit one" />
              <div className="art-orbit two" />
              <div className="art-center">
                <Wallet size={44} strokeWidth={1.25} />
              </div>
              <div className="art-chip">YOUR FINANCIAL PICTURE</div>
            </div>
          </section>
          <DemoPanel view="today" />
          <div className="content-grid">
            <section className="panel explore-panel">
              <span className="eyebrow">ONE STEP AT A TIME</span>
              <h2>
                Room to understand
                <br />
                what matters.
              </h2>
              <p>
                Explore the preview. These spaces will grow with your financial
                picture.
              </p>
              <Link href="/understand">
                <span>Understand your patterns</span>
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
              <Link href="/future">
                <span>Look a little further ahead</span>
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
              <Link href="/settings/privacy">
                <span>Know your privacy choices</span>
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
              <span className="small-note">
                Insights, forecasts and saved preferences are not active yet.
              </span>
            </section>
          </div>
        </>
      ) : section.label === "Accounts" ? (
        <>
          <ConnectorPanel />
          <QuilttPanel />
          <ConnectionsPanel />
          <DemoPanel view="accounts" />
          <FinancialQuality />
        </>
      ) : section.href === "/transactions" || section.href === "/review" ? (
        <><FinancialBrowser review={section.href === "/review"} /><FinancialQuality /></>
      ) : section.href === "/connections" ? (
        <ConnectionsPanel />
      ) : (
        <section className="panel feature-panel">
          <span className="feature-icon">
            <section.icon size={30} strokeWidth={1.5} aria-hidden="true" />
          </span>
          <span className="badge neutral-badge">Not available yet</span>
          <h2>This space is taking shape</h2>
          <p>{section.description}</p>
          <p className="small-note">
            This is a navigation preview. No live data or active financial
            feature is shown.
          </p>
          <Button asChild variant="outline">
            <Link href="/today">
              Back to Today <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </Button>
        </section>
      )}
    </div>
  );
}
