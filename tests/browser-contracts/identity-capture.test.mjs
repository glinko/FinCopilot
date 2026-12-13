import assert from "node:assert/strict";
import test from "node:test";
import { actionPageCategory, captureObservationEvidence, extractVerificationUrl, fillCredentialFields, followResendVerification, tamperVerificationUrl, validateCredentialSubmission, validateOwnedLoginContinuation, validateVerificationUrl } from "../../apps/web/tests/identity-capture.mjs";

const origin = "http://localhost:18080";
const path = "/realms/fincopilot-dev/login-actions/action-token";
const key = "eyJhbGciOiJSUzI1NiJ9.eyJ0eXAiOiJ2ZXJpZnktZW1haWwifQ.c2lnbmF0dXJl";
const link = origin + path + "?key=" + key + "&client_id=fincopilot-bff&tab_id=synthetic";
const mime = (body, headers = "Content-Type: text/plain; charset=UTF-8") => "From: noreply@example.invalid\r\n" + headers + "\r\n\r\n" + body + "\r\n";
const denied = value => assert.throws(() => validateVerificationUrl(value), { message: "Private identity capture check failed" });

test("credential fields must exist uniquely and retain the exact private input", async () => {
  const fields = { username: "synthetic", email: "synthetic@example.invalid", password: "private-value", "password-confirm": "private-value" };
  const page = (count = 1, changed = false) => ({ locator: selector => {
    let current = "";
    return { count: async () => count, fill: async value => { current = value; }, inputValue: async () => changed ? "changed" : current };
  } });
  await fillCredentialFields(page(), fields);
  // A normal remembered-user password-only form is an allowed genuine form.
  await fillCredentialFields(page(), { password: fields.password });
  for (const value of [page(0), page(2), page(1, true)]) {
    await assert.rejects(() => fillCredentialFields(value, fields), { message: "Private identity capture check failed" });
  }
  for (const [value, reason] of [[page(0), "missing"], [page(2), "ambiguous"], [page(1, true), "value_mismatch"]]) {
    const diagnostic = [];
    await assert.rejects(() => fillCredentialFields(value, fields, (field, why) => diagnostic.push([field, why])));
    assert.deepEqual(diagnostic, [["username", reason]]);
    assert.equal(JSON.stringify(diagnostic).includes(fields.password), false);
  }
  const diagnostic = [];
  const rejected = { locator: () => ({ count: async () => 1, fill: async () => { throw new Error("private-value"); } }) };
  await assert.rejects(() => fillCredentialFields(rejected, { password: fields.password }, (field, reason) => diagnostic.push([field, reason])), { message: "Private identity capture check failed" });
  assert.deepEqual(diagnostic, [["password", "fill_rejected"]]);
  await assert.rejects(() => fillCredentialFields(page(), { "unapproved-private-field": "private-value" }, () => assert.fail("Unapproved field leaked")), { message: "Private identity capture check failed" });
});

test("only exact uniquely submitted form credentials satisfy private preflight", () => {
  const expected = { username: "synthetic", email: "synthetic@example.invalid", password: "private+value&x", "password-confirm": "private+value&x" };
  const encoded = new URLSearchParams(expected).toString();
  assert.equal(validateCredentialSubmission(encoded, expected), undefined);
  assert.equal(validateCredentialSubmission(new URLSearchParams({ password: expected.password }).toString(), { password: expected.password }), undefined);
  for (const body of [encoded + "&password=other", encoded.replace("username=synthetic", "username=other"), new URLSearchParams({ username: expected.username }).toString(), "x".repeat(65537)]) {
    assert.throws(() => validateCredentialSubmission(body, expected), { message: "Private identity capture check failed" });
  }
});

