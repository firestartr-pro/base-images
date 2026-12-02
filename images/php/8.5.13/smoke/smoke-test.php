<?php
// Smoke test: php-fpm under production constraints, driven by a PHP CLI script (the image has no
// shell, and no FastCGI client).
//
// scripts/test runs it with --read-only, --tmpfs /tmp, --cap-drop ALL,
// --security-opt no-new-privileges and uid 65532. It starts php-fpm with the image's own
// configuration, sends three FastCGI requests for app.php on port 9000, and checks the responses.

function check(bool $ok, string $what): void
{
    if (!$ok) {
        fwrite(STDERR, "smoke FAILED: $what\n");
        if (is_file('/tmp/php-fpm.log')) {
            fwrite(STDERR, file_get_contents('/tmp/php-fpm.log'));
        }
        exit(1);
    }
}

// FastCGI record: version 1, type, request id 1, content length, no padding.
function record(int $type, string $content): string
{
    return pack('CCnnCx', 1, $type, 1, strlen($content), 0) . $content;
}

function pair(string $name, string $value): string
{
    $len = fn (int $n) => $n < 128 ? chr($n) : pack('N', $n | 0x80000000);
    return $len(strlen($name)) . $len(strlen($value)) . $name . $value;
}

function fastcgi(string $script, string $uri): string
{
    $sock = @stream_socket_client('tcp://127.0.0.1:9000', $errno, $error, 2);
    check($sock !== false, "connect to php-fpm: $error");
    $params = ['SCRIPT_FILENAME' => $script, 'REQUEST_METHOD' => 'GET', 'REQUEST_URI' => $uri,
               'SERVER_PROTOCOL' => 'HTTP/1.1', 'GATEWAY_INTERFACE' => 'CGI/1.1'];
    $body = implode('', array_map(fn ($k) => pair($k, $params[$k]), array_keys($params)));
    fwrite($sock, record(1, pack('nCx5', 1, 0)) . record(4, $body) . record(4, '') . record(5, ''));
    $stdout = '';
    while (($header = fread($sock, 8)) !== false && strlen($header) === 8) {
        $h = unpack('Cversion/Ctype/nid/nlength/Cpadding', $header);
        $content = $h['length'] ? stream_get_contents($sock, $h['length']) : '';
        if ($h['padding']) {
            fread($sock, $h['padding']);
        }
        if ($h['type'] === 6) {
            $stdout .= $content;
        } elseif ($h['type'] === 3) {
            break;
        }
    }
    fclose($sock);
    return $stdout;
}

check(posix_getuid() === 65532 && posix_getgid() === 65532, 'must run as nonroot');

// php-fpm with the image's configuration: foreground, logs to stderr (here, a file), port 9000.
$fpm = proc_open(['/usr/bin/php-fpm'], [0 => ['file', '/dev/null', 'r'], 1 => ['file', '/tmp/php-fpm.log', 'a'],
                 2 => ['file', '/tmp/php-fpm.log', 'a']], $pipes);
check(is_resource($fpm), 'start php-fpm');
for ($i = 0; $i < 40 && !@stream_socket_client('tcp://127.0.0.1:9000', $e, $s, 1); $i++) {
    usleep(250000);
}

for ($i = 0; $i < 3; $i++) {
    $response = fastcgi('/smoke/app.php', '/health');
}
proc_terminate($fpm);
proc_close($fpm);

[$headers, $body] = explode("\r\n\r\n", $response, 2) + [1 => ''];
$data = json_decode($body, true);
check(is_array($data), "php-fpm response: $response");
check($data['ok'] === true && $data['hits'] === 3, "state: $body");
check($data['uid'] === 65532, 'php-fpm workers run as nonroot');
check($data['missing'] === [], 'extensions missing: ' . implode(', ', $data['missing']));
check($data['sqlite'] === 'smoke', 'PDO SQLite');
check($data['opcache'] === true, 'OPcache enabled in php-fpm');
check($data['readonly'] === true, 'writing /app must fail on a read-only root filesystem');
check(!str_contains($headers, 'X-Powered-By'), 'expose_php is off');

$ext = count(get_loaded_extensions());
echo "smoke ok: php-fpm " . PHP_VERSION . " over FastCGI, $ext extensions, PDO SQLite, OPcache, files on read-only rootfs as uid 65532\n";
