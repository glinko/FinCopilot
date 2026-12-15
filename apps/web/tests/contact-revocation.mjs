// Genuine owned UPDATE_EMAIL carrier. Capture replaces delivery, never verification.
import {
  extractVerificationUrl,
  fillCredentialFields,
  tamperVerificationUrl,
  validateLifecycleContinuation,
  validateLifecycleFormAction,
  validateVerificationUrl,
} from "./identity-capture.mjs";
import {
  validateRevocationCallback,
  validateRevocationProbe,
  validateRevocationSnapshot,
} from "./credential-revocation.mjs";

import {
  validateLeaseAuthorization,
  validateLeaseCallback,
} from "./revocation-leases.mjs";
import {
  validateRollbackCounterDelta,
  validateRollbackPolicy,
} from "./revocation-rollback.mjs";

const ORIGIN = "http://localhost:13000",
  ISSUER = "http://localhost:18080";
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const ALIAS = /^owned-[a-f0-9]{32}@example\.invalid$/;
const BOOLEANS = [
  "fresh_native_reauthentication",
  "captured_new_contact_action",
  "pending_old_contact_unchanged",
  "after_remove_contact_rolled_back",
  "abandoned_form_unchanged",
  "pending_new_contact_login_denied",
  "pending_old_login_requires_confirmation",
  "existing_membership_preserved",
  "dormant_session_removed",
  "concurrent_protected_request_checked",
  "concurrent_old_sso_denied",
  "tampered_action_denied",
  "old_cookies_rejected",
  "old_bearers_rejected",
  "old_sso_rejected",
  "initiating_sso_rejected",
  "logout_unchecked",
  "fresh_verified_new_contact",
  "immutable_identity_preserved",
  "old_contact_login_denied",
  "stable_username_login",
  "replay_denied",
  "unrelated_subject_valid",
];
const PENDING = [
  "CR-03-complete",
  "CR-04-complete",
  "CR-05",
  "CR-06",
  "CR-07",
  "CR-08",
  "CR-10",
  "CR-12-complete",
];
const failure = () => new Error("Owned contact revocation check failed");
const check = (value) => {
  if (!value) throw failure();
};

export function validateNoticeReceipt(value) {
  check(
    value &&
      Object.keys(value).sort().join(",") === "notice,ok" &&
      value.ok === true &&
      value.notice === "verified_old_contact_notice",
  );
  return value.notice;
}

export function updateEmailAuthorization(value) {
  try {
    const url = new URL(validateLifecycleContinuation(value));
    check(
      url.pathname === "/realms/fincopilot-dev/protocol/openid-connect/auth" &&
        !url.searchParams.has("kc_action"),
    );
    check(
      !url.searchParams.has("prompt") ||
        url.searchParams.get("prompt") === "login",
    );
    check(
      !url.searchParams.has("max_age") ||
        url.searchParams.get("max_age") === "0",
    );
    url.searchParams.set("prompt", "login");
    url.searchParams.set("max_age", "0");
    url.searchParams.set("kc_action", "UPDATE_EMAIL");
    return validateLifecycleContinuation(url.href);
  } catch {
    throw failure();
  }
}

export function validateContactIdentity(value) {
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).sort().join(",") ===
        "contact_matches,local_id_matches,memberships,ok,subject_matches,verified",
  );
  check(
    [
      "ok",
      "subject_matches",
      "local_id_matches",
      "contact_matches",
      "verified",
    ].every((name) => value[name] === true),
  );
  check(value.memberships === 0);
  return true;
}

export function validateContactEvidence(value) {
  const names = [
    "passed",
    "scope",
    "callback",
    "native_submit_status",
    "old_contact_notice",
    "memberships",
    "pending",
    ...BOOLEANS,
  ];
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).sort().join(",") === names.sort().join(","),
  );
  check(
    value.passed === true &&
      value.scope === "owned-L1-contact-revocation-subset" &&
      value.memberships === 0,
  );
  check(BOOLEANS.every((name) => value[name] === true));
  check(
    ["dropped", "not_issued"].includes(value.callback) &&
      [200, 302, 303].includes(value.native_submit_status),
  );
  check(value.old_contact_notice === "verified_old_contact_notice");
  check(
    Array.isArray(value.pending) &&
      value.pending.join(",") === PENDING.join(","),
  );
  return value;
}

