"use client";
import { useOptionalPresentation } from "./presentation-provider";

/** Only display names change. Resource routes and financial children stay put. */
export function PresentationHeading({
  href,
  label,
  eyebrow,
  description,
}: {
  href: string;
  label: string;
  eyebrow: string;
  description: string;
}) {
  const modern = useOptionalPresentation()?.mode === "MODERN";
  const today = href === "/today";
  return (
    <div className="page-heading">
      <div>
        {!modern && <span className="eyebrow">{eyebrow}</span>}
        <h1>
          {modern && today
            ? "Present"
            : modern && href === "/transactions"
              ? "Past"
              : today
                ? "Your money, in focus."
                : label}
        </h1>
        <p>
          {today ? "A little clarity for the decisions ahead." : description}
        </p>
      </div>
      <span className="page-step">SYNTHETIC DEMO</span>
    </div>
  );
}
