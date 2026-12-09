// events: the arcade's activity feed. Services POST events; browsers follow them live with
// server-sent events. Every event goes through RabbitMQ: it's published to a topic and what comes
// back from the broker feeds the history (the last 200, in memory, since this instance connected)
// and the live streams. The broker is reached over Web-STOMP (STOMP 1.2 on a
// WebSocket), with Node.js's built-in WebSocket: standard library only.
//   POST /events            {"type": "score", ...}  published to the broker
//   GET  /events?type=score newest first
//   GET  /events/stream     text/event-stream
//   GET  /events/broker     the broker connection: server, counters
//   GET  /health            503 while the broker is not connected
import http from "node:http";

const PORT = Number(process.env.PORT ?? 3000);
const BROKER_URL = process.env.BROKER_URL ?? "ws://rabbitmq:15674/ws";
const BROKER_USER = process.env.BROKER_USER ?? "arcade";
const BROKER_PASSWORD = process.env.BROKER_PASSWORD ?? "";
const BROKER_VHOST = process.env.BROKER_VHOST ?? "/";
// A STOMP topic: RabbitMQ binds each subscriber's own queue to amq.topic with this routing key.
const DESTINATION = "/topic/arcade.events";

const events = [];
const streams = new Set();
const broker = { ws: null, connected: false, server: null, published: 0, received: 0, stopping: false };
let nextId = 1;

function json(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json" }).end(JSON.stringify(body));
}

async function readJson(req) {
  let raw = "";
  for await (const chunk of req) raw += chunk;
  return JSON.parse(raw || "null");
}

// --- the broker (STOMP 1.2 over a WebSocket) -------------------------------------------------

function frame(command, headers, body = "") {
  const lines = Object.entries(headers).map(([k, v]) => `${k}:${v}`);
  return `${command}\n${lines.join("\n")}\n\n${body}\0`;
}

function parseFrame(raw) {
  const text = raw.replace(/^[\r\n]+/, ""); // heart-beats are bare newlines
  const split = text.indexOf("\n\n");
  const head = text.slice(0, split).split("\n");
  const command = head.shift();
  const headers = {};
  for (const line of head) {
    const colon = line.indexOf(":");
    if (colon > 0 && !(line.slice(0, colon) in headers)) headers[line.slice(0, colon)] = line.slice(colon + 1);
  }
  return { command, headers, body: text.slice(split + 2) };
}

// An event back from the broker: into the history and out to every live stream.
function deliver(event) {
  events.unshift(event);
  events.length = Math.min(events.length, 200);
  for (const stream of streams) stream.write(`id: ${event.id}\ndata: ${JSON.stringify(event)}\n\n`);
}

function connectBroker() {
  const ws = new WebSocket(BROKER_URL, ["v12.stomp"]);
  broker.ws = ws;
  let buffer = "";
  ws.addEventListener("open", () => {
    ws.send(frame("CONNECT", {
      "accept-version": "1.2", host: BROKER_VHOST, login: BROKER_USER, passcode: BROKER_PASSWORD, "heart-beat": "0,0",
    }));
  });
  ws.addEventListener("message", (message) => {
    buffer += typeof message.data === "string" ? message.data : Buffer.from(message.data).toString();
    for (let end = buffer.indexOf("\0"); end >= 0; end = buffer.indexOf("\0")) {
      const raw = buffer.slice(0, end);
      buffer = buffer.slice(end + 1);
      if (!raw.trim()) continue;
      const { command, headers, body } = parseFrame(raw);
      if (command === "CONNECTED") {
        // Frames on one connection are handled in order: once SUBSCRIBE is sent, every SEND after it
        // comes back to this instance.
        ws.send(frame("SUBSCRIBE", { id: "feed", destination: DESTINATION, ack: "auto" }));
        broker.server = headers.server ?? "unknown";
        broker.connected = true;
        console.log(`events: connected to ${broker.server} at ${BROKER_URL}, vhost ${BROKER_VHOST}`);
      } else if (command === "MESSAGE") {
        broker.received++;
        try {
          deliver(JSON.parse(body));
        } catch (err) {
          console.error("events: unreadable message from the broker:", err.message);
        }
      } else if (command === "ERROR") {
        console.error(`events: broker error: ${headers.message ?? ""} ${body}`);
        ws.close();
      }
    }
  });
  ws.addEventListener("error", () => {}); // "close" follows, and reconnects
  ws.addEventListener("close", () => {
    if (broker.ws === ws) {
      if (broker.connected) console.log("events: broker connection lost, reconnecting");
      broker.ws = null;
      broker.connected = false;
    }
    if (!broker.stopping) setTimeout(connectBroker, 1000);
  });
}

// --- HTTP ------------------------------------------------------------------------------------

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://events");
  const runtime = `node ${process.version}`;
  if (url.pathname === "/health") {
    return broker.connected
      ? json(res, 200, { status: "ok", runtime, broker: broker.server })
      : json(res, 503, { status: "the message broker is not connected", runtime });
  }

  if (url.pathname === "/events/broker") {
    const { connected, server: brokerServer, published, received } = broker;
    return json(res, 200, { connected, server: brokerServer, url: BROKER_URL, vhost: BROKER_VHOST, destination: DESTINATION, published, received });
  }

  if (url.pathname === "/events" && req.method === "POST") {
    let body;
    try {
      body = await readJson(req);
    } catch {
      return json(res, 400, { detail: "invalid JSON" });
    }
    if (!body?.type) return json(res, 422, { detail: "type is required" });
    if (!broker.connected) return json(res, 503, { detail: "the message broker is not connected" });
    const event = { id: nextId++, at: new Date().toISOString(), ...body };
    broker.ws.send(frame("SEND", { destination: DESTINATION, "content-type": "application/json" }, JSON.stringify(event)));
    broker.published++;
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

connectBroker();
server.listen(PORT, () => console.log(`events listening on ${PORT}`));
process.on("SIGTERM", () => {
  broker.stopping = true;
  broker.ws?.close();
  server.closeAllConnections(); // open event streams would keep the server up
  server.close(() => process.exit(0));
});
