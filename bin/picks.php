<?php /* Known holes in what Composer installs on PHP 8.6 when the newest release refuses. Reads out/verify.json, writes out/picks.json */
require 'phar://C:/composer/composer.phar/vendor/autoload.php'; use Composer\Semver\Semver; use Composer\MetadataMinifier\MetadataMinifier;
$d = dirname(__DIR__) . '/out'; $a = json_decode(file_get_contents("$d/advisories.json"), true); $out = [];
foreach (json_decode(file_get_contents("$d/verify.json"), true) as $n => $o) { if (!array_key_exists('picks', $o)) continue; $h = []; $t = '';
  foreach (MetadataMinifier::expand(json_decode(file_get_contents("$d/meta/" . str_replace('/', '~', $n) . '.json'), true)['packages'][$n]) as $v) if ($v['version'] === $o['picks']) $t = substr($v['time'], 0, 10);
  if ($o['picks']) foreach ($a[$n] ?? [] as $x) if (Semver::satisfies($o['picks'], $x['affectedVersions'])) $h[] = ['title' => $x['title'], 'cve' => $x['cve'], 'link' => $x['link'], 'severity' => $x['severity'] ?? null];
  $out[$n] = $o + ['picks_date' => $t, 'holes' => $h]; echo $n, ' ', $o['version'], ' -> ', $o['picks'] ?? 'nothing', " $t ", count($h), ' holes ', implode('; ', array_map(fn($x) => ($x['cve'] ?? '-') . ' ' . $x['severity'] . ' ' . $x['title'], $h)), "\n"; }
file_put_contents("$d/picks.json", json_encode($out, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
