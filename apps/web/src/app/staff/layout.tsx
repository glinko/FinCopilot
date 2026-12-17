import type { ReactNode } from "react";
import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { AppShell } from "@/components/app-shell";
import { PresentationProvider } from "@/components/presentation-provider";
import "./review.css";

export default function StaffLayout({ children }: { children: ReactNode }) {
  return (
    <SessionGuard clearOnUnverified>
      <PresentationProvider>
        <TenantProvider>
          <AppShell>
            <TenantBoundary>{children}</TenantBoundary>
          </AppShell>
        </TenantProvider>
      </PresentationProvider>
    </SessionGuard>
  );
}
