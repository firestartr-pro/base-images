package arcade;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;

/**
 * scores: submits scores (checking the player with the players service and the score with the
 * validator), keeps them in a JSON-lines file in /data (a volume), serves leaderboards and
 * publishes every new score to the events service.
 */
public class ScoresService {
    record Score(long id, long playerId, String player, String game, long score, long seconds, String at) {}

    static final ObjectMapper JSON = new ObjectMapper();
    static final HttpClient HTTP = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1) // no h2c upgrade offers to HTTP/1.1 services
            .connectTimeout(Duration.ofSeconds(2)).build();
    static final String PLAYERS = env("PLAYERS_URL", "http://players:8000");
    static final String VALIDATOR = env("VALIDATOR_URL", "http://validator:8080");
    static final String EVENTS = env("EVENTS_URL", "http://events:3000");
    static final Path STORE = Path.of(env("SCORES_FILE", "/data/scores.jsonl"));
    static final List<Score> SCORES = new ArrayList<>();

    static String env(String name, String fallback) {
        String value = System.getenv(name);
        return value == null || value.isBlank() ? fallback : value;
    }

    public static void main(String[] args) throws IOException {
        if (Files.exists(STORE)) {
            for (String line : Files.readAllLines(STORE)) {
                if (!line.isBlank()) SCORES.add(JSON.readValue(line, Score.class));
            }
        }
        HttpServer server = HttpServer.create(new InetSocketAddress(Integer.parseInt(env("PORT", "8080"))), 0);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/", ScoresService::route);
        server.start();
        System.out.printf("scores listening on %d (%d scores loaded)%n", server.getAddress().getPort(), SCORES.size());
    }

    static void route(HttpExchange ex) throws IOException {
        try (ex) {
            String path = ex.getRequestURI().getPath();
            String method = ex.getRequestMethod();
            if (path.equals("/health")) {
                reply(ex, 200, Map.of("status", "ok", "runtime", "java " + Runtime.version()));
            } else if (path.equals("/scores") && method.equals("POST")) {
                submit(ex);
            } else if (path.startsWith("/leaderboard/") && method.equals("GET")) {
                leaderboard(ex, path.substring("/leaderboard/".length()));
            } else {
                reply(ex, 404, Map.of("detail", "not found"));
            }
        } catch (Exception e) {
            reply(ex, 500, Map.of("detail", String.valueOf(e.getMessage())));
        }
    }

    static void submit(HttpExchange ex) throws Exception {
        JsonNode body = JSON.readTree(ex.getRequestBody());
        for (String field : List.of("playerId", "game", "score", "seconds")) {
            if (body == null || !body.hasNonNull(field)) {
                reply(ex, 422, Map.of("detail", field + " is required"));
                return;
            }
        }
        long playerId = body.get("playerId").asLong();
        String game = body.get("game").asText();
        long points = body.get("score").asLong();
        long seconds = body.get("seconds").asLong();

        HttpResponse<String> player = get(PLAYERS + "/players/" + playerId);
        if (player.statusCode() == 404) {
            reply(ex, 404, Map.of("detail", "player " + playerId + " not found"));
            return;
        }
        if (player.statusCode() != 200) {
            reply(ex, 502, Map.of("detail", "players service answered " + player.statusCode()));
            return;
        }
        HttpResponse<String> check = get(VALIDATOR + "/validate?game=" + URLEncoder.encode(game, StandardCharsets.UTF_8)
                + "&score=" + points + "&seconds=" + seconds);
        if (check.statusCode() != 200) {
            reply(ex, 422, Map.of("detail", JSON.readTree(check.body()).path("reason").asText("rejected")));
            return;
        }

        Score score;
        synchronized (SCORES) {
            score = new Score(SCORES.size() + 1, playerId, JSON.readTree(player.body()).path("name").asText(),
                    game, points, seconds, Instant.now().toString());
            Files.writeString(STORE, JSON.writeValueAsString(score) + "\n",
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            SCORES.add(score);
        }
        publish(score);
        ObjectNode out = JSON.valueToTree(score);
        out.put("rank", ranking(game, 1000).indexOf(score) + 1);
        reply(ex, 201, out);
    }

    static void leaderboard(HttpExchange ex, String game) throws IOException {
        String query = ex.getRequestURI().getQuery();
        int limit = query != null && query.startsWith("limit=") ? Integer.parseInt(query.substring(6)) : 10;
        List<Map<String, Object>> rows = new ArrayList<>();
        List<Score> ranked = ranking(game, limit);
        for (int i = 0; i < ranked.size(); i++) {
            Score s = ranked.get(i);
            rows.add(Map.of("rank", i + 1, "playerId", s.playerId(), "player", s.player(), "score", s.score()));
        }
        reply(ex, 200, rows);
    }

    static List<Score> ranking(String game, int limit) {
        synchronized (SCORES) {
            return SCORES.stream()
                    .filter(s -> s.game().equals(game))
                    .sorted(Comparator.comparingLong(Score::score).reversed().thenComparingLong(Score::id))
                    .limit(limit)
                    .toList();
        }
    }

    /** Best effort: the score is saved even if the events service is down. */
    static void publish(Score score) throws IOException {
        String event = JSON.writeValueAsString(Map.of("type", "score", "game", score.game(),
                "player", score.player(), "score", score.score()));
        HTTP.sendAsync(HttpRequest.newBuilder(URI.create(EVENTS + "/events"))
                        .header("Content-Type", "application/json")
                        .POST(HttpRequest.BodyPublishers.ofString(event)).build(),
                HttpResponse.BodyHandlers.discarding());
    }

    static HttpResponse<String> get(String url) throws Exception {
        return HTTP.send(HttpRequest.newBuilder(URI.create(url)).timeout(Duration.ofSeconds(3)).build(),
                HttpResponse.BodyHandlers.ofString());
    }

    static void reply(HttpExchange ex, int status, Object body) throws IOException {
        byte[] bytes = JSON.writeValueAsBytes(body);
        ex.getResponseHeaders().set("Content-Type", "application/json");
        ex.sendResponseHeaders(status, bytes.length);
        ex.getResponseBody().write(bytes);
    }
}
