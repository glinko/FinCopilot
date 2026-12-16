import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { AnalysisPermissionChoice } from "@/components/analysis-permission-choice";
import {
  decideAnalysis,
  validAnalysisSelection,
  type AnalysisDocument,
  type AnalysisAgreement,
} from "@/lib/data-and-access";
import type { TenantScope } from "@/lib/tenant-controller";
import type { Workspace } from "@/lib/workspaces";
import { SESSION_INVALID } from "@/lib/session-events";

const scope: TenantScope = {
  actor: "11111111-1111-4111-8111-111111111111",
  tenant: "22222222-2222-4222-8222-222222222222",
  sessionGeneration: "a".repeat(64),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "synthetic",
};
const workspace: Workspace = {
  id: "33333333-3333-4333-8333-333333333333",
  tenant_id: scope.tenant,
  name: "My personal workspace",
  type: "personal",
  role: "Owner",
  version: 1,
  created_at: "2026-12-14T00:00:00Z",
};
const document: AnalysisDocument = {
  tenant_id: scope.tenant,
  document_id: "sandbox-human-review-v1",
  document_version: 1,
  document_digest: "d".repeat(64),
  content: "Identified synthetic human review terms.",
  purpose: "customer_financial_analysis",
};
const selection = {
  workspace_ids: [workspace.id],
  fields: ["merchant"],
  start: "2026-01-01",
  end_exclusive: "2027-01-01",
};
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
function fixture(
  options: {
    post?: (body: Record<string, unknown>) => Response | Promise<Response>;
    session?: () => Response | Promise<Response>;
  } = {},
) {
  const writes: Record<string, unknown>[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    if (new URL(request.url).pathname.endsWith("/session"))
      return (
        options.session?.() ??
        json({
          user: { id: scope.actor },
          session_generation: scope.sessionGeneration,
          active_tenant: {
            tenant_id: scope.tenant,
            tenant_version: 1,
            membership_version: 1,
          },
          csrf_token: "synthetic-csrf",
        })
      );
    expect(request.method).toBe("POST");
    expect(request.headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
    expect(request.headers.get("X-Tenant-Id")).toBe(scope.tenant);
    const body = await request.json();
    writes.push(body);
    return (
      options.post?.(body) ??
      json({
        ...body,
        customer_id: scope.actor,
        account_ids: [],
        state: body.action === "accept" ? "accepted" : "refused",
        revision: Number(body.expected_revision) + 1,
        recorded_at: "2026-12-14T00:00:00Z",
      })
    );
  });
  return writes;
}
const props = () => ({
  scope,
  document,
  agreement: null,
  workspaces: [workspace],
  isCurrent: () => true,
  onRecorded: vi.fn(),
  onUnknown: vi.fn(),
});
async function selectScope() {
  const user = userEvent.setup();
  await user.click(
    screen.getByRole("checkbox", { name: /My personal workspace/ }),
  );
  fireEvent.change(screen.getByLabelText("First review date"), {
    target: { value: selection.start },
  });
  fireEvent.change(screen.getByLabelText("End date (excluded)"), {
    target: { value: selection.end_exclusive },
  });
  await user.click(
    screen.getByRole("checkbox", { name: "Transaction merchant" }),
  );
  return user;
}

