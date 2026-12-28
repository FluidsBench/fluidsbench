"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { createHash, webcrypto } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.resolve(__dirname, "..");
const base = "https://example.test/release/";
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");

function runtime(fetch, overrides = {}) {
  const window = {
    crypto: webcrypto,
    location: { href: "https://fluidsbench.org/" },
    FluidsBenchLeaderboardBaseUrl: base,
    FluidsBenchLeaderboardManifestSha256: "a".repeat(64),
    FluidsBenchLeaderboardBundle: { url: "/bundle.gz", integrity: "sha256-test" },
    ...overrides,
  };
  const source = fs.readFileSync(path.join(root, "assets/js/leaderboard.js"), "utf8");
  const instrumented = source.slice(0, source.lastIndexOf("})();")) + "window.api = {loadLeaderboardBundle, fetchJsonWithProvenance};})();";
  vm.runInNewContext(instrumented, {
    window,
    fetch,
    URL,
    Response,
    DecompressionStream,
    TextDecoder,
    TextEncoder,
    document: { readyState: "loading", addEventListener() {} },
  });
  return window.api;
}

test("the Python bundle round-trips exact UTF-8 files through the browser reader", async () => {
  const files = {
    "leaderboard/all.json": '[\n  "Δ pressure",\n  1.00\n]\n',
    "leaderboard/revisions.json": '{\r\n    "records": [\n      "Δ pressure",\n      1.00\n    ]\n}',
  };
  const data = execFileSync(
    "python3",
    [
      "-c",
      "import json,sys; from pack_leaderboard import pack; sys.stdout.buffer.write(pack({k:v.encode() for k,v in json.load(sys.stdin).items()}))",
    ],
    { cwd: path.join(root, "bin"), input: JSON.stringify(files) }
  );
  const requests = [];
  const api = runtime(async (url, options) => {
    requests.push([url, options.integrity]);
    return new Response(data);
  });
  await api.loadLeaderboardBundle();
  for (const [name, original] of Object.entries(files)) {
    const loaded = await api.fetchJsonWithProvenance(base + name, name);
    assert.equal(loaded.text, original);
    assert.equal(loaded.sha256, sha(original));
  }
  assert.deepEqual(requests, [["/bundle.gz", "sha256-test"]]);
});

test("an unavailable or corrupt bundle falls back to the original release URL", async () => {
  const url = base + "leaderboard/manifest.json";
  for (const failure of [() => Promise.reject(new TypeError("integrity mismatch")), () => new Response("invalid gzip")]) {
    const requests = [];
    const api = runtime(async (target) => {
      requests.push(target);
      return target === url ? new Response("{}") : failure();
    });
    await api.loadLeaderboardBundle();
    assert.equal((await api.fetchJsonWithProvenance(url, "manifest")).sha256, sha("{}"));
    assert.deepEqual(requests, ["/bundle.gz", url]);
  }
});

test("localhost, previews and unpinned builds never request the production bundle", async () => {
  for (const settings of [
    { FluidsBenchLeaderboardBaseUrl: "http://localhost:4100/" },
    { FluidsBenchLeaderboardPreviewMode: true },
    { FluidsBenchLeaderboardManifestSha256: "" },
  ]) {
    let requested = false;
    await runtime(() => {
      requested = true;
    }, settings).loadLeaderboardBundle();
    assert.equal(requested, false);
  }
});
