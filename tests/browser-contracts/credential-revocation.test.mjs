import assert from "node:assert/strict";
import test from "node:test";
import {
  clickNativeRecoverySubmit,
  prepareNativeForgotPassword,
  submitRevocationPasswordAction,
  validateRevocationCallback,
  validateRevocationEvidence,
  validateRevocationProbe,
  validateRevocationSnapshot,
} from "../../apps/web/tests/credential-revocation.mjs";

const callback =
  "http://localhost:13000/api/auth/callback?code=private-code&state=private-state&iss=http%3A%2F%2Flocalhost%3A18080%2Frealms%2Ffincopilot-dev";
const handle = "00000000-0000-4000-8000-000000000001";
const evidence = () => ({
  passed: true,
  scope: "owned-L1-password-revocation-subset",
  two_independent_sso: true,
  old_cookies_rejected: true,
  old_bearers_rejected: true,
  old_sso_rejected: true,
  initiating_cookie_rejected: true,
  logout_unchecked: true,
  callback: "dropped",
  native_reset_status: 302,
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
const denied = (fn) =>
  assert.throws(fn, { message: "Owned credential revocation check failed" });

test("only the genuine fixed BFF callback with unique bounded successful fields may be dropped", () => {
  assert.equal(validateRevocationCallback(callback), callback);
  assert.equal(
    validateRevocationCallback(callback + "&session_state=opaque"),
    callback + "&session_state=opaque",
  );
  for (const value of [
    callback.replace("localhost:13000", "other.invalid"),
    callback.replace("http:", "https:"),
    callback.replace("/callback?", "/logout?"),
    callback + "#secret",
    callback + "&code=other",
    callback + "&error=secret",
    callback.replace("code=private-code", "code="),
    callback.replace("private-state", "%00"),
    callback.replace("fincopilot-dev", "other"),
    callback.replace("http://", "http://private:secret@"),
    callback + "&return_to=private",
  ])
    denied(() => validateRevocationCallback(value));
});

test("callback validation never reflects private malformed input", () => {
  for (const value of [
    "private-secret-value",
    null,
    callback + "&code=" + "s".repeat(20000),
  ]) {
    denied(() => validateRevocationCallback(value));
  }
});

test("private snapshot returns an opaque handle only", () => {
  assert.equal(
    validateRevocationSnapshot({ ok: true, credential_handle: handle }),
    handle,
  );
  for (const value of [
    { ok: true, credential_handle: handle, token: "private" },
    { ok: true, credential_handle: "private-token" },
    { ok: 1, credential_handle: handle },
    { ok: true },
    null,
  ])
    denied(() => validateRevocationSnapshot(value));
});

test("bearer result requires exact integer status and actual subject match", () => {
  for (const status of [200, 401])
    assert.equal(
      validateRevocationProbe(
        {
          ok: true,
          bearer_status: status,
          subject_matches: true,
          expiry_valid: true,
        },
        status,
      ),
      true,
    );
  for (const value of [
    {
      ok: true,
      bearer_status: 401,
      subject_matches: true,
      expiry_valid: false,
    },
    { ok: true, bearer_status: 401, subject_matches: true, expiry_valid: 1 },
    {
      ok: true,
      bearer_status: 200,
      subject_matches: false,
      expiry_valid: true,
    },
    {
      ok: true,
      bearer_status: "401",
      subject_matches: true,
      expiry_valid: true,
    },
    { ok: true, bearer_status: 503, subject_matches: true, expiry_valid: true },
    {
      ok: true,
      bearer_status: 401,
      subject_matches: true,
      expiry_valid: true,
      raw: "private",
    },
    { ok: true, bearer_status: 200, subject_matches: true, expiry_valid: true },
  ])
    denied(() => validateRevocationProbe(value, 401));
});

test("closed subset evidence preserves pending native race rollback restart and contact cases", () => {
  assert.deepEqual(validateRevocationEvidence(evidence()), evidence());
  for (const callbackState of ["dropped", "not_issued"])
    assert.equal(
      validateRevocationEvidence({ ...evidence(), callback: callbackState })
        .callback,
      callbackState,
    );
  for (const status of [200, 302, 303])
    assert.equal(
      validateRevocationEvidence({ ...evidence(), native_reset_status: status })
        .native_reset_status,
      status,
    );
});

test("a missing revocation boundary or unrelated-user control cannot become a pass", () => {
  for (const name of [
    "old_cookies_rejected",
    "old_bearers_rejected",
    "old_sso_rejected",
    "initiating_cookie_rejected",
    "unrelated_subject_valid",
    "logout_unchecked",
    "fresh_same_identity",
    "old_password_rejected",
  ]) {
    for (const value of [false, 1, "true", undefined])
      denied(() =>
        validateRevocationEvidence({ ...evidence(), [name]: value }),
      );
  }
});

test("receipt cannot hide pending proofs or accept secret output fields", () => {
  for (const value of [
    { ...evidence(), pending: [] },
    { ...evidence(), scope: "all-CR01-12-passed" },
    { ...evidence(), token: "private-token" },
    { ...evidence(), callback: "assumed" },
    { ...evidence(), native_reset_status: 500 },
  ])
    denied(() => validateRevocationEvidence(value));
});

const nativeAction =
  "http://localhost:18080/realms/fincopilot-dev/login-actions/required-action?client_id=fincopilot-bff&tab_id=owned&execution=UPDATE_PASSWORD";
const proposedPassword = "private-password-012345678901234567890123456789";
function nativePasswordPage({
  kind = "input",
  submitCount = 1,
  body,
  rejectWaits = false,
  rejectClick = false,
} = {}) {
  const values = {},
    observed = { clicked: 0, unchecked: false, requests: 0, responses: 0 };
  const form = {
    count: async () => 1,
    getAttribute: async () => nativeAction,
    locator: (selector) =>
      selector.includes("logout-sessions")
        ? {
            count: async () => 1,
            uncheck: async () => {
              observed.unchecked = true;
            },
            isChecked: async () => !observed.unchecked,
          }
        : {
            count: async () =>
              selector.includes(kind + '[type="submit"]') &&
              selector.includes('[name="login"]')
                ? submitCount
                : 0,
            click: async () => {
              if (rejectClick) throw Error("private-click");
              observed.clicked++;
            },
          },
  };
  const request = {
    method: () => "POST",
    url: () => nativeAction,
    postData: () =>
      body ??
      new URLSearchParams({
        "password-new": values["#password-new"],
        "password-confirm": values["#password-confirm"],
      }).toString(),
  };
  const response = {
    request: () => request,
    url: () => nativeAction,
    status: () => 302,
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
      observed.requests++;
      if (rejectWaits) throw Error("private-request");
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      observed.responses++;
      if (rejectWaits) throw Error("private-response");
      assert.equal(predicate(response), true);
      return response;
    },
  };
  return { page, observed };
}

test("native revocation password submit supports both themes and keeps logout unchecked", async () => {
  for (const kind of ["input", "button"]) {
    const fixture = nativePasswordPage({ kind });
    assert.deepEqual(
      await submitRevocationPasswordAction(fixture.page, proposedPassword),
      { submitted: true, native_status: 302 },
    );
    assert.deepEqual(fixture.observed, {
      clicked: 1,
      unchecked: true,
      requests: 1,
      responses: 1,
    });
  }
});

test("ambiguous or missing primary submit, cancellation and changed private body never pass", async () => {
  for (const submitCount of [0, 2]) {
    const fixture = nativePasswordPage({ submitCount });
    await assert.rejects(
      () => submitRevocationPasswordAction(fixture.page, proposedPassword),
      { message: "Owned credential revocation check failed" },
    );
    assert.equal(fixture.observed.clicked, 0);
    assert.equal(fixture.observed.requests, 0);
  }
  const valid = new URLSearchParams({
    "password-new": proposedPassword,
    "password-confirm": proposedPassword,
  }).toString();
  for (const body of [
    valid + "&cancel-aia=true",
    valid + "&logout-sessions=on",
    valid + "&password-new=changed",
  ])
    await assert.rejects(
      () =>
        submitRevocationPasswordAction(
          nativePasswordPage({ body }).page,
          proposedPassword,
        ),
      { message: "Owned credential revocation check failed" },
    );
});

test("both pending native observers are handled immediately when click or context fails", async () => {
  for (const rejectClick of [false, true]) {
    const fixture = nativePasswordPage({ rejectWaits: true, rejectClick });
    await assert.rejects(
      () => submitRevocationPasswordAction(fixture.page, proposedPassword),
      { message: "Owned credential revocation check failed" },
    );
    await new Promise((resolve) => setImmediate(resolve));
    assert.equal(fixture.observed.requests, 1);
    assert.equal(fixture.observed.responses, 1);
  }
});

test("forgot-password submit uses exactly one input or button inside the verified reset form", async () => {
  for (const kind of ["input", "button"]) {
    let clicked = false;
    const form = {
      locator: (selector) => ({
        count: async () =>
          selector.includes(kind + '[type="submit"]') ? 1 : 0,
        click: async () => {
          clicked = true;
        },
      }),
    };
    assert.deepEqual(await clickNativeRecoverySubmit(form), { clicked: true });
    assert.equal(clicked, true);
  }
  await assert.rejects(
    () =>
      clickNativeRecoverySubmit({
        locator: () => ({
          count: async () => 2,
          click: async () => assert.fail("Ambiguous submit"),
        }),
      }),
    { message: "Owned credential revocation check failed" },
  );
});

function recoveryPage({
  startStatus = 302,
  loginStatus = 200,
  authorization,
  loginCount = 1,
  usernameCount = 1,
  passwordCount = 1,
  forgotCount = 1,
  forgotTarget,
  resetCount = 1,
  resetTarget,
  kind = "input",
  body,
  nativeStatus = 200,
  nativeErrors = 0,
  changed = false,
  rejectWaits = false,
  rejectClick = false,
} = {}) {
  const origin = "http://localhost:13000",
    issuer = "http://localhost:18080",
    base = issuer + "/realms/fincopilot-dev";
  const recipient = "private-synthetic@example.invalid",
    stages = [],
    observed = { reset: false, submitted: 0, values: {}, authorization: null };
  const target =
    resetTarget ??
    base +
      "/login-actions/reset-credentials?client_id=fincopilot-bff&tab_id=private-tab&session_code=private-code";
  const request = {
    method: () => "POST",
    url: () => target,
    postData: () => body ?? new URLSearchParams(observed.values).toString(),
  };
  const response = {
    request: () => request,
    url: () => target,
    status: () => nativeStatus,
  };
  const form = {
    count: async () => (observed.reset ? resetCount : 0),
    getAttribute: async () => target,
    locator: (selector) => ({
      count: async () => (selector.includes(kind + '[type="submit"]') ? 1 : 0),
      click: async () => {
        if (rejectClick) throw Error("private-click");
        observed.submitted++;
      },
    }),
  };
  const page = {
    goto: async (value) => {
      observed.authorization = value;
      return { status: () => loginStatus };
    },
    locator: (selector) => {
      if (selector === "#kc-form-login")
        return { count: async () => loginCount };
      if (selector === "#kc-reset-password-form") return form;
      if (selector.startsWith("a[href"))
        return {
          count: async () => forgotCount,
          getAttribute: async () =>
            forgotTarget ??
            base +
              "/login-actions/reset-credentials?client_id=fincopilot-bff&tab_id=private-tab",
          click: async () => {
            observed.reset = true;
          },
        };
      if (selector === "#input-error-username, #kc-error-message")
        return { count: async () => nativeErrors };
      return {
        count: async () =>
          selector === "#username"
            ? observed.reset
              ? 1
              : usernameCount
            : selector === "#password"
              ? passwordCount
              : 0,
        fill: async (value) => {
          observed.values[selector.slice(1)] = value;
        },
        inputValue: async () =>
          changed ? "changed" : observed.values[selector.slice(1)],
      };
    },
    waitForRequest: async (predicate) => {
      if (rejectWaits) throw Error("private-request");
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      if (rejectWaits) throw Error("private-response");
      assert.equal(predicate(response), true);
      return response;
    },
  };
  const context = {
    request: {
      get: async (url, options) => {
        assert.equal(url, origin + "/api/auth/login");
        assert.equal(options.maxRedirects, 0);
        return {
          status: () => startStatus,
          headers: () => ({
            location:
              authorization ??
              base +
                "/protocol/openid-connect/auth?client_id=fincopilot-bff&redirect_uri=" +
                encodeURIComponent(origin + "/api/auth/callback") +
                "&response_type=code&scope=openid%20email&state=private-state&nonce=private-nonce&code_challenge=private-pkce&code_challenge_method=S256",
          }),
        };
      },
    },
  };
  return {
    page,
    context,
    origin,
    issuer,
    recipient,
    stage: (value) => stages.push(value),
    stages,
    observed,
  };
}

test("genuine forgot preparation preserves BFF state and submits the private recipient through both themes", async () => {
  for (const options of [
    { kind: "input" },
    { kind: "button", usernameCount: 0 },
  ]) {
    const fixture = recoveryPage(options);
    assert.deepEqual(await prepareNativeForgotPassword(fixture), {
      submitted: true,
      native_status: 200,
    });
    const authorization = new URL(fixture.observed.authorization);
    assert.equal(authorization.searchParams.get("prompt"), "login");
    assert.equal(authorization.searchParams.get("max_age"), "0");
    assert.equal(authorization.searchParams.get("state"), "private-state");
    assert.equal(fixture.observed.submitted, 1);
    assert.equal(
      fixture.stages.at(-1),
      "credential recovery native HTTP200 errors=0",
    );
    for (const privateValue of [
      fixture.recipient,
      "private-state",
      "private-tab",
      "private-code",
    ])
      assert.equal(fixture.stages.join(" ").includes(privateValue), false);
  }
});

test("unexpected BFF/issuer HTTP and invalid original authorization have exact closed diagnostic stages", async () => {
  for (const [options, stage] of [
    [{ startStatus: 200 }, "credential recovery BFF start HTTP200"],
    [{ startStatus: 503 }, "credential recovery BFF start HTTP503"],
    [
      { authorization: "https://foreign.invalid/private" },
      "credential recovery original authorization validation",
    ],
    [{ loginStatus: 400 }, "credential recovery issuer login HTTP400"],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.stages.at(-1), stage);
    assert.equal(fixture.observed.submitted, 0);
  }
});

test("missing login or forgot links, foreign recovery URL and reset form/action do not cause arbitrary navigation", async () => {
  for (const [options, phase] of [
    [
      { loginCount: 0 },
      "credential recovery login counts form=0 username=1 password=1 forgot=1",
    ],
    [
      { forgotCount: 0 },
      "credential recovery login counts form=1 username=1 password=1 forgot=0",
    ],
    [
      { forgotCount: 2 },
      "credential recovery login counts form=1 username=1 password=1 forgot=multiple",
    ],
    [
      { forgotTarget: "https://foreign.invalid/private" },
      "credential recovery forgot URL validation",
    ],
    [{ resetCount: 0 }, "credential recovery reset form count=0"],
    [
      { resetTarget: "https://foreign.invalid/private" },
      "credential recovery reset action validation",
    ],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.stages.at(-1), phase);
    assert.equal(fixture.observed.submitted, 0);
  }
});

test("recovery fill mismatch and modified or duplicate native username cannot count as a request", async () => {
  const changed = recoveryPage({ changed: true });
  await assert.rejects(() => prepareNativeForgotPassword(changed), {
    message: "Owned credential revocation check failed",
  });
  assert.equal(changed.stages.at(-1), "credential recovery fill username");
  assert.equal(changed.observed.submitted, 0);
  for (const body of [
    "username=changed",
    "username=private-synthetic%40example.invalid&username=changed",
  ]) {
    const fixture = recoveryPage({ body });
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(
      fixture.stages.at(-1),
      "credential recovery native POST validation",
    );
  }
});

test("actual native recovery errors and teardown retain a safe failed stage without unhandled waits", async () => {
  for (const [options, phase] of [
    [{ nativeStatus: 500 }, "credential recovery native HTTP500 errors=0"],
    [{ nativeErrors: 1 }, "credential recovery native HTTP200 errors=1"],
    [
      { rejectWaits: true, rejectClick: true },
      "credential recovery native submit",
    ],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.stages.at(-1), phase);
    await new Promise((resolve) => setImmediate(resolve));
  }
});
