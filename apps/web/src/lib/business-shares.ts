import type { components } from "@fincopilot/api-client";

export type BusinessProjection = components["schemas"]["BusinessProjection"];
export type ProjectionPage = components["schemas"]["BusinessProjectionPage"];
export const UUID_PATTERN =
  /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
const fields = [
  "id",
  "business_id",
  "amount_minor",
  "currency",
  "currency_exponent",
  "date",
  "merchant",
  "purpose",
]
  .sort()
  .join(",");

export function verifiedProjection(value: BusinessProjection) {
  if (
    Object.keys(value).sort().join(",") !== fields ||
    !UUID_PATTERN.test(value.id) ||
    !UUID_PATTERN.test(value.business_id) ||
    typeof value.amount_minor !== "string" ||
    !/^(?:0|-?[1-9][0-9]*)$/.test(value.amount_minor) ||
    value.amount_minor.length > 20 ||
    !["USD", "EUR"].includes(value.currency) ||
    value.currency_exponent !== 2 ||
    value.purpose !== "business" ||
    !/^\d{4}-\d{2}-\d{2}$/.test(value.date) ||
    !(
      value.merchant === null ||
      (typeof value.merchant === "string" && value.merchant.length <= 255)
    )
  )
    throw new Error("Shared entry unavailable");
  return value;
}

export function shareReference(value: string, origin: string) {
  if (UUID_PATTERN.test(value)) return value.toLowerCase();
  const url = new URL(value, origin);
  const parts = url.pathname.split("/").filter(Boolean);
  if (
    url.origin !== origin ||
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    parts.length !== 2 ||
    parts[0] !== "business-shares" ||
    !UUID_PATTERN.test(parts[1])
  )
    throw new Error("Invalid share link");
  return parts[1].toLowerCase();
}
