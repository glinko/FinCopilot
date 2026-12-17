import { createApiClient, type components } from "@fincopilot/api-client";
import { sessionFetch } from "@/lib/session-fetch";
import { contrast } from "@/lib/tenants";

type Schema = components["schemas"];
export type Configuration = Schema["PublicationConfiguration"];
export type Snapshot = Schema["ConfigurationSnapshot"];
type Change = Schema["ConfigurationChange"];
export type Command =
  | {
      action: "save" | "preview";
      snapshot: Snapshot;
      reason: "branding" | "policy";
    }
  | { action: "publish"; reason: "branding" | "policy" }
  | { action: "restore"; reason: "recovery"; restore_revision: number };
export type Source = { identity: string; value: Configuration };
export const organization = /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i;
const path = "/api/v1/platform-management/tenants/{tenant_id}/configuration";
export class Unavailable extends Error {
  constructor(readonly status: number) {
    super("Settings unavailable");
  }
}

export function validate(value: Snapshot) {
  const b = value.brand;
  if (
    !b.display_name.trim() ||
    b.display_name.length > 100 ||
    /[<>\p{C}]/u.test(b.display_name)
  )
    return "Enter a display name without markup or control characters.";
  if (
    ![b.accent_color, b.canvas_color, b.text_color].every((c) =>
      /^#[a-f0-9]{6}$/i.test(c),
    )
  )
    return "Use six hexadecimal digits after # for each color.";
  if (
    contrast(b.accent_color, b.canvas_color) < 4.5 ||
    contrast(b.text_color, b.canvas_color) < 4.5
  )
    return "Choose text and accent colors with at least 4.5 to 1 contrast against the page.";
  if (
    b.logo_asset !== "orbit" ||
    b.logo_revision !== 1 ||
    b.privacy_path !== "/privacy" ||
    b.terms_path !== "/terms" ||
    b.support_path !== "/support" ||
    b.allowed_methods.length !== 1 ||
    b.allowed_methods[0] !== "username_password"
  )
    return "This entry uses an unsupported asset or sign-in method.";
  return "";
}

async function connect(signal: AbortSignal, identity?: string) {
  const transport = {
    baseUrl: window.location.origin,
    fetch: (req: Request) => sessionFetch(req),
  };
  const { data, response } = await createApiClient(transport).GET(
    "/api/auth/session",
    { cache: "no-store", signal },
  );
  if (!data?.user.id || !data.session_generation || !data.csrf_token)
    throw new Unavailable(response.status);
  const key = data.user.id + "/" + data.session_generation;
  if (identity && identity !== key) throw new Unavailable(409);
  return {
    key,
    client: createApiClient({
      ...transport,
      headers: { "X-Session-Generation": data.session_generation },
    }),
    csrf: data.csrf_token,
  };
}

export async function read(
  tenant_id: string,
  signal: AbortSignal,
  identity?: string,
): Promise<Source> {
  if (!organization.test(tenant_id)) throw new Unavailable(404);
  const { client, key } = await connect(signal, identity);
  const { data, response } = await client.GET(path, {
    params: { path: { tenant_id } },
    signal,
    cache: "no-store",
  });
  if (
    !data ||
    data.tenant_id !== tenant_id ||
    data.catalog_version !== 1 ||
    !data.proof ||
    data.documents.terms.version !== 2 ||
    data.documents.privacy.version !== 2
  )
    throw new Unavailable(response.status);
  await connect(signal, key);
  return { identity: key, value: data };
}

export async function write(
  source: Source,
  command: Command,
  signal: AbortSignal,
) {
  const { client, csrf } = await connect(signal, source.identity);
  const v = source.value;
  const body: Change = {
    ...command,
    request_id: crypto.randomUUID(),
    expected_revision: v.publication_revision,
    draft_revision: v.draft_revision,
    tenant_revision: v.tenant_revision,
    proof: v.proof,
  };
  const { data, response } = await client.POST(path, {
    params: { path: { tenant_id: v.tenant_id } },
    body,
    headers: { "X-CSRF-Token": csrf },
    signal,
  });
  if (!data) throw new Unavailable(response.status);
  const current = await read(v.tenant_id, signal, source.identity);
  const next = current.value;
  if (
    next.publication_revision !== data.revision ||
    next.draft_revision !== data.draft_revision ||
    (command.action === "preview" &&
      (next.proof !== v.proof ||
        !data.preview ||
        validate(data.preview) ||
        !data.expires_at))
  )
    throw new Unavailable(409);
  return { current, data };
}
