// Real owned issuer AIA checks. No password mutation/admin substitute or logs.
import {
  fillCredentialFields,
  validateLifecycleContinuation,
  validateLifecycleFormAction,
} from "./identity-capture.mjs";

import { nativeRevocationLogin } from "./credential-revocation.mjs";

const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const fail = () => new Error("Owned credential rollback check failed");
const check = (value) => {
  if (!value) throw fail();
};
const modes = ["before_remove", "after_remove"];

export function validateRollbackPolicy(value, expectedMode = null) {
  check(expectedMode === null || modes.includes(expectedMode));
  check(
    value &&
      Object.keys(value).sort().join(",") ===
        "after_remove_faults,before_remove_faults,fault_mode,ok,password_policy,policy_version",
  );
  check(
    value.ok === true &&
      value.policy_version === "owned-credential-revocation-v1" &&
      value.password_policy === "length(12)" &&
      value.fault_mode === expectedMode,
  );
  for (const key of ["before_remove_faults", "after_remove_faults"])
    check(Number.isInteger(value[key]) && value[key] >= 0 && value[key] <= 32);
  return value;
}

export function validateRollbackCounterDelta(before, after, mode = null) {
  validateRollbackPolicy(before, mode);
  validateRollbackPolicy(after, mode);
  for (const selected of modes) {
    const key = selected + "_faults";
    check(after[key] === before[key] + (mode === selected ? 1 : 0));
  }
  return true;
}

export async function beginNativePasswordAia({
  page,
  context,
  origin,
  issuer,
  recipient,
  password,
}) {
  try {
    check(
      origin === "http://localhost:13000" &&
        issuer === "http://localhost:18080",
    );
    const response = await context.request.get(origin + "/api/auth/login", {
      maxRedirects: 0,
      timeout: 10000,
    });
    check(response.status() === 302);
    const authorization = new URL(
      validateLifecycleContinuation(response.headers().location),
    );
    check(
      authorization.pathname ===
        "/realms/fincopilot-dev/protocol/openid-connect/auth",
    );
    authorization.searchParams.set("kc_action", "UPDATE_PASSWORD");
    authorization.searchParams.set("prompt", "login");
    authorization.searchParams.set("max_age", "0");
    await page.goto(validateLifecycleContinuation(authorization.href));
    const login = page.locator("#kc-form-login");
    check((await login.count()) === 1);
    validateLifecycleFormAction(
      await login.getAttribute("action"),
      "authenticate",
    );
    await fillCredentialFields(page, { username: recipient, password });
    await page.locator("#kc-login").click();
    await page.locator("#kc-passwd-update-form").waitFor({ timeout: 15000 });
    return { native_action_ready: true };
  } catch {
    throw fail();
  }
}

