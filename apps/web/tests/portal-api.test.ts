import { expect, it, vi } from "vitest";
import { portalApi } from "@/lib/portal";
const session = (generation: string, user = "actor-a") =>
  new Response(
    JSON.stringify({
      user: { id: user },
      session_generation: generation,
      csrf_token: "csrf",
    }),
  );
const conflict = () => new Response("{}", { status: 409 });

it("refreshes a stale proof once for a same-principal GET", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(session("old"))
    .mockResolvedValueOnce(conflict())
    .mockResolvedValueOnce(session("new"))
    .mockResolvedValueOnce(new Response(JSON.stringify({ accepted: 7 })));
  vi.stubGlobal("fetch", fetch);
  expect(await portalApi("/projects/p/progress")).toEqual({ accepted: 7 });
  expect(fetch).toHaveBeenCalledTimes(4);
  expect(
    (fetch.mock.calls[3][1].headers as Headers).get("X-Session-Generation"),
  ).toBe("new");
});

it("never retries a note mutation after a conflict", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(session("old"))
    .mockResolvedValueOnce(conflict());
  vi.stubGlobal("fetch", fetch);
  await expect(
    portalApi("/projects/p/notes", { method: "POST", body: "{}" }),
  ).rejects.toThrow(/Refresh/);
  expect(fetch).toHaveBeenCalledTimes(2);
});

it("clears access and refuses a retry after the principal changes", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(session("old"))
    .mockResolvedValueOnce(conflict())
    .mockResolvedValueOnce(session("new", "actor-b"));
  vi.stubGlobal("fetch", fetch);
  const invalid = vi.fn();
  window.addEventListener("portal-access-invalid", invalid);
  try {
    await expect(portalApi("/projects/p/progress")).rejects.toThrow(
      /account changed/,
    );
    expect(invalid).toHaveBeenCalledOnce();
    expect(fetch).toHaveBeenCalledTimes(3);
  } finally {
    window.removeEventListener("portal-access-invalid", invalid);
  }
});

it("does not loop when the refreshed GET conflicts again", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(session("old"))
    .mockResolvedValueOnce(conflict())
    .mockResolvedValueOnce(session("new"))
    .mockResolvedValueOnce(conflict());
  vi.stubGlobal("fetch", fetch);
  await expect(portalApi("/projects/p/progress")).rejects.toThrow(/Refresh/);
  expect(fetch).toHaveBeenCalledTimes(4);
});
