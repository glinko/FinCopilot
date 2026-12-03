import Link from "next/link";
import { WorkspaceCreation } from "@/components/workspace-forms";
import { TenantWorkspaceGate } from "@/components/tenant-provider";
export default function Onboarding() {
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">GETTING STARTED</span>
          <h1>A small step toward clarity.</h1>
          <p>
            Personal, household and business setup will be available after
            workspace access is connected for your organization.
          </p>
        </div>
      </div>
      <TenantWorkspaceGate>
        <WorkspaceCreation />
      </TenantWorkspaceGate>
      <Link className="text-link" href="/today">
        Back to Today
      </Link>
    </div>
  );
}
