"""players: the arcade's player registry. FastAPI with SQLite in /data (a volume)."""
import os
import platform
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DB = os.environ.get("PLAYERS_DB", "/data/players.db")

app = FastAPI(title="players")


class NewPlayer(BaseModel):
    name: str = Field(min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


with closing(db()) as conn, conn:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS players ("
        " id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,"
        " created TEXT NOT NULL DEFAULT (datetime('now')))"
    )


@app.get("/health")
def health() -> dict:
    with closing(db()) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok", "runtime": f"python {platform.python_version()}"}


@app.post("/players", status_code=201)
def create(player: NewPlayer) -> dict:
    try:
        with closing(db()) as conn, conn:
            cur = conn.execute("INSERT INTO players (name) VALUES (?)", (player.name,))
            row = conn.execute("SELECT * FROM players WHERE id = ?", (cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"player '{player.name}' already exists")
    return dict(row)


@app.get("/players")
def list_players(name: str | None = None) -> list[dict]:
    with closing(db()) as conn:
        if name:
            rows = conn.execute("SELECT * FROM players WHERE name = ?", (name,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM players ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@app.get("/players/{player_id}")
def get(player_id: int) -> dict:
    with closing(db()) as conn:
        row = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
    if row is None:
        raise HTTPException(404, f"player {player_id} not found")
    return dict(row)
