import { TenantMembers } from "@/components/tenant-members";

export default function OrganizationSettings() {
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <h1>Your organization</h1>
          <p>Manage participants in the selected organization.</p>
        </div>
      </div>
      <TenantMembers />
    </div>
  );
}
