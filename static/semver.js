/* Does a PHP version satisfy a Composer constraint? Follows Composer's own rules for released versions (tested against composer/semver). */
(function (root) {
    'use strict';
    // A version as numbers plus a stability rank, so that 8.6.0-dev < 8.6.0RC1 < 8.6.0.
    const RANK = { dev: 0, alpha: 1, a: 1, beta: 2, b: 2, rc: 3, stable: 4, '': 4, patch: 5, pl: 5, p: 5 };
    function parse(v) {
        const m = /^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?(?:[._-]?(dev|alpha|a|beta|b|rc|stable|patch|pl|p)(?:[.-]?(\d+))?)?(?:[.-]?dev)?$/i.exec(v.trim());
        if (!m) { return null; }
        return { n: [1, 2, 3, 4].map(function (i) { return Number(m[i] || 0); }), parts: [1, 2, 3, 4].filter(function (i) { return m[i] !== undefined; }).length, s: RANK[(m[5] || '').toLowerCase()], sn: Number(m[6] || 0), tag: m[5] !== undefined };
    }
    function cmp(a, b) {
        for (let i = 0; i < 4; i++) { if (a.n[i] !== b.n[i]) { return a.n[i] - b.n[i]; } }
        return a.s - b.s || a.sn - b.sn;
    }
    function low(n) { return { n: n, s: 0, sn: 0 }; }
    function bump(n, i) { return n.map(function (x, k) { return k < i ? x : k === i ? x + 1 : 0; }); }
    // One condition => [[operator, version], ...]
    function single(c) {
        let m;
        c = c.replace(/@(dev|alpha|beta|rc|stable)$/i, '').trim();
        if (/^(v?\*(\.\*)*|)$/i.test(c)) { return []; }
        if ((m = /^v?(\d+(?:\.\d+)*)(?:\.[*x])+$/i.exec(c))) {
            const p = parse(m[1]);
            return p && [['>=', low(p.n)], ['<', low(bump(p.n, p.parts - 1))]];
        }
        if ((m = /^\^\s*(.+)$/.exec(c))) {
            const p = parse(m[1]);
            if (!p) { return null; }
            let i = 0;
            while (i < p.parts - 1 && p.n[i] === 0) { i++; }
            return [['>=', p.tag ? p : low(p.n)], ['<', low(bump(p.n, i))]];
        }
        if ((m = /^~>?\s*(.+)$/.exec(c))) {
            const p = parse(m[1]);
            return p && [['>=', p.tag ? p : low(p.n)], ['<', low(bump(p.n, Math.max(0, p.parts - 2)))]];
        }
        m = /^(<>|!=|>=?|<=?|==?)?\s*(.+)$/.exec(c);
        const p = parse(m[2]);
        if (!p) { return null; }
        const op = m[1] === '==' || !m[1] ? '=' : m[1] === '<>' ? '!=' : m[1];
        return [[op, (op === '<' || op === '>=') && !p.tag ? low(p.n) : p]];
    }
    function all(c) {
        const range = /^\s*v?(\d\S*)\s+-\s+v?(\d\S*)\s*$/.exec(c);
        if (range) {
            const a = parse(range[1]), b = parse(range[2]);
            if (!a || !b) { return null; }
            return [['>=', a.tag ? a : low(a.n)], b.parts < 3 && !b.tag ? ['<', low(bump(b.n, b.parts - 1))] : ['<=', b]];
        }
        const list = [];
        for (const one of c.replace(/(<>|!=|>=?|<=?|==?|~>?|\^)\s+/g, '$1').trim().split(/\s*,\s*|\s+/)) {
            const s = single(one);
            if (s === null) { return null; }
            list.push.apply(list, s);
        }
        return list;
    }
    /** true or false, or null when the constraint can't be read */
    function satisfies(version, constraint) {
        const v = parse(version);
        let known = true;
        for (const part of String(constraint).split(/\s*\|\|?\s*/)) {
            const list = all(part);
            if (list === null) { known = false; continue; }
            if (list.every(function (x) {
                const d = cmp(v, x[1]);
                return x[0] === '=' ? d === 0 : x[0] === '!=' ? d !== 0 : x[0] === '>=' ? d >= 0 : x[0] === '>' ? d > 0 : x[0] === '<' ? d < 0 : d <= 0;
            })) { return true; }
        }
        return known ? false : null;
    }
    /** The newer of two version names: > 0 when a is newer; names that aren't numbers count as oldest. */
    function newer(a, b) { const x = parse(a), y = parse(b); return !x ? -1 : !y ? 1 : cmp(x, y); }
    const api = { satisfies: satisfies, newer: newer, stable: function (v) { const p = parse(v); return p !== null && p.s >= 4; } };
    if (typeof module === 'object') { module.exports = api; } else { root.SemverPhp = api; }
}(this));
