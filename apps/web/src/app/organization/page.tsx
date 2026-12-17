import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { AppShell } from "@/components/app-shell";
import { PresentationProvider } from "@/components/presentation-provider";
import { OrganizationOverview } from "@/components/organization-overview";

export const metadata = { title: "Organization administration" };

export default function OrganizationOverviewPage() {
  return (
    <SessionGuard clearOnUnverified>
      <PresentationProvider>
        <TenantProvider>
          <AppShell>
            <TenantBoundary>
              <OrganizationOverview />
            </TenantBoundary>
          </AppShell>
        </TenantProvider>
      </PresentationProvider>
    </SessionGuard>
  );
}
