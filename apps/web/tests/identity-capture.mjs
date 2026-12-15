// Private owned-fixture browser checks. Never print captured content or action URLs.
import { execFile, spawnSync } from "node:child_process";
import {
  closeSync,
  constants,
  fstatSync,
  fsyncSync,
  ftruncateSync,
  lstatSync,
  openSync,
  writeSync,
} from "node:fs";
import { basename, dirname, isAbsolute, join } from "node:path";

const ACTION_PATH = "/realms/fincopilot-dev/login-actions/action-token";
const QUERY_FIELDS = new Set([
  "key",
  "client_id",
  "tab_id",
  "client_data",
  "execution",
  "auth_session_id",
]);
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
const PROBE_STAGES = new Set([
  "begin",
  "capture_only",
  "tampered",
  "verified",
  "reused",
  "resend",
  "resend_old",
  "another_browser",
  "expiry",
  "transport",
  "remaining",
  "cleanup",
  "complete",
]);
const OBSERVATIONS = {
  capture_alone: ["unverified_and_unenrolled"],
  wrong_capture_scope: ["denied"],
  tampered_action: ["rejected_without_verification"],
  normal_verification: ["email_verified_without_membership"],
  reused_action: ["rejected", "already_verified_without_new_membership"],
  resend_cooldown: ["new_message_denied"],
  old_action_after_resend: ["verified", "not_verified"],
  another_browser: [
    "confirmation_then_verified",
    "confirmation_without_verification",
    "verified_without_confirmation",
    "not_verified",
  ],
  expired_action: ["rejected_without_verification"],
  primary_action_email_verified: [true, false],
  primary_action_local_admission: [true, false],
  primary_action_page: [
    "application_today",
    "application_login",
    "application_callback",
    "application_other",
    "issuer_confirmation",
    "issuer_info",
    "issuer_login",
    "issuer_restart",
    "issuer_error",
    "issuer_other",
    "unexpected_origin",
  ],
};
const TRANSPORT = [
  "wrong_authority_denied",
  "smtp_wrong_password_denied",
  "unknown_alias_denied",
  "oversized_message_denied",
  "smtp_capture_sent",
  "wrong_scope_denied",
  "smtp_capture_roundtrip",
  "expired_capture_denied",
  "internal_only",
  "no_host_ports",
];
const REMAINING = [
  "delay_bounded",
  "drop_unknown_no_capture",
  "failure_unavailable_no_capture",
  "rate_limit_bounded",
  "unknown_bounded_no_capture",
  "aggregate_attempt_budget_enforced",
  "concurrent_issue_bounded",
  "guess_budget_across_connections",
  "production_config_rejected_before_bind",
  "real_mode_unavailable_without_fallback",
];
const failure = () => new Error("Private identity capture check failed");
function check(value) {
  if (!value) throw failure();
}

export function captureObservationEvidence(
  probeStage,
  complete,
  observations,
  transportChecks,
  remainingChecks = {},
) {
  check(PROBE_STAGES.has(probeStage) && typeof complete === "boolean");
  const safeObservations = {},
    safeTransport = {},
    safeRemaining = {};
  for (const [name, value] of Object.entries(observations)) {
    check(
      Object.hasOwn(OBSERVATIONS, name) && OBSERVATIONS[name].includes(value),
    );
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
    check(
      probeStage === "complete" &&
        Object.keys(safeObservations).length ===
          Object.keys(OBSERVATIONS).length,
    );
    check(safeObservations.primary_action_email_verified === true);
    check(TRANSPORT.every((name) => safeTransport[name] === true));
    check(REMAINING.every((name) => safeRemaining[name] === true));
  }
  return {
    probe_stage: probeStage,
    complete,
    observations: safeObservations,
    transport_checks: safeTransport,
    remaining_checks: safeRemaining,
  };
}

function observationJournal(diagnosticPath) {
  let fd;
  try {
    check(
      typeof diagnosticPath === "string" &&
        isAbsolute(diagnosticPath) &&
        basename(diagnosticPath) === "unified.json",
    );
    check(typeof process.getuid === "function");
    const parentPath = dirname(diagnosticPath),
      parent = lstatSync(parentPath);
    check(
      parent.isDirectory() &&
        !parent.isSymbolicLink() &&
        parent.uid === process.getuid() &&
        (parent.mode & 0o777) === 0o700,
    );
    const path = join(parentPath, "identity-capture-observations.json");
    check(typeof constants.O_NOFOLLOW === "number");
    fd = openSync(
      path,
      constants.O_WRONLY |
        constants.O_CREAT |
        constants.O_EXCL |
        constants.O_NOFOLLOW,
      0o600,
    );
    const initial = fstatSync(fd);
    check(
      initial.isFile() &&
        initial.uid === process.getuid() &&
        (initial.mode & 0o777) === 0o600,
    );
    return {
      save(value) {
        const currentParent = lstatSync(parentPath),
          current = lstatSync(path),
          held = fstatSync(fd);
        check(
          currentParent.isDirectory() &&
            !currentParent.isSymbolicLink() &&
            currentParent.uid === process.getuid() &&
            (currentParent.mode & 0o777) === 0o700 &&
            currentParent.ino === parent.ino &&
            currentParent.dev === parent.dev,
        );
        check(
          current.isFile() &&
            !current.isSymbolicLink() &&
            current.uid === process.getuid() &&
            (current.mode & 0o777) === 0o600,
        );
        check(
          current.ino === initial.ino &&
            current.dev === initial.dev &&
            held.ino === initial.ino &&
            held.dev === initial.dev,
        );
        const safe = captureObservationEvidence(
          value.probe_stage,
          value.complete,
          value.observations,
          value.transport_checks,
          value.remaining_checks,
        );
        ftruncateSync(fd, 0);
        writeSync(fd, JSON.stringify(safe), 0, "utf8");
        fsyncSync(fd);
      },
      close() {
        if (fd !== undefined) {
          closeSync(fd);
          fd = undefined;
        }
      },
    };
  } catch {
    if (fd !== undefined) closeSync(fd);
    throw failure();
  }
}

export function validateVerificationUrl(
  value,
  issuer = "http://localhost:18080",
) {
  try {
    check(
      issuer === "http://localhost:18080" &&
        typeof value === "string" &&
        value.length <= 16384,
    );
    check(!/[\u0000-\u0020\u007f]/.test(value));
    const url = new URL(value);
    check(
      url.origin === issuer &&
        !url.username &&
        !url.password &&
        !url.hash &&
        url.pathname === ACTION_PATH,
    );
    const seen = new Set();
    for (const [key, content] of url.searchParams) {
      check(
        QUERY_FIELDS.has(key) &&
          !seen.has(key) &&
          content.length >= 1 &&
          content.length <= 8192,
      );
      check(!/[\u0000-\u0020\u007f]/.test(content));
      seen.add(key);
    }
    check(url.searchParams.get("client_id") === "fincopilot-bff");
    check(
      /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(
        url.searchParams.get("key") ?? "",
      ),
    );
    return url.href;
  } catch {
    throw failure();
  }
}

