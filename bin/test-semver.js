const S = require('../static/semver.js'), w = require('../out/semver-cases.json');
let n = 0, bad = 0;
for (const c in w) for (const v in w[c]) {
    n++;
    const g = S.satisfies(v, c);
    if (g !== w[c][v] && ++bad < 40) console.log('WRONG', JSON.stringify(c), v, 'composer', w[c][v], 'ours', g);
}
console.log(Object.keys(w).length + ' constraints, ' + n + ' answers, ' + bad + ' wrong');
process.exit(bad ? 1 : 0);
