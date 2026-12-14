import assert from "node:assert/strict";
import test from "node:test";
import { EventEmitter, once } from "node:events";
import { createServer } from "node:http";
import { connect } from "node:net";
import { createRequire } from "node:module";
import {
  identityConnectTargets,
  installIdentityConnect,
} from "../../apps/web/tests/identity-proxy.mjs";

const require = createRequire(
  new URL("../../apps/web/package.json", import.meta.url),
);
const { request } = require("@playwright/test");
const failure = { message: "Owned identity proxy configuration unavailable" };
const listen = async (server) => {
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
};
const stop = async (server) => {
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
};

async function fixture() {
  const received = [],
    sockets = new Set();
  const upstream = (kind) =>
    createServer((req, res) => {
      received.push({
        kind,
        method: req.method,
        origin: req.headers.origin,
        cookie: req.headers.cookie,
      });
      res.setHeader("Content-Type", "application/json");
      res.setHeader("Set-Cookie", "fixture=synthetic; Path=/; HttpOnly");
      res.statusCode =
        req.method !== "POST"
          ? 200
          : req.headers.origin !== "http://localhost:13000" ||
              req.headers["x-csrf-token"] !== "synthetic"
            ? 403
            : req.headers["x-session-generation"] !== "current"
              ? 409
              : 200;
      res.end(JSON.stringify({ upstream: kind }));
    });
  const web = upstream("web"),
    idp = upstream("idp"),
    proxy = createServer((_req, res) => {
      res.statusCode = 403;
      res.end();
    });
  for (const server of [web, idp, proxy]) {
    server.on("connection", (socket) => {
      sockets.add(socket);
      socket.once("close", () => sockets.delete(socket));
    });
    await listen(server);
  }
  const configuration = {
    web: "http://127.0.0.1:" + web.address().port,
    idp: "http://127.0.0.1:" + idp.address().port,
  };
  const dispose = installIdentityConnect(proxy, configuration);
  return {
    received,
    proxy,
    configuration,
    dispose,
    async close() {
      dispose();
      for (const socket of sockets) socket.destroy();
      for (const server of [proxy, web, idp]) await stop(server);
    },
  };
}

test("only the two literal canonical authorities map to distinct trusted loopback ports", () => {
  assert.deepEqual(
    [
      ...identityConnectTargets({
        web: "http://127.0.0.1:49101",
        idp: "http://127.0.0.1:49102/",
      }),
    ],
    [
      ["localhost:13000", 49101],
      ["localhost:18080", 49102],
    ],
  );
  for (const target of [
    "http://localhost:49101",
    "https://127.0.0.1:49101",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:13000",
    "http://127.0.0.1:18080",
    "http://127.0.0.1:99999",
    "http://127.0.0.1:49101/path",
    "http://127.0.0.1:49101?secret",
    "http://private:secret@127.0.0.1:49101",
    "http://127.0.0.1:049101",
    null,
  ])
    assert.throws(
      () =>
        identityConnectTargets({ web: target, idp: "http://127.0.0.1:49102" }),
      failure,
    );
  for (const value of [
    { web: "http://127.0.0.1:49101", idp: "http://127.0.0.1:49101" },
    {
      web: "http://127.0.0.1:49101",
      idp: "http://127.0.0.1:49102",
      unknown: "private",
    },
    null,
  ])
    assert.throws(() => identityConnectTargets(value), failure);
});

