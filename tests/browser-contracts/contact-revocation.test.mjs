import assert from "node:assert/strict";
import test from "node:test";
import {
  nextContactCapture,
  requireContactFixtureReceipt,
  verifyContactRace,
  submitNativeContactAction,
  fillContactStepup,
  checkContactStepupPost,
  updateEmailAuthorization,
  validateContactEvidence,
  validateContactIdentity,
  validateNoticeReceipt,
} from "../../apps/web/tests/contact-revocation.mjs";

const issuer = "http://localhost:18080/realms/fincopilot-dev";
const authorization =
  issuer +
  "/protocol/openid-connect/auth?client_id=fincopilot-bff&redirect_uri=" +
  encodeURIComponent("http://localhost:13000/api/auth/callback") +
  "&response_type=code&scope=openid%20email&state=owned-state&nonce=owned-nonce&code_challenge=owned-challenge&code_challenge_method=S256";
const formAction =
  issuer +
  "/login-actions/required-action?execution=UPDATE_EMAIL&client_id=fincopilot-bff&tab_id=owned";
const recipient = "owned-" + "1".repeat(32) + "@example.invalid";
const error = { message: "Owned contact revocation check failed" };
const booleans = [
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
const proof = () => ({
  passed: true,
  scope: "owned-L1-contact-revocation-subset",
  ...Object.fromEntries(booleans.map((name) => [name, true])),
  callback: "not_issued",
  native_submit_status: 200,
  old_contact_notice: "verified_old_contact_notice",
  memberships: 0,
  pending: [
    "CR-03-complete",
    "CR-04-complete",
    "CR-05",
    "CR-06",
    "CR-07",
    "CR-08",
    "CR-10",
    "CR-12-complete",
  ],
});

test("stepup preserves server-issued state/PKCE and requests only the supported native email action", () => {
  const result = new URL(updateEmailAuthorization(authorization));
  const original = new URL(authorization);
  assert.equal(result.searchParams.get("scope"), "openid email");
  for (const key of [
    "state",
    "nonce",
    "code_challenge",
    "code_challenge_method",
    "client_id",
    "redirect_uri",
  ])
    assert.equal(result.searchParams.get(key), original.searchParams.get(key));
  assert.equal(result.searchParams.get("prompt"), "login");
  assert.equal(result.searchParams.get("max_age"), "0");
  assert.equal(result.searchParams.get("kc_action"), "UPDATE_EMAIL");
});

test("foreign destinations, duplicate parameters and another action cannot be relabeled email stepup", () => {
  for (const value of [
    authorization.replace("localhost:18080", "foreign.invalid"),
    authorization + "&kc_action=UPDATE_PASSWORD",
    authorization + "&prompt=none",
    authorization + "&max_age=600",
    authorization + "&state=other",
    authorization + "&redirect_uri=https://foreign.invalid",
    authorization + "#private",
  ])
    assert.throws(() => updateEmailAuthorization(value), error);
});

test("fresh contact proof requires all exact booleans and the genuine zero-membership count", () => {
  const current = {
    ok: true,
    subject_matches: true,
    local_id_matches: true,
    contact_matches: true,
    verified: true,
    memberships: 0,
  };
  assert.equal(validateContactIdentity(current), true);
  for (const changed of [
    { contact_matches: false },
    { verified: 1 },
    { memberships: 1 },
    { email: recipient },
    { token: "private" },
    { local_id_matches: null },
  ])
    assert.throws(
      () => validateContactIdentity({ ...current, ...changed }),
      error,
    );
});

function page({
  count = 1,
  target = formAction,
  returnedEmail,
  body,
  logoutCount = 1,
  checked = false,
  status = 200,
} = {}) {
  const observed = { clicks: 0, unchecks: 0, value: "" };
  const email = {
    count: async () => 1,
    fill: async (value) => {
      observed.value = value;
    },
    inputValue: async () => returnedEmail ?? observed.value,
  };
  const form = {
    count: async () => count,
    getAttribute: async () => target,
    locator: (selector) => {
      if (selector === 'input[name="email"]') return email;
      if (selector === 'input[name="logout-sessions"]')
        return {
          count: async () => logoutCount,
          uncheck: async () => {
            observed.unchecks++;
          },
          isChecked: async () => checked,
        };
      return {
        count: async () => 1,
        click: async () => {
          observed.clicks++;
        },
      };
    },
  };
  const request = {
    method: () => "POST",
    url: () => target,
    headers: () => ({ "content-type": "application/x-www-form-urlencoded" }),
    postData: () =>
      body ?? new URLSearchParams({ email: observed.value }).toString(),
  };
  return {
    observed,
    page: {
      locator: () => form,
      waitForRequest: async (predicate) => {
        assert.equal(predicate(request), true);
        return request;
      },
      waitForResponse: async (predicate) => {
        const value = {
          request: () => request,
          url: () => target,
          status: () => status,
        };
        assert.equal(predicate(value), true);
        return value;
      },
    },
  };
}

test("native email POST proves exact replacement and unchecked logout, not completed verification", async () => {
  const candidate = page();
  assert.deepEqual(await submitNativeContactAction(candidate.page, recipient), {
    submitted: true,
    native_status: 200,
  });
  assert.equal(candidate.observed.value, recipient);
  assert.equal(candidate.observed.unchecks, 1);
  assert.equal(candidate.observed.clicks, 1);
});

test("ambiguous/foreign/modified forms or mandatory-logout ambiguity cannot be submitted", async () => {
  for (const options of [
    { count: 2 },
    { target: "https://foreign.invalid/action" },
    { target: formAction.replace("UPDATE_EMAIL", "UPDATE_PASSWORD") },
    { target: formAction.replace("UPDATE_EMAIL", "VERIFY_EMAIL") },
    { target: formAction.replace("execution=UPDATE_EMAIL&", "") },
    { target: formAction + "&execution=UPDATE_EMAIL" },
    { returnedEmail: "changed@example.invalid" },
    { logoutCount: 0 },
    { checked: true },
  ]) {
    const candidate = page(options);
    await assert.rejects(
      () => submitNativeContactAction(candidate.page, recipient),
      error,
    );
    assert.equal(candidate.observed.clicks, 0);
  }
});

test("duplicate or changed POST fields and issuer errors never become a successful submission", async () => {
  for (const options of [
    {
      body:
        new URLSearchParams({ email: recipient }).toString() + "&email=other",
    },
    {
      body: new URLSearchParams({
        email: recipient,
        "logout-sessions": "on",
      }).toString(),
    },
    {
      body: new URLSearchParams({
        email: recipient,
        "cancel-aia": "true",
      }).toString(),
    },
    { body: "email=other" },
    { status: 500 },
  ])
    await assert.rejects(
      () => submitNativeContactAction(page(options).page, recipient),
      error,
    );
});

test("captured delivery alone, failed closure and unrelated-subject damage cannot complete evidence", () => {
  for (const key of booleans) {
    for (const value of [false, 1, null])
      assert.throws(
        () => validateContactEvidence({ ...proof(), [key]: value }),
        error,
      );
  }
  for (const change of [
    { pending: [] },
    { old_contact_notice: "delivered" },
    { memberships: 1 },
    { recipient },
    { invitation_token: "private" },
  ])
    assert.throws(
      () => validateContactEvidence({ ...proof(), ...change }),
      error,
    );
});

test("old-contact observation rejects mail content, identifiers and delivery claims", () => {
  for (const notice of ["not_observed", "captured_unclassified"]) {
    assert.throws(() => validateNoticeReceipt({ ok: true, notice }), error);
    assert.throws(
      () => validateContactEvidence({ ...proof(), old_contact_notice: notice }),
      error,
    );
  }
  {
    const notice = "verified_old_contact_notice";
    const receipt = { ok: true, notice };
    assert.equal(validateNoticeReceipt(receipt), notice);
    for (const extra of [
      { notice: "delivered" },
      { ok: 1 },
      { content: "private" },
      { recipient },
      { request_id: "private" },
    ])
      assert.throws(
        () => validateNoticeReceipt({ ...receipt, ...extra }),
        error,
      );
  }
});

test("contact evidence remains a closed subset and never invents a notice or remaining CR success", () => {
  const value = validateContactEvidence(proof());
  assert.equal(value.old_contact_notice, "verified_old_contact_notice");
  assert.equal(value.scope, "owned-L1-contact-revocation-subset");
  assert.equal(value.pending.includes("CR-12-complete"), true);
  assert.equal(value.pending.includes("CR-05"), true);
  assert.equal(JSON.stringify(value).includes(recipient), false);
});

test("stepup accepts only an editable actor or its exact visible readonly identity", async () => {
  const actor = { recipient, username: "owned-user" };
  const fixture = ({
    editable = 0,
    pinned = 1,
    identity = recipient,
    readonly = "",
    visible = true,
  } = {}) => ({
    locator: (key) => {
      let v;
      return {
        count: async () =>
          key === "#username"
            ? editable
            : key === "#kc-attempted-username"
              ? pinned
              : 1,
        isVisible: async () => visible,
        getAttribute: async () => readonly,
        fill: async (value) => {
          v = value;
        },
        inputValue: async () =>
          key === "#kc-attempted-username" ? identity : v,
      };
    },
  });
  for (const identity of [recipient, actor.username])
    assert.equal(
      await fillContactStepup(fixture({ identity }), actor, "test"),
      "pinned",
    );
  assert.equal(
    await fillContactStepup(fixture({ editable: 1, pinned: 0 }), actor, "test"),
    "editable",
  );
  for (const bad of [
    { editable: 1 },
    { pinned: 0 },
    { pinned: 2 },
    { visible: false },
    { identity: "other" },
    { readonly: null },
  ]) {
    await assert.rejects(
      () => fillContactStepup(fixture(bad), actor, "test"),
      error,
    );
  }
});
test("submitted stepup must bind the expected actor and one exact password", () => {
  for (const mode of ["pinned", "editable"]) {
    const body = new URLSearchParams({ password: "test" });
    if (mode === "editable") body.set("username", recipient);
    checkContactStepupPost(body, mode, recipient, "test");
    for (const name of ["password", "username"]) {
      const altered = new URLSearchParams(body);
      altered.append(name, "other");
      assert.throws(
        () => checkContactStepupPost(altered, mode, recipient, "test"),
        error,
      );
    }
    body.delete("password");
    assert.throws(
      () => checkContactStepupPost(body, mode, recipient, "test"),
      error,
    );
  }
});

test("rollback retry reads only the one new capture following the consumed action", () => {
  const a = "11111111-1111-4111-8111-111111111111";
  const b = "22222222-2222-4222-8222-222222222222";
  assert.equal(nextContactCapture([], []), null);
  assert.equal(nextContactCapture([a], []), a);
  assert.equal(nextContactCapture([a], [a]), null);
  assert.equal(nextContactCapture([a, b], [a]), b);
  for (const [ids, consumed] of [
    [[a, a], [a]],
    [[a, b], []],
    [[b, a], [a]],
    [[], [a]],
    [
      [a, b],
      [a, b],
    ],
    [[a, "private"], [a]],
    [null, []],
    [[a], null],
  ])
    assert.throws(() => nextContactCapture(ids, consumed), error);
});

test("contact fixture receipts require exact positive evidence without private data", () => {
  requireContactFixtureReceipt({ ok: true });
  for (const value of [
    null,
    {},
    { ok: 1 },
    { ok: false },
    { ok: true, recipient },
  ])
    assert.throws(() => requireContactFixtureReceipt(value), error);
});

function race({
  authStatus = 302,
  protectedStatus = 200,
  exchangeStatus = 401,
  sessionStatus = 401,
  locationCount = 1,
  redirect,
  wrongState = false,
  loginHtml = '<form id="kc-form-login">',
  sessionCookie = false,
  confirmFails = false,
} = {}) {
  const state = "1".repeat(64);
  const auth = authorization
    .replace("owned-state", state)
    .replace("owned-nonce", "2".repeat(64))
    .replace("owned-challenge", "3".repeat(43));
  const callback =
    "http://localhost:13000/api/auth/callback?state=" +
    (wrongState ? "4".repeat(64) : state) +
    "&code=private&iss=" +
    encodeURIComponent(issuer);
  const seen = [],
    stages = [];
  const clone = {
    cookies: async () => (sessionCookie ? [{ name: "fc_session" }] : []),
    request: {
      get: async (url, options) => {
        assert.equal(options.maxRedirects, 0);
        if (url === auth) {
          seen.push("authorize");
          return {
            status: () => authStatus,
            url: () => auth,
            headersArray: () =>
              Array.from({ length: locationCount }, () => ({
                name: "Location",
                value: redirect ?? callback,
              })),
            text: async () => loginHtml,
          };
        }
        if (url === callback) {
          seen.push("exchange");
          return { status: () => exchangeStatus };
        }
        assert.equal(url, "http://localhost:13000/api/auth/session");
        seen.push("session");
        return { status: () => sessionStatus };
      },
    },
  };
  return {
    seen,
    stages,
    run: () =>
      verifyContactRace({
        clone,
        authorization: auth,
        stage: (value) => stages.push(value),
        confirm: async () => {
          await Promise.resolve();
          seen.push("confirmation");
          if (confirmFails) throw new Error("private");
        },
        protectedRead: async () => {
          seen.push("protected");
          return protectedStatus;
        },
      }),
  };
}

test("concurrent SSO exchanges the captured code only after confirmation and checks the resulting session", async () => {
  const pending = race();
  await pending.run();
  assert.deepEqual(pending.seen, [
    "authorize",
    "protected",
    "confirmation",
    "exchange",
    "session",
  ]);
  const denied = race({ authStatus: 200, protectedStatus: 401 });
  await denied.run();
  assert.deepEqual(denied.seen, [
    "authorize",
    "protected",
    "confirmation",
    "session",
  ]);
});

test("racing SSO rejects surviving access, ambiguous login, unavailable service or failed confirmation", async () => {
  for (const options of [
    { exchangeStatus: 302 },
    { exchangeStatus: 503 },
    { sessionStatus: 200 },
    { sessionCookie: true },
    { authStatus: 200, loginHtml: "private" },
    { authStatus: 500 },
    { protectedStatus: 503 },
    { locationCount: 2 },
    { locationCount: 0 },
    { wrongState: true },
    { confirmFails: true },
  ])
    await assert.rejects(race(options).run, error);
});

test("racing SSO recognizes only the owned issuer email action and never follows it", async () => {
  for (const redirect of [
    formAction,
    formAction.replace("http://localhost:18080", ""),
  ]) {
    const pending = race({ redirect, authStatus: 303 });
    await pending.run();
    assert.deepEqual(pending.seen, [
      "authorize",
      "protected",
      "confirmation",
      "session",
    ]);
    assert.ok(
      pending.stages.includes(
        "contact revocation race issuer required action validation",
      ),
    );
  }
  for (const redirect of [
    formAction.replace("localhost", "foreign.invalid"),
    formAction.replace("fincopilot-dev", "foreign"),
    formAction.replace("required-action", "authenticate"),
    formAction.replace("UPDATE_EMAIL", "UPDATE_PASSWORD"),
    formAction.replace("UPDATE_EMAIL", "VERIFY_EMAIL"),
    formAction.replace("execution=UPDATE_EMAIL&", ""),
    formAction.replace("&tab_id=owned", ""),
    formAction.replace("fincopilot-bff", "another-client"),
    formAction + "&execution=UPDATE_EMAIL",
    formAction + "&code=private",
    formAction + "#private",
  ]) {
    const invalid = race({ redirect });
    await assert.rejects(invalid.run, error);
    assert.equal(invalid.seen.includes("session"), false);
  }
  for (const options of [
    { sessionCookie: true },
    { sessionStatus: 200 },
    { locationCount: 2 },
  ])
    await assert.rejects(race({ redirect: formAction, ...options }).run, error);
});

test("race diagnostics identify the failing stage without disclosing private material", async () => {
  for (const [options, expected] of [
    [{ exchangeStatus: 503 }, "callback exchange HTTP503"],
    [{ wrongState: true }, "callback validation"],
    [{ confirmFails: true }, "confirmation failed"],
    [{ protectedStatus: "private" }, "protected read unexpected status"],
    [{ sessionStatus: 200 }, "session probe HTTP200"],
    [
      { redirect: formAction + "&code=private" },
      "issuer required action validation",
    ],
  ]) {
    const probe = race(options);
    await assert.rejects(probe.run, error);
    assert.equal(probe.stages.at(-1), "contact revocation race " + expected);
    assert.doesNotMatch(
      probe.stages.join(" "),
      /private|localhost|owned|https?:|[?=&]/,
    );
  }
});
