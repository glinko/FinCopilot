// Synthetic contract fixture. Never use this server as an application backend.
import http from "node:http";
import { createHash } from "node:crypto";
if (process.env.FINCOPILOT_PREVIEW_SYNTHETIC !== "1")
  throw new Error("Synthetic guard required");
const actor = "11111111-1111-4111-8111-111111111111";
const reviewDocumentContent =
  "Synthetic preview terms for identified human review by tenant administrators and authorized specialists. This fixture records no customer agreement or source review rights and grants no staff access.";
const tenants = [
  {
    id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    slug: "fincopilot",
    display_name: "FinCopilot",
    role: "tenant_user",
    tenant_version: 1,
    membership_version: 1,
  },
  {
    id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
    slug: "harbor",
    display_name: "Harbor",
    role: "tenant_admin",
    tenant_version: 1,
    membership_version: 1,
  },
];
let state = {},
  forbidden = 0;
let unexpected = [];
let contextQueries = [], recipientQueries = [];
let generation = 1,
  active = null;
const proof = () => String(generation).padStart(64, "0");
// Explicit test-only records: never a product fallback or financial API contract.
const todaySpaces = ["eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee", "ffffffff-ffff-4fff-8fff-ffffffffffff"];
function todayScope(url) {
  const mode = url.searchParams.get("mode") === "workspace" ? "workspace" : "unified";
  const ids = mode === "workspace" ? url.searchParams.getAll("workspace_id") : todaySpaces;
  if (ids.some((id) => !todaySpaces.includes(id))) return null;
  return { tenant_id: active.tenant_id, mode, workspace_ids: ids };
}
function todayRecords(scope) {
  const household = scope.workspace_ids[0] === todaySpaces[1];
  const id = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
  const tenant_id = state.today === "foreign" ? tenants[1].id : scope.tenant_id;
  const source_workspace_id = scope.workspace_ids[0];
  const group = { ownership: household ? "joint" : "individual", currency: "USD", currency_exponent: 2,
    known_current_minor: "9007199254740993", account_count: 2, valued_account_count: 1,
    oldest_observed_at: null, observation_complete: false };
  return {
    accounts: [{ tenant_id, id, source_workspace_id, connection_id: id, name: household ? "Synthetic household account" : "Synthetic personal account",
      provider: "mock", currency: "USD", currency_exponent: 2, account_type: "checking", ownership: group.ownership, usage: "personal" }],
    transactions: [{ tenant_id, id, account_id: id, source_workspace_id, source_revision: 1, allocation_revision: 0, classification_revision: 0,
      allocation_state: "unresolved", amount: { amount_minor: "-1234", currency: "USD", currency_exponent: 2 },
      source_amount: { amount_minor: "-1234", currency: "USD", currency_exponent: 2 }, source_sign: "debit_negative",
      transaction_date: "2026-12-01", status: "posted", merchant_name: "Synthetic market", provider_category: null }],
    cash: { ...scope, groups: [group, { ...group, currency: "EUR", known_current_minor: null, valued_account_count: 0 }] },
  };
}
// P2-17 browser-only contract values. These do not implement the producers or
// prove database deduplication/authorization; real suites own that evidence.
const contextSpaces = [
  { id: "10101010-1010-4010-8010-101010101010", name: "Personal reserve", type: "personal" },
  { id: "20202020-2020-4020-8020-202020202020", name: "Business A", type: "business" },
  { id: "30303030-3030-4030-8030-303030303030", name: "Business B", type: "business" },
];
const contextAccounts = [
  { id: "41414141-4141-4141-8141-414141414141", workspace: contextSpaces[0].id, name: "Personal reserve source", ownership: "individual", currency: "USD", current: "75000", available: "70000", debt: "0" },
  { id: "42424242-4242-4242-8242-424242424242", workspace: contextSpaces[1].id, name: "Business A checking", ownership: "business", currency: "USD", current: "1234500", available: "1000000", debt: "50000" },
  { id: "43434343-4343-4343-8343-434343434343", workspace: contextSpaces[2].id, name: "Business B checking", ownership: "business", currency: "USD", current: "55555", available: "50000", debt: "30000" },
  { id: "44444444-4444-4444-8444-444444444444", workspace: contextSpaces[2].id, name: "Business B euro account", ownership: "business", currency: "EUR", current: "99999", available: null, debt: null },
];
const contextInstant = "2026-12-10T10:00:00Z";
const contextStamp = "c".repeat(64);
const contextMoney = (amount_minor, currency = "USD") => amount_minor === null ? null : ({ amount_minor, currency, currency_exponent: 2 });
function contextScope(url) {
  const mode = url.searchParams.get("mode") === "workspace" ? "workspace" : "unified";
  const all = state.recipientOnly || active.tenant_id !== tenants[0].id ? [] : contextSpaces.map((row) => row.id);
  const ids = mode === "workspace" ? url.searchParams.getAll("workspace_id") : all;
  if (ids.some((id) => !all.includes(id))) return null;
  return { tenant_id: active.tenant_id, mode, workspace_ids: ids };
}
function contextRecords(scope) {
  const selected = state.contextEmpty ? [] : contextAccounts.filter((row) => scope.workspace_ids.includes(row.workspace));
  if (!selected.length) return { accounts: [], transactions: [], cash: { ...scope, groups: [] } };
  const accounts = selected.map((row) => ({ tenant_id: scope.tenant_id, id: row.id, source_workspace_id: row.workspace,
    connection_id: row.id, name: row.name, provider: "mock", currency: row.currency, currency_exponent: 2,
    account_type: "checking", ownership: row.ownership, usage: row.ownership === "business" ? "business" : "personal" }));
  const groups = selected.map((row) => ({ ownership: row.ownership, currency: row.currency, currency_exponent: 2,
    known_current_minor: row.current, account_count: 1, valued_account_count: 1,
    oldest_observed_at: contextInstant, observation_complete: true }));
  // Existing source-summary DTO groups by ownership/currency. Explicit fixed
  // aggregate values keep that contract truthful without client fixture math.
  const cashGroups = scope.mode === "unified" ? [
    { ...groups[0], ownership: "individual", currency: "USD", known_current_minor: "75000" },
    { ...groups[0], ownership: "business", currency: "USD", known_current_minor: "1290055", account_count: 2, valued_account_count: 2 },
    { ...groups[0], ownership: "business", currency: "EUR", known_current_minor: "99999" },
  ] : groups;
  return { accounts, transactions: [], cash: { ...scope, groups: cashGroups } };
}
function contextOwnerReports(query) {
  const selected = state.contextEmpty ? [] : contextAccounts.filter((row) => query.workspace_ids.includes(row.workspace) && (!query.currency || row.currency === query.currency));
  const envelope = { scope_key: contextStamp, authority_revision: contextStamp, revision: contextStamp,
    evaluated_at: contextInstant, rule_version: "explicit-context-browser-fixture" };
  const metric = (amount, currency, name = "fixture") => ({ metric_id: name, observed: contextMoney(amount, currency), complete: null,
    status: "not_ready", known_accounts: 1, eligible_accounts: 1, missing_account_ids: [], observation_ids: [],
    warnings: [], missing_requirements: [state.contextStale ? "stale_balance_observation" : "metric_policy_unconfigured"] });
  const balanceGroup = (row) => ({ currency: row.currency, currency_exponent: 2, workspace_id: row.workspace, account_ids: [row.id],
    cash_current: metric(row.current, row.currency, "cash_current"), cash_available: metric(row.available, row.currency, "cash_available"),
    liabilities: metric(row.debt, row.currency, "liabilities"), net_position: metric(null, row.currency, "net_position"), debt_overpayment: null, warnings: [] });
  const balances = { ...envelope, accounts_truncated: false, reconciliation: [], report: {
    request: { evaluated_at: contextInstant, history_start: null, history_end_exclusive: null },
    groups: !selected.length ? [] : query.view === "unified" ? [
      { ...balanceGroup(contextAccounts[0]), workspace_id: null, account_ids: contextAccounts.filter((row) => row.currency === "USD").map((row) => row.id),
        cash_current: metric("1365055", "USD", "cash_current"), cash_available: metric(null, "USD", "cash_available"), liabilities: metric("80000", "USD", "liabilities"), net_position: metric(null, "USD", "net_position") },
      { ...balanceGroup(contextAccounts[3]), workspace_id: null },
    ].filter((row) => !query.currency || row.currency === query.currency) : selected.map(balanceGroup),
    workspace_groups: selected.map(balanceGroup),
    accounts: selected.map((row) => ({ account_id: row.id, workspace_id: row.workspace, account_type: "checking", currency: row.currency, currency_exponent: 2,
      latest: { id: row.id, current: contextMoney(row.current, row.currency), available: contextMoney(row.available, row.currency), observed_at: contextInstant,
        recorded_at: contextInstant, origin: "mock_balance_observation_v1", rule_version: "balance-v1", source_key: contextStamp },
      history: [], opening: null, closing: null, observed_delta: null, history_truncated: false, warnings: [] })), rule_version: "fixture" } };
  const request = { start: query.start, end_exclusive: query.end_exclusive, basis: query.basis, period: "month", purpose_workspaces: null, purposes: null };
  const usd = query.view === "unified" ? { gross: "18000", refunds: "2000", net: "16000", income: "400000", surplus: "384000", inflows: "500000", outflows: "67000", cash: "433000", financing: "100000" }
    : query.workspace_ids[0] === contextSpaces[1].id ? { gross: "10000", refunds: "0", net: "10000", income: "200000", surplus: "190000", inflows: "250000", outflows: "45000", cash: "205000", financing: "50000" }
      : query.workspace_ids[0] === contextSpaces[0].id ? { gross: "5000", refunds: "2000", net: "3000", income: "150000", surplus: "147000", inflows: "180000", outflows: "13000", cash: "167000", financing: "30000" }
        : { gross: "3000", refunds: "0", net: "3000", income: "50000", surplus: "47000", inflows: "70000", outflows: "9000", cash: "61000", financing: "20000" };
  const eur = { gross: "4500", refunds: "0", net: "4500", income: "20000", surplus: "15500", inflows: "40000", outflows: "14000", cash: "26000", financing: "20000" };
  const currencies = [...new Set(selected.map((row) => row.currency))];
  const flowMetric = (amount, currency, name) => ({ metric_id: name, basis: query.basis, observed: contextMoney(amount, currency), complete: null,
    status: "not_ready", warnings: [], missing_requirements: ["metric_policy_unconfigured"], transaction_ids: [], comparison_eligible: false });
  const spendingAmounts = (values, currency) => ({ gross: contextMoney(values.gross, currency), refunds: contextMoney(values.refunds, currency), net: contextMoney(values.net, currency),
    transaction_count: 2, allocation_count: 1, purchase_count: 1, refund_count: values.refunds === "0" ? 0 : 1, typical_gross: null, transaction_ids: [] });
  const spending = { ...envelope, source_revision: contextStamp, report: { request, rule_version: "fixture", groups: currencies.map((currency) => {
    const values = currency === "EUR" ? eur : usd;
    return { currency, currency_exponent: 2, status: "not_ready", observed: spendingAmounts(values, currency), complete: null,
      buckets: [], unresolved: null, pending: null, warnings: [], missing_requirements: ["metric_policy_unconfigured"], comparison_eligible: false, coverage: "observed_subset" };
  }) } };
  const cashflow = { ...envelope, source_revision: contextStamp,
    income: { request, rule_version: "fixture", groups: currencies.map((currency) => {
      const values = currency === "EUR" ? eur : usd;
      return { currency, currency_exponent: 2, income: flowMetric(values.income, currency, "income"), economic_surplus: flowMetric(values.surplus, currency, "economic_surplus"),
        spending: spending.report.groups.find((group) => group.currency === currency), sources: [], unresolved: null, pending: null, warnings: [], missing_requirements: ["metric_policy_unconfigured"] };
    }) },
    cash: { request: { start: query.start, end_exclusive: query.end_exclusive, period: "month" }, rule_version: "fixture", groups: currencies.map((currency) => {
      const values = currency === "EUR" ? eur : usd;
      return { currency, currency_exponent: 2, inflows: flowMetric(values.inflows, currency, "inflows"), outflows: flowMetric(values.outflows, currency, "outflows"),
        net: flowMetric(values.cash, currency, "cash_movement"), financing_inflows: flowMetric(values.financing, currency, "financing_inflows"), financing_outflows: flowMetric("0", currency, "financing_outflows"),
        cross_context_transfers: flowMetric("0", currency, "transfers"), transfer_activity: null, unresolved: null, pending: null,
        accounts: [], workspaces: [], periods: [], cross_context_legs: [], warnings: [], missing_requirements: ["metric_policy_unconfigured"] };
    }) } };
  return { balances, spending, cashflow };
}
const recipientRows = [
  { id: "51515151-5151-4151-8151-515151515151", business_id: contextSpaces[1].id, amount_minor: "-12000", currency: "USD", currency_exponent: 2, date: "2026-12-03", merchant: "Granted client A", purpose: "business" },
  { id: "52525252-5252-4252-8252-525252525252", business_id: contextSpaces[1].id, amount_minor: "-3000", currency: "USD", currency_exponent: 2, date: "2026-12-04", merchant: "Granted client B", purpose: "business" },
];
const recipientDuplicate = { ...recipientRows[0], id: "53535353-5353-4353-8353-535353535353" };
function contextRecipientRows() { return state.recipientMode === "revoked" ? [] : state.recipientMode === "duplicate" ? [...recipientRows, recipientDuplicate] : recipientRows; }
function contextRecipientSummary(ids) {
  const withheld = state.recipientMode === "withheld";
  // Duplicate delivery is represented by a third grant but the response carries
  // the server's two canonical contributions. No browser total is calculated.
  const items = recipientRows.filter((row) => ids.includes(row.id));
  const total = { business_id: contextSpaces[1].id, currency: "USD", currency_exponent: 2, amount_minor: "15000", count: 2 };
  return { data: { status: withheld ? "withheld" : "ready", reason: withheld ? "unproven_overlap" : null,
    metric: "granted_business_expenses_v1", coverage: "selected_grants_only", items,
    totals: withheld ? [] : [total], groups: withheld ? [] : [
      { ...total, amount_minor: "12000", count: 1, date: recipientRows[0].date, merchant: recipientRows[0].merchant },
      { ...total, amount_minor: "3000", count: 1, date: recipientRows[1].date, merchant: recipientRows[1].merchant },
    ], revision: contextStamp },
    evidence: items.map((row) => ({ kind: "recipient", object_id: row.id, scope_key: contextStamp, revision: contextStamp })),
    scope_key: contextStamp, cache_key: contextStamp };
}
const session = () => ({
  user: { id: state.actor ?? actor },
  csrf_token: proof(),
  session_generation: proof(),
  active_tenant: active,
  expires_at: "2099-01-01T00:00:00Z",
});
function config(t) {
  return {
    tenant_id: t.id,
    tenant_version: 1,
    membership_version: 1,
    settings_version: 1,
    brand: {
      display_name: t.display_name,
      logo_asset: "orbit",
      accent_color: t.slug === "harbor" ? "#7a3f18" : "#245cbd",
      canvas_color: t.slug === "harbor" ? "#fff7ed" : "#f6f8fb",
      text_color: t.slug === "harbor" ? "#332419" : "#16283f",
    },
    features: { workspace_management: true },
  };
}
http
  .createServer(async (req, res) => {
    res.setHeader("Content-Type", "application/json");
    res.setHeader("Cache-Control", "no-store");
    const send = (status, data) => {
      res.writeHead(status);
      res.end(JSON.stringify(data));
    };
    const url = new URL(req.url, "http://api:8000");
    if (url.pathname === "/api/v1/_fixture") {
      if (req.method === "POST" || req.method === "PATCH") {
        let body = "";
        for await (const chunk of req) {
          body += chunk;
          if (body.length > 1024) {
            send(413, {});
            return;
          }
        }
        try {
          const update = JSON.parse(body);
          if (req.method === "PATCH") {
            if (
              typeof update.delay !== "number" ||
              Object.keys(update).length !== 1
            )
              throw new Error("Invalid fixture delay");
            state = { ...state, delay: update.delay };
          } else {
            state = update;
            forbidden = 0;
            unexpected = [];
            contextQueries = [];
            recipientQueries = [];
            active = null;
            generation++;
          }
        } catch {
          send(400, {});
          return;
        }
      }
      send(200, { forbidden, unexpected, contextQueries, recipientQueries });
      return;
    }
    if (url.pathname === "/api/auth/session") {
      send(state.expired ? 401 : 200, session());
      return;
    }
    if (url.pathname === "/api/v1/users/me/presentation") {
      if (state.expired) { send(401, {}); return; }
      const current = state.presentation ?? { choice: null, revision: 0, updated_at: null };
      if (req.method === "PATCH") {
        let raw = "";
        for await (const chunk of req) { raw += chunk; if (raw.length > 1024) { send(413, {}); return; } }
        const body = JSON.parse(raw);
        if (req.headers["x-csrf-token"] !== proof()) { send(403, {}); return; }
        if (req.headers["x-preference-principal"] !== (state.actor ?? actor) || body.expected_revision !== current.revision) { send(409, {}); return; }
        if (![null, "CLASSIC", "MODERN"].includes(body.choice) || (body.choice === "MODERN" && !state.modernAvailable)) { send(409, {}); return; }
        state.presentation = { choice: body.choice, revision: current.revision + 1, updated_at: new Date().toISOString() };
      }
      const preference = state.presentation ?? current;
      const defaultMode = state.modernDefault ? "MODERN" : "CLASSIC";
      const requestedMode = preference.choice ?? defaultMode;
      const fallback = requestedMode === "MODERN" && !state.modernAvailable;
      send(200, { principal_id: state.actor ?? actor, ...preference, default_mode: defaultMode, effective_mode: fallback ? "CLASSIC" : requestedMode,
        modern_available: !!state.modernAvailable, fallback_reason: fallback ? "modern_unavailable" : null, rollout_revision: state.modernAvailable || state.modernDefault ? 2 : 1, contract_version: "presentation-v1" });
      return;
    }
    if (url.pathname === "/api/auth/tenant" && req.method === "POST") {
      let raw = "";
      for await (const chunk of req) {
        raw += chunk;
        if (raw.length > 1024) {
          send(413, {});
          return;
        }
      }
      let body;
      try {
        body = JSON.parse(raw);
      } catch {
        send(400, {});
        return;
      }
      if (
        req.headers["x-csrf-token"] !== proof() ||
        body.session_generation !== proof()
      ) {
        send(403, {});
        return;
      }
      const tenant = tenants.find((t) => t.id === body.tenant_id);
      if (!tenant || state.empty) {
        send(404, {});
        return;
      }
      active = {
        tenant_id: tenant.id,
        tenant_version: 1,
        membership_version: 1,
      };
      generation++;
      send(200, session());
      return;
    }
    if (url.pathname === "/api/auth/logout") {
      send(503, {});
      return;
    }
    if (url.pathname === "/api/auth/login") {
      // Next may prefetch the sign-in link before the guard verifies. This
      // fixture offers no login operation and must never fabricate a session.
      send(503, { error: "Hosted OIDC is unavailable in this UI fixture" });
      return;
    }
    // Read-only collaboration fixture for DOM/scroll regression, never OIDC,
    // database authorization, persistence, or authoritative project evidence.
    if (url.pathname.startsWith("/api/v1/portal/")) {
      if (
        req.method !== "GET" ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(403, {});
        return;
      }
      if (url.pathname === "/api/v1/portal/projects") {
        send(200, [{ id: "synthetic-project", name: "Synthetic preview" }]);
        return;
      }
      if (
        url.pathname === "/api/v1/portal/projects/synthetic-project/progress"
      ) {
        send(200, {
          actor_id: state.actor ?? actor,
          role: "reviewer",
          stale: false,
          release: null,
          snapshot: {
            project: "Synthetic preview",
            current_phase: 0,
            checkpoint: "Fixture",
            source_commit: "a".repeat(40),
            source_content_digest: "b".repeat(64),
            generated_at: "2026-12-03T00:00:00Z",
            changes: [],
            changelog: [],
            phases: Array.from({ length: 9 }, (_, id) => ({
              id,
              title: "Synthetic phase " + id,
              description: "Browser regression fixture",
              outcome: "Preserved view",
              documentation: "concept",
              status: "not_started",
              dependencies: [],
              accepted: 0,
              mandatory: id ? null : 1,
              progress: id ? null : 0,
              last_updated: null,
              tasks: id
                ? []
                : [
                    {
                      id: "P0-07",
                      title: "Synthetic financial model",
                      description: "Synthetic task detail",
                      status: "pending",
                      dependencies: [],
                      acceptance: null,
                      report_summary: "Fixture only",
                      tests: [],
                      limitations: [],
                      blockers: [],
                      changes: [],
                      last_updated: null,
                    },
                  ],
            })),
          },
        });
        return;
      }
      if (url.pathname === "/api/v1/portal/projects/synthetic-project/notes") {
        send(200, []);
        return;
      }
    }
    if (url.pathname === "/api/v1/tenants") {
      send(200, {
        items: state.empty ? [] : tenants,
        limit: 100,
        offset: 0,
        has_more: false,
      });
      return;
    }
    const t = tenants.find(
      (t) => url.pathname === `/api/v1/tenants/${t.id}/settings`,
    );
    if (t) {
      if (
        req.headers["x-tenant-id"] !== t.id ||
        req.headers["x-session-generation"] !== proof() ||
        active?.tenant_id !== t.id
      ) {
        send(404, {});
        return;
      }
      const current = { ...state };
      const result = config(t);
      if (current.malicious)
        result.brand.logo_asset = "https://evil.invalid/private-canary.svg";
      if (current.delay)
        await new Promise((resolve) =>
          setTimeout(resolve, Math.min(Number(current.delay) || 0, 5000)),
        );
      send(
        current.denied ? 403 : 200,
        current.denied ? { private: "private-canary" } : result,
      );
      return;
    }
    if (url.pathname === "/api/v1/connectors/quiltt" && req.method === "GET") {
      send(200, { enabled: false });
      return;
    }
    // P1-07 contract preview only. PostgreSQL/BFF tests prove actual authorization.
    if (
      url.pathname === "/api/v1/connections" ||
      url.pathname.startsWith("/api/v1/connections/")
    ) {
      if (
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(403, {});
        return;
      }
      if (!state.lifecycle) {
        send(200, []);
        return;
      }
      if (!state.life)
        state.life = {
          id: "12121212-1212-4212-8212-121212121212",
          tenant_id: active.tenant_id,
          workspace_id: "ffffffff-ffff-4fff-8fff-ffffffffffff",
          provider: "mock",
          environment: "synthetic",
          revision: 0,
          generation: 1,
          control: "enabled",
          authorization: "unknown",
          connectivity: "unknown",
          coverage: "unknown",
          enrichment: "unknown",
          provider_observed_at: null,
          acquisition_enabled: true,
          repair_available: true,
          refresh: "unsupported",
          next_action_at: null,
        };
      if (req.method === "GET") {
        send(
          200,
          url.pathname === "/api/v1/connections" ? [state.life] : state.life,
        );
        return;
      }
      if (req.headers["x-csrf-token"] !== proof()) {
        send(403, {});
        return;
      }
      let raw = "";
      for await (const chunk of req) raw += chunk;
      const body = raw ? JSON.parse(raw) : {};
      if (url.pathname.endsWith("/check")) {
        state.life.connectivity = "active";
        state.life.revision++;
        send(200, state.life);
        return;
      }
      if (url.pathname.endsWith("/disconnect")) {
        state.life.control = "disconnected";
        state.life.acquisition_enabled = false;
        state.life.revision++;
        send(200, {
          connection_id: state.life.id,
          local_disconnected: true,
          upstream_authorization: "unconfirmed",
        });
        return;
      }
      if (url.pathname.endsWith("/refresh")) {
        state.life.revision++;
        state.life.next_action_at = new Date(Date.now() + 30000).toISOString();
        send(200, {
          status: "unsupported",
          reason: "refresh_not_enabled",
          next_action_at: state.life.next_action_at,
        });
        return;
      }
      if (url.pathname.endsWith("/repair")) {
        if (
          !body.confirmed ||
          Object.keys(body).some(
            (key) =>
              ![
                "nonce",
                "confirmed",
                "consent_version",
                "request_id",
                "expected_revision",
              ].includes(key),
          )
        ) {
          send(422, {});
          return;
        }
        state.life.revision++;
        state.life.generation++;
        state.life.acquisition_enabled = false;
        state.repairNonce = body.nonce;
        state.repair = {
          id: "34343434-3434-4434-8434-343434343434",
          connection_id: state.life.id,
          state: "open",
          expires_at: new Date(Date.now() + 300000).toISOString(),
        };
        send(200, state.repair);
        return;
      }
      if (body.nonce !== state.repairNonce) {
        send(404, {});
        return;
      }
      if (url.pathname.endsWith("/complete")) {
        state.repair.state = "verified";
        state.life.control = "enabled";
        state.life.connectivity = "syncing";
        state.life.acquisition_enabled = true;
        state.life.revision++;
        send(200, state.repair);
        return;
      }
      if (url.pathname.endsWith("/cancel")) {
        state.repair.state = "cancelled";
        res.writeHead(204);
        res.end();
        return;
      }
      send(404, {});
      return;
    }
    // P1-06 UI contract only; never evidence of database authorization.
    if (
      state.connector &&
      (url.pathname.startsWith("/api/v1/account-discovery/") ||
        url.pathname.endsWith("/designation"))
    ) {
      if (
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof() ||
        (req.method === "POST" && req.headers["x-csrf-token"] !== proof()) ||
        state.connectorAttempt?.state !== "verified"
      ) {
        send(403, {});
        return;
      }
      if (req.method === "GET") {
        send(200, state.accountDesignation ?? null);
        return;
      }
      let raw = "";
      for await (const chunk of req) raw += chunk;
      const body = JSON.parse(raw);
      if (url.pathname.startsWith("/api/v1/account-discovery/")) {
        if (body.nonce !== state.connectorNonce) {
          send(404, {});
          return;
        }
        send(200, {
          items: state.connectorAttempt.accounts.map((item) => ({
            stage_id: item.id,
            account_id: item.id,
            state: "imported",
          })),
        });
        return;
      }
      state.accountDesignation = {
        id: "99999999-9999-4999-8999-999999999999",
        tenant_id: active.tenant_id,
        account_id: url.pathname.split("/")[4],
        source_workspace_id: state.connectorAttempt.workspace_id,
        revision: body.expected_revision + 1,
        designation: body.designation,
        target_workspace_id: body.target_workspace_id,
        recorded_at: "2026-12-05T00:00:00Z",
      };
      send(200, state.accountDesignation);
      return;
    }
    // P1-05 browser-only fake; real authorization is tested with PostgreSQL/BFF.
    if (url.pathname.startsWith("/api/v1/connectors") && state.connector) {
      if (
        req.method !== "POST" ||
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof() ||
        req.headers["x-csrf-token"] !== proof()
      ) {
        send(403, {});
        return;
      }
      let raw = "";
      for await (const chunk of req) {
        raw += chunk;
        if (raw.length > 2048) {
          send(413, {});
          return;
        }
      }
      let body;
      try {
        body = JSON.parse(raw);
      } catch {
        send(400, {});
        return;
      }
      const id = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
      if (url.pathname === "/api/v1/connectors") {
        if (!body.confirmed) {
          send(422, {});
          return;
        }
        state.connectorAttempt = {
          id,
          workspace_id: body.workspace_id,
          issuer: "mock",
          environment: "synthetic",
          state: "open",
          expires_at: new Date(Date.now() + 300000).toISOString(),
          connection_hint: "mock-" + "d".repeat(32),
          accounts: [],
        };
        state.connectorNonce = body.nonce;
        send(200, state.connectorAttempt);
        return;
      }
      if (
        !state.connectorAttempt ||
        body.nonce !== state.connectorNonce ||
        !url.pathname.startsWith(`/api/v1/connectors/${id}/`)
      ) {
        send(404, {});
        return;
      }
      const attempt = state.connectorAttempt;
      if (url.pathname.endsWith("/cancel")) {
        state.connectorAttempt = null;
        res.writeHead(204);
        res.end();
        return;
      }
      if (url.pathname.endsWith("/complete")) {
        if (state.connectorError) {
          send(503, {});
          return;
        }
        attempt.state = "verified";
        attempt.connection_hint = null;
        attempt.accounts = [
          {
            id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
            kind: "checking",
            currency: "USD",
          },
          {
            id: "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
            kind: "credit_card",
            currency: "USD",
          },
        ];
      }
      send(200, attempt);
      return;
    }
    // P2-22 empty customer transparency DTOs. The active session principal has
    // no recorded agreement, source rights or own audit activity here. These
    // read-only fixtures neither activate staff access nor simulate withdrawal.
    if (
      req.method === "GET" &&
      [
        "/api/v1/staff-analysis/document",
        "/api/v1/staff-analysis/authority",
        "/api/v1/staff-analysis/audit",
      ].includes(url.pathname)
    ) {
      if (
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      if (url.pathname === "/api/v1/staff-analysis/document") {
        send(200, {
          tenant_id: active.tenant_id,
          document_id: "synthetic-preview-human-review-v1",
          document_version: 1,
          document_digest: createHash("sha256")
            .update(reviewDocumentContent)
            .digest("hex"),
          purpose: "customer_financial_analysis",
          content: reviewDocumentContent,
        });
      } else if (url.pathname === "/api/v1/staff-analysis/authority") {
        send(200, { agreement: null, source_rights: null });
      } else {
        send(200, { items: [], next_offset: null });
      }
      return;
    }
    // Empty read-only P1-21 presentation. Real OIDC, job creation and workers
    // are exercised separately; this fixture grants no action or export proof.
    if (
      req.method === "GET" &&
      ["/api/v1/privacy/jobs", "/api/v1/privacy/action"].includes(url.pathname)
    ) {
      if (
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      if (url.pathname === "/api/v1/privacy/action") {
        send(404, {});
      } else {
        send(200, { tenant_id: active.tenant_id, items: [], next_offset: null });
      }
      return;
    }
    // Read-only empty consent state for the implemented P0-11 Privacy page.
    // This fixture cannot grant/revoke consent or prove backend authorization.
    if (url.pathname === "/api/v1/consents" && req.method === "GET") {
      if (
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      send(200, {
        tenant_id: active.tenant_id,
        items: [],
        limit: 50,
        offset: 0,
        has_more: false,
      });
      return;
    }
    // P1-20 empty read-only contract. Actual data/authorization/review are proved
    // by the separate PostgreSQL/Keycloak flow; no financial write is accepted here.
    if (
      req.method === "GET" &&
      [
        "/api/v1/financial/categories",
        "/api/v1/financial/transactions",
      ].includes(url.pathname)
    ) {
      if (
        !active ||
        req.headers["x-tenant-id"] !== active.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      if (url.pathname.endsWith("/categories")) {
        send(200, {
          version: 1,
          categories: [
            {
              code: "uncategorized",
              parent: "activity",
              label: "Uncategorized",
            },
          ],
        });
      } else {
        if (
          url.searchParams.get("mode") !== "unified" ||
          url.searchParams.get("limit") !== "25"
        ) {
          send(422, {});
          return;
        }
        if (url.searchParams.has("account_id")) {
          send(404, {});
          return;
        }
        send(200, {
          tenant_id: active.tenant_id,
          items: [],
          next_cursor: null,
          scanned: 0,
          coverage: "bounded_local_window",
          provider_calls: 0,
        });
      }
      return;
    }
    if (state.contextDashboards && url.pathname.startsWith("/api/v1/analytics/owner/")) {
      if (state.recipientOnly || req.method !== "POST" || active?.tenant_id !== tenants[0].id || req.headers["x-tenant-id"] !== active.tenant_id || req.headers["x-session-generation"] !== proof() || req.headers["x-csrf-token"] !== proof()) { ++forbidden; send(404, {}); return; }
      let raw = ""; for await (const chunk of req) { raw += chunk; if (raw.length > 4096) { send(413, {}); return; } }
      let body; try { body = JSON.parse(raw); } catch { send(422, {}); return; }
      const q = body.query, all = contextSpaces.map((row) => row.id);
      const ids = q?.workspace_ids;
      const valid = q && Array.isArray(ids) && ids.length > 0 && ids.every((id) => all.includes(id)) &&
        ((q.view === "unified" && ids.length === all.length && new Set(ids).size === all.length) ||
          (q.view === "business" && ids.length === 1 && ids[0] !== contextSpaces[0].id) ||
          (q.view === "personal" && ids.length === 1 && ids[0] === contextSpaces[0].id));
      if (!valid) { ++forbidden; send(404, {}); return; }
      const suffix = url.pathname.slice("/api/v1/analytics/owner/".length);
      if (contextQueries.length < 100) contextQueries.push({ view: q.view, workspace_ids: ids, currency: q.currency, basis: q.basis, suffix });
      if (state.analyticsMode) { send(Number(state.analyticsMode), {}); return; }
      if (suffix === "insights/page") send(200, { items: [], next_cursor: null });
      else if (suffix === "plans/list") send(200, []);
      else if (["balances", "spending", "cashflow"].includes(suffix)) send(200, contextOwnerReports(q)[suffix]);
      else { ++forbidden; send(503, {}); }
      return;
    }
    if (state.contextDashboards && url.pathname.startsWith("/api/v1/business-projections")) {
      if (req.method !== "GET" || active?.tenant_id !== tenants[0].id || req.headers["x-tenant-id"] !== active.tenant_id || req.headers["x-session-generation"] !== proof()) { send(404, {}); return; }
      const rows = contextRecipientRows();
      if (url.pathname === "/api/v1/business-projections") {
        if (url.searchParams.get("business_id") !== contextSpaces[1].id) { send(404, {}); return; }
        send(200, { items: rows, next_offset: null });
      } else {
        const row = rows.find((item) => url.pathname === "/api/v1/business-projections/" + item.id);
        send(row ? 200 : 404, row ?? {});
      }
      return;
    }
    if (state.contextDashboards && url.pathname.startsWith("/api/v1/analytics/recipient/")) {
      if (req.method !== "POST" || active?.tenant_id !== tenants[0].id || req.headers["x-tenant-id"] !== active.tenant_id || req.headers["x-session-generation"] !== proof() || req.headers["x-csrf-token"] !== proof()) { send(404, {}); return; }
      let raw = ""; for await (const chunk of req) { raw += chunk; if (raw.length > 4096) { send(413, {}); return; } }
      let body; try { body = JSON.parse(raw); } catch { send(422, {}); return; }
      const suffix = url.pathname.slice("/api/v1/analytics/recipient/".length);
      const selection = suffix === "summary" ? body : body.selection;
      const selected = selection?.projection_ids;
      const allowed = contextRecipientRows();
      if (!allowed.length) { send(404, {}); return; }
      if (selection?.business_id !== contextSpaces[1].id || !Array.isArray(selected) || selected.length !== allowed.length || new Set(selected).size !== allowed.length || allowed.some((row) => !selected.includes(row.id))) { ++forbidden; send(404, {}); return; }
      if (recipientQueries.length < 100) recipientQueries.push({ business_id: selection.business_id, projection_ids: selected, suffix });
      const result = contextRecipientSummary(selected);
      if (suffix === "summary") send(200, result);
      else if (suffix === "evidence/page") send(200, { items: result.data.items, evidence: result.evidence, scope_key: result.scope_key, revision: result.data.revision,
        cache_key: result.cache_key, offset: 0, limit: body.limit ?? 25, next_offset: null, coverage: "selected_grants_only" });
      else if (suffix === "evidence/resolve") {
        const row = result.data.items.find((item) => body.reference?.kind === "recipient" && body.reference.object_id === item.id && body.reference.scope_key === contextStamp && body.reference.revision === contextStamp);
        send(row ? 200 : 404, row ?? {});
      } else { ++forbidden; send(503, {}); }
      return;
    }
    if (state.today && url.pathname.startsWith("/api/v1/analytics/owner/")) {
      if (req.method !== "POST" || req.headers["x-tenant-id"] !== active?.tenant_id || req.headers["x-session-generation"] !== proof() || req.headers["x-csrf-token"] !== proof()) { send(404, {}); return; }
      let raw = ""; for await (const chunk of req) { raw += chunk; if (raw.length > 4096) { send(413, {}); return; } }
      let body; try { body = JSON.parse(raw); } catch { send(422, {}); return; }
      const q = body.query;
      if (!q || q.workspace_ids.length !== 1 || !todaySpaces.includes(q.workspace_ids[0])) { send(404, {}); return; }
      if (state.analyticsMode) { send(Number(state.analyticsMode), {}); return; }
      const currency = q.currency ?? "USD", amount = (amount_minor) => ({ amount_minor, currency, currency_exponent: 2 });
      const stamp = "a".repeat(64), instant = "2026-12-10T10:00:00Z";
      const envelope = { scope_key: stamp, authority_revision: stamp, revision: stamp, evaluated_at: instant, rule_version: "explicit-synthetic-fixture" };
      const request = { start: q.start, end_exclusive: q.end_exclusive, basis: q.basis, period: "month", purpose_workspaces: null, purposes: null };
      const metric = { metric_id: "fixture", observed: amount("12345"), complete: null, status: "not_ready", warnings: [], missing_requirements: ["metric_policy_unconfigured"], known_accounts: 1, eligible_accounts: 2, missing_account_ids: [], observation_ids: [], transaction_ids: [], comparison_eligible: false };
      const suffix = url.pathname.slice("/api/v1/analytics/owner/".length);
      const planId = "dddddddd-dddd-4ddd-8ddd-dddddddddddd", accountId = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
      const inputs = { workspace_id: q.workspace_ids[0], account_ids: [accountId], currency, currency_exponent: 2, start: "2026-12-10", end_exclusive: "2026-12-21", reserves: [], coverage: { accounts: true, obligations: true, essential_spending: true } };
      if (suffix === "balances") send(200, { ...envelope, report: { request: { evaluated_at: instant, history_start: null, history_end_exclusive: null }, groups: [{ currency, currency_exponent: 2, workspace_id: q.workspace_ids[0], account_ids: [], cash_current: metric, cash_available: { ...metric, observed: null }, liabilities: { ...metric, observed: amount("500") }, net_position: { ...metric, observed: null }, debt_overpayment: null, warnings: [] }], workspace_groups: [], accounts: [], rule_version: "fixture" }, accounts_truncated: false, reconciliation: [] });
      else if (suffix === "spending") send(200, { ...envelope, source_revision: stamp, report: { request, groups: [], rule_version: "fixture" } });
      else if (suffix === "cashflow") send(200, { ...envelope, source_revision: stamp, income: { request, groups: [], rule_version: "fixture" }, cash: { request: { start: q.start, end_exclusive: q.end_exclusive, period: "month" }, groups: [], rule_version: "fixture" } });
      else if (suffix === "insights/page") send(200, { items: [], next_cursor: null });
      else if (suffix === "plans/list") send(200, state.plan ? [{ id: planId, tenant_id: active.tenant_id, owner_id: actor, workspace_id: q.workspace_ids[0], account_ids: [accountId], currency, inputs, revision: 1, effective_state: "confirmed", current_evidence_revision: stamp, created_at: instant, updated_at: instant }] : []);
      else if (suffix === "plans/read" && state.plan && body.id === planId) send(200, { id: planId, tenant_id: active.tenant_id, owner_id: actor, workspace_id: q.workspace_ids[0], account_ids: [accountId], currency, inputs, revision: 1, effective_state: "confirmed", current_evidence_revision: stamp, created_at: instant, updated_at: instant });
      else if (suffix === "plans/calendar" && state.plan && body.id === planId) send(200, { inputs, items: [], prepared: { calendar: [], conditional_income: [], conditional_missing: [], estimate: null, incremental_reserve: amount("0"), reserve_floor: amount("10000"), missing_requirements: [], outflows: [], readiness: "ready" }, plan_revision: 1, evidence_revision: stamp, truncated: false });
      else if (suffix === "liquidity" && state.plan && body.id === planId) {
        const path = { estimate: amount("0"), reserve_shortfall: amount("20000"), nominal_cash_shortfall: amount("10000"), minimum_cash: amount("-10000"), minimum_headroom: amount("-20000"), minimum_headroom_date: "2026-12-13", ending_cash: amount("-10000"), daily_allowance: amount("0"), income_assumptions: [] };
        const readiness = { metric_id: "safe_to_spend_estimate", basis: "cash_movement", currency, exponent: 2, status: "ready", missing_requirements: [], warnings: [], value: null, observed_subset_available: true, comparison_eligible: false, profile_id: "explicit-test-only", profile_version: "1", profile_revision: stamp, rule_version: "fixture" };
        send(200, { plan_id: planId, scope_key: stamp, authority_revision: stamp, revision: stamp, evaluated_at: instant, balance_revision: stamp, planning_revision: stamp, balance_observed_at: [[accountId, instant]], warnings: [], metric_readiness: readiness, report: { inputs, metric_id: "safe_to_spend_estimate", readiness: "ready", primary: path, conditional: body.include_confirmed_income ? { ...path, estimate: amount("40000"), ending_cash: amount("90000"), income_assumptions: [[planId, "2026-12-11", amount("100000")]] } : null, starting_cash: amount("50000"), reserve: amount("10000"), missing_requirements: [], conditional_missing: [], observation_ids: [], included_commitments: [], excluded_accounts: [], pending_policy: "fixture", rule_version: "fixture" } });
      }
      else { ++forbidden; send(503, {}); }
      return;
    }
    // Synthetic empty workspace surface; real ownership/writes are exercised
    // only by the separately hosted PostgreSQL/Keycloak workflow.
    if (
      ["/api/v1/workspaces", "/api/v1/workspaces/scope"].includes(url.pathname)
    ) {
      if (
        req.method !== "GET" ||
        req.headers["x-tenant-id"] !== active?.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      send(
        200,
        url.pathname.endsWith("/scope")
          ? state.contextDashboards ? contextScope(url) : state.today ? todayScope(url) : { tenant_id: active.tenant_id, mode: "unified", workspace_ids: [] }
          : {
              items: state.contextDashboards ? state.recipientOnly || active.tenant_id !== tenants[0].id ? [] : contextSpaces.map((row) => ({ ...row, tenant_id: active.tenant_id, role: "Owner", version: 1,
                created_at: "2026-12-05T00:00:00Z", business: row.type === "business" ? { id: row.id, legal_name: row.name, entity_type: "unknown" } : null })) : state.today ? todaySpaces.map((id, index) => ({ id, tenant_id: active.tenant_id,
                name: index ? "Synthetic household" : "Synthetic personal", type: index ? "household" : "personal", role: "Owner", version: 1,
                created_at: "2026-12-05T00:00:00Z", business: null })) : state.connector
                ? [
                    {
                      id: "ffffffff-ffff-4fff-8fff-ffffffffffff",
                      tenant_id: active.tenant_id,
                      name: "Synthetic connector workspace",
                      type: "personal",
                      role: "Owner",
                      version: 1,
                      created_at: "2026-12-05T00:00:00Z",
                      business: null,
                    },
                  ]
                : [],
              limit: 100,
              offset: 0,
              has_more: false,
            },
      );
      return;
    }
    if (
      [
        "/api/v1/demo/profiles",
        "/api/v1/demo/current",
        "/api/v1/accounts",
        "/api/v1/transactions",
        "/api/v1/summary/cash",
      ].includes(url.pathname)
    ) {
      if (
        req.method !== "GET" ||
        req.headers["x-tenant-id"] !== active?.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      if (url.pathname === "/api/v1/demo/profiles")
        send(
          200,
          [
            "salaried",
            "family",
            "freelancer",
            "small_business",
            "financial_stress",
            "multiple_businesses",
          ].map((key) => ({ key, label: key.replaceAll("_", " ") })),
        );
      else if (url.pathname === "/api/v1/demo/current")
        send(200, { dataset_id: null });
      else if (state.contextDashboards) {
        if (state.recipientOnly) { ++forbidden; send(404, {}); return; }
        const scope = contextScope(url);
        if (!scope) send(404, {});
        else {
          const records = contextRecords(scope);
          send(200, url.pathname.endsWith("/cash") ? records.cash : url.pathname.endsWith("/accounts") ? records.accounts : records.transactions);
        }
      }
      else if (state.today) {
        const scope = todayScope(url);
        if (!scope || state.today === "denied") send(404, {});
        else {
          const records = todayRecords(scope);
          send(200, url.pathname.endsWith("/cash") ? records.cash : url.pathname.endsWith("/accounts") ? records.accounts : records.transactions);
        }
      }
      else if (url.pathname === "/api/v1/summary/cash")
        send(200, {
          tenant_id: active.tenant_id,
          mode: "unified",
          workspace_ids: [],
          groups: [],
        });
      else send(200, []);
      return;
    }
    if (url.pathname === "/api/v1/meta") {
      send(200, {
        service: "fincopilot-api",
        version: "0.0.0",
        api_version: "v1",
        environment: "development",
        data_mode: "synthetic",
        capabilities: ["foundation"],
      });
      return;
    }
    ++forbidden;
    if (unexpected.length < 10)
      unexpected.push(req.method + " " + url.pathname);
    send(503, {
      error: {
        code: "unavailable",
        message: "Synthetic fixture has no financial or identity operations",
      },
    });
  })
  .listen(8000, "0.0.0.0");
