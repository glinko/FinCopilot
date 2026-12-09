import type { PortalData, Task } from "./portal";

export type Component = {
  id: string;
  title: string;
  summary: string;
  layer: number;
  tasks: string[];
  phases?: number[];
  related: string[];
  boundary: string;
};
const ids = (phase: number, ...steps: number[]) =>
  steps.map((n) => `P${phase}-${String(n).padStart(2, "0")}`);
export const layers = [
  "Sources & connectivity",
  "Platform & financial engine",
  "Organizations & authority",
  "Experiences & future capabilities",
];
export const components: Component[] = [
  {
    id: "quiltt",
    title: "Quiltt · MX / Finicity",
    layer: 0,
    tasks: [...ids(1, 2, 3, 4, 5, 7), ...ids(2, 28, 29, 30)],
    related: ["gateway"],
    summary:
      "Protected connection, provider profiles and per-upstream Sandbox evidence. Direct and mediated routes are distinct.",
    boundary:
      "A configured provider is not proof of a working hosted integration. Read-only; authorized Sandbox only.",
  },
  {
    id: "plaid",
    title: "Plaid Sandbox",
    layer: 0,
    tasks: ids(2, 25),
    related: ["gateway", "quiltt"],
    summary:
      "Direct integration and a separate assessment of the Quiltt route, including credential compatibility.",
    boundary:
      "Planned capability; no production banking or assumed Quiltt support.",
  },
  {
    id: "fingoal",
    title: "FinGoal enrichment",
    layer: 0,
    tasks: ids(1, 15),
    related: ["taxonomy"],
    summary:
      "Provider enrichment is kept separate from bank facts and protected user decisions.",
    boundary:
      "Accepted task scope does not establish every production/provider entitlement.",
  },
  {
    id: "manual",
    title: "Manual accounts & CSV",
    layer: 0,
    tasks: ids(1, 23),
    related: ["canonical"],
    summary:
      "Controlled manual sources and import, with immutable records, provenance and duplicate handling.",
    boundary:
      "Review uses synthetic records. No real financial uploads are authorized by this map.",
  },
  {
    id: "mock",
    title: "Synthetic / Mock Provider",
    layer: 0,
    tasks: [...ids(0, 10), ...ids(1, 24)],
    related: ["gateway"],
    summary:
      "Repeatable financial scenarios and provider lifecycle fixtures for isolated verification.",
    boundary: "Fixtures never prove a hosted bank-provider route.",
  },
  {
    id: "gateway",
    title: "Provider gateway & ingestion",
    layer: 1,
    tasks: [...ids(0, 8, 9), ...ids(1, 6, 9, 10, 11, 12, 13, 14)],
    related: ["canonical", "events", "quality"],
    summary:
      "Discovery, attribution, signed webhooks, history, incremental sync, reconciliation and balance snapshots.",
    boundary:
      "Source consent, scoped external references, idempotency and revocation checks accompany every write.",
  },
  {
    id: "canonical",
    title: "Canonical financial store",
    layer: 1,
    tasks: [...ids(0, 3, 7), ...ids(1, 8)],
    related: ["economics", "analytics", "privacy"],
    summary:
      "PostgreSQL, exact Money, stable canonical records, migrations and tenant-consistent constraints.",
    boundary:
      "Bank facts, classifications, ownership and grants stay separate. Missing balances are not zero.",
  },
  {
    id: "taxonomy",
    title: "Classification & attribution",
    layer: 1,
    tasks: ids(1, 16, 17),
    related: ["economics"],
    summary:
      "Internal taxonomy, financial purpose and Personal / Business attribution with preserved user confirmation.",
    boundary:
      "Attribution does not grant access and does not establish tax deductibility.",
  },
  {
    id: "economics",
    title: "Economic relationships",
    layer: 1,
    tasks: ids(2, 4, 5, 6),
    related: ["analytics"],
    summary:
      "Transfers, credit-card settlement, refunds, financing and unresolved contributions without double counting.",
    boundary:
      "Uncertain matches remain explicit; source facts and exact conservation are protected.",
  },
  {
    id: "analytics",
    title: "Deterministic analytics",
    layer: 1,
    tasks: ids(2, 3, 7, 8, 9, 10, 14),
    related: ["api", "planning"],
    summary:
      "Versioned metrics, spending, income, cash flow, trends, recurrence and explainable rules.",
    boundary:
      "No mixed-currency sums, hidden recipient data or AI-generated financial facts.",
  },
  {
    id: "planning",
    title: "Commitments & available spending",
    layer: 1,
    tasks: ids(2, 11, 12),
    related: ["api"],
    summary:
      "Known obligations, reserves and a conservative baseline based on reliable available cash.",
    boundary:
      "Primary estimate excludes future income. Forecasts and scenarios belong to Phase 4.",
  },
  {
    id: "quality",
    title: "Evidence, coverage & readiness",
    layer: 1,
    tasks: [...ids(1, 19), ...ids(2, 2, 13)],
    related: ["api"],
    summary:
      "Authorized evidence scopes, trusted history coverage, freshness and qualified results.",
    boundary:
      "Unknown, stale and partial states are visible, not replaced with invented completeness.",
  },
  {
    id: "events",
    title: "Events & background processing",
    layer: 1,
    tasks: [...ids(0, 12), ...ids(1, 18), ...ids(2, 21)],
    related: ["canonical", "privacy"],
    summary:
      "Durable domain events, bounded jobs, invalidation and rebuild through shared domain contracts.",
    boundary:
      "Worker authority remains scoped; a diagram edge does not activate a worker or provider.",
  },
  {
    id: "privacy",
    title: "Security & privacy lifecycle",
    layer: 1,
    tasks: [...ids(0, 11), ...ids(1, 21, 25), ...ids(2, 22)],
    related: ["tenancy"],
    summary:
      "Consent, retention/deletion, derived-data protection, negative-access tests and security regression.",
    boundary:
      "Accepted synthetic scope and current runtime activation are different claims. Admin roles never bypass consent.",
  },
  {
    id: "api",
    title: "Financial & analytics API",
    layer: 1,
    tasks: [...ids(1, 20), ...ids(2, 15)],
    related: ["personal", "business", "modern"],
    summary:
      "One authoritative calculation engine and generated typed contracts shared by both presentations.",
    boundary:
      "Authorization is enforced server-side for each object, aggregate and recipient projection.",
  },
  {
    id: "delivery",
    title: "Delivery, observability & assurance",
    layer: 1,
    tasks: [
      ...ids(0, 1, 2, 13, 14, 15, 16),
      ...ids(1, 1, 22, 26),
      ...ids(2, 1, 23, 24, 52),
    ],
    related: ["operations"],
    summary:
      "Repository, isolated services, metrics, CI, integration checks, phase reconciliation and independent phase closure.",
    boundary:
      "Task completion is not production readiness. Phase acceptance and published runtime are separately evidenced.",
  },
  {
    id: "identity",
    title: "Identity & registration",
    layer: 2,
    tasks: [
      ...ids(0, 5),
      ...ids(2, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 51),
    ],
    related: ["tenancy", "members"],
    summary:
      "OIDC sessions, explicit enrollment, captured email/phone recovery and internal social-broker paths.",
    boundary:
      "Phase 2 L0/L1 mock delivery is not real email, SMS, Google, Apple or Facebook delivery proof.",
  },
  {
    id: "tenancy",
    title: "Tenant isolation & workspaces",
    layer: 2,
    tasks: ids(0, 6),
    related: ["members", "platform", "personal", "business"],
    summary:
      "An identity may join several tenants; each request has one verified tenant context and separately authorized workspaces.",
    boundary:
      "Tenants shown here are a conceptual model, not a directory of real organizations or users. No cross-tenant financial links.",
  },
  {
    id: "members",
    title: "Tenant administrator",
    layer: 2,
    tasks: ids(2, 31, 32, 33, 34),
    related: ["tenancy"],
    summary:
      "Participants, tenant roles, invitations, safe organization settings, administrative history and dashboard.",
    boundary:
      "Tenant administration grants no access to other participants' finances, bank sources or consent.",
  },
  {
    id: "platform",
    title: "Platform tenant management",
    layer: 2,
    tasks: ids(2, 48, 49, 50),
    related: ["tenancy"],
    summary:
      "Separately authorized tenant lifecycle/bootstrap, brand/capability publication and dashboard presets.",
    boundary:
      "Platform management and operational support have distinct authority. A preset does not grant financial access.",
  },
  {
    id: "operations",
    title: "System administrator",
    layer: 2,
    tasks: ids(2, 35, 36, 37),
    related: ["delivery"],
    summary:
      "Scoped technical health, sanitized incidents, runbooks, usage and operations audit.",
    boundary:
      "No customer-finance access, impersonation, SQL/shell console or unapproved recovery action. Grant enrollment UI is later Phase 3.",
  },
  {
    id: "personal",
    title: "Personal & Household",
    layer: 3,
    tasks: [...ids(0, 4), ...ids(2, 16)],
    related: ["understand", "review", "future"],
    summary:
      "Today dashboards for currently authorized personal and household records, with explicit freshness and missing-data states.",
    boundary:
      "Phase 2 does not introduce family invitations. Whole-Household read/edit sharing is planned for early Phase 3.",
  },
  {
    id: "business",
    title: "Business & Unified",
    layer: 3,
    tasks: ids(2, 17),
    related: ["understand", "review", "future"],
    summary:
      "Separate business contexts, qualified granted-recipient views and deduplicated authorized Unified totals.",
    boundary:
      "Business cash is not personal spendable cash. Unified never crosses tenant boundaries or broadens grants.",
  },
  {
    id: "understand",
    title: "Understand · charts & evidence",
    layer: 3,
    tasks: ids(2, 18),
    related: [],
    summary:
      "Period comparisons, charts and bounded drill-down to the authorized evidence behind a metric.",
    boundary:
      "Every detail request rechecks scope; aggregate access is not blanket source access.",
  },
  {
    id: "review",
    title: "Review · decisions & recurring items",
    layer: 3,
    tasks: ids(2, 19),
    related: [],
    summary:
      "Review inbox, recurring series, commitments and protected user decisions.",
    boundary:
      "No bank fact rewriting, automatic deductibility or unapproved AI classification.",
  },
  {
    id: "future",
    title: "Future · baseline planning",
    layer: 3,
    tasks: ids(2, 20),
    related: ["predictive"],
    summary:
      "Explainable baseline planning with known cash, obligations and reserves.",
    boundary:
      "Scenario modeling and predictive financial digital twin remain Phase 4 concepts.",
  },
  {
    id: "modern",
    title: "CLASSIC / MODERN",
    layer: 3,
    tasks: ids(2, 26, 27),
    related: ["personal", "business"],
    summary:
      "Parallel desktop/mobile presentations on the same API, canonical records and global preference.",
    boundary:
      "New users default to MODERN after readiness; existing users keep CLASSIC. No duplicate financial engine.",
  },
  {
    id: "expense",
    title: "Business expense intelligence",
    layer: 3,
    tasks: [],
    phases: [3],
    related: ["review"],
    summary:
      "Planned mixed-use expense review, supporting evidence and tax-readiness assistance; early sharing, mail and operations UI follow-ups.",
    boundary:
      "Future scope; Phase 3 pack authoring is deferred. A possible business expense is not a deductible expense.",
  },
  {
    id: "predictive",
    title: "Forecasts & financial digital twin",
    layer: 3,
    tasks: [],
    phases: [4],
    related: ["copilot"],
    summary:
      "Planned forecasts, scenarios and explainable comparisons beyond the Phase 2 baseline.",
    boundary:
      "Concept only until specification, reconciliation and phase authorization.",
  },
  {
    id: "copilot",
    title: "AI financial copilot",
    layer: 3,
    tasks: [],
    phases: [5],
    related: [],
    summary:
      "Planned assistance, categorization and review using authorized tools and deterministic calculations.",
    boundary:
      "No current external LLM financial processing, invented money values or money movement.",
  },
  {
    id: "engagement",
    title: "Engagement & monetization",
    layer: 3,
    tasks: [],
    phases: [6],
    related: [],
    summary: "Planned goals, engagement and reviewed commercial capabilities.",
    boundary:
      "Future product direction, not an implemented billing or subscription service.",
  },
  {
    id: "beta",
    title: "Production & controlled beta",
    layer: 3,
    tasks: [],
    phases: [7],
    related: [],
    summary:
      "Planned independent security, privacy, reliability, legal and operational release gates.",
    boundary:
      "A publicly reachable synthetic review environment is not a production service.",
  },
  {
    id: "expansion",
    title: "Platform expansion",
    layer: 3,
    tasks: [],
    phases: [8],
    related: ["platform"],
    summary:
      "Planned partner capabilities, advanced Household restrictions and optional organization presentation overrides.",
    boundary:
      "Future concepts; no speculative interfaces or implementation pack are presented as approved.",
  },
];

