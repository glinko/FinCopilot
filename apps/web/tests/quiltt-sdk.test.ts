import { beforeEach, expect, it, vi } from "vitest";
import type { components } from "@fincopilot/api-client";
import type { QuilttSdk } from "@/lib/quiltt-sdk";

beforeEach(() => {
  vi.resetModules();
  window.history.replaceState(null, "", "/");
});
function sdk() {
  return {
    authenticate: vi.fn(),
    resetConnector: vi.fn(),
    connect: vi.fn().mockReturnValue({ open: vi.fn() }),
  } as QuilttSdk;
}
function launch(): components["schemas"]["SandboxLaunch"] {
  return {
    id: "11111111-1111-4111-8111-111111111111",
    workspace_id: "22222222-2222-4222-8222-222222222222",
    state: "issued",
    issuer: "quiltt",
    environment: "sandbox",
    expected_connectivity_origin: "MOCK",
    accounts: [],
    expires_at: "2099-01-01T00:00:00Z",
    connector_id: "syntheticfixture",
    profile_id: "p_Synthetic",
    session_token: "synthetic-browser-canary",
  };
}

it("repairs only the exact existing connection and clears a substituted callback", async () => {
  const { openQuiltt } = await import("@/lib/quiltt-sdk");
  const api = {
    ...sdk(),
    reconnect: vi.fn().mockReturnValue({ open: vi.fn() }),
  };
  const value = launch(),
    failed = vi.fn();
  openQuiltt(api, value, vi.fn(), vi.fn(), failed, "conn_Original");
  expect(api.connect).not.toHaveBeenCalled();
  expect(value.session_token).toBe("");
  const options = api.reconnect.mock.calls[0][1];
  expect(options.connectionId).toBe("conn_Original");
  options.onExitSuccess({
    connectorId: value.connector_id,
    profileId: value.profile_id,
    connectionId: "conn_Replaced",
  });
  expect(failed).toHaveBeenCalledOnce();
  expect(api.authenticate).toHaveBeenLastCalledWith(null);
});

it("never overwrites an active SDK Profile session with a second flow", async () => {
  const { openQuiltt } = await import("@/lib/quiltt-sdk");
  const api = sdk(),
    first = launch(),
    second = { ...launch(), session_token: "second-synthetic-capability" };
  const cleanup = openQuiltt(api, first, vi.fn(), vi.fn(), vi.fn());
  expect(() => openQuiltt(api, second, vi.fn(), vi.fn(), vi.fn())).toThrow(
    /active/,
  );
  expect(second.session_token).toBe("");
  expect(api.authenticate).not.toHaveBeenCalledWith(
    "second-synthetic-capability",
  );
  cleanup();
  expect(api.authenticate).toHaveBeenLastCalledWith(null);
});

it("pins the audited asset with SRI/CORS and refuses load/integrity failures before authentication", async () => {
  const { loadPinnedQuiltt, SDK_INTEGRITY } = await import("@/lib/quiltt-sdk");
  const result = loadPinnedQuiltt();
  const assertion = expect(result).rejects.toThrow("integrity/load failure");
  const script = document.head.querySelector("script")!;
  expect(script.integrity).toBe(SDK_INTEGRITY);
  expect(script.crossOrigin).toBe("anonymous");
  expect(script.src).toBe("https://cdn.quiltt.io/v1/connector.js");
  script.dispatchEvent(new Event("error"));
  await assertion;
  expect(script.isConnected).toBe(false);
});

it("does not enable vendor debug logging through a URL flag", async () => {
  window.history.replaceState(null, "", "/accounts?quiltt_debug=true");
  const { loadPinnedQuiltt } = await import("@/lib/quiltt-sdk");
  await expect(loadPinnedQuiltt()).rejects.toThrow("debug/frame mode");
  expect(
    document.head.querySelector('script[src^="https://cdn.quiltt.io"]'),
  ).toBeNull();
});

it("rejects an embedded context with a closed error before loading or authenticating", async () => {
  const { loadPinnedQuiltt, QuilttEmbeddedContextError } =
    await import("@/lib/quiltt-sdk");
  const api = sdk();
  const target = window as Window & { Quiltt?: QuilttSdk };
  const previous = target.Quiltt;
  target.Quiltt = api;
  const parent = vi
    .spyOn(window, "parent", "get")
    .mockReturnValue({} as Window);
  try {
    await expect(loadPinnedQuiltt()).rejects.toBeInstanceOf(
      QuilttEmbeddedContextError,
    );
    expect(
      document.head.querySelector('script[src^="https://cdn.quiltt.io"]'),
    ).toBeNull();
    expect(api.authenticate).not.toHaveBeenCalled();
    expect(api.connect).not.toHaveBeenCalled();
  } finally {
    parent.mockRestore();
    if (previous) target.Quiltt = previous;
    else delete target.Quiltt;
  }
});

it("uses memory only, clears SDK token and rejects substituted or repeated callbacks", async () => {
  const { openQuiltt } = await import("@/lib/quiltt-sdk");
  const api = sdk(),
    value = launch(),
    success = vi.fn(),
    failure = vi.fn();
  const store = vi.spyOn(Storage.prototype, "setItem");
  openQuiltt(api, value, success, vi.fn(), failure);
  expect(api.authenticate).toHaveBeenCalledWith("synthetic-browser-canary");
  expect(value.session_token).toBe("");
  const callbacks = vi.mocked(api.connect).mock.calls[0][1];
  callbacks.onExitSuccess({
    connectorId: value.connector_id,
    profileId: "p_Other",
    connectionId: "conn_Synthetic",
  });
  callbacks.onExitSuccess({
    connectorId: value.connector_id,
    profileId: value.profile_id,
    connectionId: "conn_Synthetic",
  });
  expect(success).not.toHaveBeenCalled();
  expect(failure).toHaveBeenCalledOnce();
  expect(api.authenticate).toHaveBeenLastCalledWith(null);
  expect(store).not.toHaveBeenCalled();
});

it("accepts only the expected successful hint and withdraws SDK state on unmount/abort", async () => {
  const { openQuiltt } = await import("@/lib/quiltt-sdk");
  const api = sdk(),
    value = launch(),
    success = vi.fn(),
    cancel = vi.fn();
  const clear = openQuiltt(api, value, success, cancel, vi.fn());
  const callbacks = vi.mocked(api.connect).mock.calls[0][1];
  callbacks.onExitSuccess({
    connectorId: value.connector_id,
    profileId: value.profile_id,
    connectionId: "conn_Synthetic",
  });
  expect(success).toHaveBeenCalledExactlyOnceWith("conn_Synthetic");
  callbacks.onExitAbort({});
  expect(cancel).not.toHaveBeenCalled();
  clear();
  expect(api.resetConnector).toHaveBeenCalledWith(value.connector_id);
  expect(api.authenticate).toHaveBeenLastCalledWith(null);
});

it.each(["MX", "FINICITY"] as const)(
  "launches %s without product overrides or history requests",
  async (origin) => {
    const { openQuiltt } = await import("@/lib/quiltt-sdk");
    const api = sdk();
    const value = { ...launch(), expected_connectivity_origin: origin };
    const cleanup = openQuiltt(api, value, vi.fn(), vi.fn(), vi.fn());
    expect(api.connect).toHaveBeenCalledExactlyOnceWith(value.connector_id, {
      onExitSuccess: expect.any(Function),
      onExitAbort: expect.any(Function),
      onExitError: expect.any(Function),
    });
    cleanup();
  },
);
