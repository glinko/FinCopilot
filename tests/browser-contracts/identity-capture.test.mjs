import assert from "node:assert/strict";
import test from "node:test";
import { captureObservationEvidence, extractVerificationUrl, tamperVerificationUrl, validateVerificationUrl } from "../../apps/web/tests/identity-capture.mjs";

const origin = "http://localhost:18080";
const path = "/realms/fincopilot-dev/login-actions/action-token";
const key = "eyJhbGciOiJSUzI1NiJ9.eyJ0eXAiOiJ2ZXJpZnktZW1haWwifQ.c2lnbmF0dXJl";
const link = origin + path + "?key=" + key + "&client_id=fincopilot-bff&tab_id=synthetic";
const mime = (body, headers = "Content-Type: text/plain; charset=UTF-8") => "From: noreply@example.invalid\r\n" + headers + "\r\n\r\n" + body + "\r\n";
const denied = value => assert.throws(() => validateVerificationUrl(value), { message: "Private identity capture check failed" });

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

test("parser and minimized evidence reject secret payloads without echoing them", () => {
  const privateText = "private-fixture-action-value";
  try { extractVerificationUrl(mime(privateText)); assert.fail("Expected refusal"); }
  catch (error) { assert.equal(error.message, "Private identity capture check failed"); assert.equal(error.message.includes(privateText), false); }
  assert.deepEqual(captureObservationEvidence("resend_old", false, { old_action_after_resend: "verified" }, {}), {
    probe_stage: "resend_old", complete: false, observations: { old_action_after_resend: "verified" }, transport_checks: {},
  });
  for (const unsafe of [
    () => captureObservationEvidence(privateText, false, {}, {}),
    () => captureObservationEvidence("cleanup", false, { action_url: privateText }, {}),
    () => captureObservationEvidence("cleanup", false, { old_action_after_resend: privateText }, {}),
    () => captureObservationEvidence("cleanup", false, {}, { raw_error: privateText }),
    () => captureObservationEvidence("complete", true, {}, {}),
  ]) assert.throws(unsafe, { message: "Private identity capture check failed" });
});
