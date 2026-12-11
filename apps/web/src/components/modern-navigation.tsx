"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowLeftRight,
  ChartNoAxesCombined,
  Clock3,
  ListChecks,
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
        : pathname === "/future"
          ? "future"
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
        <Link
          href="/future"
          prefetch={false}
          aria-current={current === "future" ? "page" : undefined}
        >
          <Clock3 aria-hidden="true" size={19} />
          <span>Future</span>
        </Link>
      </div>
      <div className="modern-utilities">
        <Link
          href="/review"
          prefetch={false}
          aria-current={pathname === "/review" ? "page" : undefined}
        >
          <ListChecks aria-hidden="true" size={18} />
          <span>Review</span>
        </Link>
        <Link
          href="/understand"
          prefetch={false}
          aria-current={pathname === "/understand" ? "page" : undefined}
        >
          <ChartNoAxesCombined aria-hidden="true" size={18} />
          <span>Understand</span>
        </Link>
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
