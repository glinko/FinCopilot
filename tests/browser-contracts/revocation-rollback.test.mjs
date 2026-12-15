import assert from "node:assert/strict";
import test from "node:test";
import {
  beginNativePasswordAia,
  requirePasswordPolicyError,
  submitRollbackPasswordAction,
  validateRollbackCounterDelta,
  validateRollbackEvidence,
  validateRollbackPolicy,
  verifyRevocationRollback,
} from "../../apps/web/tests/revocation-rollback.mjs";

const failure = { message: "Owned credential rollback check failed" };
const issuer = "http://localhost:18080",
  origin = "http://localhost:13000";
const base = issuer + "/realms/fincopilot-dev";
const action =
  base +
  "/login-actions/required-action?client_id=fincopilot-bff&tab_id=private-tab&execution=UPDATE_PASSWORD";
const password = "private-password-long-012345678901234567890";
const receipt = (changes = {}) => ({
  ok: true,
  policy_version: "owned-credential-revocation-v1",
  password_policy: "length(12)",
  before_remove_faults: 0,
  after_remove_faults: 0,
  fault_mode: null,
  ...changes,
});

test("only exact attested native policy and bounded closed fault counters are accepted", () => {
  assert.deepEqual(validateRollbackPolicy(receipt()), receipt());
  for (const mode of ["before_remove", "after_remove"])
    assert.equal(
      validateRollbackPolicy(receipt({ fault_mode: mode }), mode).fault_mode,
      mode,
    );
  for (const change of [
    { ok: 1 },
    { policy_version: "private-marker" },
    { password_policy: "" },
    { fault_mode: "off" },
    { before_remove_faults: true },
    { after_remove_faults: 33 },
    { raw: "private-marker" },
  ])
    assert.throws(() => validateRollbackPolicy(receipt(change)), failure);
});

test("each injected branch needs exactly one matching real hook event, never a different or duplicate event", () => {
  for (const mode of ["before_remove", "after_remove"]) {
    const before = receipt({
      fault_mode: mode,
      before_remove_faults: 3,
      after_remove_faults: 4,
    });
    const after = {
      ...before,
      [mode + "_faults"]: before[mode + "_faults"] + 1,
    };
    assert.equal(validateRollbackCounterDelta(before, after, mode), true);
    for (const changed of [
      before,
      { ...after, [mode + "_faults"]: after[mode + "_faults"] + 1 },
      {
        ...after,
        [mode === "before_remove"
          ? "after_remove_faults"
          : "before_remove_faults"]: 10,
      },
    ])
      assert.throws(
        () => validateRollbackCounterDelta(before, changed, mode),
        failure,
      );
  }
  assert.equal(validateRollbackCounterDelta(receipt(), receipt()), true);
  assert.throws(
    () =>
      validateRollbackCounterDelta(
        receipt(),
        receipt({ before_remove_faults: 1 }),
      ),
    failure,
  );
});

function aiaPage({ location, formCount = 1, target, changed = false } = {}) {
  const values = {},
    observed = { started: 0, login: 0, ready: 0, navigated: null };
  const authorization =
    location ??
    base +
      "/protocol/openid-connect/auth?client_id=fincopilot-bff&redirect_uri=" +
      encodeURIComponent(origin + "/api/auth/callback") +
      "&response_type=code&scope=openid%20email&state=private-state&nonce=private-nonce&code_challenge=private-pkce&code_challenge_method=S256";
  const context = {
    request: {
      get: async (url, options) => {
        assert.equal(url, origin + "/api/auth/login");
        assert.equal(options.maxRedirects, 0);
        observed.started++;
        return {
          status: () => 302,
          headers: () => ({ location: authorization }),
        };
      },
    },
  };
  const form = {
    count: async () => formCount,
    getAttribute: async () =>
      target ??
      base +
        "/login-actions/authenticate?client_id=fincopilot-bff&tab_id=private-tab",
  };
  const page = {
    goto: async (value) => {
      observed.navigated = value;
    },
    locator: (selector) =>
      selector === "#kc-form-login"
        ? form
        : selector === "#kc-login"
          ? {
              click: async () => {
                observed.login++;
              },
            }
          : selector === "#kc-passwd-update-form"
            ? {
                waitFor: async () => {
                  assert.equal(observed.login, 1);
                  observed.ready++;
                },
              }
            : {
                count: async () => 1,
                fill: async (value) => {
                  values[selector] = value;
                },
                inputValue: async () =>
                  changed ? "changed" : values[selector],
              },
  };
  return {
    context,
    page,
    origin,
    issuer,
    recipient: "synthetic@example.invalid",
    password,
    observed,
  };
}

