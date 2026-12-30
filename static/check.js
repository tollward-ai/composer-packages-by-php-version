/* Reads a composer.lock in the browser and lists what refuses a PHP version. Nothing is uploaded. */
(function (root) {
    'use strict';
    const S = typeof module === 'object' ? require('./semver.js') : root.SemverPhp;
    // Extensions that report PHP's own version number. zip joined them in 8.6, so a rule like "^1.15" no longer fits.
    const OWN = ['bcmath', 'calendar', 'ctype', 'curl', 'exif', 'fileinfo', 'filter', 'ftp', 'gd', 'gettext', 'gmp', 'hash', 'iconv', 'intl', 'json', 'mbstring', 'mysqli', 'openssl', 'pcntl', 'pcre', 'pdo', 'posix', 'session', 'simplexml', 'soap', 'sockets', 'sodium', 'spl', 'sqlite3', 'tokenizer', 'xml', 'xmlreader', 'xmlwriter', 'xsl', 'zlib'];
    /** Problems of one set of requirements on this PHP. */
    function refuses(req, php) {
        const out = [];
        Object.keys(req || {}).forEach(function (k) {
            const name = k.toLowerCase(), ext = name.replace(/^ext-/, '');
            const mine = name === 'php' || (name !== ext && (OWN.includes(ext) || (ext === 'zip' && S.newer(php, '8.6.0') >= 0)));
            if (mine && S.satisfies(php, req[k]) === false) { out.push([k, req[k]]); }
        });
        return out;
    }
    /** The nearest newer release that allows this PHP. rules: [rule, newest, oldest] per run of releases, newest first. */
    function next(rules, installed, php) {
        for (let i = rules.length - 1; i >= 0; i--) {
            const oldest = rules[i][2];
            if (S.newer(oldest, installed) > 0 && S.satisfies(php, rules[i][0])) { return oldest; }
        }
        return null;
    }
    /** @returns {{total:number, php:?string, rows:Array}} */
    function check(lock, php) {
        const rows = [];
        let total = 0;
        [['packages', false], ['packages-dev', true]].forEach(function (g) {
            (lock[g[0]] || []).forEach(function (p) {
                total++;
                const why = refuses(p.require, php);
                if (why.length || p.abandoned) { rows.push({ name: p.name, version: p.version, dev: g[1], why: why, abandoned: p.abandoned || false }); }
            });
        });
        const own = refuses(lock.platform && !Array.isArray(lock.platform) ? lock.platform : {}, php);
        return { total: total, own: own, rows: rows };
    }
    /** The same short rules from Packagist's answer for one package. */
    function rulesOf(json) {
        const vs = Object.values(json.package.versions).filter(function (v) { return S.stable(v.version); }).sort(function (a, b) { return S.newer(b.version, a.version); });
        const out = [];
        vs.forEach(function (v) {
            const c = (v.require && v.require.php) || '*', last = out[out.length - 1];
            if (last && last[0] === c) { last[2] = v.version; } else { out.push([c, v.version, v.version]); }
        });
        return out;
    }
    if (typeof module === 'object') { module.exports = { check: check, next: next, refuses: refuses }; return; }

    const area = document.getElementById('lock'), file = document.getElementById('file'), php = document.getElementById('php'), out = document.getElementById('result');
    const versions = { '8.2': '8.2.99', '8.3': '8.3.99', '8.4': '8.4.99', '8.5': '8.5.99', '8.6': '8.6.1' };
    let rules = null;
    function el(tag, text, cls) { const n = document.createElement(tag); if (text !== undefined) { n.textContent = text; } if (cls) { n.className = cls; } return n; }
    function many(n, w) { return n.toLocaleString('en-US') + ' ' + w + (n === 1 ? '' : 's'); }
    function link(name) { const a = el('a', name); a.href = rules && rules[name] ? '/' + name + '/' : 'https://packagist.org/packages/' + name; return a; }
    async function run() {
        const text = area.value.trim();
        out.replaceChildren();
        if (!text) { return; }
        let lock;
        try { lock = JSON.parse(text); } catch (e) { out.append(el('p', 'This isn’t a complete composer.lock: it can’t be read as JSON. Copy the whole file, or choose it with the button.', 'fail')); return; }
        if (!Array.isArray(lock.packages)) {
            out.append(el('p', lock.require ? 'This looks like composer.json. The checker needs composer.lock, the file next to it, because only that one lists the installed versions.' : 'There’s no list of packages in this file. The checker needs composer.lock.', 'fail'));
            return;
        }
        if (rules === null) { try { rules = await (await fetch('/data/rules.json')).json(); } catch (e) { rules = {}; } }
        show(lock);
    }
    function show(lock) {
        const target = php.value, v = versions[target], r = check(lock, v), stop = r.rows.filter(function (x) { return x.why.length; }), old = r.rows.filter(function (x) { return x.abandoned; });
        out.replaceChildren();
        out.append(el('h3', stop.length === 0 ? 'None of your ' + many(r.total, 'package') + ' refuses PHP ' + target : many(stop.length, 'package') + ' of ' + r.total.toLocaleString('en-US') + (stop.length === 1 ? ' refuses' : ' refuse') + ' PHP ' + target));
        if (r.own.length) { out.append(el('p', 'Your own project refuses it too: composer.json asks for ' + r.own.map(function (w) { return w[0] + ' ' + w[1]; }).join(' and ') + '.', 'warn')); }
        if (stop.length === 0) { out.append(el('p', 'Composer will install this lock file on PHP ' + target + ', as far as PHP’s version goes. That doesn’t prove that everything works: run your tests on a copy.')); }
        const unknown = stop.filter(function (x) { return !rules[x.name]; });
        if (stop.length) {
            const box = el('div', undefined, 'scroll'), t = el('table'), h = el('tr');
            ['Package', 'Installed', 'It allows', 'First newer release for PHP ' + target].forEach(function (x) { const th = el('th', x); th.scope = 'col'; h.append(th); });
            t.append(el('thead')); t.tHead.append(h);
            const b = el('tbody'); t.append(b);
            stop.forEach(function (x) {
                const tr = el('tr'), th = el('th'); th.scope = 'row'; th.append(link(x.name)); if (x.dev) { th.append(el('small', ' (dev)')); }
                const c = el('td'); x.why.forEach(function (w) { c.append(el('code', w[0] + ' ' + w[1])); });
                const n = rules[x.name] ? next(rules[x.name], x.version, v) : undefined, phpStops = x.why.some(function (w) { return w[0] === 'php'; });
                const say = !phpStops ? 'See the package' : n === undefined ? 'Not in our list' : n === null ? 'None yet' : n + (String(parseInt(n.replace(/^v/i, ''), 10)) !== String(parseInt(x.version.replace(/^v/i, ''), 10)) ? ' (new major version)' : '');
                tr.append(th, el('td', x.version), c, el('td', say, n ? 'clean' : n === null ? 'fail' : 'soft')); b.append(tr);
            });
            box.append(t); out.append(box);
            if (unknown.length) {
                const btn = el('button', 'Look up ' + many(unknown.length, 'package') + ' at Packagist'); btn.type = 'button';
                btn.addEventListener('click', async function () {
                    btn.disabled = true; btn.textContent = 'Looking…';
                    for (const x of unknown) { try { const res = await fetch('https://packagist.org/packages/' + x.name + '.json'); rules[x.name] = res.ok ? rulesOf(await res.json()) : undefined; } catch (e) { /* stays unknown */ } if (!rules[x.name]) { delete rules[x.name]; } }
                    const left = unknown.filter(function (x) { return !rules[x.name]; }).length; show(lock);
                    if (left) { out.append(el('p', many(left, 'package') + ' couldn’t be found at Packagist, so probably private.', 'soft')); }
                });
                out.append(el('p', 'We know the 1,500 most popular packages. For the others your browser can ask Packagist.org, which then sees their names.', 'soft'), btn);
            }
            const firsts = stop.map(function (x) { return rules[x.name] ? next(rules[x.name], x.version, v) : null; });
            if (firsts.some(Boolean)) { out.append(el('p', 'Next step: composer update ' + stop.filter(function (x, i) { return firsts[i]; }).map(function (x) { return x.name; }).slice(0, 12).join(' ') + ' --with-all-dependencies. For a new major version, change its rule in composer.json first. If Composer keeps the old one, another package holds it back: composer why-not NAME VERSION tells you which.')); }
        }
        if (old.length) {
            out.append(el('h3', many(old.length, 'abandoned package')));
            const ul = el('ul'); old.forEach(function (x) { const li = el('li'); li.append(link(x.name)); if (typeof x.abandoned === 'string' && x.abandoned) { li.append(', replaced by ' + x.abandoned); } ul.append(li); }); out.append(ul);
        }
    }
    area.addEventListener('input', run); php.addEventListener('change', run);
    file.addEventListener('change', async function () { if (file.files[0]) { area.value = await file.files[0].text(); run(); } });
    area.addEventListener('dragover', function (e) { e.preventDefault(); });
    area.addEventListener('drop', async function (e) { const f = e.dataTransfer.files[0]; if (f) { e.preventDefault(); area.value = await f.text(); run(); } });
}(this));
