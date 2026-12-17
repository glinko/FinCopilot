import { createApiClient, type components } from "@fincopilot/api-client";
import { sessionFetch } from "@/lib/session-fetch";

type Schema = components["schemas"];
export type IncidentChange = Schema["IncidentChange"];
export type Queue = Schema["IncidentQueue"];
export type Status = Schema["TechnicalStatus"];

async function connect(signal: AbortSignal, expected?: string) {
  const transport = {
    baseUrl: window.location.origin,
    fetch: (request: Request) => sessionFetch(request),
  };
  const options = { signal, cache: "no-store" as const };
  const { data } = await createApiClient(transport).GET(
    "/api/auth/session",
    options,
  );
  if (!data) throw new Error("session");
  const key = data.user.id + "/" + data.session_generation;
  if (expected && expected !== key) throw new Error("changed");
  const client = createApiClient({
    ...transport,
    headers: { "X-Session-Generation": data.session_generation },
  });
  return { client, key, options, csrf: data.csrf_token };
}

type Panel<T> = T | "denied" | "unavailable";

async function read<T>(
  request: Promise<{ response: Response; data?: T }>,
): Promise<Panel<T>> {
  const result = await request.catch(() => null);
  if (!result) return "unavailable";
  const status = result.response.status;
  if (status === 409 || status === 401) throw new Error("changed");
  if (status === 404 || status === 403) return "denied";
  return result.data ?? "unavailable";
}

export async function snapshot(
  signal: AbortSignal,
  expected?: string,
  target?: string,
) {
  const { client, key, options } = await connect(signal, expected);
  const status = await read(client.GET("/api/v1/operations/status", options));
  const queue = await read(client.GET("/api/v1/operations/incidents", options));
  if (
    typeof queue !== "string" &&
    queue.items.some((entry) => entry.code !== "restore_review")
  )
    throw new Error("scope");
  const tenant =
    target && typeof status === "object"
      ? await read(
          client.GET("/api/v1/operations/tenant", {
            ...options,
            params: { query: { tenant_id: target } },
          }),
        )
      : null;
  await connect(signal, key);
  return { status, queue, key, tenant, target };
}

export type Snapshot = Awaited<ReturnType<typeof snapshot>>;

export async function submitIncident(
  signal: AbortSignal,
  key: string,
  change: IncidentChange,
) {
  if (change.code !== "restore_review" || change.tenant_id !== null)
    throw new Error("scope");
  const { client, csrf } = await connect(signal, key);
  const { response, data } = await client.POST("/api/v1/operations/incidents", {
    signal,
    headers: { "X-CSRF-Token": csrf },
    body: change,
  });
  if (response.status === 409) throw new Error("conflict");
  if (
    response.status === 404 ||
    response.status === 403 ||
    response.status === 401
  )
    throw new Error("denied");
  if (
    !data ||
    data.code !== "restore_review" ||
    data.revision <= change.expected_revision
  )
    throw new Error("unconfirmed");
}
