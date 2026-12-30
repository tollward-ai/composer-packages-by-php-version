// node bin/test-check.js folder...   compares static/check.js with "composer why-not php X --locked"
const C = require('../static/check.js'), fs = require('fs'), cp = require('child_process'); let bad = 0;
for (const d of process.argv.slice(2)) for (const php of ['8.2.32', '8.4.29', '8.5.14', '8.6.1']) {
    const lock = JSON.parse(fs.readFileSync(d + '/composer.lock', 'utf8')); lock['packages-dev'] ||= [];
    const ours = C.check(lock, php).rows.filter(r => r.why.some(w => w[0] === 'php')).map(r => r.name).sort();
    const r = cp.spawnSync('C:/php/php.exe', ['C:/composer/composer.phar', 'why-not', 'php', php, '--locked', '--no-ansi', '--no-plugins', '-d', d], { encoding: 'utf8' });
    const theirs = [...new Set(r.stdout.split('\n').map(l => /^(\S+\/\S+)\s+\S+\s+requires\s+php\s/.exec(l)).filter(Boolean).map(m => m[1]))].sort();
    const same = JSON.stringify(ours) === JSON.stringify(theirs); if (!same) bad++;
    console.log(same ? 'same' : 'DIFFERENT', php, lock.packages.length, 'packages, refuse:', ours.length, same ? ours.slice(0, 4).join(' ') : '\n ours ' + ours + '\n composer ' + theirs + r.stderr.slice(0, 300));
}
process.exit(bad ? 1 : 0);
