// JEU DE TEST du repérage des négations : séparé du jeu d'apprentissage.
//
// Apprentissage (tests/negations.js) : gabarits, negations-independantes*.json, tests/genere/ (generateurs/).
//   On peut regarder les phrases ratées et corriger les règles en conséquence.
// Test (ce fichier) : tests/genere-test/, produit par tests/generateurs-test/*.py, écrits par des agents
//   qui n'ont vu ni le code ni les jeux d'apprentissage.
//   RÈGLE : on ne corrige JAMAIS le moteur en regardant ces phrases. Ce script n'affiche que des chiffres.
//   Une fois qu'un jeu de test a servi à corriger quelque chose, il passe en apprentissage et il en faut un neuf.
//
// Usage : for g in style_libre conseils_classe; do python -I tests/generateurs-test/test_$g.py tests/genere-test/$g.json; done
//         node tests/negations-test.js
'use strict';
const fs = require('fs'), path = require('path');
const M = require('../src/moteur.js');
const dir = path.join(__dirname, 'genere-test');
const pc = x => (100 * x).toFixed(1).padStart(5) + ' %';
if (!fs.existsSync(dir)) { console.log('Pas de jeu de test : lancer d\'abord tests/generateurs-test/*.py'); process.exit(1); }
const T = { n: 0, ok: 0, vp: 0, fp: 0, fn: 0, nn: 0, na: 0, an: 0, aa: 0 };
console.log('JEU DE TEST (jamais utilisé pour corriger le moteur)');
console.log('fichier'.padEnd(28) + 'phrases  justes   précision  rappel');
for (const f of fs.readdirSync(dir).filter(n => n.endsWith('.json'))) {
  const J = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
  const t = { n: 0, ok: 0, vp: 0, fp: 0, fn: 0 };
  for (const x of J) {
    const a = new Set(x.nies.map(w => w.toLowerCase())), o = new Set(M.jetons(x.phrase).filter(j => j.nie).map(j => j.w));
    const vp = [...o].filter(w => a.has(w)).length, fp = o.size - vp, fn = a.size - vp;
    t.n++; t.vp += vp; t.fp += fp; t.fn += fn; if (!fp && !fn) t.ok++;
    T[(a.size ? 'n' : 'a') + (o.size ? 'n' : 'a')]++;
  }
  console.log(f.padEnd(28) + String(t.n).padStart(7) + pc(t.ok / t.n).padStart(9) + pc(t.vp / (t.vp + t.fp || 1)).padStart(12) + pc(t.vp / (t.vp + t.fn || 1)).padStart(9));
  for (const k of ['n', 'ok', 'vp', 'fp', 'fn']) T[k] += t[k];
}
console.log('TOTAL'.padEnd(28) + String(T.n).padStart(7) + pc(T.ok / T.n).padStart(9) + pc(T.vp / (T.vp + T.fp || 1)).padStart(12) + pc(T.vp / (T.vp + T.fn || 1)).padStart(9));
console.log(`Phrase niée ou non : ${T.nn + T.aa}/${T.n} d'accord ; négation manquée dans ${T.na} phrases, inventée dans ${T.an}.`);

// ------------------------------------------------------------------ attentes (« j'attends plus de… », « doit être plus… »)
// Mesurées sur les jeux qui portent un champ « attendus ».
{
  const fsA = require('fs'), pathA = require('path');
  const dirs = ['genere-test'].map(d => pathA.join(__dirname, d)).filter(d => fsA.existsSync(d));
  const pcA = x => (100 * x).toFixed(1).padStart(5) + ' %';
  let vus = false;
  for (const d of dirs) for (const f of fsA.readdirSync(d).filter(n => n.endsWith('.json'))) {
    const J = JSON.parse(fsA.readFileSync(pathA.join(d, f), 'utf8')).filter(x => Array.isArray(x.attendus));
    if (!J.length) continue;
    if (!vus) { console.log('\nATTENTES (reproches formulés comme une demande)'); vus = true; }
    let ok = 0, vp = 0, fp = 0, fn = 0; const rates = [];
    for (const x of J) {
      const a = new Set(x.attendus.map(w => w.toLowerCase())), o = new Set(M.jetons(x.phrase).filter(j => j.attente).map(j => j.w));
      const tp = [...o].filter(w => a.has(w)).length; vp += tp; fp += o.size - tp; fn += a.size - tp;
      if (o.size === tp && a.size === tp) ok++; else rates.push(`  ${x.phrase}\n      attendu : ${x.attendus.join(', ') || '—'} ; outil : ${[...o].join(', ') || '—'}`);
    }
    console.log(f.padEnd(28) + String(J.length).padStart(7) + pcA(ok / J.length).padStart(9) + pcA(vp / (vp + fp || 1)).padStart(12) + pcA(vp / (vp + fn || 1)).padStart(9));
  }
}
