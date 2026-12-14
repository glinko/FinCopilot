import type { components } from "@fincopilot/api-client";
import { contrast } from "@/lib/tenants";

export type PublicBrand = components["schemas"]["PublicBrandView"];
export type EntryStage = "login" | "register" | "verify" | "reset" | "error";
export const validBrandSlug = (slug: string) =>
  /^[a-z][a-z0-9-]{0,62}$/.test(slug);

// Only an authenticated publisher can supply this projection. Validate again at
// the rendering boundary: network responses never become arbitrary CSS or URLs.
export function publicBrand(value: unknown, slug: string): PublicBrand {
  if (!value || typeof value !== "object") throw new Error("Entry unavailable");
  const v = value as Record<string, unknown>;
  const methods = [
    "username_password",
    "email_password",
    "phone",
    "google",
    "apple",
    "facebook",
  ];
  if (
    !validBrandSlug(slug) ||
    v.slug !== slug ||
    !Number.isSafeInteger(v.revision) ||
    Number(v.revision) < 1 ||
    Number(v.revision) > 2147483647 ||
    v.policy_revision !== v.revision ||
    typeof v.display_name !== "string" ||
    !v.display_name.trim() ||
    v.display_name.length > 100 ||
    /[<>\p{Cc}\p{Cf}]/u.test(v.display_name) ||
    v.logo_asset !== "orbit" ||
    v.logo_revision !== 1 ||
    ![v.accent_color, v.canvas_color, v.text_color].every(
      (c) => typeof c === "string" && /^#[0-9a-fA-F]{6}$/.test(c),
    ) ||
    v.terms_path !== "/terms" ||
    v.privacy_path !== "/privacy" ||
    v.support_path !== "/support" ||
    !["closed", "invite_only", "approval_required", "open_customer"].includes(
      String(v.enrollment_mode),
    ) ||
    !Array.isArray(v.methods) ||
    !v.methods.length ||
    v.methods.length > 6 ||
    !v.methods.every((m: unknown) => {
      if (!m || typeof m !== "object") return false;
      const item = m as Record<string, unknown>;
      const state =
        item.method === "username_password"
          ? "verified"
          : item.method === "email_password"
            ? "compatibility_unverified"
            : "not_configured";
      return (
        methods.includes(String(item.method)) &&
        item.level === "L1" &&
        item.state === state
      );
    }) ||
    new Set(v.methods.map((m) => m.method)).size !== v.methods.length
  )
    throw new Error("Entry unavailable");
  if (
    contrast(String(v.text_color), String(v.canvas_color)) < 4.5 ||
    contrast(String(v.accent_color), String(v.canvas_color)) < 4.5
  )
    throw new Error("Entry unavailable");
  return value as PublicBrand;
}
