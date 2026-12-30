// Smoke test: a tiny app under production constraints.
//
// scripts/test runs it with --read-only, --tmpfs /tmp, --cap-drop ALL,
// --security-opt no-new-privileges and uid 65532. It serves HTTP on an
// unprivileged port, calls itself, and keeps state in a file under /tmp.
import assert from "node:assert/strict";
import { appendFileSync, readFileSync, writeFileSync } from "node:fs";
import http from "node:http";

assert.equal(process.getuid(), 65532, "must run as nonroot");

const log = "/tmp/hits.log";
writeFileSync(log, "");
const server = http.createServer((req, res) => {
  appendFileSync(log, `${req.url}\n`);
  const hits = readFileSync(log, "utf8").trim().split("\n").length;
  res.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify({ ok: true, hits }));
});
await new Promise((resolve) => server.listen(8080, "127.0.0.1", resolve));

let data;
for (let i = 0; i < 3; i++) {
  data = await (await fetch("http://127.0.0.1:8080/health")).json();
}
server.close();
assert.deepEqual(data, { ok: true, hits: 3 });
assert.throws(() => writeFileSync("/app/should-fail", "x"), /EROFS|EACCES/);

console.log("smoke ok: http + fetch + files on read-only rootfs as uid 65532");
