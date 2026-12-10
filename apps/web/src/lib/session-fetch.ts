// Browser API transactions share a server-side session authority lock. Queue
// this tab's requests before they reserve scarce database connections. Waiting
// consumes the caller's original deadline; it never extends authorization.
type Job = { verification: boolean; start: () => void };
const waiting: Job[] = [];
let active = false;
function drain() {
  if (active) return;
  const job = waiting.shift();
  if (!job) return;
  active = true;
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
            active = false;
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
