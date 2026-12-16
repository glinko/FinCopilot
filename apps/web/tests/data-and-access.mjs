const fieldLabels = {
  date: "Transaction date",
  amount_minor: "Transaction amount",
  currency: "Currency",
  currency_exponent: "Currency precision",
  merchant: "Transaction merchant",
};
const decisionKeys = [
  "workspace_ids",
  "expected_revision",
  "start",
  "end_exclusive",
  "action",
  "document_id",
  "document_version",
  "document_digest",
  "fields",
  "later_sources",
  "request_id",
];
function ensure(value) {
  if (!value) throw new Error("Human review UI verification failed");
}
function sameList(left, right) {
  return (
    Array.isArray(left) &&
    Array.isArray(right) &&
    left.length === right.length &&
    [...left].sort().every((item, index) => item === [...right].sort()[index])
  );
}

// Exercise the actual controls, then compare private native request/response in
// memory. No fabricated browser event, callback or direct acceptance writer.
export async function recordAnalysisUiDecision({
  page,
  panel,
  expected,
  workspaceLabel,
  actor,
  action,
}) {
  try {
    ensure(["accept", "refuse"].includes(action));
    const choice = panel.getByRole("region", {
      name: "Choose human review permission",
      exact: true,
    });
    const accept = choice.getByRole("button", {
      name: "Accept selected human review permission",
      exact: true,
    });
    const refuse = choice.getByRole("button", {
      name: "Refuse selected human review permission",
      exact: true,
    });
    const affirmation = choice.getByRole("checkbox", {
      name: "I accept the current human review terms for only the workspaces, dates and fields I selected.",
      exact: true,
    });
    const checkboxes = choice.getByRole("checkbox");
    ensure((await checkboxes.count()) > 0);
    for (const checkbox of await checkboxes.all())
      ensure(!(await checkbox.isChecked()));
    ensure((await accept.isDisabled()) && (await refuse.isDisabled()));
    const selected = choice.getByRole("checkbox", {
      name: workspaceLabel,
      exact: true,
    });
    ensure((await selected.count()) === 1);
    await selected.check();
    await choice
      .getByLabel("First review date", { exact: true })
      .fill(expected.start);
    await choice
      .getByLabel("End date (excluded)", { exact: true })
      .fill(expected.end_exclusive);
    for (const field of expected.fields) {
      ensure(Object.hasOwn(fieldLabels, field));
      await choice
        .getByRole("checkbox", { name: fieldLabels[field], exact: true })
        .check();
    }
    ensure(!(await affirmation.isChecked()) && (await accept.isDisabled()));
    ensure(!(await refuse.isDisabled()));
    if (action === "accept") await affirmation.check();
    const completed = page
      .waitForResponse(
        (response) =>
          new URL(response.url()).pathname ===
            "/api/v1/staff-analysis/agreement" &&
          response.request().method() === "POST",
      )
      .catch(() => null);
    await (action === "accept" ? accept : refuse).click();
    const response = await completed;
    ensure(response && response.status() === 200);
    const sent = response.request().postDataJSON();
    ensure(
      sent &&
        Object.keys(sent).length === decisionKeys.length &&
        decisionKeys.every((key) => Object.hasOwn(sent, key)),
    );
    ensure(
      typeof sent.request_id === "string" &&
        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
          sent.request_id,
        ),
    );
    ensure(
      sent.action === action &&
        sent.expected_revision === expected.expected_revision &&
        sent.later_sources === false,
    );
    for (const key of [
      "start",
      "end_exclusive",
      "document_id",
      "document_version",
      "document_digest",
    ])
      ensure(sent[key] === expected[key]);
    ensure(
      sameList(sent.workspace_ids, expected.workspace_ids) &&
        sameList(sent.fields, expected.fields),
    );
    const received = await response.json();
    ensure(
      received.customer_id === actor &&
        received.state === (action === "accept" ? "accepted" : "refused") &&
        received.revision === expected.expected_revision + 1 &&
        received.later_sources === false,
    );
    for (const key of [
      "start",
      "end_exclusive",
      "document_id",
      "document_version",
      "document_digest",
    ])
      ensure(received[key] === expected[key]);
    ensure(
      sameList(received.workspace_ids, expected.workspace_ids) &&
        sameList(received.fields, expected.fields),
    );
    return received;
  } catch {
    throw new Error("Human review UI verification failed");
  }
}

