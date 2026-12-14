import assert from "node:assert/strict";
import test from "node:test";
import { finishNativePasswordScreen, submitNativePasswordAction, validateLifecycleContinuation, validateLifecycleFormAction } from "../../apps/web/tests/identity-capture.mjs";

const base = "http://localhost:18080/realms/fincopilot-dev";
const action = base + "/login-actions/required-action?client_id=fincopilot-bff&tab_id=owned&execution=UPDATE_PASSWORD";
const password = "private-unit-password-01234567890123456789";
const error = { message: "Private identity capture check failed" };

function passwordPage({ count = 1, target = action, body, logoutCount = 1 } = {}) {
  const values = {}, observed = { clicked: 0, logout: false, requests: 0 };
  const form = {
    count: async () => count,
    getAttribute: async () => target,
    locator: selector => selector.includes("logout-sessions") ? {
      count: async () => logoutCount, check: async () => { observed.logout = true; },
    } : { click: async () => { observed.clicked++; } },
  };
  const page = {
    locator: selector => selector === "#kc-passwd-update-form" ? form : {
      count: async () => 1,
      fill: async value => { values[selector] = value; },
      inputValue: async () => values[selector],
    },
    waitForRequest: async predicate => {
      observed.requests++;
      const request = {
        method: () => "POST", url: () => action,
        postData: () => body ?? new URLSearchParams({ "password-new": values["#password-new"], "password-confirm": values["#password-confirm"], ...(observed.logout ? { "logout-sessions": "on" } : {}) }).toString(),
      };
      assert.equal(predicate(request), true);
      return request;
    },
  };
  return { page, observed };
}

test("native lifecycle actions retain exact issuer, realm, client and fixed endpoint", () => {
  assert.equal(validateLifecycleFormAction(action), action);
  assert.equal(validateLifecycleFormAction(action.replace("required-action", "reset-credentials"), "reset-credentials"), action.replace("required-action", "reset-credentials"));
  for (const candidate of [
    action.replace("localhost", "127.0.0.1"), action.replace("http:", "https:"), action.replace("fincopilot-dev", "foreign"),
    action.replace("fincopilot-bff", "foreign"), action + "&client_id=fincopilot-bff", action + "&redirect_uri=https://foreign.invalid",
    action + "#secret", action + "%0A", action.replace("required-action", "registration"),
  ]) assert.throws(() => validateLifecycleFormAction(candidate), error);
});

test("continuation accepts genuine issuer destinations and never an app callback or arbitrary redirect", () => {
  assert.equal(validateLifecycleContinuation(action), action);
  const normal = base + "/protocol/openid-connect/auth?client_id=fincopilot-bff&redirect_uri=" + encodeURIComponent("http://localhost:13000/api/auth/callback") + "&response_type=code&scope=openid";
  assert.equal(validateLifecycleContinuation(normal), normal);
  for (const scope of ["openid+email", "openid%20email"]) {
    const actual = normal.replace("scope=openid", "scope=" + scope);
    assert.equal(validateLifecycleContinuation(actual), actual);
  }
  for (const scope of ["openid+offline_access", "openid%09email", "openid%0Aemail", "openid+email+", "openid+email&scope=openid"]) {
    assert.throws(() => validateLifecycleContinuation(normal.replace("scope=openid", "scope=" + scope)), error);
  }
  for (const candidate of [normal.replace("localhost%3A13000", "foreign.invalid"), normal + "&redirect_uri=other", normal + "&kc_action=DELETE_ACCOUNT", "http://localhost:13000/api/auth/callback?code=private", "https://foreign.invalid/"]) {
    assert.throws(() => validateLifecycleContinuation(candidate), error);
  }
});

test("password helper proves exact private native POST only, never verifier or revocation completion", async () => {
  const { page, observed } = passwordPage();
  assert.deepEqual(await submitNativePasswordAction(page, password), { submitted: true });
  assert.deepEqual(observed, { clicked: 1, logout: true, requests: 1 });
});

test("ambiguous form, foreign action and missing requested logout control cannot be submitted", async () => {
  for (const options of [{ count: 2 }, { target: "https://foreign.invalid/" }, { logoutCount: 0 }]) {
    const { page, observed } = passwordPage(options);
    await assert.rejects(() => submitNativePasswordAction(page, password), error);
    assert.equal(observed.clicked, 0);
  }
});

test("modified or duplicate password POST and unchecked logout are not reported as submissions", async () => {
  for (const body of [
    "password-new=changed&password-confirm=changed&logout-sessions=on",
    new URLSearchParams({ "password-new": password, "password-confirm": password }).toString(),
    new URLSearchParams({ "password-new": password, "password-confirm": password, "logout-sessions": "on" }).toString() + "&password-new=other",
  ]) {
    const { page } = passwordPage({ body });
    await assert.rejects(() => submitNativePasswordAction(page, password), error);
  }
});

test("native post-verification continuation follows one genuine action then the password screen", async () => {
  const { page, observed } = passwordPage();
  const locate = page.locator;
  let ready = false;
  page.locator = selector => {
    if (selector === "#kc-passwd-update-form") {
      const form = locate(selector);
      return { ...form, count: async () => ready ? 1 : 0 };
    }
    if (selector === "#kc-info-message a, #loginContinueLink") return {
      count: async () => 1, nth: () => ({ getAttribute: async () => action, click: async () => { ready = true; } }),
    };
    return locate(selector);
  };
  assert.deepEqual(await finishNativePasswordScreen(page, password), { submitted: true });
  assert.equal(observed.clicked, 1);
});