export type TaskState =
  "completed" | "in_progress" | "blocked" | "planned" | "unknown";
export function observerComponents(data: PortalData | null): Component[] {
  const mapped = new Set(components.flatMap((n) => n.tasks));
  const extra = (data?.snapshot.phases ?? []).flatMap((phase) => {
    const tasks = phase.tasks.filter((t) => !mapped.has(t.id));
    return tasks.length
      ? [
          {
            id: `additional-${phase.id}`,
            title: `Additional Phase ${phase.id} steps`,
            layer: 3,
            tasks: tasks.map((t) => t.id),
            related: [],
            summary:
              "Newly published roadmap steps awaiting a more specific architectural mapping. Open the evidence below.",
            boundary:
              "These steps are not hidden or assigned an invented architecture. Update the catalogue during roadmap maintenance.",
          },
        ]
      : [];
  });
  return [...components, ...extra];
}
export function taskState(task: Task): TaskState {
  if (task.status === "completed" && task.acceptance?.accepted)
    return "completed";
  if (["blocked", "reopened"].includes(task.status)) return "blocked";
  if (["in_progress", "review"].includes(task.status)) return "in_progress";
  if (["pending", "ready"].includes(task.status)) return "planned";
  return "unknown";
}
export function componentTasks(
  node: Component,
  data: PortalData | null,
): Task[] {
  return (data?.snapshot.phases.flatMap((p) => p.tasks) ?? []).filter((t) =>
    node.tasks.includes(t.id),
  );
}
export function componentState(
  node: Component,
  data: PortalData | null,
): TaskState | "mixed" {
  if (!data) return "unknown";
  const tasks = componentTasks(node, data);
  if (!node.tasks.length) return "planned";
  if (tasks.length !== node.tasks.length) return "unknown";
  const states = tasks.map(taskState);
  if (states.every((s) => s === "completed")) return "completed";
  if (states.includes("blocked")) return "blocked";
  if (states.includes("in_progress")) return "in_progress";
  if (states.includes("completed")) return "mixed";
  return states.every((s) => s === "planned") ? "planned" : "unknown";
}
export const stateLabels: Record<string, string> = {
  completed: "Verified scope",
  in_progress: "In progress / review",
  mixed: "Partly verified",
  blocked: "Blocked / reopened",
  planned: "Planned",
  unknown: "Not verified",
};
