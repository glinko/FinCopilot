import { expect, it, vi } from "vitest";
import { readTodayAnalytics, type TodayQuery } from "@/lib/today-analytics";
import type { TenantScope } from "@/lib/tenant-controller";
import { deferred } from "./tenant-fixtures";
const http = vi.hoisted(() => ({ post: vi.fn() }));
vi.mock("@/lib/workspaces", async (original) => ({
  ...(await original<object>()),
  workspaceApi: () => ({ POST: http.post }),
  csrfHeaders: async () => ({}),
}));
const tenant = {} as TenantScope;
const query: TodayQuery = {
  view: "personal" as const,
  workspace_ids: ["aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"],
  start: "2026-12-01",
  end_exclusive: "2026-12-11",
  basis: "account_activity",
  include_pending: false,
};

it("keeps one financial read in flight instead of occupying the metadata pool with session-lock waiters", async () => {
  let active = 0,
    peak = 0,
    completed = 0;
  http.post.mockReset().mockImplementation(async () => {
    peak = Math.max(peak, ++active);
    await new Promise((resolve) => setTimeout(resolve, 2));
    active--;
    completed++;
    // Transport scheduling only; no fabricated passing finance envelope.
    return completed === 5
      ? { response: new Response("{}", { status: 404 }) }
      : { data: {}, response: new Response("{}", { status: 200 }) };
  });
  await expect(
    readTodayAnalytics(tenant, query, new AbortController().signal),
  ).rejects.toMatchObject({ status: 404 });
  expect(peak).toBe(1);
  expect(http.post).toHaveBeenCalledTimes(5);
});
it("stops the read sequence as soon as authorization is denied", async () => {
  http.post
    .mockReset()
    .mockResolvedValue({ response: new Response("{}", { status: 403 }) });
  await expect(
    readTodayAnalytics(tenant, query, new AbortController().signal),
  ).rejects.toMatchObject({ status: 403 });
  expect(http.post).toHaveBeenCalledTimes(1);
});
it("does not launch the remaining reads after an aborted reply even if transport ignores cancellation", async () => {
  const late = deferred<{ data: object; response: Response }>();
  http.post.mockReset().mockReturnValue(late.promise);
  const abort = new AbortController();
  const pending = readTodayAnalytics(tenant, query, abort.signal);
  const rejected = expect(pending).rejects.toMatchObject({
    name: "AbortError",
  });
  await vi.waitFor(() => expect(http.post).toHaveBeenCalledTimes(1));
  abort.abort();
  late.resolve({ data: {}, response: new Response("{}", { status: 200 }) });
  await rejected;
  expect(http.post).toHaveBeenCalledTimes(1);
});
