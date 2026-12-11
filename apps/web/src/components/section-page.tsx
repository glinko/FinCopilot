import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Button } from "@fincopilot/ui";
import type { Section } from "@/lib/navigation";
import { DemoPanel } from "./demo-panel";
import { ConnectorPanel } from "./connector-panel";
import { QuilttPanel } from "./quiltt-panel";
import { ConnectionsPanel } from "./connections-panel";
import { FinancialBrowser } from "./financial-browser";
import { ReviewInbox } from "./review-inbox";
import { FinancialQuality } from "./financial-quality";
import { PresentationHeading } from "./presentation-heading";

export function SectionPage({ section }: { section: Section }) {
  const today = section.href === "/today";
  return (
    <div className="page-content">
      <PresentationHeading
        href={section.href}
        label={section.label}
        eyebrow={section.eyebrow}
        description={section.description}
      />
      {today ? (
        <DemoPanel view="today" />
      ) : section.label === "Accounts" ? (
        <>
          <ConnectorPanel />
          <QuilttPanel />
          <ConnectionsPanel />
          <DemoPanel view="accounts" />
          <FinancialQuality />
        </>
      ) : section.href === "/review" ? (
        <>
          <ReviewInbox />
          <FinancialQuality />
        </>
      ) : section.href === "/transactions" ? (
        <>
          <FinancialBrowser />
          <FinancialQuality />
        </>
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
