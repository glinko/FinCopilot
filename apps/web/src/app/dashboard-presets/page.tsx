import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { AppShell } from "@/components/app-shell";
import { PresentationProvider } from "@/components/presentation-provider";
import { DashboardPresets } from "./editor";

export const metadata = { title: "Dashboard presets" };

export default function DashboardPresetsPage() {
  return (
    <SessionGuard clearOnUnverified>
      <PresentationProvider>
        <TenantProvider>
          <AppShell>
            <TenantBoundary>
              <DashboardPresets />
            </TenantBoundary>
          </AppShell>
        </TenantProvider>
      </PresentationProvider>
    </SessionGuard>
  );
}
