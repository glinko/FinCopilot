import { TenantMembers } from "@/components/tenant-members";
import { CustomerEnrollmentAdmin } from "@/components/customer-enrollment-admin";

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
      <div id="enrollment">
        <CustomerEnrollmentAdmin />
      </div>
    </div>
  );
}