export function actionPageCategory(value, features = {}) {
  try {
    const url = new URL(value);
    if (url.origin === "http://localhost:13000") {
      return url.pathname === "/today"
        ? "application_today"
        : url.pathname === "/login"
          ? "application_login"
          : url.pathname === "/api/auth/callback"
            ? "application_callback"
            : "application_other";
    }
    if (url.origin !== "http://localhost:18080") return "unexpected_origin";
    if (features.error) return "issuer_error";
    if (features.confirmation) return "issuer_confirmation";
    if (features.login) return "issuer_login";
    if (features.restart) return "issuer_restart";
    return features.info ? "issuer_info" : "issuer_other";
  } catch {
    return "unexpected_origin";
  }
}

export async function fillCredentialFields(
  page,
  fields,
  diagnostic = () => {},
) {
  for (const [id, value] of Object.entries(fields)) {
    check(
      [
        "username",
        "email",
        "password",
        "password-new",
        "password-confirm",
        "firstName",
        "lastName",
      ].includes(id),
    );
    const field = page.locator("#" + id);
    const count = await field.count();
    if (count !== 1) {
      diagnostic(id, count === 0 ? "missing" : "ambiguous");
      throw failure();
    }
    try {
      await field.fill(value);
    } catch {
      diagnostic(id, "fill_rejected");
      throw failure();
    }
    if ((await field.inputValue()) !== value) {
      diagnostic(id, "value_mismatch");
      throw failure();
    }
  }
}

function unescapeHtml(value) {
  return value.replace(
    /&(?:amp|quot|apos|lt|gt|#\d{1,7}|#x[a-f0-9]{1,6});/gi,
    (entity) => {
      const named = {
        "&amp;": "&",
        "&quot;": '"',
        "&apos;": "'",
        "&lt;": "<",
        "&gt;": ">",
      };
      if (named[entity.toLowerCase()]) return named[entity.toLowerCase()];
      const code = entity.toLowerCase().startsWith("&#x")
        ? parseInt(entity.slice(3, -1), 16)
        : parseInt(entity.slice(2, -1), 10);
      check(code > 0 && code <= 0x10ffff);
      return String.fromCodePoint(code);
    },
  );
}

export function extractVerificationUrl(
  message,
  issuer = "http://localhost:18080",
) {
  try {
    check(
      typeof message === "string" &&
        Buffer.byteLength(message, "utf8") <= 65536,
    );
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
        const match =
          /(?:^|;)\s*boundary=(?:"([^"\r\n]{1,70})"|([^;\s]{1,70}))/i.exec(
            type,
          );
        check(match);
        const boundary = match[1] ?? match[2];
        const chunks = body.split("--" + boundary);
        check(chunks.length >= 3 && chunks.at(-1).startsWith("--"));
        for (const chunk of chunks.slice(1, -1))
          walk(chunk.replace(/^\r?\n/, "").replace(/\r?\n$/, ""), depth + 1);
        return;
      }
      if (!/^text\/(?:plain|html)(?:;|$)/i.test(type)) return;
      const charset = /(?:^|;)\s*charset="?([^;"\s]+)/i
        .exec(type)?.[1]
        ?.toLowerCase();
      check(!charset || ["utf-8", "us-ascii", "ascii"].includes(charset));
      const encoding = (
        headers.get("content-transfer-encoding") ?? "7bit"
      ).toLowerCase();
      let bytes;
      if (encoding === "base64") {
        const compact = body.replace(/[\r\n\t ]/g, "");
        check(
          compact.length % 4 === 0 && /^[A-Za-z0-9+/]*={0,2}$/.test(compact),
        );
        bytes = Buffer.from(compact, "base64");
      } else if (encoding === "quoted-printable") {
        const unfolded = body.replace(/=\r?\n/g, "");
        check(!/=(?![a-f0-9]{2})/i.test(unfolded));
        const values = [];
        for (let i = 0; i < unfolded.length; i++) {
          if (unfolded[i] === "=") {
            values.push(parseInt(unfolded.slice(i + 1, i + 3), 16));
            i += 2;
          } else {
            check(unfolded.charCodeAt(i) < 128);
            values.push(unfolded.charCodeAt(i));
          }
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
        try {
          selected.add(validateVerificationUrl(match[0], issuer));
        } catch {
          /* Ignore unrelated template links; never follow them. */
        }
      }
    }
    check(selected.size === 1);
    return [...selected][0];
  } catch {
    throw failure();
  }
}

export function tamperVerificationUrl(value) {
  const url = new URL(validateVerificationUrl(value));
  const pieces = url.searchParams.get("key").split(".");
  pieces[2] = (pieces[2][0] === "A" ? "B" : "A") + pieces[2].slice(1);
  url.searchParams.set("key", pieces.join("."));
  return validateVerificationUrl(url.href);
}

export async function followIssuerVerification({
  page,
  link,
  readState,
  findConfirmation,
  issuer,
}) {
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
    check((await findConfirmation(page)) === null);
    const location = new URL(page.url());
    check(
      location.origin === issuer &&
        location.pathname.startsWith("/realms/fincopilot-dev/login-actions/"),
    );
    const error = (await page.locator("#kc-error-message").count()) > 0;
    const messages = await page
      .locator("#kc-page-title, #kc-info-message, #kc-error-message")
      .allTextContents();
    check(error || /expired|stale|no longer valid/i.test(messages.join(" ")));
  }
  return state;
}

export function validateLifecycleFormAction(
  value,
  expected = "required-action",
) {
  try {
    check(
      [
        "required-action",
        "reset-credentials",
        "authenticate",
        "registration",
      ].includes(expected),
    );
    check(
      typeof value === "string" &&
        value.length <= 16384 &&
        !/[\u0000-\u0020\u007f]/.test(value),
    );
    const url = new URL(value, "http://localhost:18080");
    check(
      url.origin === "http://localhost:18080" &&
        !url.username &&
        !url.password &&
        !url.hash,
    );
    check(url.pathname === "/realms/fincopilot-dev/login-actions/" + expected);
    const allowed = new Set([
        "client_id",
        "tab_id",
        "client_data",
        "session_code",
        "execution",
        "auth_session_id",
      ]),
      seen = new Set();
    for (const [key, content] of url.searchParams) {
      check(
        allowed.has(key) &&
          !seen.has(key) &&
          content.length > 0 &&
          content.length <= 8192 &&
          !/[\u0000-\u0020\u007f]/.test(content),
      );
      seen.add(key);
    }
    check(url.searchParams.get("client_id") === "fincopilot-bff");
    return url.href;
  } catch {
    throw failure();
  }
}

