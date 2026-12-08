import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ManualImport } from "@/components/manual-import";

const f = vi.hoisted(() => ({
  list: vi.fn(),
  create: vi.fn(),
  preview: vi.fn(),
  confirm: vi.fn(),
  workspace: "source",
}));
const tenantScope = {
  tenant: "tenant",
  actor: "actor",
  tenantVersion: 1,
  membershipVersion: 1,
  sessionGeneration: "a".repeat(64),
};
const isCurrent = () => true;
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope,
    status: "ready",
    scope: {
      tenant_id: "tenant",
      mode: "workspace",
      workspace_ids: [f.workspace],
    },
    isCurrent,
  }),
}));
vi.mock("@/lib/manual-import", () => ({
  manualAccounts: f.list,
  createManual: f.create,
  previewManual: f.preview,
  confirmManual: f.confirm,
}));
const account = {
  id: "manual",
  tenant_id: "tenant",
  source_workspace_id: "source",
  name: "My manual source",
  currency: "USD",
  provider: "manual",
};
const csv = "date,description,amount\n2026-12-01,Store,-90071992547409.93\n";
const preview = (duplicate = false) => ({
  tenant_id: "tenant",
  account,
  digest: "a".repeat(64),
  rows: [
    {
      row: 1,
      date: "2026-12-01",
      amount_minor: "-9007199254740993",
      currency: "USD",
      description: "Store",
      has_source_id: false,
      already_imported: false,
      possible_duplicates: duplicate ? ["existing"] : [],
      repeated_in_file: false,
    },
  ],
  issues: [],
  requires_acknowledgment: duplicate ? [1] : [],
  source_kind: "manual_csv",
});

beforeEach(() => {
  vi.resetAllMocks();
  f.workspace = "source";
  f.list.mockResolvedValue([account]);
  f.preview.mockResolvedValue(preview());
  f.confirm.mockResolvedValue({ created: 1, unchanged: 0 });
});

async function draft() {
  const user = userEvent.setup();
  await screen.findByRole("option", { name: "My manual source (USD)" });
  await user.selectOptions(
    screen.getByLabelText("Amount sign convention"),
    "debit_negative",
  );
  await user.click(screen.getByLabelText("CSV draft"));
  await user.paste(csv);
  return user;
}

function csvFile(bytes: Uint8Array) {
  const buffer = Uint8Array.from(bytes).buffer;
  const file = new File([buffer], "synthetic.csv", { type: "text/csv" });
  // jsdom File lacks Blob.arrayBuffer; emulate only the browser byte-read API.
  // The component's actual fatal UTF-8 decoder is exercised on these bytes.
  if (!file.arrayBuffer)
    Object.defineProperty(file, "arrayBuffer", {
      value: async () => buffer.slice(0),
    });
  return file;
}

it("rejects invalid UTF-8 without replacing merchant bytes or calling the API", async () => {
  render(<ManualImport />);
  await screen.findByRole("option", { name: "My manual source (USD)" });
  const prefix = new TextEncoder().encode(
      "date,description,amount\n2026-12-01,",
    ),
    suffix = new TextEncoder().encode(",-1.00\n");
  const bytes = new Uint8Array([...prefix, 0xc3, 0x28, ...suffix]);
  const user = userEvent.setup();
  await user.upload(screen.getByLabelText("CSV file"), csvFile(bytes));
  expect(
    await screen.findByText(
      "The CSV file could not be read. No upload was stored.",
    ),
  ).toBeVisible();
  expect(screen.getByLabelText("CSV draft")).toHaveValue("");
  expect(f.preview).not.toHaveBeenCalled();
  expect(f.confirm).not.toHaveBeenCalled();
});

it("preserves valid UTF-8 file content exactly through preview mapping", async () => {
  render(<ManualImport />);
  await screen.findByRole("option", { name: "My manual source (USD)" });
  const content = "date,description,amount\n2026-12-01,Synthetic café,-1.00\n";
  const user = userEvent.setup();
  await user.upload(
    screen.getByLabelText("CSV file"),
    csvFile(new TextEncoder().encode(content)),
  );
  await waitFor(() =>
    expect(screen.getByLabelText("CSV draft")).toHaveValue(content),
  );
  await user.selectOptions(
    screen.getByLabelText("Amount sign convention"),
    "debit_negative",
  );
  await user.click(screen.getByRole("button", { name: "Preview CSV" }));
  await waitFor(() => expect(f.preview).toHaveBeenCalledOnce());
  expect(f.preview.mock.calls[0][1]).toMatchObject({
    csv_text: content,
    mapping: { sign: "debit_negative", description_column: "description" },
  });
});

it("creates only an explicitly selected manual account without inventing ownership", async () => {
  f.create.mockResolvedValue({
    ...account,
    id: "new-manual",
    name: "Local credit card",
    currency: "EUR",
  });
  render(<ManualImport />);
  await screen.findByRole("option", { name: "My manual source (USD)" });
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Account name"), "Local credit card");
  await user.selectOptions(screen.getByLabelText("Account currency"), "EUR");
  await user.selectOptions(
    screen.getByLabelText("Account type"),
    "credit_card",
  );
  await user.click(
    screen.getByRole("button", { name: "Create manual account" }),
  );
  await screen.findByText(/Manual source created/);
  expect(f.create.mock.calls[0][1]).toMatchObject({
    workspace_id: "source",
    name: "Local credit card",
    currency: "EUR",
    account_type: "credit_card",
    ownership: "unknown",
    usage: "unknown",
  });
});

