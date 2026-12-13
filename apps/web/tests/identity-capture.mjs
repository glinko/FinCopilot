// Private owned-fixture browser checks. Never print captured content or action URLs.
import { spawnSync } from "node:child_process";
import { closeSync, constants, fstatSync, fsyncSync, ftruncateSync, lstatSync, openSync, writeSync } from "node:fs";
import { basename, dirname, isAbsolute, join } from "node:path";

const ACTION_PATH = "/realms/fincopilot-dev/login-actions/action-token";
const QUERY_FIELDS = new Set(["key", "client_id", "tab_id", "client_data", "execution", "auth_session_id"]);
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
const PROBE_STAGES = new Set(["begin", "capture_only", "tampered", "verified", "repeat_login", "reused", "resend", "resend_old", "another_browser", "expiry", "transport", "remaining", "cleanup", "complete"]);
const OBSERVATIONS = {
  capture_alone: ["unverified_and_unenrolled"], wrong_capture_scope: ["denied"],
  tampered_action: ["rejected_without_verification"], normal_verification: ["verified_without_membership"],
  repeat_login: ["same_uuid_without_membership"], reused_action: ["rejected", "already_verified_without_new_membership"],
  resend_cooldown: ["new_message_denied"], old_action_after_resend: ["verified", "not_verified"],
  another_browser: ["confirmation_then_verified", "confirmation_without_verification", "verified_without_confirmation", "not_verified"],
  expired_action: ["rejected_without_verification"],
  primary_action_email_verified: [true, false], primary_action_local_admission: [true, false],
  primary_action_page: ["application_today", "application_login", "application_callback", "application_other", "issuer_confirmation", "issuer_info", "issuer_login", "issuer_restart", "issuer_error", "issuer_other", "unexpected_origin"],
  primary_completion_flow: ["direct_callback", "confirmation_then_callback", "continue_then_callback", "authenticated_navigation", "explicit_signin"],
  registration_credentials_filled: [true, false], registration_credentials_submitted: [true, false],
  password_credential_present: [true, false], primary_signin_form: ["username_password", "password_only", "not_present"],
};
const TRANSPORT = ["wrong_authority_denied", "smtp_wrong_password_denied", "unknown_alias_denied", "oversized_message_denied", "smtp_capture_sent", "wrong_scope_denied", "smtp_capture_roundtrip", "expired_capture_denied", "internal_only", "no_host_ports"];
const REMAINING = ["delay_bounded", "drop_unknown_no_capture", "failure_unavailable_no_capture", "rate_limit_bounded", "unknown_bounded_no_capture", "aggregate_attempt_budget_enforced", "concurrent_issue_bounded", "guess_budget_across_connections", "production_config_rejected_before_bind", "real_mode_unavailable_without_fallback"];
const failure = () => new Error("Private identity capture check failed");
function check(value) { if (!value) throw failure(); }

export function captureObservationEvidence(probeStage, complete, observations, transportChecks, remainingChecks = {}) {
  check(PROBE_STAGES.has(probeStage) && typeof complete === "boolean");
  const safeObservations = {}, safeTransport = {}, safeRemaining = {};
  for (const [name, value] of Object.entries(observations)) {
    check(Object.hasOwn(OBSERVATIONS, name) && OBSERVATIONS[name].includes(value));
    safeObservations[name] = value;
  }
  for (const [name, value] of Object.entries(transportChecks)) {
    check(TRANSPORT.includes(name) && typeof value === "boolean");
    safeTransport[name] = value;
  }
  for (const [name, value] of Object.entries(remainingChecks)) {
    check(REMAINING.includes(name) && typeof value === "boolean");
    safeRemaining[name] = value;
  }
  if (complete) {
    check(probeStage === "complete" && Object.keys(safeObservations).length === Object.keys(OBSERVATIONS).length);
    check(safeObservations.primary_action_email_verified === true && safeObservations.primary_action_local_admission === true && safeObservations.primary_action_page === "application_today");
    check(safeObservations.registration_credentials_filled === true && safeObservations.registration_credentials_submitted === true && safeObservations.password_credential_present === true);
    check(TRANSPORT.every(name => safeTransport[name] === true));
    check(REMAINING.every(name => safeRemaining[name] === true));
  }
  return { probe_stage: probeStage, complete, observations: safeObservations, transport_checks: safeTransport, remaining_checks: safeRemaining };
}

