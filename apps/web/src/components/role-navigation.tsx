"use client";
import { useId } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { useRouter } from "next/navigation";
import type { TenantScope } from "@/lib/tenant-controller";
import {
  profiles,
  tools,
  readNavigation,
  saveNavigation,
  type Navigation,
  type Tool,
} from "@/lib/dashboard-catalog";
import { useDashboardCatalog } from "./use-dashboard-catalog";
import "./role-navigation.css";

export function useRoleNavigation(scope: TenantScope | null, path: string) {
  const { value, saving, store, retry } = useDashboardCatalog(
    scope,
    readNavigation,
    // Empty menus have no visible permissions to revoke. Recheck on
    // focus, page return and scope change without competing with Owner reads.
    (navigation) => navigation.tools.length > 0,
  );
  const current = value?.tools.find(
    (t) => t.available && tools[t.key].href === path.replace(/\/$/, ""),
  );
  function persist(
    expanded: Navigation["expanded"],
    active: Navigation["active_tool"],
  ) {
    if (!scope || !value) return Promise.resolve(false);
    return store((signal) =>
      saveNavigation(scope, signal, value, expanded, active),
    );
  }
  return { value, current, saving, persist, retry };
}

type Model = ReturnType<typeof useRoleNavigation>;
export function RoleNavigation({ model }: { model: Model }) {
  if (model.value === null)
    return (
      <button type="button" className="role-retry" onClick={model.retry}>
        Retry organization tools
      </button>
    );
  if (!model.value?.tools.length) return null;
  return (
    <nav
      aria-label="Organization roles"
      className="role-navigation"
      aria-busy={model.saving}
    >
      {(Object.keys(profiles) as Tool["profile"][]).map((profile) => {
        const leaves = model.value!.tools.filter((t) => t.profile === profile);
        return leaves.length ? (
          <Group
            key={profile}
            profile={profile}
            leaves={leaves}
            model={model}
          />
        ) : null;
      })}
    </nav>
  );
}

function Group({
  profile,
  leaves,
  model,
}: {
  profile: Tool["profile"];
  leaves: Tool[];
  model: Model;
}) {
  const id = useId(),
    router = useRouter();
  const { value, current, saving, persist } = model;
  if (!value) return null;
  const { expanded, active_tool } = value;
  const open = expanded.includes(profile);
  const Icon = open ? ChevronDown : ChevronRight;
  return (
    <div>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        aria-disabled={saving}
        onClick={() => {
          if (!saving)
            void persist(
              open
                ? expanded.filter((p) => p !== profile)
                : [...expanded, profile],
              current?.key ?? active_tool,
            );
        }}
      >
        <Icon size={16} aria-hidden="true" />
        <span>{profiles[profile]}</span>
        {!open && current?.profile === profile && <small>Current</small>}
      </button>
      <div id={id} hidden={!open}>
        {(Object.keys(tools) as Tool["key"][]).map((key) => {
          const leaf = leaves.find((t) => t.key === key);
          if (!leaf) return null;
          const { href, label } = tools[key];
          if (!leaf.available || !href)
            return (
              <button type="button" key={key} disabled>
                {label} · Not yet available
              </button>
            );
          return (
            <a
              key={key}
              href={href + "/"}
              aria-current={current?.key === key ? "page" : undefined}
              aria-disabled={saving}
              onClick={(event) => {
                if (
                  event.ctrlKey ||
                  event.metaKey ||
                  event.shiftKey ||
                  event.altKey
                )
                  return;
                event.preventDefault();
                if (!saving)
                  void persist(expanded, key).then((ok) => {
                    if (ok) router.push(href + "/");
                  });
              }}
            >
              {label}
            </a>
          );
        })}
      </div>
    </div>
  );
}

export function RoleBreadcrumb({
  model,
  organization,
}: {
  model: Model;
  organization: string;
}) {
  const { current } = model;
  return current ? (
    <p className="role-breadcrumb">
      {organization} / {profiles[current.profile]} /{" "}
      <strong>{tools[current.key].label}</strong>
    </p>
  ) : null;
}
