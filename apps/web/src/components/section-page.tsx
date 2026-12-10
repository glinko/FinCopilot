import Link from "next/link";
import { ArrowRight } from "lucide-react";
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
        <DemoPanel view="today" />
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