function observationJournal(diagnosticPath) {
  let fd;
  try {
    check(typeof diagnosticPath === "string" && isAbsolute(diagnosticPath) && basename(diagnosticPath) === "unified.json");
    check(typeof process.getuid === "function");
    const parentPath = dirname(diagnosticPath), parent = lstatSync(parentPath);
    check(parent.isDirectory() && !parent.isSymbolicLink() && parent.uid === process.getuid() && (parent.mode & 0o777) === 0o700);
    const path = join(parentPath, "identity-capture-observations.json");
    check(typeof constants.O_NOFOLLOW === "number");
    fd = openSync(path, constants.O_WRONLY | constants.O_CREAT | constants.O_EXCL | constants.O_NOFOLLOW, 0o600);
    const initial = fstatSync(fd);
    check(initial.isFile() && initial.uid === process.getuid() && (initial.mode & 0o777) === 0o600);
    return {
      save(value) {
        const currentParent = lstatSync(parentPath), current = lstatSync(path), held = fstatSync(fd);
        check(currentParent.isDirectory() && !currentParent.isSymbolicLink() && currentParent.uid === process.getuid() && (currentParent.mode & 0o777) === 0o700 && currentParent.ino === parent.ino && currentParent.dev === parent.dev);
        check(current.isFile() && !current.isSymbolicLink() && current.uid === process.getuid() && (current.mode & 0o777) === 0o600);
        check(current.ino === initial.ino && current.dev === initial.dev && held.ino === initial.ino && held.dev === initial.dev);
        const safe = captureObservationEvidence(value.probe_stage, value.complete, value.observations, value.transport_checks, value.remaining_checks);
        ftruncateSync(fd, 0);
        writeSync(fd, JSON.stringify(safe), 0, "utf8");
        fsyncSync(fd);
      },
      close() { if (fd !== undefined) { closeSync(fd); fd = undefined; } },
    };
  } catch {
    if (fd !== undefined) closeSync(fd);
    throw failure();
  }
}

export function validateVerificationUrl(value, issuer = "http://localhost:18080") {
  try {
    check(issuer === "http://localhost:18080" && typeof value === "string" && value.length <= 16384);
    check(!/[\u0000-\u0020\u007f]/.test(value));
    const url = new URL(value);
    check(url.origin === issuer && !url.username && !url.password && !url.hash && url.pathname === ACTION_PATH);
    const seen = new Set();
    for (const [key, content] of url.searchParams) {
      check(QUERY_FIELDS.has(key) && !seen.has(key) && content.length >= 1 && content.length <= 8192);
      check(!/[\u0000-\u0020\u007f]/.test(content));
      seen.add(key);
    }
    check(url.searchParams.get("client_id") === "fincopilot-bff");
    check(/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(url.searchParams.get("key") ?? ""));
    return url.href;
  } catch { throw failure(); }
}

export function validateOwnedLoginContinuation(value) {
  try {
    check(typeof value === "string" && value.length <= 16384 && !/[\u0000-\u0020\u007f]/.test(value));
    const url = new URL(value, "http://localhost:18080");
    check(!url.username && !url.password && !url.hash);
    const allowed = new Set();
    if (url.origin === "http://localhost:13000") {
      check(["/api/auth/login", "/login", "/today"].includes(url.pathname));
      if (url.pathname === "/api/auth/login") {
        allowed.add("mode"); allowed.add("return_to");
      }
    } else {
      check(url.origin === "http://localhost:18080");
      check(["authenticate", "required-action", "restart"].some(path => url.pathname === "/realms/fincopilot-dev/login-actions/" + path));
      for (const name of ["session_code", "execution", "client_id", "tab_id", "client_data", "skip_logout", "auth_session_id"]) allowed.add(name);
      check(url.searchParams.get("client_id") === "fincopilot-bff");
    }
    const seen = new Set();
    for (const [name, content] of url.searchParams) {
      check(allowed.has(name) && !seen.has(name) && content.length > 0 && content.length <= 8192 && !/[\u0000-\u0020\u007f]/.test(content));
      seen.add(name);
    }
    if (url.origin === "http://localhost:13000") {
      check(!url.searchParams.has("mode") || url.searchParams.get("mode") === "login");
      check(!url.searchParams.has("return_to") || url.searchParams.get("return_to") === "/today");
    }
    return url.href;
  } catch { throw failure(); }
}

