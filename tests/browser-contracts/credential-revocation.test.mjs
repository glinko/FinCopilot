import assert from "node:assert/strict";
import test from "node:test";
import { clickNativeRecoverySubmit, submitRevocationPasswordAction, validateRevocationCallback, validateRevocationEvidence, validateRevocationProbe, validateRevocationSnapshot } from "../../apps/web/tests/credential-revocation.mjs";

const callback = "http://localhost:13000/api/auth/callback?code=private-code&state=private-state&iss=http%3A%2F%2Flocalhost%3A18080%2Frealms%2Ffincopilot-dev";
const handle = "00000000-0000-4000-8000-000000000001";
const evidence = () => ({ passed: true, scope: "owned-L1-password-revocation-subset", two_independent_sso: true, old_cookies_rejected: true, old_bearers_rejected: true, old_sso_rejected: true, initiating_cookie_rejected: true, logout_unchecked: true, callback: "dropped", native_reset_status: 302, unrelated_subject_valid: true, fresh_same_identity: true, old_password_rejected: true, reset_replay_denied: true, pending: ["CR-03", "CR-04-complete", "CR-05", "CR-06", "CR-07", "CR-08", "CR-10", "CR-12-complete"] });
const denied = fn => assert.throws(fn, { message: "Owned credential revocation check failed" });

test("only the genuine fixed BFF callback with unique bounded successful fields may be dropped", () => {
  assert.equal(validateRevocationCallback(callback), callback);
  assert.equal(validateRevocationCallback(callback + "&session_state=opaque"), callback + "&session_state=opaque");
  for (const value of [callback.replace("localhost:13000", "other.invalid"), callback.replace("http:", "https:"), callback.replace("/callback?", "/logout?"), callback + "#secret", callback + "&code=other", callback + "&error=secret", callback.replace("code=private-code", "code="), callback.replace("private-state", "%00"), callback.replace("fincopilot-dev", "other"), callback.replace("http://", "http://private:secret@"), callback + "&return_to=private"]) denied(() => validateRevocationCallback(value));
});

test("callback validation never reflects private malformed input", () => {
  for (const value of ["private-secret-value", null, callback + "&code=" + "s".repeat(20000)]) {
    denied(() => validateRevocationCallback(value));
  }
});

test("private snapshot returns an opaque handle only", () => {
  assert.equal(validateRevocationSnapshot({ ok: true, credential_handle: handle }), handle);
  for (const value of [{ ok: true, credential_handle: handle, token: "private" }, { ok: true, credential_handle: "private-token" }, { ok: 1, credential_handle: handle }, { ok: true }, null]) denied(() => validateRevocationSnapshot(value));
});

test("bearer result requires exact integer status and actual subject match", () => {
  for (const status of [200, 401]) assert.equal(validateRevocationProbe({ ok: true, bearer_status: status, subject_matches: true, expiry_valid: true }, status), true);
  for (const value of [{ ok: true, bearer_status: 401, subject_matches: true, expiry_valid: false }, { ok: true, bearer_status: 401, subject_matches: true, expiry_valid: 1 }, { ok: true, bearer_status: 200, subject_matches: false, expiry_valid: true }, { ok: true, bearer_status: "401", subject_matches: true, expiry_valid: true }, { ok: true, bearer_status: 503, subject_matches: true, expiry_valid: true }, { ok: true, bearer_status: 401, subject_matches: true, expiry_valid: true, raw: "private" }, { ok: true, bearer_status: 200, subject_matches: true, expiry_valid: true }]) denied(() => validateRevocationProbe(value, 401));
});

test("closed subset evidence preserves pending native race rollback restart and contact cases", () => {
  assert.deepEqual(validateRevocationEvidence(evidence()), evidence());
  for (const callbackState of ["dropped", "not_issued"]) assert.equal(validateRevocationEvidence({ ...evidence(), callback: callbackState }).callback, callbackState);
  for (const status of [200, 302, 303]) assert.equal(validateRevocationEvidence({ ...evidence(), native_reset_status: status }).native_reset_status, status);
});

test("a missing revocation boundary or unrelated-user control cannot become a pass", () => {
  for (const name of ["old_cookies_rejected", "old_bearers_rejected", "old_sso_rejected", "initiating_cookie_rejected", "unrelated_subject_valid", "logout_unchecked", "fresh_same_identity", "old_password_rejected"]) {
    for (const value of [false, 1, "true", undefined]) denied(() => validateRevocationEvidence({ ...evidence(), [name]: value }));
  }
});