export async function submitRollbackPasswordAction(page, password) {
  try {
    check(
      typeof password === "string" &&
        password.length >= 1 &&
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
    check((await logout.count()) <= 1);
    if ((await logout.count()) === 1) {
      await logout.uncheck();
      check((await logout.isChecked()) === false);
    }
    const submit = form.locator(
      'input[type="submit"][name="login"], button[type="submit"][name="login"]',
    );
    check((await submit.count()) === 1);
    const nativeRequest = page
      .waitForRequest(
        (request) => request.method() === "POST" && request.url() === action,
        { timeout: 15000 },
      )
      .catch(() => null);
    const nativeResponse = page
      .waitForResponse(
        (response) =>
          response.request().method() === "POST" && response.url() === action,
        { timeout: 15000 },
      )
      .catch(() => null);
    await submit.click();
    const request = await nativeRequest,
      response = await nativeResponse;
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
    const status = response.status();
    check(Number.isInteger(status) && status >= 200 && status <= 599);
    return { submitted: true, native_status: status };
  } catch {
    throw fail();
  }
}

export async function requirePasswordPolicyError(page, status) {
  try {
    check(status === 200);
    const form = page.locator("#kc-passwd-update-form");
    const errors = page.locator(
      "#input-error-password:visible, #input-error-password-new:visible, #input-error-password-confirm:visible, #kc-error-message:visible, .pf-v5-c-alert.pf-m-danger .kc-feedback-text:visible",
    );
    await errors.first().waitFor({ state: "visible", timeout: 15000 });
    const url = new URL(page.url());
    check(
      url.origin === "http://localhost:18080" &&
        !url.username &&
        !url.password &&
        !url.hash,
    );
    check(
      (await form.count()) === 1 &&
        (await form.isVisible()) === true &&
        (await errors.count()) === 1 &&
        (await errors.innerText()).trim() ===
          "Invalid password: minimum length 12.",
    );
  } catch {
    throw fail();
  }
}

export function validateRollbackEvidence(value) {
  check(
    value &&
      Object.keys(value).sort().join(",") ===
        "after_remove_rolled_back,before_remove_rolled_back,fault_disabled,native_hook_deltas,native_policy_rejected,passed,pending,scope,stable_identity,unrelated_subject_valid",
  );
  for (const key of [
    "passed",
    "native_policy_rejected",
    "before_remove_rolled_back",
    "after_remove_rolled_back",
    "native_hook_deltas",
    "stable_identity",
    "unrelated_subject_valid",
    "fault_disabled",
  ])
    check(value[key] === true);
  check(value.scope === "owned-L1-native-password-rollback-subset");
  check(
    Array.isArray(value.pending) &&
      value.pending.join(",") ===
        "CR-03,CR-04-complete,CR-06,CR-07,CR-08,CR-10,CR-12-complete",
  );
  return value;
}

export async function verifyRevocationRollback({
  context,
  api,
  origin,
  issuer,
  actor,
  localUserId,
  subject,
  password,
  attemptPassword,
  rpc,
  readState,
  stage,
  unrelated,
}) {
  check(
    origin === "http://localhost:13000" &&
      issuer === "http://localhost:18080" &&
      UUID.test(actor?.actor_handle) &&
      UUID.test(localUserId) &&
      UUID.test(subject),
  );
  check(
    typeof password === "string" &&
      password.length >= 32 &&
      password.length <= 128 &&
      typeof attemptPassword === "string" &&
      attemptPassword.length >= 32 &&
      attemptPassword.length <= 128 &&
      attemptPassword !== password,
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
  const policy = (mode, expectedMode = null) =>
    validateRollbackPolicy(rpc("revocation_policy", { mode }), expectedMode);
  let originalError = null,
    proof;
  const login = async (
    username,
    secret,
    expected = true,
    expectedIdentity = null,
  ) => {
    const result = await nativeRevocationLogin({
      makeContext,
      api,
      origin,
      issuer,
      username,
      password: secret,
      expected,
      expectedIdentity,
      stage,
      label: expected ? "rollback_valid" : "rollback_rejected",
    });
    if (expectedIdentity !== null) {
      const tenants = await api(result.page, "/api/v1/tenants");
      check(tenants.status === 200 && tenants.data.items.length === 0);
    }
    return result;
  };
  const stable = () => {
    const value = readState();
    check(
      value.subject === subject &&
        value.local_user_id === localUserId &&
        value.email_verified === true &&
        value.memberships === 0,
    );
  };
  const prepare = async () => {
    const c = await makeContext(),
      page = await c.newPage();
    await beginNativePasswordAia({
      page,
      context: c,
      origin,
      issuer,
      recipient: actor.recipient,
      password,
    });
    return page;
  };
  try {
    stage("credential rollback current owned native policy");
    policy("observe");
    stable();
    const other = await login(unrelated.username, unrelated.password);
    check(other.id !== localUserId);
    stage("credential rollback native short password policy rejection");
    const rejected = await prepare(),
      beforeRejected = policy("observe");
    stage("credential rollback submit short password");
    const rejection = await submitRollbackPasswordAction(rejected, "x");
    stage(
      "credential rollback short password rejection HTTP" +
        rejection.native_status,
    );
    await requirePasswordPolicyError(rejected, rejection.native_status);
    stage("credential rollback unchanged counters after rejection");
    validateRollbackCounterDelta(beforeRejected, policy("observe"));
    await login(actor.recipient, password, true, localUserId);
    await login(actor.recipient, "x", false);
    stable();
    for (const mode of modes) {
      stage("credential rollback native AIA " + mode);
      const page = await prepare();
      const before = policy(mode, mode);
      check(before[mode + "_faults"] < 32);
      await submitRollbackPasswordAction(page, attemptPassword);
      validateRollbackCounterDelta(before, policy("observe", mode), mode);
      policy("off");
      // Native session invalidation may fail safe even when mutation rolls back.
      // Fresh old/new password behavior, not survival of old cookies, is proof.
      await login(actor.recipient, password, true, localUserId);
      await login(actor.recipient, attemptPassword, false);
      stable();
      const unrelatedSession = await api(other.page, "/api/auth/session");
      check(
        unrelatedSession.status === 200 &&
          unrelatedSession.data.user.id === other.id,
      );
    }
    proof = {
      passed: true,
      scope: "owned-L1-native-password-rollback-subset",
      native_policy_rejected: true,
      before_remove_rolled_back: true,
      after_remove_rolled_back: true,
      native_hook_deltas: true,
      stable_identity: true,
      unrelated_subject_valid: true,
      fault_disabled: true,
      pending: [
        "CR-03",
        "CR-04-complete",
        "CR-06",
        "CR-07",
        "CR-08",
        "CR-10",
        "CR-12-complete",
      ],
    };
  } catch {
    originalError = fail();
  } finally {
    try {
      policy("off");
    } catch {
      stage("credential rollback cleanup policy off unavailable");
      if (!originalError) originalError = fail();
    }
    for (const value of contexts.reverse()) {
      try {
        await value.close();
      } catch {
        if (!originalError) originalError = fail();
      }
    }
  }
  if (originalError) throw originalError;
  return validateRollbackEvidence(proof);
}
