import type { components } from "@fincopilot/api-client";

type Launch = components["schemas"]["SandboxLaunch"];
type Metadata = {
  connectorId?: string;
  profileId?: string;
  connectionId?: string;
};
type Exit = (metadata: Metadata) => void;
export type QuilttSdk = {
  authenticate: (token: string | null) => void;
  resetConnector: (id: string) => void;
  connect: (
    id: string,
    options: { onExitSuccess: Exit; onExitAbort: Exit; onExitError: Exit },
  ) => { open: () => void };
  reconnect?: (
    id: string,
    options: {
      connectionId: string;
      onExitSuccess: Exit;
      onExitAbort: Exit;
      onExitError: Exit;
    },
  ) => { open: () => void };
};
const URL = "https://cdn.quiltt.io/v1/connector.js";
export const SDK_INTEGRITY =
  "sha384-QqVfRvzvZMR+bMprYKiyeTPtoWrZYcckN+MUqXAQivbPuIdphr2oQR5a5kNJZijf " +
  "sha384-QUVRIhQO0GTJ05DXdd2DNiB1phVAtXtkjV1qSvUlOc9D8QzTIhzEBpWUG0D2MWm3";
let pending: Promise<QuilttSdk> | null = null;
let activeLaunch: symbol | null = null;

export class QuilttEmbeddedContextError extends Error {
  constructor() {
    super("Quiltt requires a full browser context");
    this.name = "QuilttEmbeddedContextError";
  }
}

export function loadPinnedQuiltt(): Promise<QuilttSdk> {
  if (window.parent !== window)
    return Promise.reject(new QuilttEmbeddedContextError());
  if (new globalThis.URL(window.location.href).searchParams.has("quiltt_debug"))
    return Promise.reject(
      new Error("Sandbox SDK debug/frame mode unavailable"),
    );
  if (pending) return pending;
  pending = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    const timer = window.setTimeout(() => {
      pending = null;
      script.remove();
      reject(new Error("Sandbox SDK load timeout"));
    }, 12000);
    script.src = URL;
    script.integrity = SDK_INTEGRITY;
    script.crossOrigin = "anonymous";
    script.referrerPolicy = "no-referrer";
    script.onload = () => {
      window.clearTimeout(timer);
      const sdk = (window as Window & { Quiltt?: QuilttSdk }).Quiltt;
      if (
        !sdk ||
        typeof sdk.authenticate !== "function" ||
        typeof sdk.connect !== "function" ||
        typeof sdk.resetConnector !== "function"
      ) {
        pending = null;
        script.remove();
        reject(new Error("Sandbox SDK unavailable"));
        return;
      }
      resolve(sdk);
    };
    script.onerror = () => {
      window.clearTimeout(timer);
      pending = null;
      script.remove();
      reject(new Error("Sandbox SDK integrity/load failure"));
    };
    document.head.appendChild(script);
  });
  return pending;
}

export function openQuiltt(
  sdk: QuilttSdk,
  launch: Launch,
  success: (connection: string) => void,
  cancel: () => void,
  failure: () => void,
  repairConnection?: string,
): () => void {
  if (activeLaunch !== null) {
    launch.session_token = "";
    throw new Error("Another Sandbox connection flow is active");
  }
  const owner = Symbol("sandbox-flow");
  activeLaunch = owner;
  let finished = false;
  const clear = () => {
    if (activeLaunch !== owner) return;
    activeLaunch = null;
    sdk.authenticate(null);
    sdk.resetConnector(launch.connector_id);
  };
  const exit = (action: () => void) => {
    if (finished) return;
    finished = true;
    clear();
    action();
  };
  const options = {
    onExitSuccess: (metadata: Metadata) =>
      exit(() => {
        if (
          metadata.connectorId !== launch.connector_id ||
          metadata.profileId !== launch.profile_id ||
          !/^conn_[A-Za-z0-9]{1,120}$/.test(metadata.connectionId ?? "") ||
          (repairConnection !== undefined &&
            metadata.connectionId !== repairConnection)
        ) {
          failure();
          return;
        }
        success(metadata.connectionId!);
      }),
    onExitAbort: () => exit(cancel),
    onExitError: () => exit(failure),
  };
  if (repairConnection !== undefined && typeof sdk.reconnect !== "function") {
    launch.session_token = "";
    clear();
    throw new Error("Sandbox repair SDK unavailable");
  }
  try {
    const connector =
      repairConnection === undefined
        ? sdk.connect(launch.connector_id, options)
        : sdk.reconnect!(launch.connector_id, {
            ...options,
            connectionId: repairConnection,
          });
    sdk.authenticate(launch.session_token);
    launch.session_token = "";
    connector.open();
  } catch {
    launch.session_token = "";
    exit(failure);
  }
  return () => {
    finished = true;
    clear();
  };
}