export async function submitNativePasswordAction(
  page,
  password,
  { logoutOthers = true } = {},
) {
  try {
    check(
      typeof password === "string" &&
        password.length >= 32 &&
        password.length <= 128 &&
        typeof logoutOthers === "boolean",
    );
    const form = page.locator("#kc-passwd-update-form");
    check((await form.count()) === 1);
    const action = validateLifecycleFormAction(
      await form.getAttribute("action"),
    );
    await fillCredentialFields(page, {
      "password-new": password,
      "password-confirm": password,
    });
    const logout = form.locator('input[name="logout-sessions"]');
    check((await logout.count()) <= 1);
    if (logoutOthers) {
      check((await logout.count()) === 1);
      await logout.check();
    }
    const submit = form.locator(
      'input[type="submit"][name="login"], button[type="submit"][name="login"]',
    );
    check((await submit.count()) === 1);
    const submitted = page
      .waitForRequest(
        (request) => request.method() === "POST" && request.url() === action,
        { timeout: 15000 },
      )
      .catch(() => null);
    await submit.click();
    const request = await submitted;
    check(request !== null);
    const body = new URLSearchParams(request.postData() ?? "");
    check(
      body.getAll("password-new").length === 1 &&
        body.get("password-new") === password,
    );
    check(
      body.getAll("password-confirm").length === 1 &&
        body.get("password-confirm") === password,
    );
    check(!body.has("cancel-aia"));
    if (logoutOthers)
      check(
        body.getAll("logout-sessions").length === 1 &&
          body.get("logout-sessions") === "on",
      );
    // This proves form submission only. Callers must establish success through
    // fresh password/OIDC authentication and actual old-session denial.
    return { submitted: true };
  } catch {
    throw failure();
  }
}