// Real isolated OIDC session, actual customer UI and public authority endpoints.
export async function verifyDataAndAccess({
  page,
  origin,
  api,
  session,
  proofs,
  tenant,
  workspace,
  require,
  stage,
}) {
  stage("P2-22 actual customer review document and explicit agreement");
  let current = await session(page);
  const document = await api(page, "/api/v1/staff-analysis/document", {
    headers: proofs(current, tenant),
  });
  require(document.status === 200 && document.data.tenant_id === tenant);
  const previous = await api(page, "/api/v1/staff-analysis/authority", {
    headers: proofs(current, tenant),
  });
  require(
    previous.status === 200 &&
      previous.data.agreement === null &&
      previous.data.source_rights === null,
  );
  const before = await api(page, "/api/v1/accounts?mode=unified", {
    headers: proofs(current, tenant),
  });
  require(before.status === 200 && before.data.length > 0);
  const owned = await api(page, "/api/v1/workspaces/" + workspace, {
    headers: proofs(current, tenant),
  });
  require(
    owned.status === 200 &&
      owned.data.id === workspace &&
      owned.data.tenant_id === tenant &&
      owned.data.role === "Owner",
  );
  const decision = {
    workspace_ids: [workspace],
    expected_revision: 0,
    start: "2025-01-01",
    end_exclusive: "2027-01-01",
    document_id: document.data.document_id,
    document_version: document.data.document_version,
    document_digest: document.data.document_digest,
    fields: [
      "date",
      "amount_minor",
      "currency",
      "currency_exponent",
      "merchant",
    ],
  };
  stage("P2-41 actual customer UI explicit refusal without acceptance");
  await page.goto(origin + "/settings/privacy");
  const panel = page.getByRole("region", {
    name: "Data and access",
    exact: true,
  });
  await panel
    .getByText(
      "No human review agreement is recorded for you in this organization. Membership does not create one.",
      { exact: true },
    )
    .waitFor();
  await panel
    .getByText("Read the current Sandbox review terms", { exact: true })
    .click();
  require((await panel.innerText()).includes(document.data.document_digest));
  const ui = {
    page,
    panel,
    expected: decision,
    workspaceLabel: `${owned.data.name} · ${owned.data.type}`,
    actor: current.user.id,
  };
  const refused = await recordAnalysisUiDecision({ ...ui, action: "refuse" });
  await panel
    .getByText("Human review permission: Refused", { exact: true })
    .waitFor();
  await page.reload();
  await panel
    .getByText("Human review permission: Refused", { exact: true })
    .waitFor();
  current = await session(page);
  const freshRefusal = await api(page, "/api/v1/staff-analysis/authority", {
    headers: proofs(current, tenant),
  });
  require(
    freshRefusal.status === 200 &&
      freshRefusal.data.agreement.state === "refused" &&
      freshRefusal.data.agreement.revision === refused.revision &&
      freshRefusal.data.source_rights === null,
  );
  stage(
    "P2-41 actual customer UI affirmative scoped acceptance after fresh refusal read",
  );
  const accepted = await recordAnalysisUiDecision({
    ...ui,
    expected: { ...decision, expected_revision: refused.revision },
    action: "accept",
  });
  await panel
    .getByText("Human review permission: Accepted", { exact: true })
    .waitFor();
  current = await session(page);
  const freshAcceptance = await api(page, "/api/v1/staff-analysis/authority", {
    headers: proofs(current, tenant),
  });
  require(
    freshAcceptance.status === 200 &&
      freshAcceptance.data.agreement.state === "accepted" &&
      freshAcceptance.data.agreement.revision === accepted.revision &&
      freshAcceptance.data.source_rights === null,
  );
  const rights = await api(page, "/api/v1/staff-analysis/source-rights", {
    method: "POST",
    headers: { ...proofs(current, tenant), "Content-Type": "application/json" },
    body: JSON.stringify({
      workspace_ids: [workspace],
      expected_revision: 0,
      active: true,
      start: decision.start,
      end_exclusive: decision.end_exclusive,
      request_id: crypto.randomUUID(),
    }),
  });
  require(rights.status === 200 && rights.data.active === true);
  stage("P2-22 actual customer access transparency and mobile layout");
  await page.goto(origin + "/settings/privacy");
  await panel
    .getByText("Human review permission: Accepted", { exact: true })
    .waitFor();
  const button = panel.getByRole("button", {
    name: "Withdraw human review permission",
    exact: true,
  });
  require(await button.isDisabled());
  await panel
    .getByText("Read the current Sandbox review terms", { exact: true })
    .click();
  require((await panel.innerText()).includes(document.data.document_digest));
  require(
    (await panel.innerText()).includes(
      "Synthetic Mock source review rights: Recorded as active",
    ),
  );
  require((await panel.innerText()).includes("Global identity"));
  for (const width of [390, 320, 1440]) {
    await page.setViewportSize({ width, height: 950 });
    require(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
  }
  stage("P2-22 actual confirmed customer withdrawal and retained Owner access");
  await panel
    .getByRole("checkbox", {
      name: "I confirm withdrawal of my human review permission in this organization.",
      exact: true,
    })
    .check();
  const completed = page
    .waitForResponse(
      (r) =>
        new URL(r.url()).pathname === "/api/v1/staff-analysis/agreement" &&
        r.request().method() === "POST",
    )
    .catch(() => null);
  await button.click();
  const response = await completed;
  require(response !== null && response.status() === 200);
  await panel
    .getByText("Human review permission: Withdrawn", { exact: true })
    .waitFor();
  require(
    (await panel
      .getByRole("button", {
        name: "Withdraw human review permission",
        exact: true,
      })
      .count()) === 0,
  );
  current = await session(page);
  const withdrawn = await api(page, "/api/v1/staff-analysis/authority", {
    headers: proofs(current, tenant),
  });
  require(
    withdrawn.status === 200 &&
      withdrawn.data.agreement.state === "withdrawn" &&
      withdrawn.data.agreement.revision === accepted.revision + 1,
  );
  require(withdrawn.data.source_rights.active === true);
  const after = await api(page, "/api/v1/accounts?mode=unified", {
    headers: proofs(current, tenant),
  });
  require(
    after.status === 200 &&
      JSON.stringify(after.data) === JSON.stringify(before.data),
  );
  await page.reload();
  await page
    .getByRole("region", { name: "Data and access", exact: true })
    .getByText("Human review permission: Withdrawn", { exact: true })
    .waitFor();
}
