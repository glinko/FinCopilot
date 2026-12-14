import assert from "node:assert/strict";
import test from "node:test";
import { validateRevocationCallback, validateRevocationEvidence, validateRevocationProbe, validateRevocationSnapshot } from "../../apps/web/tests/credential-revocation.mjs";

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
