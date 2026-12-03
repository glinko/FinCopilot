import { createApiClient, type components } from "@fincopilot/api-client";

export type Metadata = components["schemas"]["ApiMetadata"];
export type PreviewResult =
  { kind: "empty"; metadata: Metadata } | { kind: "error" };

/** No auth/token storage, invented records or fallback-to-demo on request errors. */
export async function loadPreview(
  signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<PreviewResult> {
  try {
    const api = createApiClient({
      baseUrl:
        typeof window === "undefined"
          ? "http://localhost:13000"
          : window.location.origin,
      fetch: fetcher,
    });
    const { data, error } = await api.GET("/api/v1/meta", { signal });
    if (
      error ||
      !data ||
      data.api_version !== "v1" ||
      !Array.isArray(data.capabilities) ||
      !data.capabilities.includes("foundation")
    )
      return { kind: "error" };
    return { kind: "empty", metadata: data };
  } catch {
    return { kind: "error" };
  }
}
