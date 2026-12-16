// Disposable Apple fixture. TLS ends here, at the browser's loopback proxy.
// The upstream is always the owned issuer gateway selected by the parent.
import { createHash, X509Certificate } from "node:crypto";
import { once } from "node:events";
import { request } from "node:http";
import { createServer } from "node:https";
import { identityConnectTargets } from "./identity-proxy.mjs";

const callback = "/realms/fincopilot-dev/broker/owned-apple/endpoint";

export function appleRoute(host, method, target) {
  if (host === "broker.invalid") {
    if (method === "POST" && target === callback) return "/owned-apple/return";
    if (method === "GET" && /^\/start\?handle=[A-Za-z0-9_-]{43}$/.test(target))
      return "/owned-apple" + target;
  }
  if (
    host === "apple.invalid" &&
    ["GET", "POST"].includes(method) &&
    /^\/authorize(?:\?[^#\s]*)?$/.test(target)
  )
    return "/owned-apple/form" + target.slice("/authorize".length);
  return null;
}

function forward(incoming, outgoing, port) {
  const { host } = incoming.headers;
  const path = appleRoute(host, incoming.method, incoming.url);
  if (
    !path ||
    incoming.socket.servername !== host ||
    incoming.headersDistinct.host?.length !== 1
  ) {
    outgoing.writeHead(403);
    outgoing.end();
    return;
  }
  const headers = { host: "localhost:18080" };
  for (const name of [
    "content-type",
    "content-length",
    "origin",
    "cookie",
    "sec-fetch-site",
    "sec-fetch-mode",
    "sec-fetch-dest",
    "accept",
    "user-agent",
  ]) {
    if (incoming.headers[name] !== undefined)
      headers[name] = incoming.headers[name];
  }
  const upstream = request(
    {
      hostname: "127.0.0.1",
      port,
      path,
      method: incoming.method,
      headers,
    },
    (result) => {
      const responseHeaders = { ...result.headers };
      delete responseHeaders.connection;
      delete responseHeaders["keep-alive"];
      // Keep Node's separate Set-Cookie array. Chromium decides which cookies travel.
      outgoing.writeHead(result.statusCode, responseHeaders);
      result.on("error", () => outgoing.destroy());
      result.pipe(outgoing);
    },
  );
  upstream.setTimeout(10000, () => upstream.destroy());
  upstream.on("error", () => {
    if (!outgoing.headersSent) outgoing.writeHead(502);
    outgoing.end();
  });
  incoming.on("error", () => upstream.destroy());
  outgoing.on("close", () => upstream.destroy());
  incoming.pipe(upstream);
}

export async function startAppleGateway(tls, configuration) {
  const port = identityConnectTargets(configuration).get("localhost:18080");
  if (
    !tls ||
    Object.keys(tls).sort().join(",") !== "cert,key" ||
    typeof tls.cert !== "string" ||
    typeof tls.key !== "string"
  )
    throw new Error("Missing owned TLS fixture");
  const certificate = new X509Certificate(tls.cert);
  if (
    certificate.subjectAltName !== "DNS:broker.invalid, DNS:apple.invalid" ||
    Date.parse(certificate.validFrom) > Date.now() ||
    Date.parse(certificate.validTo) <= Date.now()
  )
    throw new Error("Invalid owned certificate");
  const pin = createHash("sha256")
    .update(certificate.publicKey.export({ type: "spki", format: "der" }))
    .digest("base64");
  const server = createServer(
    {
      cert: tls.cert,
      key: tls.key,
      requestTimeout: 15000,
      headersTimeout: 10000,
    },
    (req, res) => forward(req, res, port),
  );
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return {
    server,
    pin,
    async close() {
      server.closeAllConnections();
      await new Promise((resolve) => server.close(resolve));
    },
  };
}
