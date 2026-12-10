import { afterEach, expect, it, vi } from "vitest";
import { verificationFetch } from "@/lib/verification-fetch";
afterEach(() => vi.useRealTimers());

it.each([401, 403, 404, 409, 422, 429, 500])(
  "never retries denial/conflict/status%s",
  async (status) => {
    const fetcher = vi.fn(async () => new Response("{}", { status }));
    vi.stubGlobal("fetch", fetcher);
    expect((await verificationFetch("/api/auth/session")).status).toBe(status);
    expect(fetcher).toHaveBeenCalledTimes(1);
  },
);
it("does not replay even an unavailable write", async () => {
  const fetcher = vi.fn(async () => new Response("{}", { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  expect(
    (await verificationFetch("/api/auth/tenant", { method: "POST" })).status,
  ).toBe(503);
  expect(fetcher).toHaveBeenCalledTimes(1);
});
it("does not mistake a request from another realm for a replayable GET", async () => {
  const fetcher = vi.fn(async () => new Response("{}", { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  const foreign = {
    method: "POST",
    signal: new AbortController().signal,
  } as Request;
  expect((await verificationFetch(foreign)).status).toBe(503);
  expect(fetcher).toHaveBeenCalledTimes(1);
});
it("bounds unavailable reads to three attempts without extending the caller deadline", async () => {
  vi.useFakeTimers();
  const fetcher = vi.fn(async () => new Response("{}", { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  const pending = verificationFetch("/api/auth/session");
  await vi.advanceTimersByTimeAsync(1000);
  expect((await pending).status).toBe(503);
  expect(fetcher).toHaveBeenCalledTimes(3);
});
it("aborting the verification while waiting prevents another request", async () => {
  vi.useFakeTimers();
  const fetcher = vi.fn(async () => new Response("{}", { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  const control = new AbortController();
  const pending = verificationFetch("/api/auth/session", {
    signal: control.signal,
  });
  const rejected = expect(pending).rejects.toMatchObject({
    name: "AbortError",
  });
  await vi.advanceTimersByTimeAsync(50);
  control.abort();
  await rejected;
  await vi.advanceTimersByTimeAsync(500);
  expect(fetcher).toHaveBeenCalledTimes(1);
});
