// Owned ADR-031 native browser carrier. Credentials remain in private memory.
import {
  fillCredentialFields,
  validateLifecycleContinuation,
  validateLifecycleFormAction,
  validateVerificationUrl,
} from "./identity-capture.mjs";

const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const failure = () => new Error("Owned credential revocation check failed");
const check = (value) => {
  if (!value) throw failure();
};

export function validateRevocationCallback(
  value,
  origin = "http://localhost:13000",
) {
  try {
    const url = new URL(value);
    check(
      origin === "http://localhost:13000" &&
        url.origin === origin &&
        !url.username &&
        !url.password &&
        !url.hash,
    );
    check(url.pathname === "/api/auth/callback" && url.href.length <= 16384);
    const keys = new Set();
    for (const [key, content] of url.searchParams) {
      check(
        ["code", "state", "session_state", "iss"].includes(key) &&
          !keys.has(key) &&
          content.length > 0 &&
          content.length <= 8192 &&
          !/[\u0000-\u0020\u007f]/.test(content),
      );
      keys.add(key);
    }
    check(keys.has("code") && keys.has("state"));
    if (keys.has("iss"))
      check(
        url.searchParams.get("iss") ===
          "http://localhost:18080/realms/fincopilot-dev",
      );
    return url.href;
  } catch {
    throw failure();
  }
}

export function validateRevocationSnapshot(value) {
  check(
    value &&
      Object.keys(value).sort().join(",") === "credential_handle,ok" &&
      value.ok === true &&
      UUID.test(value.credential_handle),
  );
  return value.credential_handle;
}

export function validateRevocationProbe(value, expected) {
  check(
    value &&
      Object.keys(value).sort().join(",") ===
        "bearer_status,expiry_valid,ok,subject_matches" &&
      value.ok === true &&
      value.subject_matches === true &&
      value.expiry_valid === true,
  );
  check(
    [200, 401].includes(expected) &&
      Number.isInteger(value.bearer_status) &&
      value.bearer_status === expected,
  );
  return true;
}

export function validateRevocationEvidence(value) {
  const booleans = [
    "two_independent_sso",
    "old_cookies_rejected",
    "old_bearers_rejected",
    "old_sso_rejected",
    "initiating_cookie_rejected",
    "logout_unchecked",
    "unrelated_subject_valid",
    "fresh_same_identity",
    "old_password_rejected",
    "reset_replay_denied",
  ];
  const keys = [
    "passed",
    "scope",
    "callback",
    "native_reset_status",
    "pending",
    ...booleans,
  ].sort();
  check(
    value &&
      Object.keys(value).sort().join(",") === keys.join(",") &&
      value.passed === true &&
      value.scope === "owned-L1-password-revocation-subset",
  );
  for (const key of booleans) check(value[key] === true);
  check(
    ["dropped", "not_issued"].includes(value.callback) &&
      [200, 302, 303].includes(value.native_reset_status),
  );
  check(
    Array.isArray(value.pending) &&
      value.pending.join(",") ===
        "CR-03,CR-04-complete,CR-05,CR-06,CR-07,CR-08,CR-10,CR-12-complete",
  );
  return value;
}

async function savedCookie(context, origin) {
  const cookies = await context.cookies(origin);
  const selected = cookies.filter((value) => value.name === "fc_session");
  check(selected.length === 1 && /^[a-f0-9]{64}$/.test(selected[0].value));
  return selected[0].value;
}

async function cookieStatus(context, origin, cookie, expected, localUserId) {
  const response = await context.request.get(origin + "/api/auth/session", {
    headers: { Cookie: "fc_session=" + cookie, "Cache-Control": "no-store" },
    maxRedirects: 0,
    timeout: 10000,
  });
  check(response.status() === expected);
  if (expected === 200) {
    const value = await response.json();
    check(value.user.id === localUserId);
  }
}

