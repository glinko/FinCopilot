import Link from "next/link";
import { OnboardingJourney } from "@/components/onboarding-journey";
import { TenantWorkspaceGate } from "@/components/tenant-provider";
export default function Onboarding() {
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">GETTING STARTED</span>
          <h1>A small step toward clarity.</h1>
          <p>Choose your financial context, then explore a synthetic demo.</p>
        </div>
      </div>
      <TenantWorkspaceGate>
        <OnboardingJourney />
      </TenantWorkspaceGate>
      <Link className="text-link" href="/today">
        Back to Today
      </Link>
    </div>
  );
}
