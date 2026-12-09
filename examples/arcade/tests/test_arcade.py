"""Integration tests of the arcade, run from a container built with the python template.

Every request goes to the site's nginx (BASE_URL), so each one crosses the whole stack:
nginx (spa) -> gateway (go) -> players (python) / scores (java) -> validator (rust)
                            -> reviews (nginx + php-fpm) / events (node) <-> rabbitmq.

    python3 -m unittest -v test_arcade                 the whole suite (the first run)
    python3 -m unittest -v test_arcade.AfterRestart    after restarting the stateful services
"""
import json
import os
import queue
import re
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("BASE_URL", "http://web:8080")
SERVICES = {"gateway", "players", "scores", "validator", "reviews", "events", "rabbitmq"}
# Created by the first run and checked again after the restart (volumes).
KEEPER = "keeper-of-scores"


def call(method, path, body=None, timeout=10):
    """Returns (status, headers, decoded body)."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            status, headers, raw = res.status, res.headers, res.read()
    except urllib.error.HTTPError as err:
        with err:
            status, headers, raw = err.code, err.headers, err.read()
    text = raw.decode()
    is_json = headers.get("Content-Type", "").startswith("application/json")
    return status, headers, (json.loads(text) if is_json and text else text)


def follow_stream():
    """Follows /api/events/stream in a thread. Returns a queue of the events it receives, once the
    stream is connected."""
    received = queue.Queue()
    ready = threading.Event()

    def follow():
        with urllib.request.urlopen(BASE + "/api/events/stream", timeout=20) as stream:
            for raw in stream:
                line = raw.decode().strip()
                if line == ": connected":
                    ready.set()
                elif line.startswith("data: "):
                    received.put(json.loads(line[6:]))

    threading.Thread(target=follow, daemon=True).start()
    assert ready.wait(10), "the event stream did not connect"
    return received


def wait_for(received, player, types):
    """Waits until the stream has delivered an event of each type for the player."""
    seen = set()
    while seen != types:
        event = received.get(timeout=10)
        if event.get("player") == player:
            seen.add(event["type"])


def new_player(prefix="p"):
    status, _, player = call("POST", "/api/players", {"name": f"{prefix}-{uuid.uuid4().hex[:8]}"})
    assert status == 201, player
    return player


class Site(unittest.TestCase):
    """The spa template: nginx serving the built site."""

    def test_index(self):
        """The home page is served by nginx, never cached so a deploy is picked up."""
        status, headers, body = call("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("RETRO ARCADE", body)
        self.assertEqual(headers["Cache-Control"], "no-cache")

    def test_client_side_routes_get_the_index(self):
        """An app route (/games/snake/leaderboard) gets index.html: client-side routing."""
        status, _, body = call("GET", "/games/snake/leaderboard")
        self.assertEqual(status, 200)
        self.assertIn("RETRO ARCADE", body)

    def test_hashed_assets_are_cached_for_a_year(self):
        """Built assets with a content hash in their name are cached as immutable."""
        _, _, body = call("GET", "/")
        script = re.search(r'src="(/assets/[^"]+\.js)"', body).group(1)
        status, headers, _ = call("GET", script)
        self.assertEqual(status, 200)
        self.assertIn("immutable", headers["Cache-Control"])

    def test_healthz_and_no_version_header(self):
        """nginx answers /healthz and doesn't reveal its version."""
        status, headers, body = call("GET", "/healthz")
        self.assertEqual((status, body), (200, "ok\n"))
        self.assertEqual(headers["Server"], "nginx")


class Health(unittest.TestCase):
    """The gateway (Go) and every service behind it."""

    def test_every_service_is_up_and_reports_its_runtime(self):
        """The gateway reaches all six services and RabbitMQ, and each reports its runtime."""
        status, _, health = call("GET", "/api/health")
        self.assertEqual(status, 200, health)
        self.assertEqual(set(health["services"]), SERVICES)
        expected = {"gateway": "go", "players": "python", "scores": "java", "validator": "rustc",
                    "reviews": "php", "events": "node", "rabbitmq": "rabbitmq 4."}
        for name, prefix in expected.items():
            self.assertEqual(health["services"][name]["status"], "ok", name)
            self.assertTrue(health["services"][name]["runtime"].startswith(prefix), health["services"][name])