export async function verifyIdentityCapture({
  context,
  api,
  origin,
  issuer,
  input,
  stage,
  onVerifiedCustomer,
}) {
  if (input.email_lifecycle === true)
    return verifyEmailLifecycle({
      context,
      api,
      origin,
      issuer,
      input,
      stage,
      onVerifiedCustomer,
    });
  check(
    origin === "http://localhost:13000" && issuer === "http://localhost:18080",
  );
  check(
    typeof input.capture_control === "string" &&
      typeof input.registration_password === "string",
  );
  const contexts = [];
  const rpc = (op, extra = {}, denied = false) => {
    const result = spawnSync("python3", [input.capture_control], {
      input: JSON.stringify({ op, ...extra }),
      encoding: "utf8",
      timeout: ["transport_checks", "remaining_checks"].includes(op)
        ? 90000
        : 60000,
      maxBuffer: 262144,
    });
    check(result.status === 0 && result.stdout.length <= 262144);
    let value;
    try {
      value = JSON.parse(result.stdout);
    } catch {
      throw failure();
    }
    check(value && typeof value === "object" && value.ok === !denied);
    return value;
  };
  const makeContext = async () => {
    const value = await context();
    contexts.push(value);
    return value;
  };
  const actorState = (actor) => {
    const value = rpc("issuer_state", { actor_handle: actor.actor_handle });
    check([true, false, null].includes(value.email_verified));
    check(value.subject === null || UUID.test(value.subject));
    check(value.local_user_id === null || UUID.test(value.local_user_id));
    check(Number.isInteger(value.memberships) && value.memberships === 0);
    return value;
  };
  const captureIds = (actor) => {
    const value = rpc("captures", { actor_handle: actor.actor_handle });
    check(
      Array.isArray(value.request_ids) &&
        value.request_ids.length <= 32 &&
        value.request_ids.every((x) => typeof x === "string" && UUID.test(x)),
    );
    check(new Set(value.request_ids).size === value.request_ids.length);
    return value.request_ids;
  };
  const waitCapture = async (actor, page, count = 1) => {
    const deadline = performance.now() + 20000;
    while (performance.now() < deadline) {
      const values = captureIds(actor);
      if (values.length >= count) {
        check(values.length === count);
        return values;
      }
      await page.waitForTimeout(250);
    }
    throw failure();
  };
  const readLink = (actor, requestId) => {
    const value = rpc("read", {
      actor_handle: actor.actor_handle,
      request_id: requestId,
      consume: true,
    });
    return extractVerificationUrl(value.content, issuer);
  };
  const register = async (actor) => {
    check(
      actor &&
        typeof actor.actor_handle === "string" &&
        /^[a-z0-9._+-]{1,100}$/.test(actor.username),
    );
    check(
      /^[a-z0-9][a-z0-9._+-]{0,63}@example\.invalid$/.test(actor.recipient),
    );
    rpc("register", {
      actor_handle: actor.actor_handle,
      purpose: "email_verification",
    });
    const c = await makeContext(),
      page = await c.newPage();
    await page.goto(origin + "/api/auth/login?mode=register");
    const counts = [];
    for (const id of ["username", "email", "password", "password-confirm"]) {
      const count = await page.locator("#" + id).count();
      counts.push(count > 1 ? "many" : String(count));
    }
    const category =
      (await page.locator("#kc-register-form").count()) === 1
        ? "registration"
        : (await page.locator("#kc-form-login").count()) > 0
          ? "login"
          : (await page.locator("#kc-verify-email-form").count()) > 0
            ? "verification"
            : (await page.locator("#kc-error-message").count()) > 0
              ? "error"
              : (await page.locator("#kc-info-message").count()) > 0
                ? "info"
                : "other";
    const formStage =
      "identity capture register " + category + " counts " + counts.join("/");
    stage(formStage);
    const credentialDiagnostic = (field, reason) =>
      stage(formStage + " " + field + " " + reason);
    const fields = {
      username: actor.username,
      email: actor.recipient,
      password: input.registration_password,
      "password-confirm": input.registration_password,
    };
    for (const [id, value] of Object.entries(fields)) {
      if (await page.locator("#" + id).count())
        await fillCredentialFields(page, { [id]: value }, credentialDiagnostic);
    }
    for (const [id, value] of [
      ["firstName", "Synthetic"],
      ["lastName", "Capture"],
    ]) {
      if (await page.locator("#" + id).count())
        await fillCredentialFields(page, { [id]: value }, credentialDiagnostic);
    }
    check((await page.locator("#kc-register-form").count()) === 1);
    const action = new URL(
      await page.locator("#kc-register-form").getAttribute("action"),
      issuer,
    );
    check(
      action.origin === issuer &&
        !action.username &&
        !action.password &&
        !action.hash &&
        action.pathname === "/realms/fincopilot-dev/login-actions/registration",
    );
    await page.locator('#kc-register-form input[type="submit"]').click();
    const ids = await waitCapture(actor, page);
    const appPage = await c.newPage();
    await appPage.goto(origin + "/login");
    check((await api(appPage, "/api/auth/session")).status === 401);
    check((await api(appPage, "/api/v1/tenants")).status === 401);
    const before = actorState(actor);
    check(
      before.email_verified === false &&
        before.subject !== null &&
        before.local_user_id === null,
    );
    return { c, page, appPage, ids, subject: before.subject };
  };
  const assertNoAdmission = async (actor, appPage) => {
    const state = actorState(actor);
    check(state.email_verified === false && state.local_user_id === null);
    check((await api(appPage, "/api/auth/session")).status === 401);
    check((await api(appPage, "/api/v1/tenants")).status === 401);
  };
  const clickResend = async (page) => {
    const link = page.getByRole("link", { name: "Click here", exact: true });
    if (await link.count()) {
      const target = new URL(await link.getAttribute("href"), issuer);
      check(
        target.origin === issuer &&
          target.pathname ===
            "/realms/fincopilot-dev/login-actions/required-action",
      );
      await link.click();
    } else {
      const form = page.locator("#kc-verify-email-form");
      const target = new URL(await form.getAttribute("action"), issuer);
      check(
        target.origin === issuer &&
          target.pathname ===
            "/realms/fincopilot-dev/login-actions/required-action",
      );
      await form.locator('input[type="submit"]').click();
    }
  };
  const observations = {};
  const transportChecks = {};
  const remainingChecks = {};
  let originalError = null,
    started = false,
    probeStage = "begin";
  const journal = observationJournal(input.diagnostic_path);
  const save = (complete = false) =>
    journal.save(
      captureObservationEvidence(
        probeStage,
        complete,
        observations,
        transportChecks,
        remainingChecks,
      ),
    );
  const advance = (value, label) => {
    probeStage = value;
    stage(label);
    save();
  };
  const observe = (name, value) => {
    observations[name] = value;
    save();
  };
  const confirmationLink = async (page) => {
    const candidates = page.locator("#kc-info-message a");
    const selected = [];
    for (let i = 0; i < (await candidates.count()); i++) {
      try {
        validateVerificationUrl(
          new URL(await candidates.nth(i).getAttribute("href"), issuer).href,
          issuer,
        );
        selected.push(candidates.nth(i));
      } catch {
        /* Never follow an unapproved informational link. */
      }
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
      error: (await view.page.locator("#kc-error-message").count()) > 0,
      info: (await view.page.locator("#kc-info-message").count()) > 0,
      login: (await view.page.locator("#kc-form-login").count()) > 0,
      restart:
        (await view.page
          .locator("#loginContinueLink, #loginRestartLink")
          .count()) > 0,
    });
    observe("primary_action_email_verified", state.email_verified === true);
    observe("primary_action_local_admission", admission.status === 200);
    observe("primary_action_page", category);
    if (admission.status === 200)
      check(
        state.local_user_id === admission.data.user.id &&
          state.subject === view.subject &&
          admission.data.active_tenant === null,
      );
    return {
      state,
      admitted: admission.status === 200,
      category,
      confirmation,
    };
  };
  const finishPrimaryAction = async (actor, view, link) => {
    try {
      const verified = await followIssuerVerification({
        page: view.page,
        link,
        issuer,
        readState: () => actorState(actor),
        findConfirmation: confirmationLink,
      });
      check(
        verified.email_verified === true &&
          verified.subject === view.subject &&
          verified.memberships === 0,
      );
      const current = await primarySnapshot(actor, view);
      if (current.admitted) {
        const tenants = await api(view.appPage, "/api/v1/tenants");
        check(tenants.status === 200 && tenants.data.items.length === 0);
      }
      // This step proves the normal email action only. A new password login,
      // explicit enrollment and repeat login belong to the P2-42 email slice.
      return current.state;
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
    check(
      actors &&
        Object.keys(actors).sort().join(",") ===
          "cross_browser,expiry,primary,resend",
    );
    check(
      Number.isInteger(begin.cooldown_seconds) &&
        begin.cooldown_seconds >= 1 &&
        begin.cooldown_seconds <= 60,
    );
    rpc("profile", { mode: "normal" });
    rpc(
      "register",
      {
        actor_handle: actors.primary.actor_handle,
        purpose: "password_recovery",
      },
      true,
    );

    advance("capture_only", "identity capture alone never verifies or enrolls");
    const primary = await register(actors.primary);
    rpc(
      "read",
      {
        actor_handle: actors.resend.actor_handle,
        request_id: primary.ids[0],
        consume: false,
      },
      true,
    );
    const primaryLink = readLink(actors.primary, primary.ids[0]);
    await assertNoAdmission(actors.primary, primary.appPage);
    observe("capture_alone", "unverified_and_unenrolled");
    observe("wrong_capture_scope", "denied");

    advance("tampered", "identity capture tampered genuine issuer action");
    const tamperedContext = await makeContext(),
      tampered = await tamperedContext.newPage();
    await tampered.goto(tamperVerificationUrl(primaryLink));
    await assertNoAdmission(actors.primary, primary.appPage);
    check(
      (await tampered.locator("#kc-error-message, #kc-info-message").count()) >
        0,
    );
    observe("tampered_action", "rejected_without_verification");

    advance("verified", "identity capture normal genuine email verifier");
    const primaryVerified = await finishPrimaryAction(
      actors.primary,
      primary,
      primaryLink,
    );
    observe("normal_verification", "email_verified_without_membership");

    advance(
      "reused",
      "identity capture already used issuer action observation",
    );
    const reusedContext = await makeContext(),
      reused = await reusedContext.newPage();
    await reused.goto(primaryLink);
    const reusedState = actorState(actors.primary);
    check(
      reusedState.email_verified === true &&
        reusedState.subject === primary.subject &&
        (primaryVerified.local_user_id === null ||
          reusedState.local_user_id === primaryVerified.local_user_id),
    );
    check(
      (await reused.locator("#kc-error-message, #kc-info-message").count()) > 0,
    );
    observe(
      "reused_action",
      (await reused.locator("#kc-error-message").count())
        ? "rejected"
        : "already_verified_without_new_membership",
    );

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
    advance(
      "resend_old",
      "identity capture old issuer token after resend observation",
    );
    const followResend = (link) =>
      followIssuerVerification({
        page: resend.page,
        link,
        issuer,
        readState: () => actorState(actors.resend),
        findConfirmation: confirmationLink,
      });
    let resendState = await followResend(oldLink);
    observe(
      "old_action_after_resend",
      resendState.email_verified ? "verified" : "not_verified",
    );
    if (!resendState.email_verified) {
      resendState = await followResend(newLink);
      check(resendState.email_verified === true);
    }
    check(resendState.subject === resend.subject);

    advance(
      "another_browser",
      "identity capture another browser confirmation observation",
    );
    const cross = await register(actors.cross_browser);
    const crossLink = readLink(actors.cross_browser, cross.ids[0]);
    const otherContext = await makeContext(),
      other = await otherContext.newPage();
    await other.goto(crossLink);
    let crossState = actorState(actors.cross_browser);
    const proceed = other.locator("#kc-info-message a");
    if (!crossState.email_verified && (await proceed.count()) === 1) {
      const confirmation = validateVerificationUrl(
        new URL(await proceed.getAttribute("href"), issuer).href,
        issuer,
      );
      check(confirmation !== crossLink);
      await proceed.click();
      crossState = actorState(actors.cross_browser);
      observe(
        "another_browser",
        crossState.email_verified
          ? "confirmation_then_verified"
          : "confirmation_without_verification",
      );
    } else
      observe(
        "another_browser",
        crossState.email_verified
          ? "verified_without_confirmation"
          : "not_verified",
      );
    check(crossState.subject === cross.subject);

    advance("expiry", "identity capture actual expired issuer action");
    rpc("profile", { mode: "expiry" });
    const expiry = await register(actors.expiry);
    const expiredLink = readLink(actors.expiry, expiry.ids[0]);
    rpc("profile", { mode: "normal" });
    await expiry.page.waitForTimeout(12000);
    await expiry.page.goto(expiredLink);
    await assertNoAdmission(actors.expiry, expiry.appPage);
    check(
      /expired|stale|no longer valid/i.test(
        await expiry.page.locator("body").innerText(),
      ),
    );
    observe("expired_action", "rejected_without_verification");

    advance("transport", "identity capture actual private transport isolation");
    const transport = rpc("transport_checks");
    check(
      Object.keys(transport).sort().join(",") ===
        ["ok", ...TRANSPORT].sort().join(","),
    );
    for (const name of TRANSPORT) {
      check(transport[name] === true);
      transportChecks[name] = true;
      save();
    }

    advance(
      "remaining",
      "identity capture actual failure abuse and configuration guards",
    );
    const remaining = rpc("remaining_checks");
    check(
      Object.keys(remaining).sort().join(",") ===
        ["ok", ...REMAINING].sort().join(","),
    );
    for (const name of REMAINING) {
      check(remaining[name] === true);
      remainingChecks[name] = true;
      save();
    }
  } catch (error) {
    originalError = error;
  } finally {
    for (const value of contexts.reverse()) await value.close().catch(() => {});
    if (started) {
      try {
        rpc("finish");
      } catch {
        if (!originalError) {
          probeStage = "cleanup";
          stage("identity capture owned cleanup");
          originalError = failure();
        }
      }
    }
    try {
      if (!originalError) probeStage = "complete";
      save(originalError === null);
    } catch {
      if (!originalError) {
        stage("identity capture private observation custody");
        originalError = failure();
      }
    } finally {
      journal.close();
    }
  }
  if (originalError) throw originalError;
  return {
    passed: true,
    observations,
    transport_checks: transportChecks,
    remaining_checks: remainingChecks,
  };
}

