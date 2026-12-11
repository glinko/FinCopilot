import { afterEach, expect, it, vi } from "vitest";
import {
  beginVerification,
  getVerificationMasked,
  sessionFetch,
} from "@/lib/session-fetch";
import { verificationFetch } from "@/lib/verification-fetch";

afterEach(() => vi.useRealTimers());

it("masks a blocked verification without cancelling the financial body, then reserves all metadata steps", async () => {
  vi.useFakeTimers();
  let complete!: (value: Response) => void;
  const fetcher = vi.fn((input: RequestInfo | URL) =>
    input === "/financial"
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : Promise.resolve(
          new Response("{}", {
            status: input === "/api/auth/tenant" ? 503 : 200,
          }),
        ),
  );
  vi.stubGlobal("fetch", fetcher);
  const financial = sessionFetch("/financial");
  const batch = beginVerification(new AbortController().signal);
  const later = sessionFetch("/later");
  try {
    await vi.advanceTimersByTimeAsync(4500);
    expect(getVerificationMasked()).toBe(true);
    expect(fetcher).toHaveBeenCalledTimes(1);
    complete(new Response("{}"));
    await financial;
    await batch.ready;
    expect(fetcher).toHaveBeenCalledTimes(1);
    await verificationFetch("/api/auth/session");
    // An await between steps must not let a queued financial request run.
    await Promise.resolve();
    expect(fetcher).toHaveBeenCalledTimes(2);
    const selection = await verificationFetch("/api/auth/tenant", {
      method: "POST",
    });
    expect(selection.status).toBe(503);
    expect(fetcher).toHaveBeenCalledTimes(3); // The POST is never retried.
    expect(getVerificationMasked()).toBe(true);
  } finally {
    batch.release();
    complete(new Response("{}"));
    await financial;
    await later;
  }
  expect(fetcher.mock.calls.map(([input]) => input)).toEqual([
    "/financial",
    "/api/auth/session",
    "/api/auth/tenant",
    "/later",
  ]);
  expect(getVerificationMasked()).toBe(false);
});

it("does not mask a healthy idle verification batch or admit financial work between its reads", async () => {
  const fetcher = vi.fn(
    async (input: RequestInfo | URL) =>
      new Response(JSON.stringify({ route: String(input) })),
  );
  vi.stubGlobal("fetch", fetcher);
  const batch = beginVerification(new AbortController().signal);
  const later = sessionFetch("/later");
  try {
    await batch.ready;
    expect(fetcher).not.toHaveBeenCalled();
    await verificationFetch("/first");
    await Promise.resolve();
    expect(fetcher).toHaveBeenCalledTimes(1);
    await verificationFetch("/second");
    expect(getVerificationMasked()).toBe(false);
  } finally {
    batch.release();
    await later;
  }
  expect(fetcher.mock.calls.map(([input]) => input)).toEqual([
    "/first",
    "/second",
    "/later",
  ]);
});

it("releases a cancelled queued verification without transmitting metadata or overtaking active work", async () => {
  vi.useFakeTimers();
  let complete!: (value: Response) => void;
  const fetcher = vi.fn((input: RequestInfo | URL) =>
    input === "/financial"
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : Promise.resolve(new Response("{}")),
  );
  vi.stubGlobal("fetch", fetcher);
  const financial = sessionFetch("/financial");
  const abort = new AbortController();
  const batch = beginVerification(abort.signal);
  const rejected = expect(batch.ready).rejects.toMatchObject({
    name: "AbortError",
  });
  const later = sessionFetch("/later");
  await vi.advanceTimersByTimeAsync(4001);
  expect(getVerificationMasked()).toBe(true);
  abort.abort();
  await rejected;
  expect(getVerificationMasked()).toBe(false);
  expect(fetcher).toHaveBeenCalledTimes(1);
  batch.release(); // Idempotent after automatic abort release.
  complete(new Response("{}"));
  await Promise.all([financial, later]);
  expect(fetcher.mock.calls.map(([input]) => input)).toEqual([
    "/financial",
    "/later",
  ]);
});

it("bounds admission at fifteen seconds and keeps content masked until the caller handles failure", async () => {
  vi.useFakeTimers();
  let complete!: (value: Response) => void;
  vi.stubGlobal(
    "fetch",
    vi.fn(
      () =>
        new Promise<Response>((resolve) => {
          complete = resolve;
        }),
    ),
  );
  const financial = sessionFetch("/financial");
  const batch = beginVerification(new AbortController().signal);
  const rejected = expect(batch.ready).rejects.toMatchObject({
    name: "TimeoutError",
  });
  try {
    await vi.advanceTimersByTimeAsync(15000);
    await rejected;
    expect(getVerificationMasked()).toBe(true);
  } finally {
    batch.release();
    complete(new Response("{}"));
    await financial;
  }
  expect(getVerificationMasked()).toBe(false);
});