test("only the exact canonical issuer and genuine action route are navigation targets", () => {
  assert.equal(validateVerificationUrl(link), link);
  for (const value of [
    link.replace(origin, "https://localhost:18080"), link.replace(origin, "http://127.0.0.1:18080"),
    link.replace(origin, "http://localhost:18081"), link.replace(origin, "http://other.example.invalid"),
    link.replace(origin, "http://private:secret@localhost:18080"), link + "#private", link + "\n",
    link.replace("fincopilot-dev/login-actions", "another/login-actions"),
    link.replace("action-token", "authenticate"), link.replace("/login-actions/", "/%2flogin-actions/"),
    link.replace("fincopilot-bff", "other-client"), link.replace("?key=", "?unknown="),
    link.replace(key, "invalid-jwt"),
  ]) denied(value);
});

test("duplicate, unknown, empty and control-containing query fields fail closed", () => {
  for (const value of [
    link + "&key=" + key, link + "&client_id=fincopilot-bff", link + "&return_to=https://other.invalid",
    link + "&execution=", link + "&execution=%00", link + "&execution=%20", link + "&execution=%7f",
  ]) denied(value);
});

test("bounded ordinary MIME plaintext extracts one private URL without following links", () => {
  assert.equal(extractVerificationUrl(mime("Verify:\r\n" + link)), link);
  assert.equal(extractVerificationUrl(mime("Docs https://example.invalid/help\r\n" + link)), link);
});

test("quoted printable HTML, soft line wrapping and entities retain exact URL bounds", () => {
  const html = '<a href="' + link.replaceAll("&", "&amp;") + '">Verify</a>';
  const encoded = html.replaceAll("=", "=3D").replace("client_id", "client_=\r\nid");
  assert.equal(extractVerificationUrl(mime(encoded, "Content-Type: text/html; charset=\"UTF-8\"\r\nContent-Transfer-Encoding: quoted-printable")), link);
});

test("base64 multipart alternatives deduplicate the same genuine action", () => {
  const body = "--owned\r\nContent-Type: text/plain\r\n\r\n" + link + "\r\n--owned\r\nContent-Type: text/html\r\nContent-Transfer-Encoding: base64\r\n\r\n" + Buffer.from('<a href="' + link.replaceAll("&", "&amp;") + '">Verify</a>').toString("base64") + "\r\n--owned--\r\n";
  assert.equal(extractVerificationUrl(mime(body, 'Content-Type: multipart/alternative; boundary="owned"')), link);
});

test("ambiguous genuine action links are rejected instead of choosing the first", () => {
  assert.throws(() => extractVerificationUrl(mime(link + "\r\n" + link.replace(key, key + "x"))), { message: "Private identity capture check failed" });
});

test("oversized, malformed, unrelated and invalidly encoded captures are not navigated", () => {
  for (const message of [
    "x".repeat(65537), "missing MIME header boundary", mime("No action available"),
    mime(link.replace(origin, "http://other.invalid")),
    mime("invalid=QZ", "Content-Transfer-Encoding: quoted-printable"),
    mime("%%%%", "Content-Transfer-Encoding: base64"),
    mime(link, "Content-Type: text/plain; charset=unknown"),
    mime(link, "Content-Type: text/plain\r\nContent-Type: text/html"),
    mime("--no-close\r\nContent-Type: text/plain\r\n\r\n" + link, 'Content-Type: multipart/alternative; boundary="no-close"'),
  ]) assert.throws(() => extractVerificationUrl(message), { message: "Private identity capture check failed" });
});

test("tampering changes actual signature bytes while retaining the allowed target", () => {
  const altered = tamperVerificationUrl(link);
  assert.notEqual(altered, link);
  const original = new URL(link), changed = new URL(altered);
  assert.deepEqual(changed.searchParams.get("key").split(".").slice(0, 2), original.searchParams.get("key").split(".").slice(0, 2));
  assert.notEqual(Buffer.from(changed.searchParams.get("key").split(".")[2], "base64url").toString("hex"), Buffer.from(original.searchParams.get("key").split(".")[2], "base64url").toString("hex"));
  assert.equal(validateVerificationUrl(altered), altered);
});

