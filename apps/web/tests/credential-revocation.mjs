// Owned ADR-031 native browser carrier. Credentials remain in private memory.
import {
  fillCredentialFields,
  validateLifecycleContinuation,
  validateLifecycleFormAction,
  validateVerificationUrl,
} from "./identity-capture.mjs";
import {
  prepareRevocationLeases,
  validateLeaseEvidence,
} from "./revocation-leases.mjs";
import {
  verifyRevocationOffline,
  validateOfflineEvidence,
} from "./revocation-offline.mjs";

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
    "old_authority_leases",
    "offline_grant_denial",
    ...booleans,
  ].sort();
  check(
    value &&
      Object.keys(value).sort().join(",") === keys.join(",") &&
      value.passed === true &&
      value.scope === "owned-L1-password-revocation-subset",
  );
  for (const key of booleans) check(value[key] === true);
  validateLeaseEvidence(value.old_authority_leases);
  validateOfflineEvidence(value.offline_grant_denial);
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

export async function cookieStatus(
  context,
  origin,
  cookie,
  expected,
  localUserId,
  stage = () => {},
) {
  const response = await context.request.get(origin + "/api/auth/session", {
    headers: { Cookie: "fc_session=" + cookie, "Cache-Control": "no-store" },
    maxRedirects: 0,
    timeout: 10000,
  });
  const status = response.status();
  check(Number.isInteger(status) && status >= 100 && status <= 599);
  stage("credential revocation saved cookie HTTP" + status);
  check(status === expected);
  if (expected === 200) {
    const value = await response.json();
    check(value.user.id === localUserId);
  }
}

export async function nativeRevocationLogin({
  makeContext,
  api,
  origin,
  issuer,
  username,
  password,
  expected = true,
  expectedIdentity = null,
  stage,
  label,
}) {
  try {
    check(
      origin === "http://localhost:13000" &&
        issuer === "http://localhost:18080",
    );
    check(
      [
        "first_old",
        "second_old",
        "unrelated",
        "fresh_new",
        "rejected_old",
        "rollback_valid",
        "rollback_rejected",
      ].includes(label),
    );
    const mark = (detail) =>
      stage("credential revocation login " + label + " " + detail);
    const c = await makeContext(),
      page = await c.newPage();
    mark("BFF start");
    await page.goto(origin + "/api/auth/login");
    const form = page.locator("#kc-form-login"),
      count = await form.count();
    check(Number.isSafeInteger(count) && count >= 0);
    mark("native form count=" + (count <= 1 ? count : "multiple"));
    check(count === 1);
    const action = validateLifecycleFormAction(
      await form.getAttribute("action"),
      "authenticate",
    );
    await fillCredentialFields(page, { username, password });
    mark("native fields filled");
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
    await page.locator("#kc-login").click();
    const request = await submitted,
      response = await received;
    mark(
      "native POST observed=" +
        (request ? "yes" : "no") +
        " response=" +
        (response ? "yes" : "no"),
    );
    check(request !== null && response !== null);
    const body = new URLSearchParams(request.postData() ?? "");
    const matches =
      body.getAll("username").length === 1 &&
      body.get("username") === username &&
      body.getAll("password").length === 1 &&
      body.get("password") === password;
    mark("native fields match=" + (matches ? "yes" : "no"));
    check(matches);
    const status = response.status();
    check(Number.isInteger(status) && status >= 100 && status <= 599);
    mark("native credentials submitted HTTP" + status);
    check([200, 302, 303].includes(status));
    if (!expected) {
      mark("expected old password rejection");
      const errors = page.locator(
        "#input-error:visible, #input-error-username:visible, #input-error-password:visible, #kc-error-message:visible",
      );
      let rendered = false;
      mark("await native rejection marker");
      try {
        await errors.first().waitFor({ state: "visible", timeout: 15000 });
        rendered = true;
      } catch {
        /* Missing, hidden or unknown render outcomes are never rejection proof. */
      }
      let rejectedOrigin = "other";
      try {
        const actual = new URL(page.url());
        if (!actual.username && !actual.password && !actual.hash) {
          if (actual.origin === issuer) rejectedOrigin = "issuer";
          else if (actual.origin === origin) rejectedOrigin = "application";
        }
      } catch {
        /* No untrusted destination is rendered or reflected. */
      }
      const forms = await form.count().catch(() => null),
        formVisible = await form.isVisible().catch(() => false),
        visibleErrors = await errors.count().catch(() => null);
      const countLabel = (value) =>
        Number.isSafeInteger(value) && value >= 0
          ? value <= 1
            ? String(value)
            : "multiple"
          : "unknown";
      mark(
        "rejection origin " +
          rejectedOrigin +
          " form=" +
          countLabel(forms) +
          " visible=" +
          (formVisible === true ? "yes" : "no") +
          " errors=" +
          countLabel(visibleErrors) +
          " render=" +
          (rendered ? "ready" : "unavailable"),
      );
      check(
        rendered &&
          rejectedOrigin === "issuer" &&
          forms === 1 &&
          formVisible === true &&
          Number.isSafeInteger(visibleErrors) &&
          visibleErrors > 0,
      );
      const app = await c.newPage();
      await app.goto(origin + "/login");
      const denied = await api(app, "/api/auth/session");
      mark(
        "rejected session " +
          (Number.isInteger(denied?.status) &&
          denied.status >= 100 &&
          denied.status <= 599
            ? "HTTP" + denied.status
            : "unconfirmed"),
      );
      check(
        Number.isInteger(denied?.status) &&
          denied.status >= 100 &&
          denied.status <= 599,
      );
      check(denied.status === 401);
      return null;
    }
    mark("await fresh application redirect");
    await page.waitForURL(origin + "/today", { timeout: 15000 });
    const actual = await api(page, "/api/auth/session");
    check(
      Number.isInteger(actual.status) &&
        actual.status >= 100 &&
        actual.status <= 599,
    );
    mark("session HTTP" + actual.status);
    check(actual.status === 200);
    const validIdentity = UUID.test(actual.data?.user?.id);
    const same =
      validIdentity &&
      (expectedIdentity === null || actual.data.user.id === expectedIdentity);
    const noTenant = actual.data?.active_tenant === null;
    mark(
      "identity same=" +
        (same ? "yes" : "no") +
        " tenant=" +
        (noTenant ? "none" : "present"),
    );
    check(validIdentity);
    if (expectedIdentity !== null) check(same && noTenant);
    return {
      context: c,
      page,
      id: actual.data.user.id,
      cookie: await savedCookie(c, origin),
    };
  } catch {
    throw failure();
  }
}