export async function submitRevocationPasswordAction(page, password) {
  try {
    check(
      typeof password === "string" &&
        password.length >= 32 &&
        password.length <= 128,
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
    check((await logout.count()) === 1);
    await logout.uncheck();
    check((await logout.isChecked()) === false);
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
    const received = page
      .waitForResponse(
        (response) =>
          response.request().method() === "POST" && response.url() === action,
        { timeout: 15000 },
      )
      .catch(() => null);
    await submit.click();
    const request = await submitted,
      response = await received;
    check(request !== null && response !== null);
    const body = new URLSearchParams(request.postData() ?? "");
    check(
      body.getAll("password-new").length === 1 &&
        body.get("password-new") === password &&
        body.getAll("password-confirm").length === 1 &&
        body.get("password-confirm") === password,
    );
    check(
      body.getAll("logout-sessions").length === 0 && !body.has("cancel-aia"),
    );
    const nativeStatus = response.status();
    check([200, 302, 303].includes(nativeStatus));
    return { submitted: true, native_status: nativeStatus };
  } catch {
    throw failure();
  }
}

export async function clickNativeRecoverySubmit(form) {
  try {
    const submit = form.locator('input[type="submit"], button[type="submit"]');
    check((await submit.count()) === 1);
    await submit.click();
    return { clicked: true };
  } catch {
    throw failure();
  }
}

export async function prepareNativeForgotPassword({
  page,
  context,
  origin,
  issuer,
  recipient,
  stage,
}) {
  try {
    check(
      origin === "http://localhost:13000" &&
        issuer === "http://localhost:18080" &&
        typeof stage === "function",
    );
    const bounded = (count) => {
      check(Number.isSafeInteger(count) && count >= 0);
      return count <= 1 ? String(count) : "multiple";
    };
    stage("credential recovery BFF start request");
    const start = await context.request.get(origin + "/api/auth/login", {
      maxRedirects: 0,
      timeout: 10000,
    });
    const startStatus = start.status();
    check(
      Number.isInteger(startStatus) && startStatus >= 100 && startStatus <= 599,
    );
    stage("credential recovery BFF start HTTP" + startStatus);
    check(startStatus === 302);
    stage("credential recovery original authorization validation");
    const authorization = new URL(
      validateLifecycleContinuation(start.headers().location),
    );
    check(
      authorization.pathname ===
        "/realms/fincopilot-dev/protocol/openid-connect/auth",
    );
    authorization.searchParams.set("prompt", "login");
    authorization.searchParams.set("max_age", "0");
    stage("credential recovery forced authorization validation");
    const destination = validateLifecycleContinuation(authorization.href);
    stage("credential recovery issuer login navigation");
    const navigation = await page.goto(destination);
    const navigationStatus = navigation?.status();
    check(
      Number.isInteger(navigationStatus) &&
        navigationStatus >= 100 &&
        navigationStatus <= 599,
    );
    stage("credential recovery issuer login HTTP" + navigationStatus);
    check(navigationStatus === 200);
    const loginCount = await page.locator("#kc-form-login").count(),
      usernameCount = await page.locator("#username").count(),
      passwordCount = await page.locator("#password").count();
    const forgot = page.locator('a[href*="/login-actions/reset-credentials"]'),
      forgotCount = await forgot.count();
    stage(
      "credential recovery login counts form=" +
        bounded(loginCount) +
        " username=" +
        bounded(usernameCount) +
        " password=" +
        bounded(passwordCount) +
        " forgot=" +
        bounded(forgotCount),
    );
    check(
      loginCount === 1 &&
        usernameCount <= 1 &&
        passwordCount <= 1 &&
        forgotCount === 1,
    );
    stage("credential recovery forgot URL validation");
    validateLifecycleFormAction(
      await forgot.getAttribute("href"),
      "reset-credentials",
    );
    stage("credential recovery forgot navigation");
    await forgot.click();
    const form = page.locator("#kc-reset-password-form"),
      formCount = await form.count();
    stage("credential recovery reset form count=" + bounded(formCount));
    check(formCount === 1);
    stage("credential recovery reset action validation");
    const action = validateLifecycleFormAction(
      await form.getAttribute("action"),
      "reset-credentials",
    );
    stage("credential recovery fill username");
    await fillCredentialFields(page, { username: recipient });
    const inputCount = await form.locator('input[type="submit"]').count(),
      buttonCount = await form.locator('button[type="submit"]').count();
    stage(
      "credential recovery reset submit counts input=" +
        bounded(inputCount) +
        " button=" +
        bounded(buttonCount),
    );
    check(inputCount + buttonCount === 1);
    stage("credential recovery native submit");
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
    await clickNativeRecoverySubmit(form);
    const request = await submitted,
      response = await received;
    check(request !== null && response !== null);
    stage("credential recovery native POST validation");
    const body = new URLSearchParams(request.postData() ?? "");
    check(
      body.getAll("username").length === 1 &&
        body.get("username") === recipient,
    );
    const nativeStatus = response.status();
    check(
      Number.isInteger(nativeStatus) &&
        nativeStatus >= 200 &&
        nativeStatus <= 599,
    );
    const errors = await page
      .locator("#input-error-username, #kc-error-message")
      .count();
    stage(
      "credential recovery native HTTP" +
        nativeStatus +
        " errors=" +
        bounded(errors),
    );
    check(nativeStatus < 400 && errors === 0);
    return { submitted: true, native_status: nativeStatus };
  } catch {
    throw failure();
  }
}

export async function verifyCredentialRevocation({
  context,
  api,
  origin,
  issuer,
  actor,
  localUserId,
  subject,
  oldPassword,
  newPassword,
  rpc,
  readState,
  waitLink,
  stage,
  unrelated,
}) {
  check(
    origin === "http://localhost:13000" &&
      issuer === "http://localhost:18080" &&
      UUID.test(actor.actor_handle) &&
      UUID.test(localUserId) &&
      UUID.test(subject),
  );
  check(
    typeof oldPassword === "string" &&
      typeof newPassword === "string" &&
      oldPassword !== newPassword &&
      oldPassword.length >= 32 &&
      newPassword.length >= 32,
  );
  check(
    unrelated?.username === "demo" && typeof unrelated.password === "string",
  );
  const contexts = [];
  const makeContext = async () => {
    const value = await context();
    contexts.push(value);
    return value;
  };
  let originalError = null,
    proof;
  const login = async (
    username,
    password,
    expected = true,
    expectedIdentity = null,
  ) => {
    const c = await makeContext(),
      page = await c.newPage();
    await page.goto(origin + "/api/auth/login");
    const form = page.locator("#kc-form-login");
    check((await form.count()) === 1);
    validateLifecycleFormAction(
      await form.getAttribute("action"),
      "authenticate",
    );
    await fillCredentialFields(page, { username, password });
    await page.locator("#kc-login").click();
    if (!expected) {
      check(
        new URL(page.url()).origin === issuer &&
          (await form.count()) === 1 &&
          (await page.locator("#input-error, #kc-error-message").count()) > 0,
      );
      const app = await c.newPage();
      await app.goto(origin + "/login");
      check((await api(app, "/api/auth/session")).status === 401);
      return null;
    }
    await page.waitForURL(origin + "/today", { timeout: 15000 });
    const response = await api(page, "/api/auth/session");
    check(response.status === 200 && UUID.test(response.data.user.id));
    if (expectedIdentity !== null)
      check(
        response.data.user.id === expectedIdentity &&
          response.data.active_tenant === null,
      );
    return {
      context: c,
      page,
      id: response.data.user.id,
      cookie: await savedCookie(c, origin),
    };
  };
  try {
    stage("credential revocation two native sessions and unrelated subject");
    const first = await login(actor.recipient, oldPassword, true, localUserId);
    const second = await login(actor.recipient, oldPassword, true, localUserId);
    const other = await login(unrelated.username, unrelated.password);
    check(other.id !== localUserId && first.cookie !== second.cookie);
    const sessions = [first, second];
    for (const row of sessions) {
      row.cookies = await row.context.cookies();
      check(
        row.cookies.some((cookie) =>
          /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/.test(cookie.name),
        ),
      );
      row.handle = validateRevocationSnapshot(
        rpc("revocation_snapshot", {
          actor_handle: actor.actor_handle,
          cookie: row.cookie,
        }),
      );
      await cookieStatus(row.context, origin, row.cookie, 200, localUserId);
      validateRevocationProbe(
        rpc("revocation_probe", { credential_handle: row.handle }),
        200,
      );
    }
    const sso = (row) =>
      row.cookies.filter((cookie) =>
        /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/.test(cookie.name),
      );
    check(
      sso(first).some((cookie) =>
        sso(second).some(
          (other) => cookie.name === other.name && cookie.value !== other.value,
        ),
      ),
    );
    await cookieStatus(other.context, origin, other.cookie, 200, other.id);
    rpc("advance", {
      actor_handle: actor.actor_handle,
      purpose: "password_recovery",
    });
    stage(
      "credential revocation native reset without logout checkbox or callback",
    );
    await prepareNativeForgotPassword({
      page: first.page,
      context: first.context,
      origin,
      issuer,
      recipient: actor.recipient,
      stage,
    });
    const recovery = validateVerificationUrl(
      await waitLink(first.page),
      issuer,
    );
    await first.page.goto(recovery);
    // Follow only the existing bounded native action links, never arbitrary destinations.
    for (
      let step = 0;
      (await first.page.locator("#kc-passwd-update-form").count()) === 0 &&
      step < 4;
      step++
    ) {
      const links = first.page.locator(
          "#kc-info-message a, #loginContinueLink",
        ),
        selected = [];
      check((await links.count()) <= 8);
      for (let index = 0; index < (await links.count()); index++) {
        try {
          validateLifecycleContinuation(
            await links.nth(index).getAttribute("href"),
          );
          selected.push(links.nth(index));
        } catch {
          /* Unapproved destinations are ignored. */
        }
      }
      check(selected.length === 1);
      await selected[0].click();
    }
    let callbackCount = 0,
      invalidCallback = false;
    await first.page.route(origin + "/api/auth/callback**", async (route) => {
      try {
        validateRevocationCallback(route.request().url(), origin);
        callbackCount++;
      } catch {
        invalidCallback = true;
      }
      try {
        await route.abort("blockedbyclient");
      } catch {
        invalidCallback = true;
      }
    });
    const { native_status: nativeStatus } =
      await submitRevocationPasswordAction(first.page, newPassword);
    check(invalidCallback === false);
    stage(
      "credential revocation saved old authority denied after native mutation",
    );
    for (const row of sessions) {
      await cookieStatus(row.context, origin, row.cookie, 401, localUserId);
      validateRevocationProbe(
        rpc("revocation_probe", { credential_handle: row.handle }),
        401,
      );
      const clone = await makeContext();
      await clone.addCookies(row.cookies);
      const page = await clone.newPage();
      await page.goto(origin + "/api/auth/login");
      check(
        new URL(page.url()).origin === issuer &&
          (await page.locator("#kc-form-login").count()) === 1,
      );
    }
    await cookieStatus(other.context, origin, other.cookie, 200, other.id);
    const fresh = await login(actor.recipient, newPassword, true, localUserId);
    const tenants = await api(fresh.page, "/api/v1/tenants");
    check(tenants.status === 200 && tenants.data.items.length === 0);
    await login(actor.recipient, oldPassword, false);
    const after = readState();
    check(
      after.subject === subject &&
        after.local_user_id === localUserId &&
        after.email_verified === true &&
        after.memberships === 0,
    );
    const replay = await makeContext(),
      replayPage = await replay.newPage();
    await replayPage.goto(recovery);
    check(
      (await replayPage.locator("#kc-passwd-update-form").count()) === 0 &&
        (await replayPage
          .locator("#kc-info-message, #kc-error-message")
          .count()) > 0,
    );
    proof = validateRevocationEvidence({
      passed: true,
      scope: "owned-L1-password-revocation-subset",
      two_independent_sso: true,
      old_cookies_rejected: true,
      old_bearers_rejected: true,
      old_sso_rejected: true,
      initiating_cookie_rejected: true,
      logout_unchecked: true,
      callback: callbackCount > 0 ? "dropped" : "not_issued",
      native_reset_status: nativeStatus,
      unrelated_subject_valid: true,
      fresh_same_identity: true,
      old_password_rejected: true,
      reset_replay_denied: true,
      pending: [
        "CR-03",
        "CR-04-complete",
        "CR-05",
        "CR-06",
        "CR-07",
        "CR-08",
        "CR-10",
        "CR-12-complete",
      ],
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
