// Private, sequential owned-issuer evidence. This does not prove a refresh race.
const ORIGIN = "http://localhost:13000";
const ISSUER_ORIGIN = "http://localhost:18080";
const ISSUER = ISSUER_ORIGIN + "/realms/fincopilot-dev";
const CALLBACK = ORIGIN + "/api/auth/callback";
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const HEX = /^[a-f0-9]{64}$/;
const SSO = /^KEYCLOAK_(SESSION|IDENTITY)(?:_LEGACY)?$/;
const PENDING = [
  "CR-06-concurrent",
  "CR-07",
  "CR-08",
  "CR-10",
  "CR-12-complete",
];
const failure = () => new Error("Owned revocation lease check failed");
const check = (value) => {
  if (!value) throw failure();
};
const exact = (value, keys) =>
  value !== null &&
  typeof value === "object" &&
  !Array.isArray(value) &&
  Object.keys(value).sort().join(",") === [...keys].sort().join(",");
const printable = (value, max) =>
  typeof value === "string" &&
  value.length > 0 &&
  value.length <= max &&
  !/[^\x21-\x7e]/.test(value);

export function validateLeaseAuthorization(value) {
  try {
    check(printable(value, 8192));
    const url = new URL(value);
    check(
      url.origin === ISSUER_ORIGIN &&
        url.pathname ===
          "/realms/fincopilot-dev/protocol/openid-connect/auth" &&
        !url.username &&
        !url.password &&
        !url.hash,
    );
    const fields = Object.create(null);
    for (const [key, content] of url.searchParams) {
      check(!(key in fields));
      fields[key] = content;
    }
    check(
      exact(fields, [
        "client_id",
        "redirect_uri",
        "response_type",
        "scope",
        "state",
        "nonce",
        "code_challenge",
        "code_challenge_method",
      ]),
    );
    check(
      fields.client_id === "fincopilot-bff" &&
        fields.redirect_uri === CALLBACK &&
        fields.response_type === "code" &&
        fields.scope === "openid email",
    );
    check(
      HEX.test(fields.state) &&
        HEX.test(fields.nonce) &&
        /^[A-Za-z0-9_-]{43}$/.test(fields.code_challenge) &&
        fields.code_challenge_method === "S256",
    );
    return url.href;
  } catch {
    throw failure();
  }
}

export function validateLeaseCallback(value, authorization) {
  try {
    const expected = new URL(validateLeaseAuthorization(authorization));
    check(printable(value, 8192));
    const url = new URL(value);
    check(
      url.origin === ORIGIN &&
        url.pathname === "/api/auth/callback" &&
        !url.username &&
        !url.password &&
        !url.hash,
    );
    const fields = Object.create(null);
    for (const [key, content] of url.searchParams) {
      check(!(key in fields));
      fields[key] = content;
    }
    check(
      exact(fields, ["code", "state", "iss"]) ||
        exact(fields, ["code", "state", "iss", "session_state"]),
    );
    check(
      fields.iss === ISSUER &&
        fields.state === expected.searchParams.get("state") &&
        printable(fields.code, 4096),
    );
    if ("session_state" in fields) check(printable(fields.session_state, 255));
    return url.href;
  } catch {
    throw failure();
  }
}

export function validateLeaseOutcome(value) {
  check(value?.ok === true);
  if (value.outcome === "invalid_grant") {
    check(exact(value, ["ok", "outcome"]));
  } else {
    check(
      exact(value, [
        "ok",
        "outcome",
        "api_status",
        "subject_matches",
        "expiry_valid",
      ]),
    );
    check(value.subject_matches === true && value.expiry_valid === true);
    check(
      (value.outcome === "issued" && value.api_status === 200) ||
        (value.outcome === "issued_api_denied" && value.api_status === 401),
    );
  }
  return value.outcome;
}

export function validateLeaseProbe(value, expected) {
  check(
    exact(value, ["ok", "statuses", "subject_matches", "expiry_valid"]) &&
      value.ok === true &&
      value.subject_matches === true &&
      value.expiry_valid === true,
  );
  check(
    Array.isArray(expected) &&
      expected.length >= 1 &&
      expected.length <= 3 &&
      expected.every((status) => status === 200 || status === 401),
  );
  check(
    Array.isArray(value.statuses) &&
      value.statuses.length === expected.length &&
      value.statuses.every(
        (status, index) =>
          Number.isInteger(status) && status === expected[index],
      ),
  );
  return true;
}

