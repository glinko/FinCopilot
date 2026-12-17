"use client";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { useDashboardCatalog } from "./use-dashboard-catalog";
import { readInvitations } from "@/lib/participant-invitations";
import type { TenantScope } from "@/lib/tenant-controller";

export function InvitationSummary({ scope }: { scope: TenantScope }) {
  const { value } = useDashboardCatalog(scope, readInvitations);
  return (
    <>
      <p>
        {value === undefined
          ? "Checking invitations…"
          : value === null
            ? "Invitation totals are unavailable."
            : value.length === 50
              ? "Pending count unavailable for a limited list."
              : "Pending invitations · " +
                value.filter((i) => i.status === "pending").length}
      </p>
      <Link href="/organization/invitations" prefetch={false}>
        Manage invitations <ArrowUpRight size={16} aria-hidden />
      </Link>
      <p>Customer enrollment is separate from participant invitations.</p>
    </>
  );
}
