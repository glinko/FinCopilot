import {
  TenantWorkspaceProvider,
  WorkspaceSelector,
  WorkspaceScopeNote,
} from "@/components/workspace-provider";
import { AppShell } from "@/components/app-shell";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import Link from "next/link";
import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { PresentationProvider } from "@/components/presentation-provider";
export default async function WorkspaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const cookie = (await cookies()).get("fc_session")?.value;
  if (!cookie || !/^[a-f0-9]{64}$/.test(cookie)) redirect("/login");
  let status = 503;
  try {
    const response = await fetch("http://api:8000/api/auth/session", {
      headers: { Cookie: `fc_session=${cookie}` },
      cache: "no-store",
      signal: AbortSignal.timeout(4000),
    });
    status = response.status;
  } catch {
    /* A private dependency outage fails closed. */
  }
  if (status === 401) redirect("/login");
  if (status !== 200)
    return (
      <main id="main">
        <h1>Session unavailable</h1>
        <p>We couldn’t verify your session. Please try again.</p>
        <Link href="/login">Return to sign in</Link>
      </main>
    );
  return (
    <SessionGuard clearOnUnverified>
      <PresentationProvider>
        <TenantProvider>
          <AppShell>
            <TenantBoundary>
              <TenantWorkspaceProvider>
                <WorkspaceSelector />
                <WorkspaceScopeNote />
                {children}
              </TenantWorkspaceProvider>
            </TenantBoundary>
          </AppShell>
        </TenantProvider>
      </PresentationProvider>
    </SessionGuard>
  );
}
