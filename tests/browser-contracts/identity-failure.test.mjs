import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { identityFailureLine } from "../../apps/web/tests/identity-failure.mjs";

test("native failure projection is bounded and never carries error messages or private status", () => {
  const secret = "https://private.invalid/?token=never-print-credential";
  const error = new Error(secret);
  const line = identityFailureLine(
    "email lifecycle " + "x".repeat(300),
    secret,
    error,
  );
  assert.match(
    line,
    /^Tenant identity check failed at: [a-zA-Z0-9 /-]{1,240}\.$/,
  );
  assert.ok(!line.includes("never-print") && !line.includes("private.invalid"));
  assert.match(line, /last HTTP 0 error Error origin flow\.$/);
  assert.match(
    identityFailureLine(undefined, 503, {
      get name() {
        throw error;
      },
    }),
    /unavailable last HTTP 503 error Error/,
  );
});

for (const origin of ["unhandled", "uncaught"]) {
  test(`${origin} native error really exits unsuccessfully with only the current closed phase`, () => {
    const moduleUrl = new URL(
      "../../apps/web/tests/identity-failure.mjs",
      import.meta.url,
    ).href;
    const code = `
      import { installIdentityFailureGuard } from ${JSON.stringify(moduleUrl)};
      installIdentityFailureGuard({currentStage:()=> 'email lifecycle action',currentHttp:()=>401,close:async()=>{}});
      ${origin === "unhandled" ? "Promise.reject" : "setImmediate(()=>{throw"}(new Error('https://private.invalid/?code=secret-token'))${origin === "unhandled" ? ";" : "});"}
    `;
    const result = spawnSync(
      process.execPath,
      ["--input-type=module", "--eval", code],
      { encoding: "utf8", timeout: 5000 },
    );
    assert.equal(result.error, undefined);
    assert.equal(result.status, 1);
    assert.equal(result.stdout, "");
    assert.equal(
      result.stderr,
      `Tenant identity check failed at: email lifecycle action last HTTP 401 error Error origin ${origin}.`,
    );
  });
}

test("guard removal restores the caller's existing failure listener inventory", () => {
  const moduleUrl = new URL(
    "../../apps/web/tests/identity-failure.mjs",
    import.meta.url,
  ).href;
  const result = spawnSync(
    process.execPath,
    [
      "--input-type=module",
      "--eval",
      `
    import assert from 'node:assert/strict';
    import {installIdentityFailureGuard} from ${JSON.stringify(moduleUrl)};
    const before=['unhandledRejection','uncaughtException'].map(name=>process.listenerCount(name));
    const dispose=installIdentityFailureGuard({currentStage:()=>'',currentHttp:()=>0,close:async()=>{}});
    dispose();dispose();
    assert.deepEqual(['unhandledRejection','uncaughtException'].map(name=>process.listenerCount(name)),before);
  `,
    ],
    { encoding: "utf8", timeout: 5000 },
  );
  assert.equal(result.status, 0);
  assert.equal(result.stderr, "");
});