export function validateLeaseEvidence(value) {
  const booleans = [
    "prechange_lease_issued",
    "prechange_bearer_valid",
    "pending_native_code_held",
    "old_bearers_rejected",
    "unexpired_authority",
    "concurrent_refresh_issued",
  ];
  check(
    exact(value, [
      "passed",
      "scope",
      "refresh_outcome",
      "pending_code_outcome",
      "pending",
      ...booleans,
    ]),
  );
  check(
    value.passed === true &&
      value.scope === "owned-L1-old-refresh-and-pending-code-subset",
  );
  for (const key of booleans) check(value[key] === true);
  check(
    ["invalid_grant", "issued_api_denied"].includes(value.refresh_outcome) &&
      ["invalid_grant", "issued_api_denied"].includes(
        value.pending_code_outcome,
      ),
  );
  check(
    Array.isArray(value.pending) &&
      value.pending.join(",") === PENDING.join(","),
  );
  return value;
}

export async function prepareRevocationLeases({
  context,
  origin,
  issuer,
  actor,
  localUserId,
  rpc,
  sessions,
  stage,
}) {
  const contexts = [],
    entries = [];
  let disposed = false,
    cleanupFailed = false,
    refreshStarted = false,
    refreshIssued = false,
    verificationStarted = false;
  const dispose = async () => {
    if (disposed) {
      if (cleanupFailed) throw failure();
      return;
    }
    disposed = true;
    let failed = false;
    for (const entry of entries) {
      entry.callback = null;
      entry.authorization = null;
      entry.handle = null;
    }
    for (const owned of contexts.splice(0).reverse()) {
      try {
        await owned.close();
      } catch {
        failed = true;
      }
    }
    if (failed) {
      cleanupFailed = true;
      throw failure();
    }
  };
  try {
    check(
      origin === ORIGIN &&
        issuer === ISSUER_ORIGIN &&
        UUID.test(actor?.actor_handle) &&
        UUID.test(localUserId),
    );
    check(
      typeof context === "function" &&
        typeof rpc === "function" &&
        typeof stage === "function" &&
        Array.isArray(sessions) &&
        sessions.length === 2,
    );
    for (const row of sessions) {
      check(
        row?.id === localUserId &&
          Array.isArray(row.cookies) &&
          row.cookies.length >= 1 &&
          row.cookies.length <= 32,
      );
      check(
        row.cookies.some(
          (cookie) =>
            SSO.test(cookie.name) &&
            typeof cookie.value === "string" &&
            cookie.value.length > 0,
        ),
      );
    }
    check(
      sessions[0].cookies.some(
        (cookie) =>
          SSO.test(cookie.name) &&
          sessions[1].cookies.some(
            (other) =>
              other.name === cookie.name && other.value !== cookie.value,
          ),
      ),
    );
    stage("credential revocation prepare genuine prechange code leases");
    for (let index = 0; index < 2; index++) {
      const mark = (detail) =>
        stage("credential revocation lease " + index + " " + detail);
      mark("begin RPC");
      const begin = await rpc("lease_begin", {
        actor_handle: actor.actor_handle,
      });
      const validReceipt =
        exact(begin, ["ok", "lease_handle", "authorization_url"]) &&
        begin.ok === true &&
        UUID.test(begin.lease_handle);
      mark("begin receipt valid " + (validReceipt ? "yes" : "no"));
      check(validReceipt);
      mark("authorization validation");
      const entry = {
        receivedAt: performance.now(),
        handle: begin.lease_handle,
        authorization: validateLeaseAuthorization(begin.authorization_url),
        callback: null,
        invalid: false,
        failure: null,
        count: 0,
      };
      check(!entries.some((other) => other.handle === entry.handle));
      entries.push(entry);
      mark("authorization verified context allocation");
      const clone = await context();
      check(
        clone &&
          !contexts.includes(clone) &&
          !sessions.some((row) => row.context === clone),
      );
      contexts.push(clone);
      mark("cookie load");
      await clone.addCookies(
        sessions[index].cookies.map((cookie) => ({ ...cookie })),
      );
      mark("cookies loaded native route setup");
      const rejectRoute = (reason, url, request) => {
        entry.invalid = true;
        if (entry.failure !== null) return;
        const origin =
          url?.origin === ISSUER_ORIGIN
            ? "issuer"
            : url?.origin === ORIGIN
              ? "application"
              : "other";
        const path =
          origin !== "application"
            ? "other"
            : url.pathname === "/api/auth/callback"
              ? "callback"
              : ["/login", "/api/auth/login"].includes(url.pathname)
                ? "login"
                : url.pathname === "/api/auth/session"
                  ? "auth-session"
                  : url.pathname === "/"
                    ? "root"
                    : ["/favicon.ico", "/favicon.svg"].includes(url.pathname)
                      ? "favicon"
                      : url.pathname.startsWith("/_next/static/")
                        ? "static"
                        : "other";
        let resource = "other",
          navigation = "unknown";
        try {
          const value = request?.resourceType?.();
          if (
            [
              "document",
              "stylesheet",
              "image",
              "script",
              "font",
              "xhr",
              "fetch",
              "other",
            ].includes(value)
          )
            resource = value;
        } catch {
          /* Diagnostic metadata never changes the route decision. */
        }
        try {
          const value = request?.isNavigationRequest?.();
          if (value === true) navigation = "yes";
          else if (value === false) navigation = "no";
        } catch {
          /* No raw error or request metadata is retained. */
        }
        // All inputs are internal fixed enums. Never retain a rejected URL.
        entry.failure = { reason, origin, path, resource, navigation };
        mark(
          "route failure " +
            reason +
            " origin " +
            origin +
            " apppath " +
            path +
            " resource " +
            resource +
            " nav " +
            navigation,
        );
      };
      await clone.route("**/*", async (route) => {
        let url, request;
        try {
          request = route.request();
          const raw = request.url();
          url = new URL(raw);
          if (raw === entry.authorization) {
            // Redirects from route.continue are not routed again. Observe only
            // this genuine initial SSO response, then abort before the callback.
            if (disposed) rejectRoute("disposed", url, request);
            else if (entry.count !== 0)
              rejectRoute("duplicatecallback", url, request);
            else if (
              request.method() !== "GET" ||
              request.isNavigationRequest() !== true
            )
              rejectRoute("authorizationrequest", url, request);
            else {
              let response;
              try {
                response = await route.fetch({
                  maxRedirects: 0,
                  maxRetries: 0,
                  timeout: 15000,
                });
                check(response.url() === entry.authorization);
                const status = response.status();
                mark(
                  "native redirect " +
                    ([302, 303].includes(status)
                      ? "HTTP" + status
                      : "unconfirmed"),
                );
                check(status === 302 || status === 303);
                const headers = await response.headersArray();
                check(Array.isArray(headers) && headers.length <= 128);
                const locations = headers.filter(
                  (header) =>
                    typeof header?.name === "string" &&
                    header.name.toLowerCase() === "location",
                );
                check(locations.length === 1);
                const captured = validateLeaseCallback(
                  locations[0].value,
                  entry.authorization,
                );
                if (disposed) rejectRoute("disposed", url, request);
                else if (entry.count !== 0)
                  rejectRoute("duplicatecallback", url, request);
                check(!disposed && entry.count === 0);
                entry.count++;
                entry.callback = captured;
              } catch {
                rejectRoute(
                  response ? "authorizationresponse" : "fetchfailure",
                  url,
                  request,
                );
              } finally {
                if (response) {
                  try {
                    await response.dispose();
                  } catch {
                    rejectRoute("disposefailure", url, request);
                  }
                }
              }
            }
            try {
              await route.abort("blockedbyclient");
            } catch {
              rejectRoute("abortfailure", url, request);
            }
            return;
          }
          if (url.pathname.startsWith("/api/auth/callback")) {
            if (disposed) rejectRoute("disposed", url, request);
            else if (entry.count !== 0)
              rejectRoute("duplicatecallback", url, request);
            else {
              entry.count++;
              try {
                entry.callback = validateLeaseCallback(
                  raw,
                  entry.authorization,
                );
              } catch {
                rejectRoute(
                  url.username || url.password
                    ? "credentials"
                    : "invalidcallback",
                  url,
                  request,
                );
              }
            }
            try {
              await route.abort("blockedbyclient");
            } catch {
              rejectRoute("abortfailure", url, request);
            }
            return;
          }
          if (
            disposed ||
            url.origin !== ISSUER_ORIGIN ||
            url.username ||
            url.password
          ) {
            rejectRoute(
              disposed
                ? "disposed"
                : url.username || url.password
                  ? "credentials"
                  : "foreignorigin",
              url,
              request,
            );
            await route.abort("blockedbyclient");
            return;
          }
          await route.continue();
        } catch {
          rejectRoute("routeexception", url, request);
          try {
            await route.abort("blockedbyclient");
          } catch {
            /* Already closed. */
          }
        }
      });
      const page = await clone.newPage();
      mark("native SSO navigation");
      try {
        const navigation = await page.goto(entry.authorization, {
          waitUntil: "domcontentloaded",
          timeout: 15000,
        });
        const status = navigation?.status?.();
        mark(
          "native navigation " +
            (Number.isInteger(status) && status >= 100 && status <= 599
              ? "HTTP" + status
              : "no HTTP response"),
        );
      } catch {
        /* A captured, aborted callback is required below. */
        mark("native navigation interrupted");
      }
      mark(
        "callback count " +
          (entry.count <= 1 ? entry.count : "multiple") +
          " invalid " +
          (entry.invalid ? "yes" : "no") +
          " captured " +
          (entry.callback !== null ? "yes" : "no") +
          " failure " +
          (entry.failure?.reason ?? "none") +
          " origin " +
          (entry.failure?.origin ?? "none") +
          " path " +
          (entry.failure?.path ?? "none") +
          " res " +
          (entry.failure?.resource ?? "none") +
          " nav " +
          (entry.failure?.navigation ?? "none"),
      );
      check(!entry.invalid && entry.count === 1 && entry.callback !== null);
      if (index === 0) {
        mark("exchange RPC");
        const exchanged = await rpc("lease_finish", {
          lease_handle: entry.handle,
          callback_url: entry.callback,
        });
        mark(
          "exchange outcome " +
            (["issued", "invalid_grant", "issued_api_denied"].includes(
              exchanged?.outcome,
            )
              ? exchanged.outcome
              : "unconfirmed"),
        );
        check(validateLeaseOutcome(exchanged) === "issued");
        entry.callback = null;
        mark("bearer probe RPC");
        const tested = await rpc("lease_probe", { lease_handle: entry.handle });
        const status =
          Array.isArray(tested?.statuses) &&
          tested.statuses.length === 1 &&
          [200, 401].includes(tested.statuses[0])
            ? tested.statuses[0]
            : null;
        mark(
          "bearer probe " + (status !== null ? "HTTP" + status : "unconfirmed"),
        );
        validateLeaseProbe(tested, [200]);
        mark("prechange bearer verified");
      } else {
        mark("pending native code held");
      }
    }
    const refreshDuringReset = async () => {
      try {
        check(
          !disposed &&
            !refreshStarted &&
            !verificationStarted &&
            entries.every((entry) => !entry.invalid && entry.count === 1),
        );
        refreshStarted = true;
        stage("credential revocation refresh during native password reset");
        const outcome = validateLeaseOutcome(
          await rpc("lease_refresh", { lease_handle: entries[0].handle }),
        );
        stage("credential revocation concurrent refresh " + outcome);
        check(outcome === "issued" || outcome === "issued_api_denied");
        refreshIssued = true;
      } catch {
        throw failure();
      }
    };
    const verifyAfterCommit = async () => {
      try {
        check(
          !disposed &&
            refreshIssued &&
            !verificationStarted &&
            entries.every((entry) => !entry.invalid && entry.count === 1),
        );
        verificationStarted = true;
        // Redeem the held code first. The private harness enforces the issuer
        // window before and after exchange, independent of this diagnostic.
        stage(
          performance.now() - entries[1].receivedAt >= 30000
            ? "credential revocation held code outcome after window"
            : "credential revocation held code outcome",
        );
        const pending = validateLeaseOutcome(
          await rpc("lease_finish", {
            lease_handle: entries[1].handle,
            callback_url: entries[1].callback,
          }),
        );
        entries[1].callback = null;
        if (pending === "issued")
          stage("credential revocation held code API accepted");
        check(pending === "invalid_grant" || pending === "issued_api_denied");
        if (pending === "issued_api_denied") {
          stage("credential revocation held code bearer");
          validateLeaseProbe(
            await rpc("lease_probe", { lease_handle: entries[1].handle }),
            [401],
          );
        }
        stage("credential revocation saved bearer before refresh");
        validateLeaseProbe(
          await rpc("lease_probe", { lease_handle: entries[0].handle }),
          [401, 401],
        );
        stage("credential revocation saved refresh outcome");
        const refresh = validateLeaseOutcome(
          await rpc("lease_refresh", { lease_handle: entries[0].handle }),
        );
        check(refresh === "invalid_grant" || refresh === "issued_api_denied");
        stage("credential revocation saved bearer after refresh");
        validateLeaseProbe(
          await rpc("lease_probe", { lease_handle: entries[0].handle }),
          refresh === "invalid_grant" ? [401, 401] : [401, 401, 401],
        );
        stage("credential revocation final lease evidence");
        check(entries.every((entry) => !entry.invalid && entry.count === 1));
        return validateLeaseEvidence({
          passed: true,
          scope: "owned-L1-old-refresh-and-pending-code-subset",
          prechange_lease_issued: true,
          prechange_bearer_valid: true,
          pending_native_code_held: true,
          old_bearers_rejected: true,
          unexpired_authority: true,
          concurrent_refresh_issued: true,
          refresh_outcome: refresh,
          pending_code_outcome: pending,
          pending: [...PENDING],
        });
      } catch {
        throw failure();
      } finally {
        await dispose();
      }
    };
    return { refreshDuringReset, verifyAfterCommit, dispose };
  } catch {
    try {
      await dispose();
    } catch {
      /* The preparation still fails closed. */
    }
    throw failure();
  }
}