export async function submitNativeContactAction(page, recipient) {
  try {
    check(typeof recipient === "string" && ALIAS.test(recipient));
    const form = page.locator("#kc-update-email-form");
    check((await form.count()) === 1);
    const action = validateLifecycleFormAction(
      await form.getAttribute("action"),
    );
    check(new URL(action).searchParams.get("execution") === "UPDATE_EMAIL");
    const email = form.locator('input[name="email"]');
    check((await email.count()) === 1);
    await email.fill(recipient);
    check((await email.inputValue()) === recipient);
    const logout = form.locator('input[name="logout-sessions"]');
    check((await logout.count()) === 1);
    await logout.uncheck();
    check((await logout.isChecked()) === false);
    const submit = form.locator('#kc-submit, input[type="submit"]');
    check((await submit.count()) === 1);
    const sent = page.waitForRequest(
      (request) => request.method() === "POST" && request.url() === action,
      { timeout: 15000 },
    );
    const response = page.waitForResponse(
      (result) =>
        result.request().method() === "POST" && result.url() === action,
      { timeout: 15000 },
    );
    await submit.click();
    const request = await sent;
    check(
      (request.headers()["content-type"] ?? "").split(";", 1)[0] ===
        "application/x-www-form-urlencoded",
    );
    const body = new URLSearchParams(request.postData() ?? "");
    check(
      body.getAll("email").length === 1 &&
        body.get("email") === recipient &&
        body.getAll("logout-sessions").length === 0 &&
        body.getAll("cancel-aia").length === 0,
    );
    const status = (await response).status();
    check([200, 302, 303].includes(status));
    // Submission/SMTP completion alone never proves a changed contact.
    return { submitted: true, native_status: status };
  } catch {
    throw failure();
  }
}

async function cookie(context) {
  const values = (await context.cookies(ORIGIN)).filter(
    (value) => value.name === "fc_session",
  );
  check(values.length === 1 && /^[a-f0-9]{64}$/.test(values[0].value));
  return values[0].value;
}

async function readCookieStatus(row) {
  const response = await row.context.request.get(ORIGIN + "/api/auth/session", {
    headers: {
      Cookie: "fc_session=" + row.cookie,
      "Cache-Control": "no-store",
    },
    timeout: 10000,
    maxRedirects: 0,
  });
  if (response.status() === 200)
    check((await response.json()).user.id === row.id);
  return response.status();
}

async function cookieStatus(row, expected) {
  check((await readCookieStatus(row)) === expected);
}

export function requireContactFixtureReceipt(value) {
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).join(",") === "ok" &&
      value.ok === true,
  );
}

function uniqueLocation(response) {
  const headers = response.headersArray();
  check(Array.isArray(headers) && headers.length <= 128);
  const locations = headers.filter(
    (header) => header.name.toLowerCase() === "location",
  );
  check(locations.length === 1);
  return locations[0].value;
}

