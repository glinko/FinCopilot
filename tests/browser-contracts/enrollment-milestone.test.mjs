import assert from "node:assert/strict";
import fs from "node:fs";
import { syncBuiltinESMExports } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import vm from "node:vm";
import { enrollmentEvidence } from "../../apps/web/tests/customer-enrollment.mjs";
import {
  validateEnrollmentMilestone,
  writeEnrollmentMilestone,
} from "../../apps/web/tests/enrollment-milestone.mjs";

const error = { message: "Owned enrollment milestone unavailable" };
const native = {
  skip:
    process.platform !== "linux"
      ? "Actual Linux O_NOFOLLOW/owner/mode/procfd required"
      : false,
};
const proof = () =>
  enrollmentEvidence(
    Object.fromEntries(
      [
        "closed_denied",
        "open_customer_join",
        "invitation_captured",
        "capture_alone_unenrolled",
        "invitation_prefetch_unconsumed",
        "approval_requires_customer_confirmation",
        "exactly_once_workspace",
        "customer_admin_denied",
        "existing_member_not_rejoined",
        "browser_get_without_origin",
        "financial_isolation",
        "fixture_cleanup",
      ].map((name) => [name, true]),
    ),
  );

function directory() {
  const path = fs.mkdtempSync(
    join(tmpdir(), "fincopilot-enrollment-milestone-"),
  );
  fs.chmodSync(path, 0o700);
  return path;
}

test("milestone accepts only the exact completed enrollment proof and copies its closed primitives", () => {
  const value = proof(),
    safe = validateEnrollmentMilestone(value);
  assert.deepEqual(safe, value);
  assert.notEqual(safe, value);
  assert.equal(Object.keys(safe).length, 16);
  assert.equal(safe.automatic_financial_grants, 0);
  assert.equal(safe.external_delivery_verified, false);
});

test("every incomplete, coerced, missing, extra or secret field is rejected without its value", () => {
  for (const [name, expected] of Object.entries(proof())) {
    const missing = proof();
    delete missing[name];
    assert.throws(() => validateEnrollmentMilestone(missing), error);
    for (const value of [
      null,
      undefined,
      "private-contact@example.invalid",
      true,
      false,
      1,
      -0,
    ]) {
      if (Object.is(value, expected)) continue;
      assert.throws(
        () => validateEnrollmentMilestone({ ...proof(), [name]: value }),
        error,
      );
    }
  }
  for (const [name, value] of [
    ["subject", "private-subject"],
    ["recipient", "private-contact@example.invalid"],
    ["token", "private-token"],
    ["invitation_url", "https://private.invalid/action"],
    ["tenant_id", "private-tenant"],
    ["error", "private-provider-error"],
  ]) {
    assert.throws(
      () => validateEnrollmentMilestone({ ...proof(), [name]: value }),
      error,
    );
  }
  for (const value of [
    null,
    [],
    "private-value",
    1,
    Object.create({ ...proof() }),
  ])
    assert.throws(() => validateEnrollmentMilestone(value), error);
});

test("non-enumerable, symbol and accessor extras cannot hide private state or execute getters", () => {
  let accessed = 0;
  for (const value of [
    Object.defineProperty(proof(), "private", { value: "private-token" }),
    Object.assign(proof(), { [Symbol("private")]: "private-token" }),
    Object.defineProperty(proof(), "scope", {
      get() {
        accessed++;
        throw new Error("private-token");
      },
      enumerable: true,
    }),
  ])
    assert.throws(() => validateEnrollmentMilestone(value), error);
  assert.equal(accessed, 0);
});

test(
  "actual private file is exclusive, owned0600 and contains only bounded closed JSON",
  native,
  () => {
    const parent = directory(),
      path = join(parent, "customer-enrollment.json");
    try {
      assert.equal(writeEnrollmentMilestone(path, proof()), undefined);
      const stat = fs.lstatSync(path),
        bytes = fs.readFileSync(path);
      assert.equal(stat.mode & 0o777, 0o600);
      assert.equal(stat.uid, process.getuid());
      assert.equal(stat.nlink, 1);
      assert.equal(stat.isSymbolicLink(), false);
      assert(bytes.length > 0 && bytes.length <= 16384);
      assert.deepEqual(JSON.parse(bytes.toString()), proof());
      assert.throws(() => writeEnrollmentMilestone(path, proof()), error);
      assert.deepEqual(fs.readFileSync(path), bytes);
    } finally {
      fs.rmSync(parent, { recursive: true, force: true });
    }
  },
);

test(
  "full-write loop survives actual short writes and syncs both file and owned parent",
  native,
  (t) => {
    const parent = directory(),
      path = join(parent, "customer-enrollment.json");
    const originalWrite = fs.writeSync,
      originalSync = fs.fsyncSync;
    let writes = 0;
    const synced = [];
    const write = t.mock.method(
      fs,
      "writeSync",
      (fd, buffer, offset, length) => {
        writes++;
        return originalWrite(fd, buffer, offset, Math.min(length, 11));
      },
    );
    const sync = t.mock.method(fs, "fsyncSync", (fd) => {
      synced.push(fs.fstatSync(fd).isDirectory() ? "directory" : "file");
      return originalSync(fd);
    });
    syncBuiltinESMExports();
    try {
      writeEnrollmentMilestone(path, proof());
      assert(writes > 1);
      assert.deepEqual(synced, ["file", "directory"]);
      assert.deepEqual(JSON.parse(fs.readFileSync(path, "utf8")), proof());
    } finally {
      write.mock.restore();
      sync.mock.restore();
      syncBuiltinESMExports();
      fs.rmSync(parent, { recursive: true, force: true });
    }
  },
);

