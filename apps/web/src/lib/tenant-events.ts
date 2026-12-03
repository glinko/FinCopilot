export const TENANT_RESET_CHANNEL = "fincopilot-ui-reset";
/** An invalidation hint only. Never send identity, tenant IDs, roles or credentials. */
let channel: BroadcastChannel | null = null;
const listeners = new Set<() => void>();
export function subscribeTenantReset(listener: () => void) {
  if (typeof BroadcastChannel === "undefined") return () => {};
  if (!channel) {
    channel = new BroadcastChannel(TENANT_RESET_CHANNEL);
    channel.onmessage = (event) => {
      if (event.data === "reset") for (const notify of listeners) notify();
    };
  }
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    if (!listeners.size) {
      channel?.close();
      channel = null;
    }
  };
}
export function signalTenantReset() {
  if (typeof BroadcastChannel === "undefined") return;
  // A channel does not receive its own post. Reuse the subscribed instance so
  // the switching tab is not accidentally invalidated by a second local sender.
  if (channel) channel.postMessage("reset");
  else {
    const temporary = new BroadcastChannel(TENANT_RESET_CHANNEL);
    temporary.postMessage("reset");
    temporary.close();
  }
}
