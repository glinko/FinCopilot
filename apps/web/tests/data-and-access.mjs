// Real isolated OIDC session and actual public authority endpoints; no mock grants.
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
  const decision = {
    workspace_ids: [workspace],
    expected_revision: 0,
    start: "2025-01-01",
    end_exclusive: "2027-01-01",
    action: "accept",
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
    later_sources: true,
    request_id: crypto.randomUUID(),
  };
  const accepted = await api(page, "/api/v1/staff-analysis/agreement", {
    method: "POST",
    headers: { ...proofs(current, tenant), "Content-Type": "application/json" },
    body: JSON.stringify(decision),
  });
  require(
    accepted.status === 200 &&
      accepted.data.state === "accepted" &&
      accepted.data.customer_id === current.user.id,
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
  const panel = page.getByRole("region", {
    name: "Data and access",
    exact: true,
  });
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
  await panel.getByRole("checkbox").check();
  const completed = page.waitForResponse(
    (r) =>
      new URL(r.url()).pathname === "/api/v1/staff-analysis/agreement" &&
      r.request().method() === "POST",
  );
  await button.click();
  require((await completed).status() === 200);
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
      withdrawn.data.agreement.revision === accepted.data.revision + 1,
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
