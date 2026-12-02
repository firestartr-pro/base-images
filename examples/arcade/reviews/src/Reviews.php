<?php

declare(strict_types=1);

namespace Arcade;

use PDO;

/** Reviews stored in SQLite (/data, a volume). */
final class Reviews
{
    public const GAMES = ['snake', 'tetris', 'pong'];

    private PDO $db;

    public function __construct(string $path)
    {
        $this->db = new PDO("sqlite:$path", options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
        $this->db->exec('CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY, player_id INTEGER NOT NULL, player TEXT NOT NULL, game TEXT NOT NULL,
            rating INTEGER NOT NULL, text TEXT NOT NULL, created TEXT NOT NULL DEFAULT (datetime(\'now\')))');
    }

    /** @return list<array<string, mixed>> */
    public function forGame(string $game): array
    {
        $stmt = $this->db->prepare('SELECT * FROM reviews WHERE game = ? ORDER BY id DESC');
        $stmt->execute([$game]);
        return array_map(self::row(...), $stmt->fetchAll(PDO::FETCH_ASSOC));
    }

    /** @return array<string, mixed> */
    public function add(int $playerId, string $player, string $game, int $rating, string $text): array
    {
        $this->db->prepare('INSERT INTO reviews (player_id, player, game, rating, text) VALUES (?, ?, ?, ?, ?)')
            ->execute([$playerId, $player, $game, $rating, $text]);
        $stmt = $this->db->prepare('SELECT * FROM reviews WHERE id = ?');
        $stmt->execute([(int) $this->db->lastInsertId()]);
        return self::row($stmt->fetch(PDO::FETCH_ASSOC));
    }

    public function ping(): void
    {
        $this->db->query('SELECT 1');
    }

    /** @param array<string, mixed> $row */
    private static function row(array $row): array
    {
        return ['id' => (int) $row['id'], 'playerId' => (int) $row['player_id'], 'player' => $row['player'],
                'game' => $row['game'], 'rating' => (int) $row['rating'], 'text' => $row['text'],
                'created' => $row['created']];
    }
}
