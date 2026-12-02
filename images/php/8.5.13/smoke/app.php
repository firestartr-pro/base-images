<?php
// The app php-fpm serves in the smoke test: state in /tmp, extensions, SQLite, OPcache.
$log = '/tmp/hits.log';
file_put_contents($log, ($_SERVER['REQUEST_URI'] ?? '/') . "\n", FILE_APPEND);
$expected = ['bcmath', 'ctype', 'curl', 'dom', 'fileinfo', 'iconv', 'intl', 'mbstring', 'openssl', 'pcntl',
             'pdo_mysql', 'pdo_pgsql', 'pdo_sqlite', 'posix', 'simplexml', 'sodium', 'xml', 'xmlreader',
             'xmlwriter', 'zip', 'Zend OPcache', 'session', 'sqlite3', 'tokenizer'];
$db = new PDO('sqlite::memory:');
$db->exec("CREATE TABLE t (v TEXT); INSERT INTO t VALUES ('smoke')");
header('Content-Type: application/json');
echo json_encode([
    'ok' => true,
    'hits' => count(file($log)),
    'uid' => posix_getuid(),
    'missing' => array_values(array_filter($expected, fn ($e) => !extension_loaded($e))),
    'sqlite' => $db->query('SELECT v FROM t')->fetchColumn(),
    'opcache' => (bool) (opcache_get_status(false)['opcache_enabled'] ?? false),
    'readonly' => @file_put_contents('/app/should-fail', 'x') === false,
]);