export function validateLifecycleContinuation(value) {
  try {
    const url = new URL(value, "http://localhost:18080");
    if (url.pathname.startsWith("/realms/fincopilot-dev/login-actions/")) {
      const endpoint = url.pathname.split("/").at(-1);
      return endpoint === "action-token"
        ? validateVerificationUrl(url.href)
        : validateLifecycleFormAction(url.href, endpoint);
    }
    check(
      url.origin === "http://localhost:18080" &&
        !url.username &&
        !url.password &&
        !url.hash &&
        url.href.length <= 16384,
    );
    check(
      url.pathname === "/realms/fincopilot-dev/protocol/openid-connect/auth",
    );
    const allowed = new Set([
        "client_id",
        "redirect_uri",
        "response_type",
        "scope",
        "state",
        "nonce",
        "code_challenge",
        "code_challenge_method",
        "prompt",
        "max_age",
        "kc_action",
      ]),
      seen = new Set();
    for (const [key, content] of url.searchParams) {
      check(
        allowed.has(key) &&
          !seen.has(key) &&
          content.length > 0 &&
          content.length <= 8192 &&
          (key === "scope"
            ? ["openid", "openid email"].includes(content)
            : !/[\u0000-\u0020\u007f]/.test(content)),
      );
      seen.add(key);
    }
    check(url.searchParams.get("client_id") === "fincopilot-bff");
    check(
      url.searchParams.get("redirect_uri") ===
        "http://localhost:13000/api/auth/callback",
    );
    check(url.searchParams.get("response_type") === "code");
    check(
      !url.searchParams.has("kc_action") ||
        ["UPDATE_PASSWORD", "UPDATE_EMAIL"].includes(
          url.searchParams.get("kc_action"),
        ),
    );
    return url.href;
  } catch {
    throw failure();
  }
}

export async function finishNativePasswordScreen(page, password) {
  try {
    for (let step = 0; step < 4; step++) {
      if ((await page.locator("#kc-passwd-update-form").count()) === 1)
        return submitNativePasswordAction(page, password);
      const links = page.locator("#kc-info-message a, #loginContinueLink"),
        selected = [];
      check((await links.count()) <= 8);
      for (let index = 0; index < (await links.count()); index++) {
        const candidate = links.nth(index);
        try {
          validateLifecycleContinuation(await candidate.getAttribute("href"));
          selected.push(candidate);
        } catch {
          /* Never navigate an unapproved informational destination. */
        }
      }
      check(selected.length === 1);
      await selected[0].click();
    }
    throw failure();
  } catch {
    throw failure();
  }
}

