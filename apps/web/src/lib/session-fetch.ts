// Browser API transactions share a server-side session authority lock. Queue
// this tab's requests before they reserve scarce database connections. Financial
// deadlines remain absolute. Verification batches separately bound admission,
// mask content after four seconds, then retain their original network deadline.
type Job = { verification: boolean; start: () => void };
const waiting: Job[] = [];
let active: Job | null = null;
const batches = new Set<symbol>();
const admissions = new Set<() => void>();
const maskListeners = new Set<() => void>();
let masked = false;
export const getVerificationMasked = () => masked;
export function subscribeVerificationMask(listener: () => void) {
  maskListeners.add(listener);
  return () => {
    maskListeners.delete(listener);
  };
}
function setMasked(value: boolean) {
  if (masked === value) return;
  masked = value;
  for (const listener of maskListeners) listener();
}

/** A scheduling reservation, never permission or cached identity evidence.
 * Callers must release in finally, after handling denial/unavailable state.
 * Abort also releases so a transport ignoring cancellation cannot hold a tab.
 */
export function beginVerification(signal: AbortSignal) {
  signal.throwIfAborted();
  const token = Symbol();
  batches.add(token);
  let admitted = false,
    released = false;
  let resolveReady!: () => void, rejectReady!: (error: unknown) => void;
  let admissionTimer: ReturnType<typeof setTimeout> | undefined;
  const ready = new Promise<void>((resolve, reject) => {
    resolveReady = resolve;
    rejectReady = reject;
  });
  const maskTimer = setTimeout(() => {
    if (!released) setMasked(true);
  }, 4000);
  const admit = () => {
    if (released || admitted || (active && !active.verification)) return;
    admitted = true;
    clearTimeout(admissionTimer);
    admissions.delete(admit);
    resolveReady();
  };
  const release = () => {
    if (released) return;
    released = true;
    clearTimeout(maskTimer);
    clearTimeout(admissionTimer);
    admissions.delete(admit);
    signal.removeEventListener("abort", abort);
    batches.delete(token);
    if (!admitted)
      rejectReady(
        signal.reason ??
          new DOMException("Verification cancelled", "AbortError"),
      );
    if (!batches.size) setMasked(false);
    drain();
  };
  const abort = () => {
    rejectReady(
      signal.reason ?? new DOMException("Verification cancelled", "AbortError"),
    );
    release();
  };
  admissions.add(admit);
  signal.addEventListener("abort", abort, { once: true });
  admissionTimer = setTimeout(() => {
    if (!admitted && !released)
      rejectReady(
        new DOMException("Verification admission unavailable", "TimeoutError"),
      );
  }, 15000);
  admit();
  if (signal.aborted) abort();
  return { ready, release };
}

function drain() {
  if (active) return;
  const index = batches.size ? waiting.findIndex((job) => job.verification) : 0;
  if (index < 0) return;
  const job = waiting.splice(index, 1)[0];
  if (!job) return;
  active = job;
  job.start();
}

function abortable<T>(
  work: Promise<T>,
  signal?: AbortSignal | null,
): Promise<T> {
  if (!signal) return work;
  return new Promise<T>((resolve, reject) => {
    const abort = () => {
      signal.removeEventListener("abort", abort);
      reject(signal.reason ?? new DOMException("Aborted", "AbortError"));
    };
    signal.addEventListener("abort", abort, { once: true });
    work.then(
      (value) => {
        signal.removeEventListener("abort", abort);
        resolve(value);
      },
      (error: unknown) => {
        signal.removeEventListener("abort", abort);
        reject(error);
      },
    );
    if (signal.aborted) abort();
  });
}

export async function sessionFetch(
  input: RequestInfo | URL,
  init?: RequestInit,
  verification = false,
): Promise<Response> {
  const request = typeof input === "object" && "signal" in input ? input : null;
  const signal = init?.signal ?? request?.signal;
  signal?.throwIfAborted();
  return new Promise<Response>((resolve, reject) => {
    const cancelQueued = () => {
      const index = waiting.indexOf(job);
      if (index >= 0) waiting.splice(index, 1);
      signal?.removeEventListener("abort", cancelQueued);
      reject(signal?.reason ?? new DOMException("Aborted", "AbortError"));
    };
    const job: Job = {
      verification,
      start: () => {
        signal?.removeEventListener("abort", cancelQueued);
        void (async () => {
          signal?.throwIfAborted();
          const response = await abortable(fetch(input, init), signal);
          // Headers are not request completion. Preserve the original Response.
          await abortable(response.clone().arrayBuffer(), signal);
          return response;
        })()
          .then(resolve, reject)
          .finally(() => {
            active = null;
            for (const admit of admissions) admit();
            drain();
          });
      },
    };
    // Verification has the original short deadline. Let it precede queued
    // calculations, while never preempting an active request or replaying a write.
    const index = verification
      ? waiting.findIndex((item) => !item.verification)
      : -1;
    if (index < 0) waiting.push(job);
    else waiting.splice(index, 0, job);
    signal?.addEventListener("abort", cancelQueued, { once: true });
    if (signal?.aborted) cancelQueued();
    drain();
  });
}
