// Owned browser fixture only: no public proxy, DNS lookup or arbitrary target.
import { Server as HttpsServer } from "node:https";
import { connect } from "node:net";

const denied = () =>
  new Error("Owned identity proxy configuration unavailable");
const reserved = new Set([
  2525, 5432, 5672, 6379, 8000, 8080, 8082, 13000, 18000, 18080,
]);

export function identityConnectTargets(value) {
  if (!value || Object.keys(value).sort().join(",") !== "idp,web")
    throw denied();
  const ports = ["web", "idp"].map((name) => {
    const target = value[name];
    const match =
      typeof target === "string"
        ? /^http:\/\/127\.0\.0\.1:([1-9][0-9]{3,4})\/?$/.exec(target)
        : null;
    if (!match) throw denied();
    const port = Number(match[1]);
    if (
      !Number.isInteger(port) ||
      port < 1024 ||
      port > 65535 ||
      reserved.has(port)
    )
      throw denied();
    return port;
  });
  if (ports[0] === ports[1]) throw denied();
  return new Map([
    ["localhost:13000", ports[0]],
    ["localhost:18080", ports[1]],
  ]);
}

export function installIdentityConnect(server, configuration, appleServer) {
  const targets = identityConnectTargets(configuration);
  if (appleServer !== undefined) {
    if (!(appleServer instanceof HttpsServer)) throw denied();
    const address = appleServer.address();
    if (
      !address ||
      address.address !== "127.0.0.1" ||
      address.port < 1024 ||
      reserved.has(address.port) ||
      [...targets.values()].includes(address.port)
    )
      throw denied();
    targets.set("apple.invalid:443", address.port);
    targets.set("broker.invalid:443", address.port);
  }
  if (
    !server ||
    typeof server.on !== "function" ||
    typeof server.off !== "function" ||
    server.listenerCount("connect") !== 0
  )
    throw denied();
  const pairs = new Set();
  let closed = false;
  const handler = (request, client, head) => {
    const port = targets.get(request.url);
    if (
      closed ||
      request.method !== "CONNECT" ||
      !port ||
      request.headers.host !== request.url ||
      !Buffer.isBuffer(head) ||
      head.length > 65536 ||
      pairs.size >= 32
    ) {
      client.on("error", () => {});
      client.end(
        "HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 0\r\n\r\n",
      );
      client.destroySoon();
      return;
    }
    const upstream = connect({ host: "127.0.0.1", port });
    const pair = { client, upstream };
    pairs.add(pair);
    const finish = () => {
      clearTimeout(timer);
      pairs.delete(pair);
      client.destroy();
      upstream.destroy();
    };
    const timer = setTimeout(finish, 3000);
    pair.finish = finish;
    timer.unref();
    for (const socket of [client, upstream]) {
      socket.setTimeout(10000, finish);
      socket.on("error", finish);
      socket.on("close", finish);
    }
    upstream.once("connect", () => {
      clearTimeout(timer);
      if (closed || client.destroyed) {
        finish();
        return;
      }
      client.write("HTTP/1.1 200 Connection Established\r\n\r\n");
      if (head.length) upstream.write(head);
      upstream.pipe(client);
      client.pipe(upstream);
    });
  };
  const dispose = () => {
    if (closed) return;
    closed = true;
    server.off("connect", handler);
    server.off("close", dispose);
    for (const pair of pairs) pair.finish();
    pairs.clear();
  };
  server.on("connect", handler);
  server.once("close", dispose);
  return dispose;
}
