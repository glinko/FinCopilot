"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowLeftRight,
  Clock3,
  LayoutDashboard,
  Settings2,
  Wallet,
} from "lucide-react";

/** Names change; canonical resource routes and domain components do not. */
export function ModernNavigation() {
  const pathname = usePathname();
  const current =
    pathname === "/today"
      ? "present"
      : pathname === "/transactions" || pathname.startsWith("/transactions/")
        ? "past"
        : null;
  return (
    <nav className="modern-navigation" aria-label="Modern perspectives">
      <div className="modern-perspectives">
        <Link
          href="/transactions"
          prefetch={false}
          aria-current={current === "past" ? "page" : undefined}
        >
          <ArrowLeftRight aria-hidden="true" size={19} />
          <span>Past</span>
        </Link>
        <Link
          href="/today"
          prefetch={false}
          aria-current={current === "present" ? "page" : undefined}
        >
          <LayoutDashboard aria-hidden="true" size={19} />
          <span>Present</span>
        </Link>
        <button type="button" disabled aria-label="Future — not available yet">
          <Clock3 aria-hidden="true" size={19} />
          <span>
            Future<small>Not available yet</small>
          </span>
        </button>
      </div>
      <div className="modern-utilities">
        <Link href="/accounts" prefetch={false}>
          <Wallet aria-hidden="true" size={18} />
          <span>Accounts</span>
        </Link>
        <Link href="/settings" prefetch={false}>
          <Settings2 aria-hidden="true" size={18} />
          <span>Settings</span>
        </Link>
      </div>
    </nav>
  );
}