test(
  "unsafe parent modes, symlink, missing path and wrong owner fail without an artifact",
  native,
  (t) => {
    const root = directory(),
      parent = join(root, "private"),
      path = join(parent, "customer-enrollment.json");
    try {
      fs.mkdirSync(parent, { mode: 0o700 });
      for (const mode of [0o755, 0o750, 0o777]) {
        fs.chmodSync(parent, mode);
        assert.throws(() => writeEnrollmentMilestone(path, proof()), error);
        assert.equal(fs.existsSync(path), false);
      }
      fs.chmodSync(parent, 0o700);
      const link = join(root, "linked");
      fs.symlinkSync(parent, link);
      assert.throws(
        () =>
          writeEnrollmentMilestone(
            join(link, "customer-enrollment.json"),
            proof(),
          ),
        error,
      );
      assert.throws(
        () =>
          writeEnrollmentMilestone(
            join(root, "missing", "customer-enrollment.json"),
            proof(),
          ),
        error,
      );
      const uid = process.getuid();
      const fakeUid = t.mock.method(process, "getuid", () => uid + 1);
      try {
        assert.throws(() => writeEnrollmentMilestone(path, proof()), error);
      } finally {
        fakeUid.mock.restore();
      }
      assert.equal(fs.existsSync(path), false);
    } finally {
      fs.rmSync(root, { recursive: true, force: true });
    }
  },
);

test(
  "existing files, hardlinks and symlinks are never overwritten",
  native,
  () => {
    const parent = directory(),
      path = join(parent, "customer-enrollment.json"),
      target = join(parent, "sentinel");
    const bytes = Buffer.from("unchanged-private-sentinel");
    try {
      fs.writeFileSync(target, bytes, { mode: 0o600 });
      for (const kind of ["file", "symlink", "hardlink"]) {
        if (kind === "file") fs.writeFileSync(path, bytes, { mode: 0o600 });
        if (kind === "symlink") fs.symlinkSync(target, path);
        if (kind === "hardlink") fs.linkSync(target, path);
        assert.throws(() => writeEnrollmentMilestone(path, proof()), error);
        assert.deepEqual(fs.readFileSync(path), bytes);
        assert.deepEqual(fs.readFileSync(target), bytes);
        fs.unlinkSync(path);
      }
    } finally {
      fs.rmSync(parent, { recursive: true, force: true });
    }
  },
);

test("unsafe destinations and invalid proof cannot create any file", () => {
  const parent = directory();
  try {
    for (const path of [
      null,
      1,
      "customer-enrollment.json",
      join(parent, "foreign.json"),
      join(parent, "private", "..", "customer-enrollment.json") +
        "/../customer-enrollment.json",
    ])
      assert.throws(() => writeEnrollmentMilestone(path, proof()), error);
    assert.throws(
      () =>
        writeEnrollmentMilestone(join(parent, "customer-enrollment.json"), {
          ...proof(),
          token: "private-token",
        }),
      error,
    );
    assert.deepEqual(fs.readdirSync(parent), []);
  } finally {
    fs.rmSync(parent, { recursive: true, force: true });
  }
});

test(
  "non-Linux runtime fails closed rather than ignoring native custody requirements",
  { skip: process.platform === "linux" },
  () => {
    const parent = directory();
    try {
      assert.throws(
        () =>
          writeEnrollmentMilestone(
            join(parent, "customer-enrollment.json"),
            proof(),
          ),
        error,
      );
      assert.deepEqual(fs.readdirSync(parent), []);
    } finally {
      fs.rmSync(parent, { recursive: true, force: true });
    }
  },
);

test("actual parent callback writes only after enrollment resolves; rejection and later failure stay failures", async () => {
  const source = fs.readFileSync(
    new URL("../../apps/web/tests/tenant-identity.mjs", import.meta.url),
    "utf8",
  );
  const start = source.indexOf(
    "onVerifiedCustomer: async (customer, actorHandle) => {",
  );
  const end = source.indexOf(
    "\n              },\n            }\n          : {})",
    start,
  );
  assert(start > 0 && end > start);
  const callback =
    source.slice(start + "onVerifiedCustomer: ".length, end) + "\n}";
  for (const accepted of [true, false]) {
    let resolve, reject;
    const pending = new Promise((yes, no) => {
      resolve = yes;
      reject = no;
    });
    const writes = [];
    const sandbox = {
      context() {},
      api() {},
      session() {},
      origin: "http://localhost:13000",
      issuer: "http://localhost:18080",
      input: { enrollment_evidence_path: "/private/customer-enrollment.json" },
      customerEnrollmentEvidence: undefined,
      verifyCustomerEnrollment: async () => pending,
      writeEnrollmentMilestone: (...args) => writes.push(args),
    };
    const run = vm.runInNewContext("(" + callback + ")", sandbox);
    const result = run({}, "private-owned-actor");
    assert.equal(writes.length, 0);
    if (accepted) {
      const evidence = proof();
      resolve(evidence);
      await result;
      assert.deepEqual(writes, [
        [sandbox.input.enrollment_evidence_path, evidence],
      ]);
      await assert.rejects(
        async () => {
          throw new Error("Later recovery failed");
        },
        { message: "Later recovery failed" },
      );
      assert.equal(writes.length, 1);
    } else {
      reject(new Error("Enrollment failed"));
      await assert.rejects(result, { message: "Enrollment failed" });
      assert.equal(writes.length, 0);
    }
  }
});