it("starts with no scope or affirmation and sends no automatic decision", () => {
  const writes = fixture();
  render(<AnalysisPermissionChoice {...props()} />);
  expect(
    screen
      .getAllByRole("checkbox")
      .every((input) => !(input as HTMLInputElement).checked),
  ).toBe(true);
  expect(screen.getByLabelText("First review date")).toHaveValue("");
  expect(
    screen.getByRole("button", { name: /Accept selected/ }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", { name: /Refuse selected/ }),
  ).toBeDisabled();
  expect(writes).toEqual([]);
});

it("records refusal of explicit scope without checking acceptance or granting source rights", async () => {
  const writes = fixture(),
    hooks = props();
  render(<AnalysisPermissionChoice {...hooks} />);
  const user = await selectScope();
  expect(
    screen.getByRole("button", { name: /Accept selected/ }),
  ).toBeDisabled();
  await user.click(screen.getByRole("button", { name: /Refuse selected/ }));
  await waitFor(() => expect(hooks.onRecorded).toHaveBeenCalledOnce());
  expect(writes).toHaveLength(1);
  expect(writes[0]).toMatchObject({
    ...selection,
    action: "refuse",
    expected_revision: 0,
    document_id: document.document_id,
    document_version: 1,
    document_digest: document.document_digest,
    later_sources: false,
  });
  expect(Object.keys(writes[0]).sort()).toEqual(
    [
      "workspace_ids",
      "fields",
      "start",
      "end_exclusive",
      "action",
      "expected_revision",
      "document_id",
      "document_version",
      "document_digest",
      "later_sources",
      "request_id",
    ].sort(),
  );
});

it("requires fresh affirmation after any scope edit and uses current revision CAS", async () => {
  const writes = fixture(),
    hooks = props();
  const agreement: AnalysisAgreement = {
    ...selection,
    customer_id: scope.actor,
    account_ids: [],
    state: "withdrawn",
    revision: 9,
    document_id: document.document_id,
    document_version: 1,
    document_digest: document.document_digest,
    later_sources: false,
    recorded_at: "2026-12-14T00:00:00Z",
  };
  render(<AnalysisPermissionChoice {...hooks} agreement={agreement} />);
  const user = await selectScope();
  const affirmation = screen.getByRole("checkbox", {
    name: /I accept the current/,
  });
  await user.click(affirmation);
  await user.click(screen.getByRole("checkbox", { name: "Currency" }));
  expect(affirmation).not.toBeChecked();
  await user.click(affirmation);
  await user.click(screen.getByRole("button", { name: /Accept selected/ }));
  await waitFor(() => expect(hooks.onRecorded).toHaveBeenCalledOnce());
  expect(writes[0]).toMatchObject({
    action: "accept",
    expected_revision: 9,
    fields: ["merchant", "currency"],
  });
});

it("locks an unknown committed-or-lost response without automatic replay or raw error", async () => {
  const writes = fixture({
      post: () => {
        throw new Error("private-capability-marker");
      },
    }),
    hooks = props();
  render(<AnalysisPermissionChoice {...hooks} />);
  const user = await selectScope();
  await user.click(screen.getByRole("button", { name: /Refuse selected/ }));
  await waitFor(() => expect(hooks.onUnknown).toHaveBeenCalledOnce());
  await user.click(screen.getByRole("button", { name: /Refuse selected/ }));
  expect(writes).toHaveLength(1);
  expect(screen.queryByText(/private-capability/)).not.toBeInTheDocument();
});

it.each([false, true])(
  "invalidates protected views after refusal, including unknown outcome %s",
  async (unknown) => {
    const invalidate = vi.fn();
    window.addEventListener(SESSION_INVALID, invalidate);
    try {
      fixture(
        unknown
          ? {
              post: () => {
                throw new Error("private-marker");
              },
            }
          : {},
      );
      const decision = decideAnalysis({
        scope,
        document,
        agreement: null,
        workspaces: [workspace],
        selection,
        action: "refuse",
        signal: new AbortController().signal,
        isCurrent: () => true,
      });
      if (unknown) await expect(decision).rejects.toThrow();
      else await expect(decision).resolves.toMatchObject({ state: "refused" });
      expect(invalidate).toHaveBeenCalledOnce();
    } finally {
      window.removeEventListener(SESSION_INVALID, invalidate);
    }
  },
);

it("discards a successful response after the principal becomes stale", async () => {
  let release!: (value: Response) => void;
  let current = true;
  const waiting = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const writes = fixture({ post: () => waiting });
  const decision = decideAnalysis({
    scope,
    document,
    agreement: null,
    workspaces: [workspace],
    selection,
    action: "accept",
    signal: new AbortController().signal,
    isCurrent: () => current,
  });
  await waitFor(() => expect(writes).toHaveLength(1));
  current = false;
  release(
    json({
      ...writes[0],
      customer_id: scope.actor,
      account_ids: [],
      state: "accepted",
      revision: 1,
      recorded_at: "2026-12-14T00:00:00Z",
    }),
  );
  await expect(decision).rejects.toThrow("Access information unavailable");
});

it("aborts stale component work before posting when context changes during CSRF read", async () => {
  let release!: (value: Response) => void;
  const waiting = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const writes = fixture({ session: () => waiting }),
    hooks = props();
  const view = render(<AnalysisPermissionChoice {...hooks} />);
  const user = await selectScope();
  await user.click(screen.getByRole("button", { name: /Refuse selected/ }));
  view.unmount();
  await act(async () =>
    release(
      json({
        user: { id: scope.actor },
        session_generation: scope.sessionGeneration,
        active_tenant: {
          tenant_id: scope.tenant,
          tenant_version: 1,
          membership_version: 1,
        },
        csrf_token: "synthetic-csrf",
      }),
    ),
  );
  expect(writes).toHaveLength(0);
  expect(hooks.onRecorded).not.toHaveBeenCalled();
  expect(hooks.onUnknown).not.toHaveBeenCalled();
});

it.each([
  { ...selection, workspace_ids: ["foreign"] },
  { ...selection, workspace_ids: [workspace.id, workspace.id] },
  { ...selection, fields: ["provider_token"] },
  { ...selection, fields: ["merchant", "merchant"] },
  { ...selection, start: "2026-02-30" },
  { ...selection, end_exclusive: selection.start },
  { ...selection, end_exclusive: "2040-01-01" },
])(
  "rejects unsupported, unowned or ambiguous scope before any request: %j",
  async (bad) => {
    const fetch = vi.fn();
    vi.stubGlobal("fetch", fetch);
    expect(validAnalysisSelection(scope, [workspace], bad)).toBe(false);
    await expect(
      decideAnalysis({
        scope,
        document,
        agreement: null,
        workspaces: [workspace],
        selection: bad,
        action: "accept",
        signal: new AbortController().signal,
        isCurrent: () => true,
      }),
    ).rejects.toThrow("Access information unavailable");
    expect(fetch).not.toHaveBeenCalled();
  },
);

it.each(["customer", "scope", "document", "revision", "state"])(
  "does not accept a mismatched %s receipt",
  async (kind) => {
    fixture({
      post: (body) =>
        json({
          ...body,
          customer_id: kind === "customer" ? "foreign" : scope.actor,
          account_ids: [],
          state: kind === "state" ? "accepted" : "refused",
          revision: kind === "revision" ? 5 : 1,
          workspace_ids: kind === "scope" ? [] : body.workspace_ids,
          document_digest:
            kind === "document" ? "e".repeat(64) : body.document_digest,
          recorded_at: "2026-12-14T00:00:00Z",
        }),
    });
    await expect(
      decideAnalysis({
        scope,
        document,
        agreement: null,
        workspaces: [workspace],
        selection,
        action: "refuse",
        signal: new AbortController().signal,
        isCurrent: () => true,
      }),
    ).rejects.toThrow("Access information unavailable");
  },
);