test("genuine continuation is restricted to fixed issuer actions and ordinary app login", () => {
  for (const value of [
    "/realms/fincopilot-dev/login-actions/authenticate?client_id=fincopilot-bff&session_code=opaque&execution=password",
    "/realms/fincopilot-dev/login-actions/restart?client_id=fincopilot-bff&tab_id=owned&client_data=opaque",
    "http://localhost:13000/api/auth/login", "http://localhost:13000/api/auth/login?mode=login&return_to=%2Ftoday",
    "http://localhost:13000/login", "http://localhost:13000/today",
  ]) assert.equal(new URL(validateOwnedLoginContinuation(value)).username, "");
  for (const value of [
    "http://localhost:13000/api/auth/callback?code=not-fabricated&state=not-fabricated",
    "http://localhost:13000/api/auth/login?mode=register", "http://localhost:13000/api/auth/login?return_to=https://other.invalid",
    "http://localhost:13000/api/auth/login?return_to=%2Ftoday&return_to=%2Ftoday",
    "http://other.invalid/realms/fincopilot-dev/login-actions/restart?client_id=fincopilot-bff",
    "http://private:secret@localhost:18080/realms/fincopilot-dev/login-actions/restart?client_id=fincopilot-bff",
    "/realms/other/login-actions/restart?client_id=fincopilot-bff",
    "/realms/fincopilot-dev/login-actions/restart?client_id=other",
    "/realms/fincopilot-dev/login-actions/authenticate?client_id=fincopilot-bff&redirect_uri=http://other.invalid",
    "/realms/fincopilot-dev/login-actions/authenticate?client_id=fincopilot-bff&client_id=fincopilot-bff",
  ]) assert.throws(() => validateOwnedLoginContinuation(value), { message: "Private identity capture check failed" });
});

test("primary diagnostics contain coarse categories instead of private URLs or bodies", () => {
  assert.equal(actionPageCategory(link, { confirmation: true }), "issuer_confirmation");
  assert.equal(actionPageCategory(link, { info: true }), "issuer_info");
  assert.equal(actionPageCategory(link, { login: true }), "issuer_login");
  assert.equal(actionPageCategory(link, { error: true }), "issuer_error");
  assert.equal(actionPageCategory("http://localhost:13000/today"), "application_today");
  assert.equal(actionPageCategory("http://localhost:13000/api/auth/callback?code=private"), "application_callback");
  assert.equal(actionPageCategory("http://other.invalid/private"), "unexpected_origin");
  const snapshot = captureObservationEvidence("verified", false, {
    primary_action_email_verified: true, primary_action_local_admission: false, primary_action_page: "issuer_info",
  }, {});
  assert.equal(snapshot.complete, false);
  assert.equal(snapshot.observations.primary_action_email_verified, true);
  assert.equal(snapshot.observations.primary_action_local_admission, false);
  assert.equal(JSON.stringify(snapshot).includes("private"), false);
});

test("resend follows bounded genuine confirmation and never labels pending info as invalidation", async () => {
  const scenario = ({ completeAfter = Infinity, confirmation = false, verified = false, error = false, messages = [], pageUrl = link } = {}) => {
    let actual = verified, clicks = 0;
    const visited = [];
    return {
      arguments: {
        link, issuer: origin,
        page: { goto: async value => { visited.push(value); }, url: () => pageUrl, locator: () => ({ count: async () => error ? 1 : 0, allTextContents: async () => messages }) },
        readState: () => ({ email_verified: actual }),
        findConfirmation: async () => !actual && confirmation ? { click: async () => { if (++clicks >= completeAfter) actual = true; } } : null,
      },
      clicks: () => clicks, visited,
    };
  };
  const confirmed = scenario({ confirmation: true, completeAfter: 1 });
  assert.equal((await followResendVerification(confirmed.arguments)).email_verified, true);
  assert.equal(confirmed.clicks(), 1);
  assert.deepEqual(confirmed.visited, [link]);
  const pending = scenario({ confirmation: true });
  await assert.rejects(() => followResendVerification(pending.arguments), { message: "Private identity capture check failed" });
  assert.equal(pending.clicks(), 2);
  await assert.rejects(() => followResendVerification(scenario().arguments), { message: "Private identity capture check failed" });
  assert.equal((await followResendVerification(scenario({ error: true }).arguments)).email_verified, false);
  assert.equal((await followResendVerification(scenario({ messages: ["Action expired. Please start again."] }).arguments)).email_verified, false);
  assert.equal((await followResendVerification(scenario({ verified: true }).arguments)).email_verified, true);
  await assert.rejects(() => followResendVerification(scenario({ error: true, pageUrl: "http://localhost:13000/login" }).arguments), { message: "Private identity capture check failed" });
});