export function actionPageCategory(value, features = {}) {
  try {
    const url = new URL(value);
    if (url.origin === "http://localhost:13000") {
      return url.pathname === "/today" ? "application_today" : url.pathname === "/login" ? "application_login" : url.pathname === "/api/auth/callback" ? "application_callback" : "application_other";
    }
    if (url.origin !== "http://localhost:18080") return "unexpected_origin";
    if (features.error) return "issuer_error";
    if (features.confirmation) return "issuer_confirmation";
    if (features.login) return "issuer_login";
    if (features.restart) return "issuer_restart";
    return features.info ? "issuer_info" : "issuer_other";
  } catch { return "unexpected_origin"; }
}

export function validateCredentialSubmission(body, expected) {
  check(typeof body === "string" && Buffer.byteLength(body, "utf8") <= 65536);
  const submitted = new URLSearchParams(body);
  for (const [name, value] of Object.entries(expected)) {
    check(typeof value === "string" && submitted.getAll(name).length === 1 && submitted.get(name) === value);
  }
}

export async function fillCredentialFields(page, fields, diagnostic = () => {}) {
  for (const [id, value] of Object.entries(fields)) {
    check(["username", "email", "password", "password-confirm", "firstName", "lastName"].includes(id));
    const field = page.locator("#" + id);
    const count = await field.count();
    if (count !== 1) {
      diagnostic(id, count === 0 ? "missing" : "ambiguous");
      throw failure();
    }
    try { await field.fill(value); }
    catch { diagnostic(id, "fill_rejected"); throw failure(); }
    if (await field.inputValue() !== value) {
      diagnostic(id, "value_mismatch");
      throw failure();
    }
  }
}

function registrationAction(value) {
  const action = new URL(value, "http://localhost:18080");
  check(action.pathname === "/realms/fincopilot-dev/login-actions/registration");
  const normal = new URL(action);
  normal.pathname = "/realms/fincopilot-dev/login-actions/authenticate";
  validateOwnedLoginContinuation(normal.href);
  return action.href;
}

async function submitCredentials(page, action, selector, expected) {
  // The body exists only in memory for this fixed issuer POST and is never
  // returned, journaled, logged or included in an exception.
  const posted = page.waitForRequest(request => request.method() === "POST" && request.url() === action, { timeout: 10000 });
  const [request] = await Promise.all([posted, page.locator(selector).click()]);
  check(/^application\/x-www-form-urlencoded(?:;|$)/i.test(request.headers()["content-type"] ?? ""));
  validateCredentialSubmission(request.postData(), expected);
}

function unescapeHtml(value) {
  return value.replace(/&(?:amp|quot|apos|lt|gt|#\d{1,7}|#x[a-f0-9]{1,6});/gi, entity => {
    const named = { "&amp;": "&", "&quot;": '"', "&apos;": "'", "&lt;": "<", "&gt;": ">" };
    if (named[entity.toLowerCase()]) return named[entity.toLowerCase()];
    const code = entity.toLowerCase().startsWith("&#x") ? parseInt(entity.slice(3, -1), 16) : parseInt(entity.slice(2, -1), 10);
    check(code > 0 && code <= 0x10ffff);
    return String.fromCodePoint(code);
  });
}