it.each(["resolve", "reject"])(
  "keeps a newly created source when the initial account read settles late (%s)",
  async (outcome) => {
    let resolve!: (rows: (typeof account)[]) => void;
    let reject!: (error: Error) => void;
    f.list.mockReturnValue(
      new Promise((yes, no) => {
        resolve = yes;
        reject = no;
      }),
    );
    f.create.mockResolvedValue({
      ...account,
      id: "new-manual",
      name: "New source",
    });
    render(<ManualImport />);
    await waitFor(() => expect(f.list).toHaveBeenCalledOnce());
    const user = userEvent.setup();
    await user.type(screen.getByLabelText("Account name"), "New source");
    await user.click(
      screen.getByRole("button", { name: "Create manual account" }),
    );
    await screen.findByText(/Manual source created/);
    expect(screen.getByLabelText("Manual account")).toHaveValue("new-manual");
    await act(async () => {
      if (outcome === "resolve") resolve([account]);
      else reject(new Error("Synthetic delayed list failure"));
    });
    expect(screen.getByLabelText("Manual account")).toHaveValue("new-manual");
    expect(
      screen.getByRole("option", { name: "New source (USD)" }),
    ).toBeVisible();
    expect(screen.getByText(/Manual source created/)).toBeVisible();
    expect(f.preview).not.toHaveBeenCalled();
    expect(f.confirm).not.toHaveBeenCalled();
  },
);

it("previews exact money and requires a second explicit confirmation", async () => {
  render(<ManualImport />);
  const user = await draft();
  await user.click(screen.getByRole("button", { name: "Preview CSV" }));
  expect(await screen.findByText("−90071992547409.93 USD")).toBeVisible();
  expect(f.confirm).not.toHaveBeenCalled();
  await user.click(screen.getByRole("button", { name: "Confirm import" }));
  expect(
    await screen.findByText(/Import confirmed: 1 new transactions/),
  ).toBeVisible();
  expect(screen.getByLabelText("CSV draft")).toHaveValue("");
  expect(f.confirm.mock.calls[0][1]).toMatchObject({
    csv_text: csv,
    confirmed: true,
    acknowledged_rows: [],
  });
});

it("keeps uncertain duplicates separate only after explicit review", async () => {
  f.preview.mockResolvedValue(preview(true));
  render(<ManualImport />);
  const user = await draft();
  await user.click(screen.getByRole("button", { name: "Preview CSV" }));
  expect(await screen.findByText(/Possible duplicate/)).toBeVisible();
  expect(screen.getByRole("button", { name: "Confirm import" })).toBeDisabled();
  await user.click(screen.getByRole("checkbox"));
  await user.click(screen.getByRole("button", { name: "Confirm import" }));
  await waitFor(() => expect(f.confirm).toHaveBeenCalledOnce());
  expect(f.confirm.mock.calls[0][1].acknowledged_rows).toEqual([1]);
});

it("cancels a memory-only draft without importing or retaining the CSV", async () => {
  render(<ManualImport />);
  const user = await draft();
  await user.click(
    screen.getByRole("button", { name: "Cancel and clear draft" }),
  );
  expect(screen.getByLabelText("CSV draft")).toHaveValue("");
  expect(f.preview).not.toHaveBeenCalled();
  expect(f.confirm).not.toHaveBeenCalled();
  expect(
    screen.getByText("Draft cleared. No temporary upload was stored."),
  ).toBeVisible();
});

it("preserves the confirmation request identity after an ambiguous failure", async () => {
  f.confirm.mockRejectedValueOnce(new Error("unconfirmed"));
  render(<ManualImport />);
  const user = await draft();
  await user.click(screen.getByRole("button", { name: "Preview CSV" }));
  await screen.findByRole("button", { name: "Confirm import" });
  await user.click(screen.getByRole("button", { name: "Confirm import" }));
  await screen.findByText(/Import is unconfirmed/);
  expect(screen.getByLabelText("CSV draft")).toHaveValue(csv);
  await user.click(screen.getByRole("button", { name: "Confirm import" }));
  await waitFor(() => expect(f.confirm).toHaveBeenCalledTimes(2));
  expect(f.confirm.mock.calls[0][1].request_id).toEqual(
    f.confirm.mock.calls[1][1].request_id,
  );
});

it("clears context-bound drafts and ignores late preview responses on workspace change", async () => {
  let resolve!: (value: ReturnType<typeof preview>) => void;
  f.preview.mockImplementation(
    () =>
      new Promise((done) => {
        resolve = done;
      }),
  );
  const view = render(<ManualImport />);
  const user = await draft();
  await user.click(screen.getByRole("button", { name: "Preview CSV" }));
  f.workspace = "other";
  view.rerender(<ManualImport />);
  await act(async () => resolve(preview()));
  expect(screen.getByLabelText("CSV draft")).toHaveValue("");
  expect(
    screen.queryByRole("region", { name: "Import preview" }),
  ).not.toBeInTheDocument();
  expect(f.confirm).not.toHaveBeenCalled();
});
