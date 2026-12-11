import { sessionFetch } from "./session-fetch";

/** A transient unavailable read is not proof that a principal or grant changed.
 * Retry only safe GETs, within the caller's existing deadline and abort signal.
 * Denials/conflicts and every write are returned immediately, without replay. */
export async function verificationFetch(
  input: RequestInfo | URL,
  init?: RequestInit,
): Promise<Response> {
  // Requests may originate in another browser realm; instanceof must not turn
  // an unrecognized POST into the default GET retry policy.
  const request = typeof input === "object" && "method" in input ? input : null;
  const method = (init?.method ?? request?.method ?? "GET").toUpperCase();
  const signal = init?.signal ?? request?.signal;
  // A tenant selection belongs to its already reserved verification batch.
  // Scheduling priority never changes the GET-only retry policy below.
  const source = request?.url ?? String(input);
  let selection = false;
  try {
    selection =
      method === "POST" &&
      new URL(source, "http://localhost").pathname === "/api/auth/tenant";
  } catch {
    /* Invalid URLs still fail at fetch, without reserved scheduling. */
  }
  for (let attempt = 0; ; attempt++) {
    signal?.throwIfAborted();
    const response = await sessionFetch(
      input,
      init,
      method === "GET" || selection,
    );
    if (method !== "GET" || response.status !== 503 || attempt === 2)
      return response;
    await response.body?.cancel();
    await new Promise<void>((resolve, reject) => {
      const abort = () => {
        clearTimeout(timer);
        signal?.removeEventListener("abort", abort);
        reject(signal?.reason ?? new DOMException("Aborted", "AbortError"));
      };
      const timer = setTimeout(
        () => {
          signal?.removeEventListener("abort", abort);
          resolve();
        },
        150 * (attempt + 1),
      );
      signal?.addEventListener("abort", abort, { once: true });
      if (signal?.aborted) abort();
    });
  }
}