test("parser and minimized evidence reject secret payloads without echoing them", () => {
  const privateText = "private-fixture-action-value";
  try { extractVerificationUrl(mime(privateText)); assert.fail("Expected refusal"); }
  catch (error) { assert.equal(error.message, "Private identity capture check failed"); assert.equal(error.message.includes(privateText), false); }
  assert.deepEqual(captureObservationEvidence("resend_old", false, { old_action_after_resend: "verified" }, {}), {
    probe_stage: "resend_old", complete: false, observations: { old_action_after_resend: "verified" }, transport_checks: {}, remaining_checks: {},
  });
  for (const unsafe of [
    () => captureObservationEvidence(privateText, false, {}, {}),
    () => captureObservationEvidence("cleanup", false, { action_url: privateText }, {}),
    () => captureObservationEvidence("cleanup", false, { old_action_after_resend: privateText }, {}),
    () => captureObservationEvidence("cleanup", false, {}, { raw_error: privateText }),
    () => captureObservationEvidence("remaining", false, {}, {}, { action_url: privateText }),
    () => captureObservationEvidence("remaining", false, {}, {}, { delay_bounded: privateText }),
    () => captureObservationEvidence("verified", false, { primary_action_email_verified: 1 }, {}),
    () => captureObservationEvidence("complete", true, {}, {}),
  ]) assert.throws(unsafe, { message: "Private identity capture check failed" });
  const observations = {
    capture_alone: "unverified_and_unenrolled", wrong_capture_scope: "denied", tampered_action: "rejected_without_verification",
    normal_verification: "verified_without_membership", repeat_login: "same_uuid_without_membership",
    reused_action: "already_verified_without_new_membership", resend_cooldown: "new_message_denied",
    old_action_after_resend: "verified", another_browser: "confirmation_then_verified", expired_action: "rejected_without_verification",
    primary_action_email_verified: true, primary_action_local_admission: true, primary_action_page: "application_today", primary_completion_flow: "explicit_signin",
    registration_credentials_filled: true, registration_credentials_submitted: true, password_credential_present: true, primary_signin_form: "password_only",
  };
  const transport = Object.fromEntries(["wrong_authority_denied", "smtp_wrong_password_denied", "unknown_alias_denied", "oversized_message_denied", "smtp_capture_sent", "wrong_scope_denied", "smtp_capture_roundtrip", "expired_capture_denied", "internal_only", "no_host_ports"].map(name => [name, true]));
  const remaining = Object.fromEntries(["delay_bounded", "drop_unknown_no_capture", "failure_unavailable_no_capture", "rate_limit_bounded", "unknown_bounded_no_capture", "aggregate_attempt_budget_enforced", "concurrent_issue_bounded", "guess_budget_across_connections", "production_config_rejected_before_bind", "real_mode_unavailable_without_fallback"].map(name => [name, true]));
  assert.throws(() => captureObservationEvidence("complete", true, observations, transport), { message: "Private identity capture check failed" });
  assert.throws(() => captureObservationEvidence("complete", true, observations, transport, { ...remaining, concurrent_issue_bounded: false }), { message: "Private identity capture check failed" });
  assert.throws(() => captureObservationEvidence("complete", true, { ...observations, primary_action_local_admission: false }, transport, remaining), { message: "Private identity capture check failed" });
  assert.equal(captureObservationEvidence("complete", true, observations, transport, remaining).complete, true);
  const partial = captureObservationEvidence("remaining", false, observations, transport, { delay_bounded: true });
  assert.equal(partial.complete, false);
  assert.equal(partial.observations.old_action_after_resend, "verified");
});