// Launch the two reads alongside the genuine confirmation. Ordering inside
// the issuer is deliberately unspecified. A pre-commit response can be valid,
// but a code obtained by the old SSO cannot mint a session after confirmation.
export async function verifyContactRace({
  clone,
  authorization,
  confirm,
  protectedRead,
  stage = () => {},
}) {
  try {
    const mark = (step) => stage("contact revocation race " + step);
    const status = (step, code) => {
      const known = [
        200, 302, 303, 400, 401, 403, 404, 409, 429, 500, 502, 503, 504,
      ];
      mark(
        step + (known.includes(code) ? " HTTP" + code : " unexpected status"),
      );
    };
    mark("authorization validation");
    const target = validateLeaseAuthorization(authorization);
    const options = { maxRedirects: 0, timeout: 10000 };
    mark("launch confirmation login and protected read");
    const [confirmation, authorizationResult, read] = await Promise.allSettled([
      confirm(),
      clone.request.get(target, options),
      protectedRead(),
    ]);
    if (confirmation.status !== "fulfilled") {
      mark("confirmation failed");
      throw failure();
    }
    if (authorizationResult.status !== "fulfilled") {
      mark("issuer login failed");
      throw failure();
    }
    if (read.status !== "fulfilled") {
      mark("protected read failed");
      throw failure();
    }
    status("protected read", read.value);
    check([200, 401].includes(read.value));
    const login = authorizationResult.value;
    status("issuer login", login.status());
    check(login.url() === target);
    if (login.status() === 200) {
      mark("issuer form validation");
      const html = await login.text();
      check(
        html.length <= 262144 &&
          /<form\b[^>]*\bid=["'](?:kc-form-login|kc-update-email-form)["']/.test(
            html,
          ),
      );
    } else {
      check([302, 303].includes(login.status()));
      mark("single issuer redirect");
      const location = uniqueLocation(login);
      if (new URL(location, ISSUER).origin === ISSUER) {
        // A required action is an unfinished issuer login. Do not submit
        // or follow it. A callback must always take the exchange path.
        mark("issuer required action validation");
        const action = new URL(
          validateLifecycleFormAction(location, "required-action"),
        );
        check(
          action.searchParams.get("execution") === "UPDATE_EMAIL" &&
            action.searchParams.has("tab_id"),
        );
      } else {
        mark("callback validation");
        const callback = validateLeaseCallback(location, target);
        mark("postconfirmation callback exchange");
        const exchange = await clone.request.get(callback, {
          ...options,
          headers: { Accept: "application/json" },
        });
        status("callback exchange", exchange.status());
        check(exchange.status() === 401);
      }
    }
    mark("session cookie absence");
    check(
      !(await clone.cookies(ORIGIN)).some((item) => item.name === "fc_session"),
    );
    mark("postconfirmation session probe");
    const session = await clone.request.get(
      ORIGIN + "/api/auth/session",
      options,
    );
    status("session probe", session.status());
    check(session.status() === 401);
    mark("complete");
  } catch {
    throw failure();
  }
}

// Keycloak v2 may bind prompt=login to the existing SSO subject. In
// this case it renders the attempted identity outside the password form.
export async function fillContactStepup(page, actor, password) {
  try {
    const editable = await page.locator("#username").count();
    const attempted = page.locator("#kc-attempted-username");
    const pinned = await attempted.count();
    if (editable === 1 && pinned === 0) {
      await fillCredentialFields(page, { username: actor.recipient, password });
      return "editable";
    }
    check(
      editable === 0 &&
        pinned === 1 &&
        (await attempted.isVisible()) &&
        (await attempted.getAttribute("readonly")) !== null,
    );
    const identity = await attempted.inputValue();
    check(
      typeof identity === "string" &&
        identity.length > 0 &&
        [actor.recipient, actor.username].includes(identity),
    );
    await fillCredentialFields(page, { password });
    return "pinned";
  } catch {
    throw failure();
  }
}

export function checkContactStepupPost(body, mode, recipient, password) {
  check(
    (mode === "editable" &&
      body.getAll("username").length === 1 &&
      body.get("username") === recipient) ||
      (mode === "pinned" && !body.has("username")),
  );
  check(
    body.getAll("password").length === 1 && body.get("password") === password,
  );
}

// The capture server retains consumed IDs in append order. Never read a stale
// action or advance through extra deliveries when testing rollback and retry.
export function nextContactCapture(ids, consumed) {
  check(Array.isArray(ids) && Array.isArray(consumed) && consumed.length <= 1);
  check(
    ids.length >= consumed.length &&
      ids.length <= consumed.length + 1 &&
      ids.every((id) => typeof id === "string" && UUID.test(id)) &&
      new Set(ids).size === ids.length &&
      consumed.every((id, index) => id === ids[index]),
  );
  return ids[consumed.length] ?? null;
}

