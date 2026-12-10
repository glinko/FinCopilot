import { createApiClient, type components } from "@fincopilot/api-client";
import { browserIdentity } from "./tenants";
import { verificationFetch } from "./verification-fetch";

export type PresentationPreference =
  components["schemas"]["PresentationPreference"];
export type PresentationMode = PresentationPreference["effective_mode"];
export type PresentationChoice = PresentationPreference["choice"];

export class PresentationError extends Error {
  constructor(public readonly conflict = false) {
    super(
      conflict
        ? "Presentation changed. Reload before saving."
        : "Presentation preference unavailable.",
    );
  }
}

export function validatePreference(
  value: unknown,
  principal: string,
): PresentationPreference {
  const p = value as PresentationPreference | null;
  const fields = [
    "principal_id",
    "choice",
    "revision",
    "updated_at",
    "default_mode",
    "effective_mode",
    "modern_available",
    "fallback_reason",
    "rollout_revision",
    "contract_version",
  ];
  const mode = (v: unknown) => v === "CLASSIC" || v === "MODERN";
  if (
    !p ||
    Object.keys(p).sort().join("|") !== fields.sort().join("|") ||
    p.principal_id !== principal ||
    p.contract_version !== "presentation-v1" ||
    !(p.choice === null || mode(p.choice)) ||
    !mode(p.default_mode) ||
    !mode(p.effective_mode) ||
    !Number.isSafeInteger(p.revision) ||
    p.revision < 0 ||
    p.revision > 2147483646 ||
    !Number.isSafeInteger(p.rollout_revision) ||
    p.rollout_revision < 1 ||
    typeof p.modern_available !== "boolean" ||
    !(
      p.updated_at === null ||
      (typeof p.updated_at === "string" &&
        Number.isFinite(Date.parse(p.updated_at)))
    )
  )
    throw new PresentationError();
  const requested = p.choice ?? p.default_mode;
  const fallback = requested === "MODERN" && !p.modern_available;
  if (
    p.effective_mode !== (fallback ? "CLASSIC" : requested) ||
    p.fallback_reason !== (fallback ? "modern_unavailable" : null)
  )
    throw new PresentationError();
  return p;
}

export interface PresentationGateway {
  read(signal: AbortSignal): Promise<PresentationPreference>;
  write(
    current: PresentationPreference,
    choice: PresentationChoice,
    signal: AbortSignal,
  ): Promise<PresentationPreference>;
}
function api() {
  return createApiClient({
    baseUrl: window.location.origin,
    fetch: verificationFetch,
  });
}
export const presentationGateway: PresentationGateway = {
  async read(signal) {
    const identity = await api().GET("/api/auth/session", {
      cache: "no-store",
      signal,
    });
    if (!identity.data) throw new PresentationError();
    const principal = browserIdentity(identity.data).actor;
    const result = await api().GET("/api/v1/users/me/presentation", {
      cache: "no-store",
      signal,
    });
    if (!result.data) throw new PresentationError();
    return validatePreference(result.data, principal);
  },
  async write(current, choice, signal) {
    const identity = await api().GET("/api/auth/session", {
      cache: "no-store",
      signal,
    });
    if (
      !identity.data ||
      browserIdentity(identity.data).actor !== current.principal_id ||
      !/^[a-f0-9]{64}$/.test(identity.data.csrf_token)
    )
      throw new PresentationError();
    const result = await api().PATCH("/api/v1/users/me/presentation", {
      params: { header: { "x-preference-principal": current.principal_id } },
      body: { choice, expected_revision: current.revision },
      headers: {
        "X-CSRF-Token": identity.data.csrf_token,
      },
      cache: "no-store",
      signal,
    });
    if (!result.data)
      throw new PresentationError(result.response.status === 409);
    const next = validatePreference(result.data, current.principal_id);
    if (next.revision !== current.revision + 1 || next.choice !== choice)
      throw new PresentationError();
    return next;
  },
};

/** Presentation changes retain this authorized view; neither mode grants access.
 * Financial payloads are the existing generated DTOs, not a second money model.
 * Consumers must invalidate on scope/data revision changes before rendering. */
export type PresentationView<T> = Readonly<{
  authorityKey: string;
  dataRevision: string;
  href: string;
  data: T;
}>;
export type DraftDecision = "save" | "discard" | "cancel";
export interface PresentationDraft {
  dirty(): boolean;
  decide(): Promise<DraftDecision>;
  save(): Promise<boolean>;
  discard(): void;
}

/** Callers supply a live authority key, not a cached permission boolean. Route,
 * query/period/currency filters and DTO identity are preserved. Failed saves and
 * revoked context prevent switching, even if preference persistence succeeded. */
export async function changePresentation<T>(
  view: PresentationView<T>,
  currentAuthority: () => Pick<
    PresentationView<T>,
    "authorityKey" | "dataRevision"
  > | null,
  draft: PresentationDraft,
  persist: () => Promise<PresentationPreference>,
): Promise<{
  preference: PresentationPreference;
  view: PresentationView<T>;
} | null> {
  const current = () => {
    const proof = currentAuthority();
    return (
      proof?.authorityKey === view.authorityKey &&
      proof?.dataRevision === view.dataRevision
    );
  };
  if (!current()) return null;
  if (draft.dirty()) {
    const decision = await draft.decide();
    if (!current() || decision === "cancel") return null;
    if (decision === "save" && !(await draft.save())) return null;
    if (!current()) return null;
    if (decision === "discard") draft.discard();
  }
  if (!current()) return null;
  const preference = await persist();
  return current() ? { preference, view } : null;
}

export function presentationLabel(
  section: "today" | "transactions" | "understand" | "review" | "future",
  mode: PresentationMode,
) {
  if (mode === "MODERN" && section === "today") return "Present";
  if (mode === "MODERN" && section === "transactions") return "Past";
  return {
    today: "Today",
    transactions: "Transactions",
    understand: "Understand",
    review: "Review",
    future: "Future",
  }[section];
}
