import { WorkspaceSettingsForm } from "@/components/workspace-forms";
import { TenantWorkspaceGate } from "@/components/tenant-provider";
export default function WorkspaceSettings() {
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">SETTINGS / WORKSPACE</span>
          <h1>Your workspace</h1>
          <p>
            Workspace settings are awaiting organization access integration.
          </p>
        </div>
      </div>
      <TenantWorkspaceGate>
        <WorkspaceSettingsForm />
      </TenantWorkspaceGate>
    </div>
  );
}
