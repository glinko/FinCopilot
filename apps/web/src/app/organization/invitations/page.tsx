import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { AppShell } from "@/components/app-shell";
import { PresentationProvider } from "@/components/presentation-provider";
import { OrganizationInvitations } from "./admin";

export const metadata = { title: "Participant invitations" };

export default function OrganizationInvitationsPage() {
  return (
    <SessionGuard clearOnUnverified>
      <PresentationProvider>
        <TenantProvider>
          <AppShell>
            <TenantBoundary>
              <OrganizationInvitations />
            </TenantBoundary>
          </AppShell>
        </TenantProvider>
      </PresentationProvider>
    </SessionGuard>
  );
}