export async function submitLifecycleRegistration({
  page,
  origin,
  actor,
  stage,
}) {
  try {
    check(origin === "http://localhost:13000" && typeof stage === "function");
    stage("email lifecycle registration navigation");
    const navigation = await page.goto(
      origin + "/api/auth/login?mode=register",
    );
    const status = navigation?.status();
    check(Number.isInteger(status) && status >= 100 && status <= 599);
    stage("email lifecycle registration navigation HTTP" + status);
    check(status === 200);
    const form = page.locator("#kc-register-form");
    stage("email lifecycle registration form presence");
    const formCount = await form.count();
    check(Number.isSafeInteger(formCount) && formCount >= 0);
    stage(
      "email lifecycle registration form count=" +
        (formCount <= 1 ? formCount : "multiple"),
    );
    check(formCount === 1);
    stage("email lifecycle registration action validation");
    const action = validateLifecycleFormAction(
      await form.getAttribute("action"),
      "registration",
    );
    const counts = {};
    for (const id of [
      "username",
      "email",
      "firstName",
      "lastName",
      "password",
      "password-confirm",
    ]) {
      const count = await page.locator("#" + id).count();
      check(Number.isSafeInteger(count) && count >= 0);
      counts[id] = count;
    }
    const inputCount = await form.locator('input[type="submit"]').count();
    const buttonCount = await form.locator('button[type="submit"]').count();
    check(
      [inputCount, buttonCount].every(
        (count) => Number.isSafeInteger(count) && count >= 0,
      ),
    );
    const bounded = (count) => (count <= 1 ? String(count) : "multiple");
    stage(
      "email lifecycle registration counts " +
        Object.entries(counts)
          .map(([id, count]) => id + "=" + bounded(count))
          .join(" ") +
        " submitInput=" +
        bounded(inputCount) +
        " submitButton=" +
        bounded(buttonCount),
    );
    check(
      counts.username === 1 &&
        counts.email === 1 &&
        counts.firstName <= 1 &&
        counts.lastName <= 1,
    );
    // Pinned26.8.2 RegistrationPassword defers password creation while this
    // owned realm verifies email. Do not silently claim a different flow.
    check(counts.password === 0 && counts["password-confirm"] === 0);
    check(inputCount + buttonCount === 1);
    const values = { username: actor.username, email: actor.recipient };
    if (counts.firstName === 1) values.firstName = "Synthetic";
    if (counts.lastName === 1) values.lastName = "Lifecycle";
    for (const [id, value] of Object.entries(values)) {
      stage("email lifecycle registration fill " + id);
      await fillCredentialFields(page, { [id]: value });
    }
    stage("email lifecycle registration native submit");
    const submitted = page
      .waitForRequest(
        (request) => request.method() === "POST" && request.url() === action,
        { timeout: 15000 },
      )
      .catch(() => null);
    const received = page
      .waitForResponse(
        (response) =>
          response.request().method() === "POST" && response.url() === action,
        { timeout: 15000 },
      )
      .catch(() => null);
    await form.locator('input[type="submit"], button[type="submit"]').click();
    const request = await submitted;
    check(request !== null);
    const body = new URLSearchParams(request.postData() ?? "");
    for (const [id, value] of Object.entries(values))
      check(body.getAll(id).length === 1 && body.get(id) === value);
    const response = await received;
    check(response !== null);
    const nativeStatus = response.status();
    check(
      Number.isInteger(nativeStatus) &&
        nativeStatus >= 200 &&
        nativeStatus <= 599,
    );
    const remainingForm = await form.count();
    const passwordForm = await page.locator("#kc-passwd-update-form").count();
    const errors = await page
      .locator(
        "#input-error-username, #input-error-email, #input-error-firstName, #input-error-lastName, #input-error-password, #input-error-password-confirm, #kc-error-message",
      )
      .count();
    check(
      [remainingForm, passwordForm, errors].every(
        (count) => Number.isSafeInteger(count) && count >= 0,
      ),
    );
    stage(
      "email lifecycle registration native HTTP" +
        nativeStatus +
        " form=" +
        bounded(remainingForm) +
        " passwordForm=" +
        bounded(passwordForm) +
        " errors=" +
        bounded(errors),
    );
    check(nativeStatus < 400 && errors === 0);
    stage("email lifecycle registration native POST submitted");
    return { submitted: true };
  } catch {
    throw failure();
  }
}

export function lifecycleCaptureIds({
  rpc,
  actor,
  stage,
  beforeRegistration = false,
}) {
  try {
    stage(
      "email lifecycle capture " +
        (beforeRegistration ? "before registration " : "") +
        "list request",
    );
    const value = rpc("captures", { actor_handle: actor.actor_handle });
    stage("email lifecycle capture list response validation");
    check(value && Array.isArray(value.request_ids));
    const count = value.request_ids.length;
    stage(
      "email lifecycle capture " +
        (beforeRegistration ? "before registration " : "") +
        "list count=" +
        (count <= 1 ? count : "multiple"),
    );
    check(
      count <= 1 &&
        value.request_ids.every(
          (id) => typeof id === "string" && UUID.test(id),
        ),
    );
    if (beforeRegistration) check(count === 0);
    return value.request_ids;
  } catch {
    throw failure();
  }
}

export async function waitLifecycleVerification({
  page,
  rpc,
  actor,
  issuer,
  stage,
  now = () => performance.now(),
}) {
  try {
    const deadline = now() + 20000;
    while (now() < deadline) {
      const ids = lifecycleCaptureIds({ rpc, actor, stage });
      if (ids.length === 1) {
        stage("email lifecycle capture read request");
        const message = rpc("read", {
          actor_handle: actor.actor_handle,
          request_id: ids[0],
          consume: true,
        });
        stage("email lifecycle capture recipient comparison");
        check(message && message.recipient === actor.recipient);
        stage("email lifecycle capture action extraction");
        const link = extractVerificationUrl(message.content, issuer);
        stage("email lifecycle capture action extracted");
        return link;
      }
      await page.waitForTimeout(250);
    }
    const formCounts = await Promise.all(
      ["#kc-register-form", "#kc-passwd-update-form", "#kc-error-message"].map(
        (selector) => page.locator(selector).count(),
      ),
    );
    check(
      formCounts.every((count) => Number.isSafeInteger(count) && count >= 0),
    );
    stage(
      "email lifecycle capture list timeout count=0 registerForm=" +
        (formCounts[0] <= 1 ? formCounts[0] : "multiple") +
        " passwordForm=" +
        (formCounts[1] <= 1 ? formCounts[1] : "multiple") +
        " errors=" +
        (formCounts[2] <= 1 ? formCounts[2] : "multiple"),
    );
    throw failure();
  } catch {
    throw failure();
  }
}