test("AIA uses genuine BFF-issued state/PKCE then normal password login and native action", async () => {
  const fixture = aiaPage();
  assert.deepEqual(await beginNativePasswordAia(fixture), {
    native_action_ready: true,
  });
  const url = new URL(fixture.observed.navigated);
  assert.equal(url.searchParams.get("kc_action"), "UPDATE_PASSWORD");
  assert.equal(url.searchParams.get("prompt"), "login");
  assert.equal(url.searchParams.get("max_age"), "0");
  assert.equal(url.searchParams.get("state"), "private-state");
  assert.equal(url.searchParams.get("code_challenge"), "private-pkce");
  assert.deepEqual(
    [fixture.observed.started, fixture.observed.login, fixture.observed.ready],
    [1, 1, 1],
  );
});

test("foreign authorization, ambiguous login or private fill mismatch cannot reach mutation", async () => {
  for (const options of [
    { location: "https://foreign.invalid/private" },
    { formCount: 2 },
    { target: "https://foreign.invalid/private" },
    { changed: true },
  ]) {
    const fixture = aiaPage(options);
    await assert.rejects(() => beginNativePasswordAia(fixture), failure);
    assert.equal(fixture.observed.login, 0);
    assert.equal(fixture.observed.ready, 0);
  }
});

function passwordPage({
  count = 1,
  submitCount = 1,
  target = action,
  body,
  status = 500,
  logoutCount = 1,
} = {}) {
  const values = {},
    observed = { clicked: 0, unchecked: false, selector: null };
  const form = {
    count: async () => count,
    getAttribute: async () => target,
    locator: (selector) =>
      selector.includes("logout-sessions")
        ? {
            count: async () => logoutCount,
            uncheck: async () => {
              observed.unchecked = true;
            },
            isChecked: async () => !observed.unchecked,
          }
        : {
            count: async () => submitCount,
            click: async () => {
              observed.selector = selector;
              observed.clicked++;
            },
          },
  };
  const request = {
    method: () => "POST",
    url: () => action,
    postData: () =>
      body ??
      new URLSearchParams({
        "password-new": values["#password-new"],
        "password-confirm": values["#password-confirm"],
        login: "Submit",
      }).toString(),
  };
  const response = {
    request: () => request,
    url: () => action,
    status: () => status,
  };
  const page = {
    locator: (selector) =>
      selector === "#kc-passwd-update-form"
        ? form
        : {
            count: async () => 1,
            fill: async (value) => {
              values[selector] = value;
            },
            inputValue: async () => values[selector],
          },
    waitForRequest: async (predicate) => {
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      assert.equal(predicate(response), true);
      return response;
    },
  };
  return { page, observed };
}

test("native short and valid-password POSTs are observed even when issuer responds with a failure", async () => {
  for (const [proposed, status] of [
    ["x", 200],
    [password, 500],
    [password, 503],
  ]) {
    const fixture = passwordPage({ status });
    assert.deepEqual(
      await submitRollbackPasswordAction(fixture.page, proposed),
      { submitted: true, native_status: status },
    );
    assert.equal(fixture.observed.unchecked, true);
    assert.equal(
      fixture.observed.selector,
      'input[type="submit"][name="login"], button[type="submit"][name="login"]',
    );
    assert.equal(fixture.observed.clicked, 1);
  }
});