class Players(unittest.TestCase):
    """players: Python (FastAPI) and SQLite."""

    def test_register_and_fetch(self):
        """A player is registered (python, SQLite) and read back through the gateway."""
        player = new_player()
        status, _, fetched = call("GET", f"/api/players/{player['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["name"], player["name"])

    def test_duplicate_name_is_a_conflict(self):
        """Registering a taken name is refused with 409."""
        player = new_player()
        status, _, _ = call("POST", "/api/players", {"name": player["name"]})
        self.assertEqual(status, 409)

    def test_invalid_name_is_rejected(self):
        """An invalid name is refused by FastAPI's validation with 422."""
        status, _, _ = call("POST", "/api/players", {"name": "x"})
        self.assertEqual(status, 422)

    def test_unknown_player(self):
        """An unknown player id answers 404."""
        status, _, _ = call("GET", "/api/players/999999")
        self.assertEqual(status, 404)


class Scores(unittest.TestCase):
    """scores: Java, calling players (Python) and the validator (Rust)."""

    def test_score_is_ranked_on_the_leaderboard(self):
        """A score (java) is checked with players and the validator, stored, and ranked."""
        player = new_player("ace")
        status, _, score = call("POST", "/api/scores",
                                {"playerId": player["id"], "game": "tetris", "score": 23000, "seconds": 120})
        self.assertEqual(status, 201, score)
        self.assertEqual(score["player"], player["name"])
        self.assertGreaterEqual(score["rank"], 1)
        _, _, board = call("GET", "/api/leaderboard/tetris?limit=100")
        self.assertIn(player["name"], [row["player"] for row in board])
        self.assertEqual([row["rank"] for row in board], list(range(1, len(board) + 1)))
        self.assertEqual([row["score"] for row in board], sorted((row["score"] for row in board), reverse=True))

    def test_impossible_score_is_rejected_by_the_validator(self):
        """An impossible score is rejected by the validator (rust), through java."""
        player = new_player()
        status, _, error = call("POST", "/api/scores",
                                {"playerId": player["id"], "game": "pong", "score": 500, "seconds": 10})
        self.assertEqual(status, 422)
        self.assertIn("points per second", error["detail"])

    def test_unknown_game_is_rejected(self):
        """A score for a game that doesn't exist is rejected."""
        player = new_player()
        status, _, error = call("POST", "/api/scores",
                                {"playerId": player["id"], "game": "chess", "score": 1, "seconds": 1})
        self.assertEqual(status, 422)
        self.assertIn("unknown game", error["detail"])

    def test_unknown_player_is_rejected(self):
        """A score for an unknown player is rejected after java asks python."""
        status, _, _ = call("POST", "/api/scores", {"playerId": 999999, "game": "snake", "score": 1, "seconds": 1})
        self.assertEqual(status, 404)

    def test_validator_through_the_gateway(self):
        """The validator (rust) answers directly through the gateway."""
        status, _, verdict = call("GET", "/api/validate?game=snake&score=100&seconds=10")
        self.assertEqual((status, verdict["valid"]), (200, True))


class Reviews(unittest.TestCase):
    """reviews: php-fpm behind the php template's nginx."""

    def test_review_is_listed(self):
        """A review is stored by php-fpm (SQLite) behind its nginx, and listed."""
        player = new_player()
        status, _, review = call("POST", "/api/reviews",
                                 {"playerId": player["id"], "game": "snake", "rating": 5, "text": "Classic!"})
        self.assertEqual(status, 201, review)
        _, _, reviews = call("GET", "/api/reviews?game=snake")
        self.assertIn(review["id"], [r["id"] for r in reviews])

    def test_invalid_rating(self):
        """A rating outside 1 to 5 is refused with 422."""
        player = new_player()
        status, _, _ = call("POST", "/api/reviews",
                            {"playerId": player["id"], "game": "snake", "rating": 6, "text": "too good"})
        self.assertEqual(status, 422)

    def test_unknown_player(self):
        """A review by an unknown player is refused after php asks python."""
        status, _, _ = call("POST", "/api/reviews", {"playerId": 999999, "game": "pong", "rating": 3, "text": "meh"})
        self.assertEqual(status, 404)

    def test_php_files_and_dotfiles_are_not_served_raw(self):
        """nginx denies dotfiles and never serves PHP source."""
        status, _, body = call("GET", "/api/reviews/.env")
        self.assertIn(status, (403, 404))
        self.assertNotIn("<?php", str(body))


class Events(unittest.TestCase):
    """events: Node.js server-sent events, end to end, through RabbitMQ."""

    def test_scores_and_reviews_reach_the_live_stream(self):
        """A score and a review reach a live event stream (nginx -> gateway -> node -> RabbitMQ -> node, unbuffered)."""
        received = follow_stream()
        player = new_player("live")
        call("POST", "/api/scores", {"playerId": player["id"], "game": "snake", "score": 300, "seconds": 60})
        call("POST", "/api/reviews", {"playerId": player["id"], "game": "snake", "rating": 4, "text": "Live!"})
        wait_for(received, player["name"], {"score", "review"})

        _, _, history = call("GET", "/api/events?type=score")
        self.assertIn(player["name"], [e["player"] for e in history])

    def test_events_go_through_rabbitmq(self):
        """events is connected to RabbitMQ (Web-STOMP, the vhost RABBITMQ_VHOST created) and every event it publishes comes back from the broker."""
        status, _, before = call("GET", "/api/events/broker")
        self.assertEqual(status, 200, before)
        self.assertTrue(before["connected"], before)
        self.assertTrue(before["server"].startswith("RabbitMQ/4."), before)
        self.assertEqual(before["vhost"], "arcade")
        received = follow_stream()
        player = new_player("broker")
        call("POST", "/api/reviews", {"playerId": player["id"], "game": "pong", "rating": 3, "text": "via the broker"})
        wait_for(received, player["name"], {"review"})
        _, _, after = call("GET", "/api/events/broker")
        self.assertGreater(after["published"], before["published"])
        self.assertGreater(after["received"], before["received"])


class Persistence(unittest.TestCase):
    """Writes the records AfterRestart looks for (idempotent: the name may already exist)."""

    def test_keeper_has_a_score_and_a_review(self):
        """Writes a player, score and review that must survive a restart."""
        status, _, player = call("POST", "/api/players", {"name": KEEPER})
        if status == 409:
            player = call("GET", f"/api/players?name={KEEPER}")[2][0]
        else:
            self.assertEqual(status, 201, player)
        status, _, score = call("POST", "/api/scores",
                                {"playerId": player["id"], "game": "pong", "score": 99, "seconds": 3600})
        self.assertEqual(status, 201, score)
        status, _, review = call("POST", "/api/reviews",
                                 {"playerId": player["id"], "game": "pong", "rating": 5, "text": "kept"})
        self.assertEqual(status, 201, review)


@unittest.skipUnless(os.environ.get("ARCADE_PHASE") == "after-restart", "only after the services restart")
class AfterRestart(unittest.TestCase):
    """The data of the first run survived a restart (SQLite and JSON lines on volumes), and events
    reconnected to the restarted broker."""

    def test_player_survived(self):
        """The player written before the restart is still there (SQLite volume)."""
        _, _, players = call("GET", f"/api/players?name={KEEPER}")
        self.assertEqual(len(players), 1)

    def test_score_survived(self):
        """The score written before the restart is still ranked (JSON lines volume)."""
        _, _, board = call("GET", "/api/leaderboard/pong?limit=1000")
        self.assertIn(KEEPER, [row["player"] for row in board])

    def test_review_survived(self):
        """The review written before the restart is still listed (SQLite volume)."""
        _, _, reviews = call("GET", "/api/reviews?game=pong")
        self.assertIn(KEEPER, [r["player"] for r in reviews])

    def test_live_feed_after_the_broker_restarted(self):
        """events reconnected to the restarted RabbitMQ (its user and vhost on the data volume), and the live feed works again."""
        # events can look healthy for a while after the broker restarts, before it has reconnected
        # (its healthcheck only fails after several misses): wait for the connection itself, or the
        # review's event is published to nowhere (reviews publishes it best-effort).
        for _ in range(60):
            status, _, broker = call("GET", "/api/events/broker")
            if status == 200 and broker.get("connected"):
                break
            time.sleep(1)
        self.assertTrue(broker.get("connected"), broker)
        received = follow_stream()
        _, _, player = call("GET", f"/api/players?name={KEEPER}")
        # The first request after a restart can hit a connection the gateway kept open to the old
        # container (a POST isn't retried by the proxy): retry until the review is created.
        for _ in range(10):
            status, _, review = call("POST", "/api/reviews",
                                     {"playerId": player[0]["id"], "game": "snake", "rating": 5, "text": "after the restart"})
            if status == 201:
                break
            time.sleep(1)
        self.assertEqual(status, 201, review)
        wait_for(received, KEEPER, {"review"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