export function readLifecycleIssuerState({ rpc, actor, stage }) {
  try {
    stage("email lifecycle issuer state request");
    const value = rpc("issuer_state", { actor_handle: actor.actor_handle });
    stage("email lifecycle issuer state response validation");
    check(
      value &&
        (value.subject === null ||
          (typeof value.subject === "string" && UUID.test(value.subject))),
    );
    check([true, false, null].includes(value.email_verified));
    check(
      value.local_user_id === null ||
        (typeof value.local_user_id === "string" &&
          UUID.test(value.local_user_id)),
    );
    check(Number.isSafeInteger(value.memberships) && value.memberships >= 0);
    stage(
      "email lifecycle issuer state subject=" +
        (value.subject === null ? "absent" : "present") +
        " email=" +
        (value.email_verified === null
          ? "absent"
          : value.email_verified
            ? "verified"
            : "unverified") +
        " local=" +
        (value.local_user_id === null ? "absent" : "present") +
        " memberships=" +
        (value.memberships <= 1 ? value.memberships : "multiple"),
    );
    check(value.memberships === 0);
    return value;
  } catch {
    throw failure();
  }
}

export function createVerifiedCustomerCompletion({
  freshLogin,
  readState,
  onVerifiedCustomer,
  input,
  actor,
  subject,
}) {
  let started = false;
  return async () => {
    try {
      check(
        !started &&
          typeof freshLogin === "function" &&
          typeof readState === "function" &&
          typeof subject === "string" &&
          UUID.test(subject),
      );
      check(
        input &&
          typeof input.registration_password === "string" &&
          input.registration_password.length >= 32 &&
          input.registration_password.length <= 128,
      );
      const password = input.registration_password;
      const runId = input.enrollment_run_id,
        actorHandle = actor?.actor_handle,
        recipient = actor?.recipient;
      const verified = readState();
      check(
        verified.subject === subject &&
          verified.email_verified === true &&
          verified.memberships === 0,
      );
      started = true;
      const localUserId = await freshLogin(password);
      check(typeof localUserId === "string" && UUID.test(localUserId));
      const current = readState();
      check(
        current.subject === subject &&
          current.local_user_id === localUserId &&
          current.email_verified === true &&
          current.memberships === 0,
      );
      if (onVerifiedCustomer !== undefined) {
        check(
          typeof onVerifiedCustomer === "function" &&
            typeof runId === "string" &&
            UUID.test(runId),
        );
        check(typeof actorHandle === "string" && UUID.test(actorHandle));
        await onVerifiedCustomer(
          Object.freeze({
            run_id: runId,
            subject,
            local_user_id: localUserId,
            recipient,
            password,
          }),
          actorHandle,
        );
        const after = readState();
        check(
          after.subject === subject &&
            after.local_user_id === localUserId &&
            after.email_verified === true &&
            after.memberships === 0,
        );
      }
      return {
        localUserId,
        enrollmentCompleted: onVerifiedCustomer !== undefined,
      };
    } catch {
      throw failure();
    }
  };
}

export function customerEnrollmentOnly(input, onVerifiedCustomer) {
  check(
    input &&
      (input.customer_enrollment_only === undefined ||
        typeof input.customer_enrollment_only === "boolean"),
  );
  const only = input.customer_enrollment_only === true;
  check(!only || typeof onVerifiedCustomer === "function");
  return only;
}

export function validateCustomerEnrollmentProof(value) {
  check(
    value &&
      Object.keys(value).sort().join(",") ===
        "automatic_memberships,email_verified,enrollment,external_delivery_verified,immutable_identity_preserved,passed,password_set_after_verification,pending,recovery,revocation,scope,signup_password_login",
  );
  for (const key of [
    "passed",
    "email_verified",
    "password_set_after_verification",
    "signup_password_login",
    "immutable_identity_preserved",
  ])
    check(value[key] === true);
  check(
    value.scope === "owned-L1-email-signup-and-customer-enrollment" &&
      value.enrollment === "verified-owned-fixture" &&
      value.automatic_memberships === 0 &&
      value.external_delivery_verified === false,
  );
  check(
    value.recovery === "not_executed" &&
      value.revocation === "not_executed" &&
      Array.isArray(value.pending) &&
      value.pending.length === 1 &&
      value.pending[0] === "P2-42-credential-recovery-and-revocation",
  );
  return value;
}

export async function completeEmailLifecycleProof({
  customerOnly,
  enrollmentCompleted,
  credentials,
}) {
  check(
    typeof customerOnly === "boolean" &&
      typeof enrollmentCompleted === "boolean",
  );
  if (customerOnly) {
    check(enrollmentCompleted);
    return validateCustomerEnrollmentProof({
      passed: true,
      scope: "owned-L1-email-signup-and-customer-enrollment",
      email_verified: true,
      password_set_after_verification: true,
      signup_password_login: true,
      immutable_identity_preserved: true,
      enrollment: "verified-owned-fixture",
      automatic_memberships: 0,
      external_delivery_verified: false,
      recovery: "not_executed",
      revocation: "not_executed",
      pending: ["P2-42-credential-recovery-and-revocation"],
    });
  }
  check(typeof credentials === "function");
  return await credentials();
}

