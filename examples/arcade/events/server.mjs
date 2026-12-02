// events: the arcade's activity feed. Services POST events; browsers follow them live with
// server-sent events. In memory (the last 200), Node.js standard library only.
//   POST /events            {"type": "score", ...}
//   GET  /events?type=score newest first
//   GET  /events/stream     text/event-stream
//   GET  /health
import http from "node:http";

const PORT = Number(process.env.PORT ?? 3000);
const events = [];
const streams = new Set();
let nextId = 1;

function json(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json" }).end(JSON.stringify(body));
}

async function readJson(req) {
  let raw = "";
  for await (const chunk of req) raw += chunk;
  return JSON.parse(raw || "null");
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://events");
  if (url.pathname === "/health") return json(res, 200, { status: "ok", runtime: `node ${process.version}` });

  if (url.pathname === "/events" && req.method === "POST") {
    let body;
    try {
      body = await readJson(req);
    } catch {
      return json(res, 400, { detail: "invalid JSON" });
    }
    if (!body?.type) return json(res, 422, { detail: "type is required" });
    const event = { id: nextId++, at: new Date().toISOString(), ...body };
    events.unshift(event);
    events.length = Math.min(events.length, 200);
    for (const stream of streams) stream.write(`id: ${event.id}\ndata: ${JSON.stringify(event)}\n\n`);
    return json(res, 201, event);
  }

  if (url.pathname === "/events" && req.method === "GET") {
    const type = url.searchParams.get("type");
    return json(res, 200, type ? events.filter((e) => e.type === type) : events);
  }

  if (url.pathname === "/events/stream") {
    res.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-cache", Connection: "keep-alive" });
    res.write("retry: 2000\n: connected\n\n");
    streams.add(res);
    const keepAlive = setInterval(() => res.write(": keep-alive\n\n"), 15000);
    req.on("close", () => {
      clearInterval(keepAlive);
      streams.delete(res);
    });
    return;
  }

  json(res, 404, { detail: "not found" });
});

server.listen(PORT, () => console.log(`events listening on ${PORT}`));
process.on("SIGTERM", () => {
  server.closeAllConnections(); // open event streams would keep the server up
  server.close(() => process.exit(0));
});
