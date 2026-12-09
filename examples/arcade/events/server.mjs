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
// The broker sends a heart-beat at least this often (asked for in CONNECT); after three missed ones
// the connection is taken as dead (a half-open TCP connection never closes on its own).
const HEARTBEAT_MS = 10000;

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

// STOMP 1.2 header values escape \r, \n, : and \ (not in CONNECTED, which this decodes the same way:
// its values have none of them).
function unescapeHeader(value) {
  return value.replace(/\\([rnc\\])/g, (_, c) => ({ r: "\r", n: "\n", c: ":", "\\": "\\" })[c]);
}

// Takes the complete frames off the front of a byte buffer. Returns them and the bytes left over (a
// frame split across WebSocket messages). Bare EOLs between frames are heart-beats. A body is read by
// its content-length header when there is one (it may contain NUL bytes), else up to the NUL.
function takeFrames(buffer) {
  const frames = [];
  for (;;) {
    let start = 0;
    while (start < buffer.length && (buffer[start] === 0x0a || buffer[start] === 0x0d)) start++;
    buffer = buffer.subarray(start);
    let headEnd = buffer.indexOf("\n\n");
    let sep = 2;
    const crlf = buffer.indexOf("\r\n\r\n");
    if (crlf >= 0 && (headEnd < 0 || crlf < headEnd)) [headEnd, sep] = [crlf, 4];
    if (headEnd < 0) return { frames, rest: buffer };
    const lines = buffer.subarray(0, headEnd).toString("utf8").split(/\r?\n/);
    const command = lines.shift();
    const headers = {};
    for (const line of lines) {
      const colon = line.indexOf(":");
      const name = unescapeHeader(line.slice(0, colon));
      if (colon > 0 && !(name in headers)) headers[name] = unescapeHeader(line.slice(colon + 1));
    }
    const bodyStart = headEnd + sep;
    let bodyEnd;
    if (headers["content-length"] !== undefined) {
      bodyEnd = bodyStart + Number(headers["content-length"]);
      if (buffer.length <= bodyEnd) return { frames, rest: buffer }; // body or its NUL not here yet
    } else {
      bodyEnd = buffer.indexOf(0, bodyStart);
      if (bodyEnd < 0) return { frames, rest: buffer };
    }
    frames.push({ command, headers, body: buffer.subarray(bodyStart, bodyEnd).toString("utf8") });
    buffer = buffer.subarray(bodyEnd + 1);
  }
}

// An event back from the broker: into the history and out to every live stream.
function deliver(event) {
  events.unshift(event);
  events.length = Math.min(events.length, 200);
  for (const stream of streams) stream.write(`id: ${event.id}\ndata: ${JSON.stringify(event)}\n\n`);
}

function connectBroker() {
  const ws = new WebSocket(BROKER_URL, ["v12.stomp"]);
  ws.binaryType = "arraybuffer"; // binary frames as bytes (the default is a Blob)
  broker.ws = ws;
  let buffer = Buffer.alloc(0);
  let lastSeen = Date.now();
  let watchdog;
  ws.addEventListener("open", () => {
    ws.send(frame("CONNECT", {
      "accept-version": "1.2", host: BROKER_VHOST, login: BROKER_USER, passcode: BROKER_PASSWORD,
      "heart-beat": `0,${HEARTBEAT_MS}`, // we send none; the broker sends one every HEARTBEAT_MS
    }));
  });
  ws.addEventListener("message", (message) => {
    lastSeen = Date.now();
    const data = typeof message.data === "string" ? Buffer.from(message.data, "utf8") : Buffer.from(message.data);
    const { frames, rest } = takeFrames(Buffer.concat([buffer, data]));
    buffer = rest;
    for (const { command, headers, body } of frames) {
      if (command === "CONNECTED") {
        // Frames on one connection are handled in order: once SUBSCRIBE is sent, every SEND after it
        // comes back to this instance.
        ws.send(frame("SUBSCRIBE", { id: "feed", destination: DESTINATION, ack: "auto" }));
        broker.server = headers.server ?? "unknown";
        broker.connected = true;
        // The broker's heart-beats come every max(its cx, our cy) ms; none if its cx is 0.
        const [brokerCx] = (headers["heart-beat"] ?? "0,0").split(",").map(Number);
        if (brokerCx > 0) {
          const interval = Math.max(brokerCx, HEARTBEAT_MS);
          watchdog = setInterval(() => {
            if (Date.now() - lastSeen > 3 * interval) {
              console.error(`events: no heart-beat from the broker for ${3 * interval} ms, reconnecting`);
              ws.close();
            }
          }, interval);
        }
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
    clearInterval(watchdog);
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
    // Checked again on the socket itself: between the broker's close frame and the "close" event,
    // a send would be dropped without an error.
    if (!broker.connected || broker.ws?.readyState !== WebSocket.OPEN) {
      return json(res, 503, { detail: "the message broker is not connected" });
    }
    // A UUID, not a counter: unique across restarts and events instances, as the stream's ids.
    const event = { id: crypto.randomUUID(), at: new Date().toISOString(), ...body };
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