export async function verifyEmailLifecycle({
  context,
  api,
  origin,
  issuer,
  input,
  stage,
  onVerifiedCustomer,
}) {
  check(
    origin === "http://localhost:13000" &&
      issuer === "http://localhost:18080" &&
      input.email_lifecycle === true,
  );
  const customerOnly = customerEnrollmentOnly(input, onVerifiedCustomer);
  check(
    typeof input.registration_password === "string" &&
      (customerOnly ||
        (typeof input.recovery_password === "string" &&
          input.registration_password !== input.recovery_password)),
  );
  const contexts = [];
  const makeContext = async () => {
    const value = await context();
    contexts.push(value);
    return value;
  };
  const rpc = (op, extra = {}) => {
    // The native reset POST must keep moving through Playwright's route handlers
    // while the controller refreshes. Blocking the event loop serializes them.
    if (op === "lease_refresh") {
      return new Promise((resolve, reject) => {
        const refused = () => reject(failure());
        const child = execFile(
          "python3",
          [input.capture_control],
          { encoding: "utf8", timeout: 60000, maxBuffer: 262144 },
          (error, stdout) => {
            if (error) return refused();
            try {
              const value = JSON.parse(stdout);
              check(value?.ok === true);
              resolve(value);
            } catch {
              refused();
            }
          },
        );
        child.stdin.on("error", refused);
        child.stdin.end(JSON.stringify({ op, ...extra }));
      });
    }
    const result = spawnSync("python3", [input.capture_control], {
      input: JSON.stringify({ op, ...extra }),
      encoding: "utf8",
      timeout: 60000,
      maxBuffer: 262144,
    });
    check(result.status === 0 && result.stdout.length <= 262144);
    let value;
    try {
      value = JSON.parse(result.stdout);
    } catch {
      throw failure();
    }
    check(value && typeof value === "object" && value.ok === true);
    return value;
  };
  let started = false,
    originalError = null,
    proof;
  try {
    stage("email lifecycle owned capture begin");
    started = true;
    const begin = rpc("begin"),
      actor = begin.actors.primary;
    check(Object.keys(begin.actors).sort().join(",") === "primary,replacement");
    const { verifyRevocationRollback, validateRollbackPolicy } =
      await import("./revocation-rollback.mjs");
    stage("email lifecycle owned revocation policy attestation");
    validateRollbackPolicy(rpc("revocation_policy", { mode: "observe" }));
    check(
      UUID.test(actor.actor_handle) &&
        /^capture-[a-f0-9]{32}$/.test(actor.username) &&
        /^[a-z0-9._+-]+@example\.invalid$/.test(actor.recipient),
    );
    const state = () => readLifecycleIssuerState({ rpc, actor, stage });
    const waitLink = (page) =>
      waitLifecycleVerification({ page, rpc, actor, issuer, stage });
    const freshLogin = async (password, expected = true) => {
      const c = await makeContext(),
        page = await c.newPage();
      await page.goto(origin + "/api/auth/login");
      const form = page.locator("#kc-form-login");
      check((await form.count()) === 1);
      validateLifecycleFormAction(
        await form.getAttribute("action"),
        "authenticate",
      );
      await fillCredentialFields(page, { username: actor.recipient, password });
      await page.locator("#kc-login").click();
      if (!expected) {
        check(
          new URL(page.url()).origin === issuer &&
            (await page.locator("#kc-form-login").count()) === 1,
        );
        check(
          (await page.locator("#input-error, #kc-error-message").count()) > 0,
        );
        const app = await c.newPage();
        await app.goto(origin + "/login");
        check((await api(app, "/api/auth/session")).status === 401);
        return null;
      }
      await page.waitForURL(origin + "/today", { timeout: 15000 });
      const response = await api(page, "/api/auth/session");
      check(
        response.status === 200 &&
          UUID.test(response.data.user.id) &&
          response.data.active_tenant === null,
      );
      const tenants = await api(page, "/api/v1/tenants");
      check(tenants.status === 200 && tenants.data.items.length === 0);
      return response.data.user.id;
    };
    rpc("register", {
      actor_handle: actor.actor_handle,
      purpose: "email_verification",
    });
    stage("email lifecycle native registration");
    lifecycleCaptureIds({ rpc, actor, stage, beforeRegistration: true });
    const signupContext = await makeContext(),
      signup = await signupContext.newPage();
    await submitLifecycleRegistration({ page: signup, origin, actor, stage });
    stage("email lifecycle registration captured verification");
    const verification = await waitLink(signup);
    stage("email lifecycle registration before issuer state");
    const before = state();
    check(
      before.subject !== null &&
        before.email_verified === false &&
        before.local_user_id === null,
    );
    const confirm = async (page) => {
      const candidates = page.locator("#kc-info-message a"),
        selected = [];
      check((await candidates.count()) <= 8);
      for (let index = 0; index < (await candidates.count()); index++) {
        try {
          validateVerificationUrl(
            new URL(await candidates.nth(index).getAttribute("href"), issuer)
              .href,
            issuer,
          );
          selected.push(candidates.nth(index));
        } catch {
          /* Non-action links are never verifier proof. */
        }
      }
      check(selected.length <= 1);
      return selected[0] ?? null;
    };
    stage("email lifecycle genuine verification and password setup");
    const verified = await followIssuerVerification({
      page: signup,
      link: verification,
      readState: state,
      findConfirmation: confirm,
      issuer,
    });
    check(
      verified.email_verified === true && verified.subject === before.subject,
    );
    await finishNativePasswordScreen(signup, input.registration_password);
    stage("email lifecycle fresh password login");
    const completeCustomer = createVerifiedCustomerCompletion({
      freshLogin,
      readState: state,
      onVerifiedCustomer,
      input,
      actor,
      subject: before.subject,
    });
    const { localUserId: local, enrollmentCompleted } =
      await completeCustomer();
    // Build the selected proof, then always fall through the shared finally.
    // Capture cleanup failure must still reject an otherwise completed result.
    if (input.action_expiry === true) {
      check(!customerOnly && enrollmentCompleted);
      const { verifyActionExpiry } =
        await import("./identity-action-expiry.mjs");
      proof = await verifyActionExpiry({
        makeContext,
        api,
        origin,
        issuer,
        actor,
        replacement: begin.actors.replacement,
        password: input.registration_password,
        local,
        subject: before.subject,
        rpc,
        stage,
        state,
        waitLink,
      });
    } else
      proof = await completeEmailLifecycleProof({
        customerOnly,
        enrollmentCompleted,
        credentials: async () => {
          const { verifyCredentialRevocation } =
            await import("./credential-revocation.mjs");
          const revocation = await verifyCredentialRevocation({
            context,
            api,
            origin,
            issuer,
            actor,
            localUserId: local,
            subject: before.subject,
            oldPassword: input.registration_password,
            newPassword: input.recovery_password,
            rpc,
            readState: state,
            waitLink,
            stage,
            unrelated: { username: "demo", password: input.password },
          });
          const rollback = await verifyRevocationRollback({
            context,
            api,
            origin,
            issuer,
            actor,
            localUserId: local,
            subject: before.subject,
            password: input.recovery_password,
            attemptPassword: input.recovery_password + "A",
            rpc,
            readState: state,
            stage,
            unrelated: { username: "demo", password: input.password },
          });
          const { verifyContactRevocation } =
            await import("./contact-revocation.mjs");
          const contact = await verifyContactRevocation({
            context,
            api,
            origin,
            issuer,
            actor,
            replacement: begin.actors.replacement,
            localUserId: local,
            subject: before.subject,
            password: input.recovery_password,
            rpc,
            readState: state,
            stage,
            unrelated: { username: "demo", password: input.password },
          });
          return {
            passed: true,
            scope: "owned-L1-email-password-probe",
            email_verified: true,
            password_set_after_verification: true,
            signup_password_login: true,
            new_password_login: true,
            old_password_rejected: true,
            immutable_identity_preserved: true,
            reset_replay_denied: true,
            automatic_memberships: 0,
            external_delivery_verified: false,
            contact_change: "verified-contact-subset",
            all_old_sessions: "verified-password-and-contact-subsets",
            enrollment: enrollmentCompleted
              ? "verified-owned-fixture"
              : "pending",
            credential_revocation: revocation,
            credential_rollback: rollback,
            contact_revocation: contact,
          };
        },
      });
  } catch (error) {
    originalError = error;
  } finally {
    for (const value of contexts.reverse()) await value.close().catch(() => {});
    if (started) {
      try {
        rpc("finish");
      } catch {
        if (!originalError) originalError = failure();
      }
    }
  }
  if (originalError) throw originalError;
  return proof;
}