export async function submitRevocationPasswordAction(
  page,
  password,
  refreshDuringReset,
) {
  check(typeof refreshDuringReset === "function");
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
    // The issuer holds the mutation until refresh. Do not wait for navigation
    // before dispatching the private refresh, or the two operations deadlock.
    const clicked = submit.click({ timeout: 15000 }).then(
      () => true,
      () => false,
    );
    const request = await submitted;
    check(request !== null);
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
    await refreshDuringReset();
    const response = await received;
    check(
      response !== null && response.request() === request && (await clicked),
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
  waitLink,
}) {
  try {
    check(
      origin === "http://localhost:13000" &&
        issuer === "http://localhost:18080" &&
        typeof stage === "function" &&
        typeof waitLink === "function",
    );
    const bounded = (count) => {
      check(Number.isSafeInteger(count) && count >= 0);
      return count <= 1 ? String(count) : "multiple";
    };
    const capturedRecovery = async () => {
      stage("credential recovery awaiting owned capture");
      // The caller's reader is bound to this actor, purpose and exact recipient.
      // An info/login page is not evidence of either delivery or password reset.
      const recovery = validateVerificationUrl(await waitLink(page), issuer);
      stage("credential recovery owned capture action received");
      return recovery;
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
    const forgotUrl = validateLifecycleFormAction(
      await forgot.getAttribute("href"),
      "reset-credentials",
    );
    stage("credential recovery forgot navigation");
    const navigationResponse = page
      .waitForResponse(
        (response) =>
          response.url() === forgotUrl &&
          response.request().method() === "GET" &&
          response.request().isNavigationRequest() &&
          response.frame() === page.mainFrame(),
        { timeout: 15000 },
      )
      .catch(() => null);
    await forgot.click();
    const status = (await navigationResponse)?.status();
    const http =
      Number.isInteger(status) && status >= 100 && status <= 599
        ? String(status)
        : "unknown";
    stage("credential recovery forgot HTTP" + http);
    check([200, 302, 303].includes(status));
    // The issuer can fork to another document after the first navigation.
    // A transient empty document must not select the existing-SSO branch.
    try {
      await page
        .locator(
          "#kc-reset-password-form:visible, #kc-form-login:visible, #kc-info-message:visible",
        )
        .first()
        .waitFor({ state: "visible", timeout: 15000 });
    } catch {
      const state = await page
        .evaluate(() => document.readyState)
        .catch(() => null);
      const ready = ["loading", "interactive", "complete"].includes(state)
        ? state
        : "unknown";
      stage(
        "credential recovery forgot HTTP" +
          http +
          " unrecognized render ready=" +
          ready,
      );
      throw failure();
    }
    const form = page.locator("#kc-reset-password-form"),
      formCount = await form.count();
    stage("credential recovery reset form count=" + bounded(formCount));
    if (formCount === 0) {
      // Keycloak 26.8.2 selects the existing identity cookie without rendering
      // the identifier form, then forks to its native login/info destination.
      stage("credential recovery existing SSO destination validation");
      const destination = new URL(validateLifecycleContinuation(page.url()));
      check(
        [
          "/realms/fincopilot-dev/login-actions/reset-credentials",
          "/realms/fincopilot-dev/login-actions/authenticate",
          "/realms/fincopilot-dev/protocol/openid-connect/auth",
        ].includes(destination.pathname),
      );
      const login = await page.locator("#kc-form-login").count(),
        info = await page.locator("#kc-info-message").count(),
        username = await page.locator("#username").count(),
        password = await page.locator("#password").count(),
        newPassword = await page
          .locator("#password-new, #password-confirm")
          .count(),
        errors = await page
          .locator(
            "#input-error, #input-error-username, #input-error-password, #kc-error-message",
          )
          .count();
      stage(
        "credential recovery existing SSO counts login=" +
          bounded(login) +
          " info=" +
          bounded(info) +
          " username=" +
          bounded(username) +
          " password=" +
          bounded(password) +
          " newPassword=" +
          bounded(newPassword) +
          " errors=" +
          bounded(errors),
      );
      check(
        (login === 1 && info === 0 && username <= 1 && password === 1) ||
          (login === 0 && info === 1 && username === 0 && password === 0),
      );
      check(newPassword === 0 && errors === 0);
      const recovery = await capturedRecovery();
      return {
        submitted: false,
        native_status: null,
        selection: "existing_sso",
        recovery,
      };
    }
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
    const recovery = await capturedRecovery();
    return {
      submitted: true,
      native_status: nativeStatus,
      selection: "identifier_post",
      recovery,
    };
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
    proof,
    leases;
  const login = async (
    username,
    password,
    expected = true,
    expectedIdentity = null,
    label,
  ) =>
    nativeRevocationLogin({
      makeContext,
      api,
      origin,
      issuer,
      username,
      password,
      expected,
      expectedIdentity,
      stage,
      label,
    });
  try {
    stage("credential revocation two native sessions and unrelated subject");
    const first = await login(
      actor.recipient,
      oldPassword,
      true,
      localUserId,
      "first_old",
    );
    const second = await login(
      actor.recipient,
      oldPassword,
      true,
      localUserId,
      "second_old",
    );
    const other = await login(
      unrelated.username,
      unrelated.password,
      true,
      null,
      "unrelated",
    );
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
    // Acquire genuine old refresh/pending-code authority only after both native
    // SSO and saved cookie/bearer positive controls, and before any mutation.
    leases = await prepareRevocationLeases({
      context,
      origin,
      issuer,
      actor,
      localUserId,
      rpc,
      sessions,
      stage,
    });
    rpc("advance", {
      actor_handle: actor.actor_handle,
      purpose: "password_recovery",
    });
    stage(
      "credential revocation native reset without logout checkbox or callback",
    );
    const { recovery } = await prepareNativeForgotPassword({
      page: first.page,
      context: first.context,
      origin,
      issuer,
      recipient: actor.recipient,
      stage,
      waitLink,
    });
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
      await submitRevocationPasswordAction(
        first.page,
        newPassword,
        leases.refreshDuringReset,
      );
    check(invalidCallback === false);
    // A response status is not a committed mutation. Prove actual password
    // persistence before interpreting any surviving credential as a policy bug.
    stage("credential revocation prove native password mutation committed");
    const fresh = await login(
      actor.recipient,
      newPassword,
      true,
      localUserId,
      "fresh_new",
    );
    // The fresh login proves persistence and the expected local identity.
    // Check the short-lived held code before any further browser round trips.
    // Only the complete proof below can pass the recovery scenario.
    const oldAuthorityLeases = validateLeaseEvidence(
      await leases.verifyAfterCommit(),
    );
    const tenants = await api(fresh.page, "/api/v1/tenants");
    check(tenants.status === 200 && tenants.data.items.length === 0);
    await login(actor.recipient, oldPassword, false, null, "rejected_old");
    const after = readState();
    check(
      after.subject === subject &&
        after.local_user_id === localUserId &&
        after.email_verified === true &&
        after.memberships === 0,
    );
    stage(
      "credential revocation saved old authority denied after native mutation",
    );
    for (const row of sessions) {
      await cookieStatus(
        row.context,
        origin,
        row.cookie,
        401,
        localUserId,
        stage,
      );
      stage("credential revocation saved bearer probe");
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
    const offlineGrantDenial = validateOfflineEvidence(
      await verifyRevocationOffline({
        context,
        api,
        origin,
        issuer,
        actor,
        localUserId,
        password: newPassword,
        stage,
      }),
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
      old_authority_leases: oldAuthorityLeases,
      offline_grant_denial: offlineGrantDenial,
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
    if (leases) {
      try {
        await leases.dispose();
      } catch {
        if (!originalError) originalError = failure();
      }
    }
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