export function extractVerificationUrl(message, issuer = "http://localhost:18080") {
  try {
    check(typeof message === "string" && Buffer.byteLength(message, "utf8") <= 65536);
    const parts = [];
    let count = 0;
    const walk = (raw, depth) => {
      check(depth <= 4 && ++count <= 16);
      const split = /\r?\n\r?\n/.exec(raw);
      check(split && split.index <= 16384);
      const header = raw.slice(0, split.index).replace(/\r?\n[ \t]+/g, " ");
      const body = raw.slice(split.index + split[0].length);
      const headers = new Map();
      for (const line of header.split(/\r?\n/)) {
        const colon = line.indexOf(":");
        check(colon > 0 && line.length <= 8192);
        const key = line.slice(0, colon).toLowerCase();
        if (["content-type", "content-transfer-encoding"].includes(key)) {
          check(!headers.has(key));
          headers.set(key, line.slice(colon + 1).trim());
        }
      }
      const type = headers.get("content-type") ?? "text/plain";
      if (/^multipart\//i.test(type)) {
        const match = /(?:^|;)\s*boundary=(?:"([^"\r\n]{1,70})"|([^;\s]{1,70}))/i.exec(type);
        check(match);
        const boundary = match[1] ?? match[2];
        const chunks = body.split("--" + boundary);
        check(chunks.length >= 3 && chunks.at(-1).startsWith("--"));
        for (const chunk of chunks.slice(1, -1)) walk(chunk.replace(/^\r?\n/, "").replace(/\r?\n$/, ""), depth + 1);
        return;
      }
      if (!/^text\/(?:plain|html)(?:;|$)/i.test(type)) return;
      const charset = /(?:^|;)\s*charset="?([^;"\s]+)/i.exec(type)?.[1]?.toLowerCase();
      check(!charset || ["utf-8", "us-ascii", "ascii"].includes(charset));
      const encoding = (headers.get("content-transfer-encoding") ?? "7bit").toLowerCase();
      let bytes;
      if (encoding === "base64") {
        const compact = body.replace(/[\r\n\t ]/g, "");
        check(compact.length % 4 === 0 && /^[A-Za-z0-9+/]*={0,2}$/.test(compact));
        bytes = Buffer.from(compact, "base64");
      } else if (encoding === "quoted-printable") {
        const unfolded = body.replace(/=\r?\n/g, "");
        check(!/=(?![a-f0-9]{2})/i.test(unfolded));
        const values = [];
        for (let i = 0; i < unfolded.length; i++) {
          if (unfolded[i] === "=") { values.push(parseInt(unfolded.slice(i + 1, i + 3), 16)); i += 2; }
          else { check(unfolded.charCodeAt(i) < 128); values.push(unfolded.charCodeAt(i)); }
        }
        bytes = Buffer.from(values);
      } else {
        check(["7bit", "8bit", "binary"].includes(encoding));
        bytes = Buffer.from(body, "utf8");
      }
      check(bytes.length <= 65536);
      parts.push(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    };
    walk(message, 0);
    const selected = new Set();
    for (const part of parts) {
      const text = unescapeHtml(part);
      for (const match of text.matchAll(/https?:\/\/[^\s<>"']+/g)) {
        try { selected.add(validateVerificationUrl(match[0], issuer)); } catch { /* Ignore unrelated template links; never follow them. */ }
      }
    }
    check(selected.size === 1);
    return [...selected][0];
  } catch { throw failure(); }
}

export function tamperVerificationUrl(value) {
  const url = new URL(validateVerificationUrl(value));
  const pieces = url.searchParams.get("key").split(".");
  pieces[2] = (pieces[2][0] === "A" ? "B" : "A") + pieces[2].slice(1);
  url.searchParams.set("key", pieces.join("."));
  return validateVerificationUrl(url.href);
}

export async function followResendVerification({ page, link, readState, findConfirmation, issuer }) {
  await page.goto(validateVerificationUrl(link, issuer));
  let state = readState();
  for (let step = 0; !state.email_verified && step < 2; step++) {
    const confirmation = await findConfirmation(page);
    if (!confirmation) break;
    await confirmation.click();
    state = readState();
  }
  check(typeof state.email_verified === "boolean");
  if (!state.email_verified) {
    // An unconsumed genuine confirmation is not rejection or invalidation.
    check(await findConfirmation(page) === null);
    const location = new URL(page.url());
    check(location.origin === issuer && location.pathname.startsWith("/realms/fincopilot-dev/login-actions/"));
    const error = await page.locator("#kc-error-message").count() > 0;
    const messages = await page.locator("#kc-page-title, #kc-info-message, #kc-error-message").allTextContents();
    check(error || /expired|stale|no longer valid/i.test(messages.join(" ")));
  }
  return state;
}

