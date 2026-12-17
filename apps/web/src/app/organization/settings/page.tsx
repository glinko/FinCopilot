import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { AppShell } from "@/components/app-shell";
import { PresentationProvider } from "@/components/presentation-provider";
import { OrganizationPreferences } from "./preferences";

export const metadata = { title: "Organization settings" };

export default function OrganizationPreferencesPage() {
  return (
    <SessionGuard clearOnUnverified>
      <PresentationProvider>
        <TenantProvider>
          <AppShell>
            <TenantBoundary>
              <OrganizationPreferences />
            </TenantBoundary>
          </AppShell>
        </TenantProvider>
      </PresentationProvider>
    </SessionGuard>
  );
}
