"use client";
import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowUpRight, Menu, Orbit, X } from "lucide-react";
import { sections } from "@/lib/navigation";
import {
  RoleBreadcrumb,
  RoleNavigation,
  useRoleNavigation,
} from "./role-navigation";
import { ModernNavigation } from "./modern-navigation";
import {
  PresentationSwitcher,
  useOptionalPresentation,
} from "./presentation-provider";

import { SignOut } from "@/components/session-guard";
import {
  TenantSelector,
  TenantScopeNote,
  useOptionalTenant,
  useTenant,
} from "@/components/tenant-provider";

export function Brand() {
  const tenant = useOptionalTenant();
  return tenant ? <ScopedBrand /> : <BrandLink name="FinCopilot" logo />;
}
function ScopedBrand() {
  const { configuration, status } = useTenant();
  return status === "ready" && configuration ? (
    <BrandLink
      name={configuration.brand.display_name}
      logo={configuration.brand.logo_asset === "orbit"}
    />
  ) : (
    <BrandLink name="FinCopilot" logo />
  );
}
function BrandLink({ name, logo }: { name: string; logo: boolean }) {
  return (
    <Link href="/" className="brand" aria-label={`${name} home`}>
      {logo && (
        <span className="brand-mark">
          <Orbit size={23} aria-hidden="true" />
        </span>
      )}
      <span>
        {name}
        <span className="brand-dot">.</span>
      </span>
    </Link>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const tenant = useTenant();
  const roles = useRoleNavigation(
    tenant.status === "ready" ? tenant.scope : null,
    pathname,
  );
  const [menu, setMenu] = useState(false);
  const presentation = useOptionalPresentation();
  const modern = presentation?.mode === "MODERN";
  const links = sections.map(({ href, label, icon: Icon }) => (
    <Link
      key={href}
      href={href}
      aria-current={
        pathname === href || pathname.startsWith(href + "/")
          ? "page"
          : undefined
      }
      onClick={() => setMenu(false)}
    >
      <Icon size={19} aria-hidden="true" />
      <span>{label}</span>
    </Link>
  ));
  return (
    <div className={`app-frame${modern ? " presentation-modern" : ""}`}>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <aside className="sidebar">
        <Brand />
        {!modern && <RoleNavigation model={roles} />}
        <div className="sidebar-label">YOUR FINANCIAL SPACE</div>
        <nav aria-label="Main navigation">{links}</nav>
        <div className="sidebar-footer">
          <span className="preview-dot" /> Development preview
          <p>Synthetic only · No bank connected</p>
          <Link href="/business-shares">Shared business entries</Link>
          <Link href="/" className="back-link">
            About this preview <ArrowUpRight size={14} aria-hidden="true" />
          </Link>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <div className="mobile-brand">
            <Brand />
          </div>
          <div className="workspace-switcher">
            <TenantSelector />
          </div>
          <div className="topbar-actions">
            {presentation && <PresentationSwitcher />}
            <span className="badge preview-badge">Synthetic preview</span>
            <SignOut />
            <button
              className="menu-button"
              aria-expanded={menu}
              aria-controls="mobile-navigation"
              aria-label={menu ? "Close navigation" : "Open navigation"}
              onClick={() => setMenu((value) => !value)}
            >
              {menu ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
            </button>
          </div>
        </header>
        <div className="mobile-preview-note">
          Development preview · Synthetic only
        </div>
        <TenantScopeNote />

        {!modern && menu && (
          <div className="mobile-roles">
            <RoleNavigation model={roles} />
          </div>
        )}
        {modern && (
          <div className="modern-roles">
            <RoleNavigation model={roles} />
          </div>
        )}
        <nav
          id="mobile-navigation"
          className="mobile-navigation"
          aria-label="Mobile navigation"
          hidden={!menu || modern}
        >
          {links}
        </nav>
        {modern && <ModernNavigation />}
        <main id="main" tabIndex={-1}>
          <RoleBreadcrumb
            model={roles}
            organization={tenant.configuration?.brand.display_name ?? ""}
          />
          {children}
        </main>
        <footer className="main-footer">
          <span>Built for a clearer financial picture.</span>
          <Link href="/settings/privacy">Privacy & permissions</Link>
        </footer>
      </div>
    </div>
  );
}
