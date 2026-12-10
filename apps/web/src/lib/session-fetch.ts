// Browser API transactions share a server-side session authority lock. Queue
// this tab's requests before they reserve scarce database connections. Waiting
// consumes the caller's original deadline; it never extends authorization.
let tail: Promise<void> = Promise.resolve();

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
): Promise<Response> {
  const request = typeof input === "object" && "signal" in input ? input : null;
  const signal = init?.signal ?? request?.signal;
  signal?.throwIfAborted();
  const previous = tail;
  let release!: () => void;
  tail = new Promise<void>((resolve) => {
    release = resolve;
  });
  try {
    await abortable(previous, signal);
    signal?.throwIfAborted();
    const response = await abortable(fetch(input, init), signal);
    // fetch resolves at headers. Keep the slot until the bounded API body has
    // finished, so the server can release request-scoped dependencies too.
    // A clone preserves the original Response/URL and readable body for callers.
    await abortable(response.clone().arrayBuffer(), signal);
    return response;
  } finally {
    // An aborted queued request must not let later requests overtake the one
    // still running. An aborted in-flight request cannot hold a new scope hostage.
    void previous.then(release);
  }
}
