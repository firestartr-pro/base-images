// The arcade's single-page app. Everything goes through /api (nginx -> gateway -> services).
import "./style.css";

type Player = { id: number; name: string };
type Row = { rank: number; player: string; score: number };
type Review = { player: string; rating: number; text: string };
type Health = { status: string; services: Record<string, { status: string; runtime?: string }> };

const GAMES = ["snake", "tetris", "pong"] as const;
const $ = <T extends HTMLElement>(selector: string) => document.querySelector<T>(selector)!;

async function api<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
  return data as T;
}

function escape(text: string): string {
  return text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

let player: Player | null = JSON.parse(localStorage.getItem("arcade-player") ?? "null");

function renderPlayer(message = "") {
  $("#player").innerHTML = player
    ? `<h2>Player</h2><p>Playing as <b>${escape(player.name)}</b> (#${player.id})</p>
       <button id="logout">Switch player</button>`
    : `<h2>Player</h2><form id="join"><input name="name" placeholder="name" required>
       <button>Join</button></form><p class="error">${escape(message)}</p>`;
  $("#player").querySelector("#logout")?.addEventListener("click", () => {
    player = null;
    localStorage.removeItem("arcade-player");
    renderPlayer();
  });
  $("#player").querySelector<HTMLFormElement>("#join")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = new FormData(e.target as HTMLFormElement).get("name");
    try {
      player = await api<Player>("/players", { name });
      localStorage.setItem("arcade-player", JSON.stringify(player));
      renderPlayer();
    } catch (err) {
      renderPlayer((err as Error).message);
    }
  });
}

async function renderGame(game: string) {
  const box = $(`#game-${game}`);
  const [board, reviews] = await Promise.all([
    api<Row[]>(`/leaderboard/${game}?limit=5`),
    api<Review[]>(`/reviews?game=${game}`),
  ]);
  box.querySelector(".board")!.innerHTML =
    board.map((r) => `<li>${escape(r.player)} — ${r.score}</li>`).join("") || "<li>no scores yet</li>";
  box.querySelector(".reviews")!.innerHTML =
    reviews.slice(0, 3).map((r) => `<li>${"★".repeat(r.rating)} ${escape(r.text)} — ${escape(r.player)}</li>`).join("")
    || "<li>no reviews yet</li>";
}

function renderGames() {
  $("#games").innerHTML = `<h2>Games</h2><div class="games">${GAMES.map((game) => `
    <div class="game" id="game-${game}">
      <h3>${game.toUpperCase()}</h3>
      <form class="score"><input name="score" type="number" min="0" placeholder="score" required>
        <input name="seconds" type="number" min="1" placeholder="seconds" required><button>Submit score</button></form>
      <ol class="board"></ol>
      <form class="review"><select name="rating">${[5, 4, 3, 2, 1].map((r) => `<option>${r}</option>`).join("")}</select>
        <input name="text" placeholder="your review" required><button>Review</button></form>
      <ul class="reviews"></ul>
      <p class="message"></p>
    </div>`).join("")}</div>`;
  for (const game of GAMES) {
    const box = $(`#game-${game}`);
    const message = box.querySelector(".message")!;
    const submit = (selector: string, send: (form: FormData) => Promise<unknown>) =>
      box.querySelector(selector)!.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!player) return void (message.textContent = "Join first.");
        try {
          await send(new FormData(e.target as HTMLFormElement));
          (e.target as HTMLFormElement).reset();
          message.textContent = "";
          await renderGame(game);
        } catch (err) {
          message.className = "message error";
          message.textContent = (err as Error).message;
        }
      });
    submit(".score", (f) => api("/scores", { playerId: player!.id, game, score: Number(f.get("score")), seconds: Number(f.get("seconds")) }));
    submit(".review", (f) => api("/reviews", { playerId: player!.id, game, rating: Number(f.get("rating")), text: f.get("text") }));
    renderGame(game).catch(() => {});
  }
}

function followEvents() {
  const list = $("#events");
  const stream = new EventSource("/api/events/stream");
  stream.onmessage = (message) => {
    const e = JSON.parse(message.data);
    const what = e.type === "score" ? `scored ${e.score} at ${e.game}` : `rated ${e.game} ${"★".repeat(e.rating)}`;
    list.insertAdjacentHTML("afterbegin", `<li>${escape(e.player)} ${what}</li>`);
    if (GAMES.includes(e.game)) renderGame(e.game).catch(() => {});
  };
}

async function renderHealth() {
  const res = await fetch("/api/health");
  const health = (await res.json()) as Health;
  $("#services").innerHTML = Object.entries(health.services).sort().map(([name, s]) =>
    `<tr><td>${name}</td><td class="${s.status === "ok" ? "ok" : "error"}">${escape(s.status)}</td>
     <td>${escape(s.runtime ?? "")}</td></tr>`).join("");
}

renderPlayer();
renderGames();
followEvents();
renderHealth();
setInterval(renderHealth, 15000);