test("receipt cannot hide pending proofs or accept secret output fields", () => {
  for (const value of [{ ...evidence(), pending: [] }, { ...evidence(), scope: "all-CR01-12-passed" }, { ...evidence(), token: "private-token" }, { ...evidence(), callback: "assumed" }, { ...evidence(), native_reset_status: 500 }]) denied(() => validateRevocationEvidence(value));
});

const nativeAction = "http://localhost:18080/realms/fincopilot-dev/login-actions/required-action?client_id=fincopilot-bff&tab_id=owned&execution=UPDATE_PASSWORD";
const proposedPassword = "private-password-012345678901234567890123456789";
function nativePasswordPage({ kind = "input", submitCount = 1, body, rejectWaits = false, rejectClick = false } = {}) {
  const values = {}, observed = { clicked: 0, unchecked: false, requests: 0, responses: 0 };
  const form = { count: async () => 1, getAttribute: async () => nativeAction, locator: selector => selector.includes("logout-sessions") ? { count: async () => 1, uncheck: async () => { observed.unchecked = true; }, isChecked: async () => !observed.unchecked } : { count: async () => selector.includes(kind + '[type="submit"]') && selector.includes('[name="login"]') ? submitCount : 0, click: async () => { if (rejectClick) throw Error("private-click"); observed.clicked++; } } };
  const request = { method: () => "POST", url: () => nativeAction, postData: () => body ?? new URLSearchParams({ "password-new": values["#password-new"], "password-confirm": values["#password-confirm"] }).toString() };
  const response = { request: () => request, url: () => nativeAction, status: () => 302 };
  const page = { locator: selector => selector === "#kc-passwd-update-form" ? form : { count: async () => 1, fill: async value => { values[selector] = value; }, inputValue: async () => values[selector] }, waitForRequest: async predicate => { observed.requests++; if (rejectWaits) throw Error("private-request"); assert.equal(predicate(request), true); return request; }, waitForResponse: async predicate => { observed.responses++; if (rejectWaits) throw Error("private-response"); assert.equal(predicate(response), true); return response; } };
  return { page, observed };
}

test("native revocation password submit supports both themes and keeps logout unchecked", async () => {
  for (const kind of ["input", "button"]) {
    const fixture = nativePasswordPage({ kind });
    assert.deepEqual(await submitRevocationPasswordAction(fixture.page, proposedPassword), { submitted: true, native_status: 302 });
    assert.deepEqual(fixture.observed, { clicked: 1, unchecked: true, requests: 1, responses: 1 });
  }
});

test("ambiguous or missing primary submit, cancellation and changed private body never pass", async () => {
  for (const submitCount of [0, 2]) {
    const fixture = nativePasswordPage({ submitCount });
    await assert.rejects(() => submitRevocationPasswordAction(fixture.page, proposedPassword), { message: "Owned credential revocation check failed" });
    assert.equal(fixture.observed.clicked, 0); assert.equal(fixture.observed.requests, 0);
  }
  const valid = new URLSearchParams({ "password-new": proposedPassword, "password-confirm": proposedPassword }).toString();
  for (const body of [valid + "&cancel-aia=true", valid + "&logout-sessions=on", valid + "&password-new=changed"]) await assert.rejects(() => submitRevocationPasswordAction(nativePasswordPage({ body }).page, proposedPassword), { message: "Owned credential revocation check failed" });
});

test("both pending native observers are handled immediately when click or context fails", async () => {
  for (const rejectClick of [false, true]) {
    const fixture = nativePasswordPage({ rejectWaits: true, rejectClick });
    await assert.rejects(() => submitRevocationPasswordAction(fixture.page, proposedPassword), { message: "Owned credential revocation check failed" });
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(fixture.observed.requests, 1); assert.equal(fixture.observed.responses, 1);
  }
});

test("forgot-password submit uses exactly one input or button inside the verified reset form", async () => {
  for (const kind of ["input", "button"]) {
    let clicked = false;
    const form = { locator: selector => ({ count: async () => selector.includes(kind + '[type="submit"]') ? 1 : 0, click: async () => { clicked = true; } }) };
    assert.deepEqual(await clickNativeRecoverySubmit(form), { clicked: true }); assert.equal(clicked, true);
  }
  await assert.rejects(() => clickNativeRecoverySubmit({ locator: () => ({ count: async () => 2, click: async () => assert.fail("Ambiguous submit") }) }), { message: "Owned credential revocation check failed" });
});