export async function verifyIdentityCapture({ context, api, origin, issuer, input, stage }) {
  check(origin === "http://localhost:13000" && issuer === "http://localhost:18080");
  check(typeof input.capture_control === "string" && typeof input.registration_password === "string");
  const contexts = [];
  const rpc = (op, extra = {}, denied = false) => {
    const result = spawnSync("python3", [input.capture_control], {
      input: JSON.stringify({ op, ...extra }), encoding: "utf8", timeout: ["transport_checks", "remaining_checks"].includes(op) ? 90000 : 60000, maxBuffer: 262144,
    });
    check(result.status === 0 && result.stdout.length <= 262144);
    let value;
    try { value = JSON.parse(result.stdout); } catch { throw failure(); }
    check(value && typeof value === "object" && value.ok === !denied);
    return value;
  };
  const makeContext = async () => { const value = await context(); contexts.push(value); return value; };
  const actorState = actor => {
    const value = rpc("issuer_state", { actor_handle: actor.actor_handle });
    check([true, false, null].includes(value.email_verified));
    check(value.subject === null || UUID.test(value.subject));
    check(value.local_user_id === null || UUID.test(value.local_user_id));
    check([true, false, null].includes(value.password_credential_present));
    check(Number.isInteger(value.memberships) && value.memberships === 0);
    return value;
  };
  const captureIds = actor => {
    const value = rpc("captures", { actor_handle: actor.actor_handle });
    check(Array.isArray(value.request_ids) && value.request_ids.length <= 32 && value.request_ids.every(x => typeof x === "string" && UUID.test(x)));
    check(new Set(value.request_ids).size === value.request_ids.length);
    return value.request_ids;
  };
  const waitCapture = async (actor, page, count = 1) => {
    const deadline = performance.now() + 20000;
    while (performance.now() < deadline) {
      const values = captureIds(actor);
      if (values.length >= count) { check(values.length === count); return values; }
      await page.waitForTimeout(250);
    }
    throw failure();
  };
  const readLink = (actor, requestId) => {
    const value = rpc("read", { actor_handle: actor.actor_handle, request_id: requestId, consume: true });
    return extractVerificationUrl(value.content, issuer);
  };
  const register = async actor => {
    check(actor && typeof actor.actor_handle === "string" && /^[a-z0-9._+-]{1,100}$/.test(actor.username));
    check(/^[a-z0-9][a-z0-9._+-]{0,63}@example\.invalid$/.test(actor.recipient));
    rpc("register", { actor_handle: actor.actor_handle, purpose: "email_verification" });
    const c = await makeContext(), page = await c.newPage();
    await page.goto(origin + "/api/auth/login?mode=register");
    observe("registration_credentials_filled", false);
    observe("registration_credentials_submitted", false);
    const counts = [];
    for (const id of ["username", "email", "password", "password-confirm"]) {
      const count = await page.locator("#" + id).count();
      counts.push(count > 1 ? "many" : String(count));
    }
    const category = await page.locator("#kc-register-form").count() === 1 ? "registration"
      : await page.locator("#kc-form-login").count() > 0 ? "login"
        : await page.locator("#kc-verify-email-form").count() > 0 ? "verification"
          : await page.locator("#kc-error-message").count() > 0 ? "error"
            : await page.locator("#kc-info-message").count() > 0 ? "info" : "other";
    const formStage = "identity capture register " + category + " counts " + counts.join("/");
    stage(formStage);
    const credentialDiagnostic = (field, reason) => stage(formStage + " " + field + " " + reason);
    const fields = { username: actor.username, email: actor.recipient, password: input.registration_password, "password-confirm": input.registration_password };
    await fillCredentialFields(page, fields, credentialDiagnostic);
    for (const [id, value] of [["firstName", "Synthetic"], ["lastName", "Capture"]]) {
      if (await page.locator("#" + id).count()) await fillCredentialFields(page, { [id]: value }, credentialDiagnostic);
    }
    observe("registration_credentials_filled", true);
    check(await page.locator("#kc-register-form").count() === 1);
    const action = registrationAction(await page.locator("#kc-register-form").getAttribute("action"));
    await submitCredentials(page, action, '#kc-register-form input[type="submit"]', fields);
    observe("registration_credentials_submitted", true);
    const ids = await waitCapture(actor, page);
    const appPage = await c.newPage();
    await appPage.goto(origin + "/login");
    check((await api(appPage, "/api/auth/session")).status === 401);
    check((await api(appPage, "/api/v1/tenants")).status === 401);
    const before = actorState(actor);
    observe("password_credential_present", before.password_credential_present === true);
    check(before.email_verified === false && before.subject !== null && before.local_user_id === null);
    return { c, page, appPage, ids, subject: before.subject };
  };
  const assertNoAdmission = async (actor, appPage) => {
    const state = actorState(actor);
    check(state.email_verified === false && state.local_user_id === null);
    check((await api(appPage, "/api/auth/session")).status === 401);
    check((await api(appPage, "/api/v1/tenants")).status === 401);
  };
  const verifiedSession = async (actor, page, subject) => {
    await page.waitForURL(origin + "/today", { timeout: 15000 });
    const active = await api(page, "/api/auth/session");
    check(active.status === 200 && UUID.test(active.data.user.id) && active.data.active_tenant === null);
    const tenants = await api(page, "/api/v1/tenants");
    check(tenants.status === 200 && tenants.data.items.length === 0);
    const current = actorState(actor);
    check(current.email_verified === true && current.subject === subject && current.local_user_id === active.data.user.id);
    return active.data.user.id;
  };
  const clickResend = async page => {
    const link = page.getByRole("link", { name: "Click here", exact: true });
    if (await link.count()) {
      const target = new URL(await link.getAttribute("href"), issuer);
      check(target.origin === issuer && target.pathname === "/realms/fincopilot-dev/login-actions/required-action");
      await link.click();
    } else {
      const form = page.locator("#kc-verify-email-form");
      const target = new URL(await form.getAttribute("action"), issuer);
      check(target.origin === issuer && target.pathname === "/realms/fincopilot-dev/login-actions/required-action");
      await form.locator('input[type="submit"]').click();
    }
  };
  const observations = {};
  const transportChecks = {};
  const remainingChecks = {};
  let originalError = null, started = false, probeStage = "begin";
  const journal = observationJournal(input.diagnostic_path);
  const save = (complete = false) => journal.save(captureObservationEvidence(probeStage, complete, observations, transportChecks, remainingChecks));
  const advance = (value, label) => { probeStage = value; stage(label); save(); };
  const observe = (name, value) => { observations[name] = value; save(); };
  const confirmationLink = async page => {
    const candidates = page.locator("#kc-info-message a");
    const selected = [];
    for (let i = 0; i < await candidates.count(); i++) {
      try {
        validateVerificationUrl(new URL(await candidates.nth(i).getAttribute("href"), issuer).href, issuer);
        selected.push(candidates.nth(i));
      } catch { /* Never follow an unapproved informational link. */ }
    }
    check(selected.length <= 1);
    return selected[0] ?? null;
  };
  const primarySnapshot = async (actor, view) => {
    const state = actorState(actor);
    const admission = await api(view.appPage, "/api/auth/session");
    check([200, 401].includes(admission.status));
    const confirmation = await confirmationLink(view.page);
    const category = actionPageCategory(view.page.url(), {
      confirmation: confirmation !== null,
      error: await view.page.locator("#kc-error-message").count() > 0,
      info: await view.page.locator("#kc-info-message").count() > 0,
      login: await view.page.locator("#kc-form-login").count() > 0,
      restart: await view.page.locator("#loginContinueLink, #loginRestartLink").count() > 0,
    });
    observe("primary_action_email_verified", state.email_verified === true);
    observe("primary_action_local_admission", admission.status === 200);
    observe("primary_action_page", category);
    if (admission.status === 200) check(state.local_user_id === admission.data.user.id && state.subject === view.subject && admission.data.active_tenant === null);
    return { state, admitted: admission.status === 200, category, confirmation };
  };
  const fillNormalLogin = async (page, actor) => {
    if (await page.locator("#kc-form-login").count()) {
      check(await page.locator("#kc-form-login").count() === 1);
      const action = validateOwnedLoginContinuation(await page.locator("#kc-form-login").getAttribute("action"));
      const hasUsername = await page.locator("#username").count() > 0;
      observe("primary_signin_form", hasUsername ? "username_password" : "password_only");
      const fields = hasUsername ? { username: actor.username, password: input.registration_password } : { password: input.registration_password };
      await fillCredentialFields(page, fields);
      await submitCredentials(page, action, "#kc-login", fields);
    }
  };
  const finishPrimaryAction = async (actor, view, link) => {
    let flow = "direct_callback";
    await view.page.goto(link);
    let current = await primarySnapshot(actor, view);
    try {
      // The genuine issuer may require confirmation even in this context.
      for (let i = 0; !current.state.email_verified && current.confirmation && i < 2; i++) {
        await current.confirmation.click();
        flow = "confirmation_then_callback";
        current = await primarySnapshot(actor, view);
      }
      check(current.state.email_verified === true);
      if (!current.admitted && current.category !== "application_callback") {
        let followed = false;
        for (const selector of ["#loginContinueLink", "#loginRestartLink", "#kc-info-message a"]) {
          const links = view.page.locator(selector);
          for (let i = 0; i < await links.count(); i++) {
            try { validateOwnedLoginContinuation(await links.nth(i).getAttribute("href")); }
            catch { continue; }
            await links.nth(i).click();
            await fillNormalLogin(view.page, actor);
            flow = "continue_then_callback";
            followed = true;
            break;
          }
          if (followed) break;
        }
        current = await primarySnapshot(actor, view);
        if (!current.admitted && current.category !== "application_callback") {
          // A verified contact is not itself an OIDC callback. Start an ordinary
          // user login instead of fabricating a callback or issuer claims.
          await view.page.goto(origin + "/api/auth/login");
          await fillNormalLogin(view.page, actor);
          flow = "explicit_signin";
          current = await primarySnapshot(actor, view);
        }
      }
      if (current.admitted && current.category !== "application_today") {
        await view.page.goto(origin + "/today");
        flow = "authenticated_navigation";
        await primarySnapshot(actor, view);
      }
      const principal = await verifiedSession(actor, view.page, view.subject);
      await primarySnapshot(actor, view);
      observe("primary_completion_flow", flow);
      return principal;
    } catch (error) {
      await primarySnapshot(actor, view).catch(() => {});
      throw error;
    }
  };
  try {
    advance("begin", "identity capture private component begin");
    started = true;
    const begin = rpc("begin");
    const actors = begin.actors;
    check(actors && Object.keys(actors).sort().join(",") === "cross_browser,expiry,primary,resend");
    check(Number.isInteger(begin.cooldown_seconds) && begin.cooldown_seconds >= 1 && begin.cooldown_seconds <= 60);
    rpc("profile", { mode: "normal" });
    rpc("register", { actor_handle: actors.primary.actor_handle, purpose: "password_recovery" }, true);

    advance("capture_only", "identity capture alone never verifies or enrolls");
    const primary = await register(actors.primary);
    rpc("read", { actor_handle: actors.resend.actor_handle, request_id: primary.ids[0], consume: false }, true);
    const primaryLink = readLink(actors.primary, primary.ids[0]);
    await assertNoAdmission(actors.primary, primary.appPage);
    observe("capture_alone", "unverified_and_unenrolled");
    observe("wrong_capture_scope", "denied");

    advance("tampered", "identity capture tampered genuine issuer action");
    const tamperedContext = await makeContext(), tampered = await tamperedContext.newPage();
    await tampered.goto(tamperVerificationUrl(primaryLink));
    await assertNoAdmission(actors.primary, primary.appPage);
    check(await tampered.locator("#kc-error-message, #kc-info-message").count() > 0);
    observe("tampered_action", "rejected_without_verification");

    advance("verified", "identity capture normal verifier and real OIDC completion");
    observe("primary_signin_form", "not_present");
    const principal = await finishPrimaryAction(actors.primary, primary, primaryLink);
    observe("normal_verification", "verified_without_membership");

    advance("repeat_login", "identity capture repeated login keeps canonical identity");
    const repeatContext = await makeContext(), repeat = await repeatContext.newPage();
    await repeat.goto(origin + "/api/auth/login");
    await repeat.locator("#username").fill(actors.primary.username);
    await repeat.locator("#password").fill(input.registration_password);
    await repeat.locator("#kc-login").click();
    check(await verifiedSession(actors.primary, repeat, primary.subject) === principal);
    observe("repeat_login", "same_uuid_without_membership");

    advance("reused", "identity capture already used issuer action observation");
    const reusedContext = await makeContext(), reused = await reusedContext.newPage();
    await reused.goto(primaryLink);
    const reusedState = actorState(actors.primary);
    check(reusedState.email_verified === true && reusedState.local_user_id === principal);
    check(await reused.locator("#kc-error-message, #kc-info-message").count() > 0);
    observe("reused_action", await reused.locator("#kc-error-message").count() ? "rejected" : "already_verified_without_new_membership");

    advance("resend", "identity capture native resend cooldown");
    const resend = await register(actors.resend);
    const oldLink = readLink(actors.resend, resend.ids[0]);
    await clickResend(resend.page);
    check(captureIds(actors.resend).length === 1);
    observe("resend_cooldown", "new_message_denied");
    await resend.page.waitForTimeout((begin.cooldown_seconds + 1) * 1000);
    await clickResend(resend.page);
    const resentIds = await waitCapture(actors.resend, resend.page, 2);
    const newLink = readLink(actors.resend, resentIds[1]);
    check(newLink !== oldLink);
    await assertNoAdmission(actors.resend, resend.appPage);
    advance("resend_old", "identity capture old issuer token after resend observation");
    const followResend = link => followResendVerification({
      page: resend.page, link, issuer,
      readState: () => actorState(actors.resend), findConfirmation: confirmationLink,
    });
    let resendState = await followResend(oldLink);
    observe("old_action_after_resend", resendState.email_verified ? "verified" : "not_verified");
    if (!resendState.email_verified) {
      resendState = await followResend(newLink);
      check(resendState.email_verified === true);
    }
    check(resendState.subject === resend.subject);

    advance("another_browser", "identity capture another browser confirmation observation");
    const cross = await register(actors.cross_browser);
    const crossLink = readLink(actors.cross_browser, cross.ids[0]);
    const otherContext = await makeContext(), other = await otherContext.newPage();
    await other.goto(crossLink);
    let crossState = actorState(actors.cross_browser);
    const proceed = other.locator("#kc-info-message a");
    if (!crossState.email_verified && await proceed.count() === 1) {
      const confirmation = validateVerificationUrl(new URL(await proceed.getAttribute("href"), issuer).href, issuer);
      check(confirmation !== crossLink);
      await proceed.click();
      crossState = actorState(actors.cross_browser);
      observe("another_browser", crossState.email_verified ? "confirmation_then_verified" : "confirmation_without_verification");
    } else observe("another_browser", crossState.email_verified ? "verified_without_confirmation" : "not_verified");
    check(crossState.subject === cross.subject);

    advance("expiry", "identity capture actual expired issuer action");
    rpc("profile", { mode: "expiry" });
    const expiry = await register(actors.expiry);
    const expiredLink = readLink(actors.expiry, expiry.ids[0]);
    rpc("profile", { mode: "normal" });
    await expiry.page.waitForTimeout(12000);
    await expiry.page.goto(expiredLink);
    await assertNoAdmission(actors.expiry, expiry.appPage);
    check(/expired|stale|no longer valid/i.test(await expiry.page.locator("body").innerText()));
    observe("expired_action", "rejected_without_verification");

    advance("transport", "identity capture actual private transport isolation");
    const transport = rpc("transport_checks");
    check(Object.keys(transport).sort().join(",") === ["ok", ...TRANSPORT].sort().join(","));
    for (const name of TRANSPORT) { check(transport[name] === true); transportChecks[name] = true; save(); }

    advance("remaining", "identity capture actual failure abuse and configuration guards");
    const remaining = rpc("remaining_checks");
    check(Object.keys(remaining).sort().join(",") === ["ok", ...REMAINING].sort().join(","));
    for (const name of REMAINING) { check(remaining[name] === true); remainingChecks[name] = true; save(); }
  } catch (error) { originalError = error; }
  finally {
    for (const value of contexts.reverse()) await value.close().catch(() => {});
    if (started) {
      try { rpc("finish"); }
      catch { if (!originalError) { probeStage = "cleanup"; stage("identity capture owned cleanup"); originalError = failure(); } }
    }
    try {
      if (!originalError) probeStage = "complete";
      save(originalError === null);
    } catch { if (!originalError) { stage("identity capture private observation custody"); originalError = failure(); } }
    finally { journal.close(); }
  }
  if (originalError) throw originalError;
  return { passed: true, observations, transport_checks: transportChecks, remaining_checks: remainingChecks };
}