export async function verifyContactRevocation({
  context,
  api,
  origin,
  issuer,
  actor,
  replacement,
  localUserId,
  subject,
  password,
  rpc,
  readState,
  stage,
  unrelated,
}) {
  check(origin === ORIGIN && issuer === ISSUER);
  check(
    UUID.test(actor?.actor_handle) &&
      UUID.test(replacement?.actor_handle) &&
      actor.actor_handle !== replacement.actor_handle &&
      actor.username === replacement.username,
  );
  check(
    /^capture-[a-f0-9]{32}$/.test(actor.username) &&
      ALIAS.test(actor.recipient) &&
      ALIAS.test(replacement.recipient) &&
      actor.recipient !== replacement.recipient,
  );
  check(
    UUID.test(localUserId) &&
      UUID.test(subject) &&
      typeof password === "string" &&
      /^[a-f0-9]{64}$/.test(password),
  );
  check(
    unrelated?.username === "demo" && typeof unrelated.password === "string",
  );
  for (const callback of [context, api, rpc, readState, stage])
    check(typeof callback === "function");
  const contexts = [];
  const makeContext = async () => {
    const value = await context();
    contexts.push(value);
    return value;
  };
  let originalError, proof;
  const state = () => {
    const value = readState();
    check(
      value.subject === subject &&
        value.local_user_id === localUserId &&
        value.email_verified === true &&
        value.memberships === 0,
    );
    return value;
  };
  const contact = (row, recipient) =>
    validateContactIdentity(
      rpc("contact_identity", {
        actor_handle: actor.actor_handle,
        cookie: row.cookie,
        recipient_handle: recipient.actor_handle,
      }),
    );
  const login = async (
    username,
    suppliedPassword,
    expected = true,
    expectedId = localUserId,
  ) => {
    const c = await makeContext(),
      page = await c.newPage();
    await page.goto(origin + "/api/auth/login");
    const form = page.locator("#kc-form-login");
    await form.waitFor({ timeout: 15000 });
    const action = validateLifecycleFormAction(
      await form.getAttribute("action"),
      "authenticate",
    );
    await fillCredentialFields(page, { username, password: suppliedPassword });
    const submitted = page.waitForResponse(
      (response) =>
        response.url() === action && response.request().method() === "POST",
      { timeout: 15000 },
    );
    await page.locator("#kc-login").click();
    await submitted;
    if (!expected) {
      await page
        .locator(
          "#input-error:visible, #input-error-username:visible, #input-error-password:visible, #kc-error-message:visible",
        )
        .first()
        .waitFor({ timeout: 15000 });
      check(
        new URL(page.url()).origin === issuer &&
          (await form.count()) === 1 &&
          (await form.isVisible()) === true,
      );
      const app = await c.newPage();
      await app.goto(origin + "/login");
      check((await api(app, "/api/auth/session")).status === 401);
      return null;
    }
    if (expected === "pending") {
      stage("contact revocation native pending update challenge");
      const update = page.locator("#kc-update-email-form");
      await update.waitFor({ timeout: 15000 });
      check(new URL(page.url()).origin === issuer);
      const action = validateLifecycleFormAction(
        await update.getAttribute("action"),
      );
      check(new URL(action).searchParams.get("execution") === "UPDATE_EMAIL");
      check(
        !(await c.cookies(origin)).some((value) => value.name === "fc_session"),
      );
      check(
        (
          await c.request.get(origin + "/api/auth/session", { maxRedirects: 0 })
        ).status() === 401,
      );
      return { page, context: c };
    }
    await page.waitForURL(origin + "/today", { timeout: 15000 });
    const current = await api(page, "/api/auth/session");
    check(current.status === 200 && UUID.test(current.data.user.id));
    if (expectedId !== null)
      check(
        current.data.user.id === expectedId &&
          current.data.active_tenant === null,
      );
    return {
      context: c,
      page,
      cookie: await cookie(c),
      id: current.data.user.id,
    };
  };
  const consumed = [];
  const capturedLink = async (page) => {
    const deadline = performance.now() + 20000;
    while (performance.now() < deadline) {
      const status = rpc("captures", {
        actor_handle: replacement.actor_handle,
      });
      const requestId = nextContactCapture(status.request_ids, consumed);
      if (requestId !== null) {
        const message = rpc("read", {
          actor_handle: replacement.actor_handle,
          request_id: requestId,
          consume: true,
        });
        check(message.recipient === replacement.recipient);
        consumed.push(requestId);
        return validateVerificationUrl(
          extractVerificationUrl(message.content, issuer),
          issuer,
        );
      }
      await page.waitForTimeout(250);
    }
    throw failure();
  };
  try {
    rpc("register", {
      actor_handle: replacement.actor_handle,
      purpose: "contact_change",
    });
    rpc("advance", {
      actor_handle: actor.actor_handle,
      purpose: "security_notice",
    });

    const openEmailForm = async (row) => {
      stage(
        "contact revocation genuine password stepup and native update email",
      );
      const start = await row.context.request.get(origin + "/api/auth/login", {
        timeout: 10000,
        maxRedirects: 0,
      });
      check(start.status() === 302);
      stage("contact revocation open email action");
      await row.page.goto(updateEmailAuthorization(start.headers().location));
      const loginForm = row.page.locator("#kc-form-login");
      await loginForm.waitFor({ timeout: 15000 });
      const action = validateLifecycleFormAction(
        await loginForm.getAttribute("action"),
        "authenticate",
      );
      stage("contact revocation fill password stepup");
      const stepupMode = await fillContactStepup(row.page, actor, password);
      stage("contact revocation submit " + stepupMode + " password stepup");
      const reauthentication = row.page
        .waitForRequest(
          (request) => request.method() === "POST" && request.url() === action,
          { timeout: 15000 },
        )
        .catch(() => null);
      await row.page.locator("#kc-login").click();
      stage("contact revocation validate password stepup");
      const posted = await reauthentication;
      check(posted !== null);
      const body = new URLSearchParams(posted.postData() ?? "");
      checkContactStepupPost(body, stepupMode, actor.recipient, password);
      stage("contact revocation wait for native email form");
      await row.page
        .locator("#kc-update-email-form")
        .waitFor({ timeout: 15000 });
    };

    const confirm = async (page, verification) => {
      await page.goto(verification);
      // An alternate native confirmation can contain the same bounded action link.
      // Old email_verified=true cannot be mistaken for proof of a changed email.
      for (let step = 0; step < 2; step++) {
        check(new URL(page.url()).origin === issuer);
        const links = page.locator("#kc-info-message a"),
          candidates = [];
        check((await links.count()) <= 8);
        for (let index = 0; index < (await links.count()); index++) {
          const link = links.nth(index);
          try {
            validateVerificationUrl(
              new URL(await link.getAttribute("href"), issuer).href,
              issuer,
            );
            candidates.push(link);
          } catch {
            /* Never follow general navigation as a confirmation action. */
          }
        }
        check(candidates.length <= 1);
        if (candidates.length === 0) break;
        await candidates[0].click();
      }
    };
    stage("contact revocation rollback after native session removal");
    state();
    stage("contact revocation rollback original login");
    const attempt = await login(actor.recipient, password);
    await openEmailForm(attempt);
    await submitNativeContactAction(attempt.page, replacement.recipient);
    stage("contact revocation rollback capture");
    const rollbackLink = await capturedLink(attempt.page);
    const mode = "after_remove";
    validateRollbackPolicy(rpc("revocation_policy", { mode: "observe" }));
    try {
      const before = validateRollbackPolicy(
        rpc("revocation_policy", { mode }),
        mode,
      );
      check(before.after_remove_faults < 32);
      stage("contact revocation rollback verification");
      await confirm(attempt.page, rollbackLink);
      stage("contact revocation rollback counter");
      validateRollbackCounterDelta(
        before,
        rpc("revocation_policy", { mode: "observe" }),
        mode,
      );
    } finally {
      validateRollbackPolicy(rpc("revocation_policy", { mode: "off" }));
    }
    // A counter alone is insufficient. Require a fresh old-address sign-in,
    // the signed old contact and rejection of the uncommitted address.
    stage("contact revocation rollback actual native login checks");
    await login(replacement.recipient, password, false);
    // The failed confirmation rolled back to EMAIL_PENDING. Sign in with the
    // old identifier and explicitly keep the original verified contact.
    const retained = await login(actor.recipient, password, "pending");
    stage("contact revocation retain original verified address");
    await cookieStatus(attempt, 200);
    contact(attempt, actor);
    await submitNativeContactAction(retained.page, actor.recipient);
    stage("contact revocation fresh prechange sessions and identity");
    state();
    stage("contact revocation post rollback sign in");
    const first = await login(actor.recipient, password),
      second = await login(actor.recipient, password);
    const other = await login(
      unrelated.username,
      unrelated.password,
      true,
      null,
    );
    check(first.cookie !== second.cookie && other.id !== localUserId);
    stage("contact revocation post rollback snapshot controls");
    const sessions = [first, second];
    for (const row of sessions) {
      row.cookies = await row.context.cookies();
      check(
        row.cookies.some((value) =>
          /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/.test(value.name),
        ),
      );
      row.handle = validateRevocationSnapshot(
        rpc("revocation_snapshot", {
          actor_handle: actor.actor_handle,
          cookie: row.cookie,
        }),
      );
      await cookieStatus(row, 200);
      validateRevocationProbe(
        rpc("revocation_probe", { credential_handle: row.handle }),
        200,
      );
    }
    check(
      first.cookies.some(
        (value) =>
          /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/.test(value.name) &&
          second.cookies.some(
            (other) => other.name === value.name && other.value !== value.value,
          ),
      ),
    );
    stage("contact revocation post rollback signed identity");
    contact(first, actor);
    await cookieStatus(other, 200);
    stage("contact revocation abandon an unsubmitted native replacement");
    await openEmailForm(second);
    const draft = second.page.locator(
      '#kc-update-email-form input[name="email"]',
    );
    await draft.fill(replacement.recipient);
    check((await draft.inputValue()) === replacement.recipient);
    await second.page.close();
    const captures = rpc("captures", {
      actor_handle: replacement.actor_handle,
    });
    check(nextContactCapture(captures.request_ids, consumed) === null);
    await cookieStatus(second, 200);
    contact(second, actor);
    state();

    requireContactFixtureReceipt(
      rpc("contact_offline_prepare", { actor_handle: actor.actor_handle }),
    );
    const pending = await login(actor.recipient, password);
    check(!sessions.some((row) => row.cookie === pending.cookie));
    contact(pending, actor);
    const pendingCookies = await pending.context.cookies();
    check(
      pendingCookies.some((value) =>
        /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/.test(value.name),
      ),
    );
    state();

    await openEmailForm(first);
    const initiatingCookies = await first.context.cookies();
    let callbackCount = 0,
      invalidCallback = false;
    await first.page.route(origin + "/api/auth/callback**", async (route) => {
      try {
        validateRevocationCallback(route.request().url(), origin);
        callbackCount++;
      } catch {
        invalidCallback = true;
      }
      await route.abort("blockedbyclient");
    });
    stage("contact revocation submit replacement");
    const submitted = await submitNativeContactAction(
      first.page,
      replacement.recipient,
    );
    stage("contact revocation wait for captured confirmation");
    const verification = await capturedLink(first.page);
    check(verification !== rollbackLink);
    stage("contact revocation preconfirmation old contact");
    // The old signed contact remains usable until genuine confirmation, not capture.
    await cookieStatus(first, 200);
    contact(first, actor);
    state();

    stage("contact revocation pending login verifies only the old address");
    await login(replacement.recipient, password, false);
    await login(actor.recipient, password, "pending");
    contact(pending, actor);
    state();

    stage("contact revocation tampered action leaves old contact unchanged");
    const invalidContext = await makeContext(),
      invalid = await invalidContext.newPage();
    await invalid.goto(tamperVerificationUrl(verification));
    check(
      (await invalid.locator("#kc-error-message, #kc-info-message").count()) >
        0,
    );
    await cookieStatus(first, 200);
    contact(first, actor);
    state();

    stage("contact revocation pending sign-in positive control");
    await cookieStatus(pending, 200);
    const pendingHandle = validateRevocationSnapshot(
      rpc("revocation_snapshot", {
        actor_handle: actor.actor_handle,
        cookie: pending.cookie,
      }),
    );
    validateRevocationProbe(
      rpc("revocation_probe", { credential_handle: pendingHandle }),
      200,
    );
    stage("contact revocation prepare old SSO login transaction");
    const clone = await makeContext();
    await clone.addCookies(
      pendingCookies.filter((item) =>
        /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/.test(item.name),
      ),
    );
    const begin = await clone.request.get(origin + "/api/auth/login", {
      maxRedirects: 0,
      timeout: 10000,
    });
    check(begin.status() === 302);
    const authorization = validateLeaseAuthorization(uniqueLocation(begin));
    const browserCookies = await clone.cookies(origin);
    check(
      browserCookies.filter(
        (item) => item.name === "fc_login" && /^[a-f0-9]{64}$/.test(item.value),
      ).length === 1,
    );
    check(!browserCookies.some((item) => item.name === "fc_session"));

    stage(
      "contact revocation preserve existing membership during confirmation",
    );
    requireContactFixtureReceipt(
      rpc("contact_membership_begin", { actor_handle: actor.actor_handle }),
    );
    try {
      stage("contact revocation genuine captured email confirmation");
      await verifyContactRace({
        stage,
        clone,
        authorization,
        confirm: () => confirm(first.page, verification),
        protectedRead: () => readCookieStatus(pending),
      });
    } finally {
      try {
        requireContactFixtureReceipt(
          rpc("contact_membership_finish", {
            actor_handle: actor.actor_handle,
          }),
        );
      } catch {
        stage("contact revocation membership or dormant session mismatch");
        throw failure();
      }
    }
    stage("contact revocation postcommit cookie and bearer denial");
    check(invalidCallback === false);
    for (const row of sessions) {
      await cookieStatus(row, 401);
      validateRevocationProbe(
        rpc("revocation_probe", { credential_handle: row.handle }),
        401,
      );
    }
    await cookieStatus(pending, 401);
    validateRevocationProbe(
      rpc("revocation_probe", { credential_handle: pendingHandle }),
      401,
    );
    for (const cookies of [
      pendingCookies,
      ...sessions.map((row) => row.cookies),
      initiatingCookies,
    ]) {
      const clone = await makeContext();
      await clone.addCookies(cookies);
      const page = await clone.newPage();
      await page.goto(origin + "/api/auth/login");
      await page.locator("#kc-form-login").waitFor({ timeout: 15000 });
      check(new URL(page.url()).origin === issuer);
    }
    await cookieStatus(other, 200);

    stage("contact revocation fresh signed new contact and stable username");
    const fresh = await login(replacement.recipient, password);
    contact(fresh, replacement);
    const stable = await login(actor.username, password);
    contact(stable, replacement);
    await login(actor.recipient, password, false);
    const tenants = await api(fresh.page, "/api/v1/tenants");
    check(tenants.status === 200 && tenants.data.items.length === 0);
    state();
    const replayContext = await makeContext(),
      replay = await replayContext.newPage();
    await replay.goto(verification);
    check(
      (await replay.locator("#kc-update-email-form").count()) === 0 &&
        (await replay.locator("#kc-error-message, #kc-info-message").count()) >
          0,
    );
    await cookieStatus(fresh, 200);
    contact(fresh, replacement);
    state();
    stage("contact revocation verify old address notice");
    const notice = validateNoticeReceipt(
      rpc("observe_notice", { actor_handle: actor.actor_handle }),
    );
    stage("contact revocation positive control for restart");
    const currentHandle = validateRevocationSnapshot(
      rpc("revocation_snapshot", {
        actor_handle: actor.actor_handle,
        cookie: fresh.cookie,
      }),
    );
    validateRevocationProbe(
      rpc("revocation_probe", { credential_handle: currentHandle }),
      200,
    );
    proof = validateContactEvidence({
      passed: true,
      scope: "owned-L1-contact-revocation-subset",
      ...Object.fromEntries(BOOLEANS.map((name) => [name, true])),
      callback: callbackCount > 0 ? "dropped" : "not_issued",
      native_submit_status: submitted.native_status,
      old_contact_notice: notice,
      memberships: 0,
      pending: [...PENDING],
    });
  } catch {
    originalError = failure();
  } finally {
    for (const value of contexts.reverse()) {
      try {
        await value.close();
      } catch {
        if (!originalError) originalError = failure();
      }
    }
  }
  if (originalError) throw originalError;
  return proof;
}
