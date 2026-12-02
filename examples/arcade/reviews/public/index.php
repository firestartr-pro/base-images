<?php

// Front controller of the reviews service (php-fpm, behind the nginx of the php template's "web" target).
//   GET  /health
//   GET  /reviews?game=snake
//   POST /reviews {"playerId": 1, "game": "snake", "rating": 5, "text": "..."}

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use Arcade\Http;
use Arcade\Reviews;

$players = getenv('PLAYERS_URL') ?: 'http://players:8000';
$events = getenv('EVENTS_URL') ?: 'http://events:3000';
$reviews = new Reviews(getenv('REVIEWS_DB') ?: '/data/reviews.db');
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';

if ($path === '/health') {
    $reviews->ping();
    Http::reply(200, ['status' => 'ok', 'runtime' => 'php ' . PHP_VERSION]);
}

if ($path === '/reviews' && $method === 'GET') {
    $game = (string) ($_GET['game'] ?? '');
    in_array($game, Reviews::GAMES, true) || Http::reply(422, ['detail' => "unknown game '$game'"]);
    Http::reply(200, $reviews->forGame($game));
}

if ($path === '/reviews' && $method === 'POST') {
    $in = json_decode(file_get_contents('php://input') ?: '', true);
    is_array($in) || Http::reply(422, ['detail' => 'expected a JSON object']);
    $game = (string) ($in['game'] ?? '');
    $rating = $in['rating'] ?? null;
    $text = trim((string) ($in['text'] ?? ''));
    $playerId = (int) ($in['playerId'] ?? 0);
    in_array($game, Reviews::GAMES, true) || Http::reply(422, ['detail' => "unknown game '$game'"]);
    (is_int($rating) && $rating >= 1 && $rating <= 5) || Http::reply(422, ['detail' => 'rating must be 1 to 5']);
    ($text !== '' && mb_strlen($text) <= 280) || Http::reply(422, ['detail' => 'text must be 1 to 280 characters']);

    [$status, $player] = Http::call('GET', "$players/players/$playerId");
    $status === 404 && Http::reply(404, ['detail' => "player $playerId not found"]);
    $status === 200 || Http::reply(502, ['detail' => "players service answered $status"]);

    $review = $reviews->add($playerId, $player['name'], $game, $rating, $text);
    // Best effort: the review is saved even if the events service is down.
    Http::call('POST', "$events/events", ['type' => 'review', 'game' => $game, 'player' => $player['name'],
                                          'rating' => $rating]);
    Http::reply(201, $review);
}

Http::reply(404, ['detail' => 'not found']);
