<?php
/**
 * For each popular package: the newest stable release for every PHP version, what blocks it on 8.6 (its own rule or a package
 * it needs), known security holes, and compact lists of rules for the checker. php bin/analyze.php   writes out/facts.json, out/rules.json
 */
declare(strict_types=1);
require 'phar://C:/composer/composer.phar/vendor/autoload.php';
use Composer\MetadataMinifier\MetadataMinifier; use Composer\Semver\{Semver, VersionParser, Comparator};
const PHPS = ['7.4' => '7.4.33', '8.0' => '8.0.30', '8.1' => '8.1.34', '8.2' => '8.2.32', '8.3' => '8.3.35', '8.4' => '8.4.29', '8.5' => '8.5.14', '8.6' => '8.6.1'];
$dir = dirname(__DIR__) . '/out';
$cache = [];
$ok = static function (string $v, ?string $c) use (&$cache): bool { return $c === null || ($cache["$v|$c"] ??= (static function () use ($v, $c) { try { return Semver::satisfies($v, $c); } catch (Throwable) { return false; } })()); };
$virtual = array_flip(json_decode((string) file_get_contents("$dir/virtual.json"), true));
$advisories = json_decode((string) file_get_contents("$dir/advisories.json"), true);
$mem = [];
$versions = static function (string $name) use (&$mem, $dir): ?array {
    if (array_key_exists($name, $mem)) return $mem[$name];
    $f = "$dir/meta/" . str_replace('/', '~', $name) . '.json';
    if (!is_file($f)) return $mem[$name] = null;
    $all = MetadataMinifier::expand(json_decode((string) file_get_contents($f), true)['packages'][$name]);
    $out = [];
    foreach ($all as $v) {
        $r = $v['require'] ?? []; if (!is_array($r)) $r = [];
        $out[] = ['v' => $v['version'], 'n' => $v['version_normalized'], 'stable' => VersionParser::parseStability($v['version']) === 'stable', 'time' => substr($v['time'] ?? '', 0, 10), 'php' => $r['php'] ?? null, 'req' => $r,
            'type' => $v['type'] ?? 'library', 'abandoned' => $v['abandoned'] ?? false, 'dist' => $v['dist']['url'] ?? '', 'source' => $v['source']['url'] ?? '', 'desc' => $v['description'] ?? ''];
    }
    usort($out, static fn($a, $b) => Comparator::equalTo($a['n'], $b['n']) ? 0 : (Comparator::greaterThan($a['n'], $b['n']) ? -1 : 1));
    return $mem[$name] = $out;
};
/** Is there a release within the rule whose needs can be met on this PHP? A cycle counts as fine. null = yes, otherwise the names that stop it. */
$memo = [];
$stops = static function (string $name, string $rule, string $php, array $path) use (&$stops, &$memo, $versions, $virtual, $ok): ?array {
    if (isset($virtual[$name]) || in_array($name, $path, true) || count($path) > 12) return null;
    $k = "$name|$rule|$php"; if (array_key_exists($k, $memo)) return $memo[$k];
    $vs = $versions($name); if ($vs === null) return $memo[$k] = null;
    $why = null; $tried = 0;
    foreach ($vs as $v) {
        if (!$v['stable'] || !$ok($v['v'], $rule)) continue;
        if (++$tried > 40) break;
        if (!$ok(PHPS[$php], $v['php'])) { $why ??= [[$name, $v['v'], $v['php']]]; continue; }
        $bad = null;
        foreach ($v['req'] as $n => $r) if (str_contains($n, '/') && ($bad = $stops($n, $r, $php, [...$path, $name])) !== null) break;
        if ($bad === null) return $memo[$k] = null;
        $why ??= [[$name, $v['v'], null], ...$bad];
    }
    return $memo[$k] = $tried === 0 ? null : $why;   // no stable release in the rule: not something PHP decides
};
$facts = $rules = [];
foreach (json_decode((string) file_get_contents("$dir/popular.json"), true) as $rank => $p) {
    $name = $p['name']; $vs = $versions($name); $st = array_values(array_filter($vs, static fn($v) => $v['stable']));
    if ($st === []) continue;
    $l = $st[0]; $f = ['name' => $name, 'rank' => $rank + 1, 'downloads' => $p['downloads'], 'desc' => $l['desc'], 'type' => $l['type'], 'abandoned' => $vs[0]['abandoned'], 'stable' => $l['v'], 'date' => $l['time'], 'php' => $l['php'], 'dist' => $l['dist'], 'source' => preg_replace('/\.git$/', '', $l['source'])];
    $f['ext'] = (object) array_filter($l['req'], static fn($k) => str_starts_with($k, 'ext-'), ARRAY_FILTER_USE_KEY);
    foreach (PHPS as $k => $v) {
        $new = $since = $before = null; $open = true; $pinned = null;
        foreach ($st as $s) {
            $yes = $ok($v, $s['php']);
            if ($yes && $new === null) { $new = $s; }
            if ($open) { if ($yes) $since = $s; else { $before = $s; $open = false; } }
        }
        $holes = [];
        if ($new !== null) foreach ($advisories[$name] ?? [] as $a) try { if (Semver::satisfies($new['v'], $a['affectedVersions'])) $holes[$a['cve'] ?: $a['title']] = ['title' => $a['title'], 'cve' => $a['cve'], 'link' => $a['link'], 'severity' => $a['severity'] ?? null]; } catch (Throwable) {}
        $f['for'][$k] = $new === null ? null : ['v' => $new['v'], 'date' => $new['time'], 'php' => $new['php'], 'holes' => array_values($holes),
            'since' => $since !== null && $before !== null ? [$since['v'], $since['time'], $before['v'], $before['php']] : null];
    }
    if ($f['for']['8.6'] !== null) $f['stopped'] = $stops($name, $f['for']['8.6']['v'], '8.6', []);
    if (($f['stopped'] ?? null) !== null) { $f['installable'] = null; foreach ($st as $s) if ($ok(PHPS['8.6'], $s['php']) && $stops($name, $s['v'], '8.6', []) === null) { $f['installable'] = [$s['v'], $s['time']]; break; } }
    // release lines: major versions, with the PHP versions their newest release allows
    foreach ($st as $s) { $m = strtok(ltrim($s['v'], 'vV'), '.'); $f['lines'][$m] ??= ['v' => $s['v'], 'date' => $s['time'], 'php' => $s['php'], 'on' => array_keys(array_filter(PHPS, static fn($x) => $ok($x, $s['php']))), 'n' => 0]; $f['lines'][$m]['n']++; $f['lines'][$m]['first'] = $s['time']; }
    $f['lines'] = array_slice(array_values($f['lines']), 0, 8);
    if (!$ok(PHPS['8.6'], $l['php'])) foreach ($vs as $a) if (!$a['stable'] && $ok(PHPS['8.6'], $a['php']) && Comparator::greaterThan($a['n'], $l['n'])) { $f['pre'] = $a['v']; break; }
    $facts[] = $f;
    // for the checker: [first release with this rule .. newest], newest first
    $r = []; foreach ($st as $s) { $c = $s['php'] ?? '*'; $i = count($r) - 1; if ($i >= 0 && $r[$i][0] === $c) $r[$i][2] = $s['v']; else $r[] = [$c, $s['v'], $s['v']]; }
    $rules[$name] = $r;
}
$flags = JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR;
file_put_contents("$dir/facts.json", json_encode($facts, $flags)); file_put_contents("$dir/rules.json", json_encode($rules, $flags));
echo count($facts), " packages\n";
