// Closed evidence only. A later recovery failure must retain its own failure.
import {
  closeSync,
  constants,
  fstatSync,
  fsyncSync,
  lstatSync,
  openSync,
  writeSync,
} from "node:fs";
import { basename, dirname, isAbsolute, join, resolve } from "node:path";
import { enrollmentEvidence } from "./customer-enrollment.mjs";

const failure = () => new Error("Owned enrollment milestone unavailable");
function check(value) {
  if (!value) throw failure();
}

export function validateEnrollmentMilestone(value) {
  try {
    check(
      value !== null &&
        typeof value === "object" &&
        !Array.isArray(value) &&
        [Object.prototype, null].includes(Object.getPrototypeOf(value)),
    );
    const fields = Object.getOwnPropertyDescriptors(value);
    check(
      Reflect.ownKeys(value).every(
        (name) =>
          typeof name === "string" &&
          fields[name].enumerable &&
          Object.hasOwn(fields[name], "value"),
      ),
    );
    const metadata = new Set([
      "passed",
      "scope",
      "automatic_financial_grants",
      "external_delivery_verified",
    ]);
    const proof = Object.fromEntries(
      Object.entries(fields)
        .filter(([name]) => !metadata.has(name))
        .map(([name, field]) => [name, field.value]),
    );
    const safe = enrollmentEvidence(proof);
    check(
      Object.keys(fields).length === Object.keys(safe).length &&
        Object.entries(safe).every(([name, expected]) =>
          Object.is(fields[name]?.value, expected),
        ),
    );
    return safe;
  } catch {
    throw failure();
  }
}

export function writeEnrollmentMilestone(path, evidence) {
  let parentFd, fd;
  try {
    const safe = validateEnrollmentMilestone(evidence);
    check(
      process.platform === "linux" &&
        typeof process.getuid === "function" &&
        typeof constants.O_NOFOLLOW === "number" &&
        typeof constants.O_DIRECTORY === "number" &&
        typeof path === "string" &&
        isAbsolute(path) &&
        path === resolve(path) &&
        basename(path) === "customer-enrollment.json",
    );
    const parentPath = dirname(path),
      uid = process.getuid(),
      original = lstatSync(parentPath);
    const ownedParent = (stat) =>
      stat.isDirectory() &&
      !stat.isSymbolicLink() &&
      stat.uid === uid &&
      (stat.mode & 0o777) === 0o700 &&
      stat.dev === original.dev &&
      stat.ino === original.ino;
    check(ownedParent(original));
    parentFd = openSync(
      parentPath,
      constants.O_RDONLY | constants.O_DIRECTORY | constants.O_NOFOLLOW,
    );
    check(ownedParent(fstatSync(parentFd)));
    // Anchor creation to the opened directory; a renamed parent cannot redirect it.
    const anchored = join(
      `/proc/self/fd/${parentFd}`,
      "customer-enrollment.json",
    );
    fd = openSync(
      anchored,
      constants.O_WRONLY |
        constants.O_CREAT |
        constants.O_EXCL |
        constants.O_NOFOLLOW,
      0o600,
    );
    const initial = fstatSync(fd);
    const ownedFile = (stat) =>
      stat.isFile() &&
      !stat.isSymbolicLink() &&
      stat.uid === uid &&
      stat.nlink === 1 &&
      (stat.mode & 0o777) === 0o600 &&
      stat.dev === initial.dev &&
      stat.ino === initial.ino;
    check(ownedFile(initial) && initial.size === 0);
    const bytes = Buffer.from(JSON.stringify(safe), "utf8");
    check(bytes.length > 0 && bytes.length <= 16384);
    let offset = 0;
    while (offset < bytes.length) {
      const written = writeSync(fd, bytes, offset, bytes.length - offset);
      check(Number.isSafeInteger(written) && written > 0);
      offset += written;
    }
    fsyncSync(fd);
    check(
      ownedParent(lstatSync(parentPath)) &&
        ownedParent(fstatSync(parentFd)) &&
        ownedFile(lstatSync(path)) &&
        ownedFile(fstatSync(fd)) &&
        fstatSync(fd).size === bytes.length,
    );
    fsyncSync(parentFd);
  } catch {
    throw failure();
  } finally {
    let closeFailed = false;
    for (const handle of [fd, parentFd]) {
      if (handle !== undefined) {
        try {
          closeSync(handle);
        } catch {
          closeFailed = true;
        }
      }
    }
    if (closeFailed) throw failure();
  }
}