test("actual APIRequest CONNECT reaches upstream guards with Origin and shared context cookie unchanged", async () => {
  const f = await fixture();
  let api;
  try {
    api = await request.newContext({
      proxy: {
        server: "http://127.0.0.1:" + f.proxy.address().port,
        bypass: "<-loopback>",
      },
      timeout: 3000,
    });
    assert.equal(
      (await api.get("http://localhost:13000/fixture")).status(),
      200,
    );
    for (const [headers, expected] of [
      [
        {
          Origin: "https://foreign.invalid",
          "X-CSRF-Token": "synthetic",
          "X-Session-Generation": "current",
        },
        403,
      ],
      [
        {
          Origin: "http://localhost:13000",
          "X-CSRF-Token": "wrong",
          "X-Session-Generation": "current",
        },
        403,
      ],
      [
        {
          Origin: "http://localhost:13000",
          "X-CSRF-Token": "synthetic",
          "X-Session-Generation": "stale",
        },
        409,
      ],
    ]) {
      const response = await api.post("http://localhost:13000/guard", {
        headers,
        data: { synthetic: true },
      });
      assert.equal(response.status(), expected);
      assert.equal((await response.json()).upstream, "web");
    }
    assert.equal(
      (await (await api.get("http://localhost:18080/fixture")).json()).upstream,
      "idp",
    );
    const posts = f.received.filter((row) => row.method === "POST");
    assert.equal(posts.length, 3);
    assert.equal(posts[0].origin, "https://foreign.invalid");
    assert.ok(posts.every((row) => row.cookie === "fixture=synthetic"));
    const count = f.received.length;
    for (const authority of [
      "localhost:18000",
      "127.0.0.1:13000",
      "localhost:8000",
    ])
      assert.equal(
        (await api.get("http://" + authority + "/denied")).status(),
        403,
      );
    assert.equal(f.received.length, count);
  } finally {
    if (api) await api.dispose();
    await f.close();
  }
});

function tunnel(proxy, authority) {
  return new Promise((resolve, reject) => {
    const client = connect(proxy.address().port, "127.0.0.1");
    client.setTimeout(3000, () => {
      client.destroy();
      reject(Error("Owned proxy probe timeout"));
    });
    client.once("error", reject);
    client.once("connect", () =>
      client.write(
        "CONNECT " + authority + " HTTP/1.1\r\nHost: " + authority + "\r\n\r\n",
      ),
    );
    client.once("data", (bytes) => {
      client.setTimeout(0);
      resolve({
        client,
        accepted: bytes.toString().startsWith("HTTP/1.1 200 "),
      });
    });
  });
}

test("the global 32-pair bound spans both destinations and disposal closes held tunnels", async () => {
  const f = await fixture(),
    clients = [];
  try {
    for (let index = 0; index < 32; index++) {
      const result = await tunnel(
        f.proxy,
        index % 2 ? "localhost:13000" : "localhost:18080",
      );
      clients.push(result.client);
      assert.equal(result.accepted, true);
    }
    const overflow = await tunnel(f.proxy, "localhost:13000");
    clients.push(overflow.client);
    assert.equal(overflow.accepted, false);
    const closed = clients
      .filter((client) => !client.destroyed)
      .map((client) => once(client, "close"));
    f.dispose();
    await Promise.all(closed);
    assert.ok(clients.every((client) => client.destroyed));
    f.dispose();
  } finally {
    for (const client of clients) client.destroy();
    await f.close();
  }
});

test("malformed authority, Host mismatch and oversized optimistic head are denied before connect", () => {
  const server = new EventEmitter();
  const dispose = installIdentityConnect(server, {
    web: "http://127.0.0.1:49101",
    idp: "http://127.0.0.1:49102",
  });
  try {
    for (const [url, host, size] of [
      ["LOCALHOST:13000", "LOCALHOST:13000", 0],
      ["localhost:13000", "localhost:18080", 0],
      ["localhost:13000", "localhost:13000", 65537],
    ]) {
      const client = new EventEmitter();
      let denied = false,
        destroyed = false;
      client.end = (response) => {
        denied = response.startsWith("HTTP/1.1 403 ");
      };
      client.destroySoon = () => {
        destroyed = true;
      };
      server.emit(
        "connect",
        { method: "CONNECT", url, headers: { host } },
        client,
        Buffer.alloc(size),
      );
      assert.equal(denied, true);
      assert.equal(destroyed, true);
    }
  } finally {
    dispose();
  }
  assert.equal(server.listenerCount("connect"), 0);
});

test("installation refuses to replace an existing CONNECT policy", () => {
  const server = new EventEmitter();
  server.on("connect", () => {});
  assert.throws(
    () =>
      installIdentityConnect(server, {
        web: "http://127.0.0.1:49101",
        idp: "http://127.0.0.1:49102",
      }),
    failure,
  );
  assert.equal(server.listenerCount("connect"), 1);
});