test("wrong action or ambiguous primary submit never accidentally selects the AIA cancel control", async () => {
  for (const options of [
    { count: 0 },
    { target: "https://foreign.invalid/private" },
    { submitCount: 2 },
    { logoutCount: 2 },
  ]) {
    const fixture = passwordPage(options);
    await assert.rejects(
      () => submitRollbackPasswordAction(fixture.page, password),
      failure,
    );
    assert.equal(fixture.observed.clicked, 0);
  }
});

test("duplicate/mutated password, selected cancellation and logout injection are rejected as evidence", async () => {
  const valid = new URLSearchParams({
    "password-new": password,
    "password-confirm": password,
  }).toString();
  for (const body of [
    valid + "&password-new=other",
    valid + "&cancel-aia=true",
    valid + "&logout-sessions=on",
    "password-new=other&password-confirm=other",
  ]) {
    await assert.rejects(
      () => submitRollbackPasswordAction(passwordPage({ body }).page, password),
      failure,
    );
  }
});

test("early failure still forces fault off and closes every owned browser context", async () => {
  const commands = [],
    stages = [];
  let closed = false;
  const actor = "10000000-0000-4000-8000-000000000001",
    localUserId = "10000000-0000-4000-8000-000000000002",
    subject = "10000000-0000-4000-8000-000000000003";
  await assert.rejects(
    () =>
      verifyRevocationRollback({
        context: async () => ({
          newPage: async () => {
            throw Error("private-marker");
          },
          close: async () => {
            closed = true;
          },
        }),
        api: async () => assert.fail("No forged auth"),
        origin,
        issuer,
        actor: { actor_handle: actor, recipient: "synthetic@example.invalid" },
        localUserId,
        subject,
        password,
        attemptPassword: password + "A",
        rpc: (op, command) => {
          commands.push({ op, ...command });
          return receipt();
        },
        readState: () => ({
          subject,
          local_user_id: localUserId,
          email_verified: true,
          memberships: 0,
        }),
        stage: (value) => stages.push(value),
        unrelated: { username: "demo", password },
      }),
    failure,
  );
  assert.deepEqual(commands, [
    { op: "revocation_policy", mode: "observe" },
    { op: "revocation_policy", mode: "off" },
  ]);
  assert.equal(closed, true);
  assert.equal(stages.join(" ").includes("private-marker"), false);
});

test("a rollback-subset receipt cannot hide its pending native scenarios or accept nonboolean proof", () => {
  const evidence = {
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
  assert.deepEqual(validateRollbackEvidence(evidence), evidence);
  for (const change of [
    { fault_disabled: false },
    { before_remove_rolled_back: 1 },
    { native_hook_deltas: false },
    { pending: [] },
    { token: "private-marker" },
  ])
    assert.throws(
      () => validateRollbackEvidence({ ...evidence, ...change }),
      failure,
    );
});

test("short-password rejection requires a rendered issuer error and the update form", async () => {
  const fixture = ({
    url = issuer,
    status = 200,
    visible = true,
    count = 1,
    errors = 1,
    message = "Invalid password: minimum length 12.",
    timeout = false,
  } = {}) =>
    requirePasswordPolicyError(
      {
        url: () => url,
        locator: (selector) =>
          selector === "#kc-passwd-update-form"
            ? { count: async () => count, isVisible: async () => visible }
            : {
                first: () => ({
                  waitFor: async () => {
                    if (timeout) throw Error("private");
                  },
                }),
                count: async () => errors,
                innerText: async () => {
                  assert.match(selector, /pf-v5-c-alert\.pf-m-danger/);
                  return message;
                },
              },
      },
      status,
    );
  await fixture();
  for (const change of [
    { url: origin },
    { status: 500 },
    { visible: false },
    { count: 2 },
    { errors: 0 },
    { errors: 2 },
    { message: "Invalid password: minimum length 8." },
    { message: "Unexpected error" },
    { timeout: true },
  ])
    await assert.rejects(() => fixture(change), failure);
});
