import test from "node:test";
import assert from "node:assert/strict";
import { matchesAction } from "../../apps/web/tests/identity-action-expiry.mjs";

function action(typ) {
  const url = new URL(
    "/realms/fincopilot-dev/login-actions/action-token",
    "http://localhost:18080",
  );
  url.searchParams.set("client_id", "fincopilot-bff");
  url.searchParams.set(
    "key",
    [
      "stub",
      Buffer.from(JSON.stringify({ typ })).toString("base64url"),
      "stub",
    ].join("."),
  );
  return url;
}
test("an action for another purpose cannot enter the verification flow", () => {
  for (const purpose of ["reset-credentials", "update-email"]) {
    assert.equal(matchesAction(action(purpose).href, purpose), true);
    for (const typ of [
      "verify-email",
      null,
      {},
      [purpose],
      purpose === "update-email" ? "reset-credentials" : "update-email",
    ]) {
      assert.equal(matchesAction(action(typ).href, purpose), false);
    }
  }
  assert.equal(matchesAction(action("other").href, "other"), false);
});
test("the purpose filter rejects ambiguous or foreign issuer URLs", () => {
  const link = action("update-email");
  link.hostname = "example.invalid";
  assert.equal(matchesAction(link.href, "update-email"), false);
  link.hostname = "localhost";
  link.searchParams.append("key", "second");
  assert.equal(matchesAction(link.href, "update-email"), false);
});
