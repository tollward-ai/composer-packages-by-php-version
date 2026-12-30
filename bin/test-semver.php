<?php
/** Compares static/semver.js with Composer's own answers, for every PHP constraint in the metadata. php bin/test-semver.php (needs node) */
declare(strict_types=1);
require 'phar://C:/composer/composer.phar/vendor/autoload.php';
use Composer\MetadataMinifier\MetadataMinifier; use Composer\Semver\Semver;
$dir = str_replace('\\', '/', dirname(__DIR__)); $c = [];
foreach (glob("$dir/out/meta/*.json") as $i => $f) foreach (json_decode((string) file_get_contents($f), true)['packages'] as $vs) foreach (MetadataMinifier::expand($vs) as $v) { if (isset($v['require']['php'])) $c[$v['require']['php']] = 1; foreach ($v['require'] ?? [] as $k => $x) if (str_starts_with($k, 'ext-') || $k === 'php-64bit') $c[$x] = 1; }
foreach (['>8.5', '8.6', '>=8.6', '<=8.6', '<8.6', '8.6.*', '^8.6', '~8', '~8.6.0', '8.2 - 8.5', '8.2 - 8.6.0', '!=8.6.1', '>=8.6.0RC1', '^8', '^0.3', '>= 8.1 , < 8.7', '^8.1 | ^9', 'v8.6.1', '*', '>8.6.1', '<8.6.1'] as $x) $c[$x] = 1;
$V = ['5.6.40', '7.0.0', '7.4.33', '8.0.30', '8.1.0', '8.2.29', '8.3.1', '8.4.29', '8.5.0', '8.5.14', '8.6.0', '8.6.1', '8.7.0', '9.0.0', '1.22.8', '6.3.0']; $want = [];
foreach (array_keys($c) as $x) { $x = (string) $x; foreach ($V as $v) { try { $want[$x][$v] = Semver::satisfies($v, $x); } catch (Throwable) { $want[$x][$v] = null; } } }
file_put_contents("$dir/out/semver-cases.json", json_encode($want));
passthru('node ' . escapeshellarg("$dir/bin/test-semver.js"), $code); exit($code);
