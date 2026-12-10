import { expect, it, vi } from "vitest";
import { sessionFetch } from "@/lib/session-fetch";

it("keeps reads behind one mutation without replaying or modifying requests", async () => {
  let complete!: (response: Response) => void;
  const fetcher = vi.fn((input: RequestInfo | URL) =>
    input === "/command"
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : Promise.resolve(new Response("{}")),
  );
  vi.stubGlobal("fetch", fetcher);
  const command = sessionFetch("/command", {
    method: "POST",
    body: "synthetic",
  });
  await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
  const read = sessionFetch("/verification");
  await Promise.resolve();
  expect(fetcher).toHaveBeenCalledTimes(1);
  complete(new Response("{}"));
  await Promise.all([command, read]);
  expect(fetcher.mock.calls.map(([input]) => input)).toEqual([
    "/command",
    "/verification",
  ]);
  expect(fetcher.mock.calls[0]).toEqual([
    "/command",
    { method: "POST", body: "synthetic" },
  ]);
});

it("cancels a queued write without sending it or letting later reads overtake the active request", async () => {
  let complete!: (response: Response) => void;
  const fetcher = vi.fn((input: RequestInfo | URL) =>
    input === "/active"
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : Promise.resolve(new Response("{}")),
  );
  vi.stubGlobal("fetch", fetcher);
  const active = sessionFetch("/active");
  await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
  const abort = new AbortController();
  const queued = sessionFetch("/must-not-write", {
    method: "POST",
    signal: abort.signal,
  });
  const rejected = expect(queued).rejects.toMatchObject({ name: "AbortError" });
  const after = sessionFetch("/after");
  abort.abort();
  await rejected;
  expect(fetcher).toHaveBeenCalledTimes(1);
  complete(new Response("{}"));
  await Promise.all([active, after]);
  expect(fetcher.mock.calls.map(([input]) => input)).toEqual([
    "/active",
    "/after",
  ]);
});

it("releases an aborted scope even when a delayed transport ignores cancellation", async () => {
  let complete!: (response: Response) => void;
  const fetcher = vi.fn((input: RequestInfo | URL) =>
    input === "/old-scope"
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : Promise.resolve(new Response("{}")),
  );
  vi.stubGlobal("fetch", fetcher);
  const abort = new AbortController();
  const old = sessionFetch("/old-scope", { signal: abort.signal });
  const rejected = expect(old).rejects.toMatchObject({ name: "AbortError" });
  await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
  abort.abort();
  await rejected;
  expect((await sessionFetch("/new-scope")).status).toBe(200);
  complete(new Response("{}"));
  expect(fetcher).toHaveBeenCalledTimes(2);
});

it("returns failures once and allows the next independently authorized request", async () => {
  const fetcher = vi.fn(async () => new Response("{}", { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  expect((await sessionFetch("/command", { method: "POST" })).status).toBe(503);
  expect((await sessionFetch("/next")).status).toBe(503);
  expect(fetcher).toHaveBeenCalledTimes(2);
});

it("holds the slot through the response body while preserving it for the caller", async () => {
  let finish!: () => void;
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(new TextEncoder().encode("synthetic"));
      finish = () => controller.close();
    },
  });
  const fetcher = vi.fn(
    async (input: RequestInfo | URL) =>
      new Response(input === "/stream" ? body : "next"),
  );
  vi.stubGlobal("fetch", fetcher);
  const first = sessionFetch("/stream");
  await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
  const second = sessionFetch("/next");
  await Promise.resolve();
  expect(fetcher).toHaveBeenCalledTimes(1);
  finish();
  expect(await (await first).text()).toBe("synthetic");
  expect(await (await second).text()).toBe("next");
  expect(fetcher).toHaveBeenCalledTimes(2);
});

it("prioritizes verification ahead of queued calculations without interrupting an active write", async () => {
  let complete!: (response: Response) => void;
  const fetcher = vi.fn((input: RequestInfo | URL) =>
    input === "/active-write"
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : Promise.resolve(new Response("{}")),
  );
  vi.stubGlobal("fetch", fetcher);
  const write = sessionFetch("/active-write", { method: "POST" });
  await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
  const calculation = sessionFetch("/calculation");
  const verification = sessionFetch("/verification", undefined, true);
  await Promise.resolve();
  expect(fetcher).toHaveBeenCalledTimes(1);
  complete(new Response("{}"));
  await Promise.all([write, calculation, verification]);
  expect(fetcher.mock.calls.map(([input]) => input)).toEqual([
    "/active-write",
    "/verification",
    "/calculation",
  ]);
});
