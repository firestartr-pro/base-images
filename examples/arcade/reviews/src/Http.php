<?php

declare(strict_types=1);

namespace Arcade;

/** Small HTTP helpers: JSON replies, and calls to the other services with the curl extension. */
final class Http
{
    public static function reply(int $status, mixed $body): never
    {
        http_response_code($status);
        header('Content-Type: application/json');
        echo json_encode($body);
        exit;
    }

    /** @return array{int, mixed} status and decoded JSON body (0 if the service can't be reached) */
    public static function call(string $method, string $url, ?array $body = null): array
    {
        $curl = curl_init($url);
        curl_setopt_array($curl, [
            CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => 3,
            CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
        ]);
        if ($body !== null) {
            curl_setopt($curl, CURLOPT_POSTFIELDS, json_encode($body));
        }
        $response = curl_exec($curl);
        $status = (int) curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
        return [$response === false ? 0 : $status, json_decode((string) $response, true)];
    }
}
