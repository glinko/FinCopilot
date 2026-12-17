"use client";
import Link from "next/link";
import { ArrowRight, Mail } from "lucide-react";
import { useSyncExternalStore } from "react";
import { isolatedCatalog } from "@/lib/dashboard-catalog";

const subscribe = () => () => {};
export function InvitationInboxLink() {
  const visible = useSyncExternalStore(subscribe, isolatedCatalog, () => false);
  if (!visible) return null;
  return (
    <Link prefetch={false} className="panel settings-link" href="/invitations">
      <Mail aria-hidden="true" />
      <h2>Participant invitations</h2>
      <p>Review invitations addressed to your signed-in account.</p>
      <span>
        Open invitations <ArrowRight size={17} aria-hidden="true" />
      </span>
    </Link>
  );
}
