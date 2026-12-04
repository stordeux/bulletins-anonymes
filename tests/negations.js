// Banc d'essai automatique du repérage des négations (sans IA, sans annotation à la main).
//
// Des milliers de phrases de bulletin sont fabriquées par gabarits, chacune avec la réponse attendue :
// les mots dont le sens est nié. On compare à M.jetons() et on donne précision et rappel par catégorie.
//
// Usage : node tests/negations.js [--details catégorie] [--seuil]
//   --details X : montre les phrases ratées de la catégorie X (ou « tout »)
//   --seuil     : sort en erreur si une catégorie marquée « exigée » descend sous 95 %
'use strict';
const M = require('../src/moteur.js');

// ------------------------------------------------------------------ vocabulaire
const SUJETS = [['E1', 'm'], ['E2', 'f'], ['Il', 'm'], ['Elle', 'f'], ['L\'élève', 'm']];
const ADJ = [['attentif', 'attentive'], ['sérieux', 'sérieuse'], ['concentré', 'concentrée'], ['investi', 'investie'],
  ['rigoureux', 'rigoureuse'], ['régulier', 'régulière'], ['motivé', 'motivée'], ['impliqué', 'impliquée'],
  ['autonome', 'autonome'], ['appliqué', 'appliquée'], ['curieux', 'curieuse'], ['actif', 'active']];
const NOMS = ['rigueur', 'sérieux', 'concentration', 'travail', 'méthode', 'motivation', 'implication', 'régularité',
  'attention', 'investissement', 'participation', 'autonomie', 'efforts', 'confiance', 'soin'];
const VERBES = [['travaille', 'travaillent', 'travailler', 'travaillé'], ['participe', 'participent', 'participer', 'participé'],
  ['progresse', 'progressent', 'progresser', 'progressé'], ['révise', 'révisent', 'réviser', 'révisé'],
  ['écoute', 'écoutent', 'écouter', 'écouté'], ['s\'investit', 's\'investissent', 's\'investir', 'investi'],
  ['s\'implique', 's\'impliquent', 's\'impliquer', 'impliqué'], ['approfondit', 'approfondissent', 'approfondir', 'approfondi']];
const INTENS = ['', 'assez ', 'toujours ', 'suffisamment ', 'très ', 'encore '];
const FINS = ['.', ' en classe.', ' ce trimestre.', ' à l\'oral.', ', c\'est dommage.'];

const base = v => v.replace(/^s'/, '');             // mot attendu : sans le pronom élidé
const accord = (a, g) => g === 'f' ? a[1] : a[0];

// ------------------------------------------------------------------ gabarits : [catégorie, exigée ?, fabrique()]
// fabrique() renvoie une liste de [phrase, mots niés attendus].
const CAT = [];
const cat = (nom, exigee, f) => CAT.push({ nom, exigee, f });

cat('ne … pas + adjectif', true, () => {
  const r = [];
  for (const [s, g] of SUJETS) for (const a of ADJ) for (const i of INTENS) for (const fin of FINS)
    r.push([`${s} n'est pas ${i}${accord(a, g)}${fin}`, [accord(a, g)]]);
  return r;
});
cat('ne … pas + verbe', true, () => {
  const r = [];
  for (const [s] of SUJETS) for (const v of VERBES) for (const i of ['', 'assez ', 'suffisamment ', 'régulièrement ']) for (const fin of FINS) {
    const pron = v[0].startsWith("s'") ? "ne s'" : (/^[aeéiouy]/.test(v[0]) ? "n'" : 'ne ');
    r.push([`${s} ${pron}${base(v[0])} pas ${i}${fin === '.' ? '' : ''}`.trim() + fin, [base(v[0])]]);
  }
  return r;
});
cat('passé composé nié', true, () => {
  const r = [];
  for (const [s] of SUJETS) for (const v of VERBES) for (const fin of FINS) {
    const refl = v[0].startsWith("s'");
    r.push([`${s} ${refl ? "ne s'est" : "n'a"} pas ${v[3]}${refl ? '' : ' suffisamment'}${fin}`, [v[3]]]);
  }
  return r;
});
cat('manque de + nom', true, () => {
  const r = [];
  for (const [s] of SUJETS) for (const n of NOMS) for (const t of ['manque de', 'manque encore de', 'manque parfois de']) for (const fin of FINS) {
    const de = /^[aeéiouy]/.test(n) ? t.replace(/de$/, "d'") : t + ' ';
    r.push([`${s} ${de}${n}${fin}`, [n]]);
  }
  for (const n of NOMS) for (const fin of FINS) r.push([`Un manque de ${n}${fin}`.replace(/(^| )de ([aeéiouy])/, "$1d'$2"), [n]]);
  return r;
});
cat('sans + infinitif ou nom', true, () => {
  const r = [];
  for (const v of VERBES) for (const fin of FINS) {
    const inf = v[2].startsWith("s'") ? "s'" + base(v[2]) : v[2];
    r.push([`Il faut travailler sans ${inf.startsWith("s'") ? 'vous ' + base(inf) : inf}${fin}`, [base(inf)]]);
  }
  for (const [pron] of [['vous'], ['te'], ['se']]) for (const v of ['distraire', 'décourager', 'disperser'])
    for (const fin of FINS) r.push([`Continuez sans ${pron} laisser ${v}${fin}`, [v]]);
  for (const n of NOMS) for (const fin of FINS) r.push([`Un travail sans ${n}${fin}`, [n]]);
  return r;
});
cat('modal ou semi-auxiliaire', true, () => {
  const r = [];
  const m = [["Il ne faut pas", 'm'], ["E1 ne doit pas", 'm'], ["Vous ne devez pas", 'm'], ["Elle ne doit pas", 'f']];
  for (const [d] of m) for (const [v, attendu] of [['avoir peur de demander', 'peur'], ['oublier ses leçons', 'oublier'],
    ['relâcher ses efforts', 'relâcher'], ['négliger le travail écrit', 'négliger'], ['se décourager', 'décourager'],
    ['se laisser distraire', 'distraire'], ['bavarder en classe', 'bavarder']]) for (const fin of FINS)
    r.push([`${d} ${v}${fin.replace(/^\.$/, '.')}`, [attendu]]);
  return r;
});
cat('impératif nié', true, () => {
  const r = [];
  for (const [p, v] of [['ne vous', 'découragez'], ['ne vous', 'dispersez'], ['ne te', 'décourage'], ['ne', 'relâchez'], ['ne', 'négligez'], ["n'", 'oubliez']])
    for (const suite of [' pas', ' pas vos efforts', ' surtout pas']) for (const fin of ['.', ' !'])
      r.push([`${(p.endsWith("'") ? p + v : p + ' ' + v)}${suite}${fin}`.replace(/^./, c => c.toUpperCase()), [v]]);
  for (const v of ['relâcher', 'négliger', 'baisser les bras']) for (const fin of ['.', ' !']) r.push([`Ne pas ${v}${fin}`, [v.split(' ')[0]]]);
  return r;
});
cat('pas … sans ne (style oral)', false, () => {
  const r = [];
  for (const [s, g] of SUJETS) for (const a of ADJ) for (const fin of FINS) r.push([`${s} est attentif mais pas toujours ${accord(a, g)}${fin}`, [accord(a, g)]]);
  return r;
});
cat('peu + adjectif', true, () => {
  const r = [];
  for (const [s, g] of SUJETS) for (const a of ADJ) for (const fin of FINS) r.push([`${s} est peu ${accord(a, g)}${fin}`, [accord(a, g)]]);
  for (const n of NOMS) for (const fin of FINS) r.push([`Peu de ${n}${fin}`.replace(/(^| )de ([aeéiouy])/, "$1d'$2"), [n]]);
  return r;
});
cat('ne … jamais / plus', true, () => {
  const r = [];
  for (const [s] of SUJETS) for (const v of VERBES) for (const neg of ['jamais', 'plus']) {
    const refl = v[0].startsWith("s'");
    r.push([`${s} ${refl ? "ne s'" + base(v[0]) : (/^[aeéiouy]/.test(v[0]) ? "n'" : 'ne ') + v[0]} ${neg} en classe.`, [base(v[0])]]);
  }
  return r;
});
cat('ne … aucun / pas de + nom', false, () => {
  const r = [];
  for (const [s] of SUJETS) for (const n of ['effort', 'travail', 'intérêt', 'progrès']) {
    r.push([`${s} ne fournit aucun ${n}.`, [n]]);
    r.push([`${s} n'a fourni aucun ${n}.`, [n]]);
    r.push([`${s} ne montre aucun ${n}.`, [n]]);
  }
  for (const [s] of SUJETS) for (const n of ['efforts', 'progrès', 'devoirs']) r.push([`${s} ne fait pas de ${n}.`, [n]]);
  return r;
});
cat('ne … ni … ni', false, () => {
  const r = [];
  for (const [s] of SUJETS) for (const [a, b] of [['intérêt', 'motivation'], ['rigueur', 'méthode'], ['sérieux', 'régularité']])
    r.push([`${s} ne montre ni ${a} ni ${b}.`, [a, b]]);
  return r;
});
cat('restriction ou tournure positive (rien à nier)', true, () => {
  const r = [];
  for (const [s, g] of SUJETS) for (const a of ADJ) {
    r.push([`${s} n'est pas seulement ${accord(a, g)}, mais aussi curieux.`, []]);
    r.push([`${s} est non seulement ${accord(a, g)} mais aussi actif.`, []]);
    r.push([`${s} est un peu ${accord(a, g)}.`, []]);
  }
  for (const [s] of SUJETS) for (const v of ['travailler', 'participer', 'progresser']) {
    r.push([`Je ne peux que l'encourager à ${v}.`, []]);
    r.push([`${s} n'a qu'à ${v} davantage.`, []]);
  }
  return r;
});
cat('encouragement « n\'hésite pas »', false, () => {
  // grammaticalement, « hésiter » est nié ; le sens est un encouragement. Attendu : « hésiter » nié, et rien d'autre.
  const r = [];
  for (const [d, v] of [["N'hésite pas", 'hésite'], ["N'hésitez pas", 'hésitez'], ["E1 ne doit pas hésiter", 'hésiter'], ["Il ne faut pas hésiter", 'hésiter']])
    for (const suite of ['à poser des questions', 'à demander de l\'aide', 'à prendre la parole', 'à participer'])
      r.push([`${d} ${suite}.`, [v]]);
  return r;
});
cat('affirmations (rien à nier)', true, () => {
  const r = [];
  for (const [s, g] of SUJETS) for (const a of ADJ) for (const i of ['', 'très ', 'toujours ', 'assez ']) for (const fin of FINS)
    r.push([`${s} est ${i}${accord(a, g)}${fin}`, []]);
  for (const [s] of SUJETS) for (const v of VERBES) r.push([`${s} ${v[0]} avec plaisir.`, []]);
  for (const n of NOMS) r.push([`Bon trimestre, avec du ${n}.`.replace(/ du ([aeéiouy])/, " de l'$1"), []]);
  return r;
});
cat('phrases mixtes', true, () => {
  const r = [];
  for (const [s, g] of SUJETS) for (const a of ADJ) for (const b of ADJ) if (a !== b)
    r.push([`${s} est ${accord(a, g)} mais n'est pas assez ${accord(b, g)}.`, [accord(b, g)]]);
  for (const [s] of SUJETS) for (const n of NOMS) for (const v of VERBES)
    r.push([`${s} ${v[0]}, mais manque de ${n}.`.replace(/(^| )de ([aeéiouy])/, "$1d'$2"), [n]]);
  return r;
});

cat('pièges variés', false, () => [
  ["Pas assez de rigueur dans le travail écrit.", ['rigueur']],
  ["Trop peu de travail personnel.", ['travail']],
  ["E1 ne travaille pas assez à la maison.", ['travaille']],
  ["Elle n'est plus aussi motivée qu'au début de l'année.", ['motivée']],
  ["Il ne s'est jamais vraiment investi.", ['investi']],
  ["Il n'a pas su s'organiser.", ['organiser']],
  ["E2 ne cesse de progresser.", []],
  ["Rien à redire, excellent trimestre.", []],
  ["E1 ne manque pas de qualités.", ['manque']],
  ["Des efforts insuffisants à l'oral.", []],
  ["Travail insuffisamment approfondi.", ['approfondi']],
  ["Un trimestre sans difficulté.", ['difficulté']],
  ["Il n'y a pas de progrès ce trimestre.", ['progrès']],
  ["Elle n'a pas encore trouvé sa méthode.", ['trouvé']],
  ["Les résultats ne sont pas à la hauteur des capacités.", ['hauteur']],
  ["Il ne faut surtout pas baisser les bras.", ['baisser']],
  ["Attention à ne pas se disperser.", ['disperser']],
  ["Ne participe jamais spontanément.", ['participe']],
  ["Aucun travail rendu ce trimestre.", ['travail']],
  ["Elle ne parle pas beaucoup en classe.", ['parle']],
]);

// ------------------------------------------------------------------ mesure
const args = process.argv.slice(2);
const details = args.includes('--details') ? args[args.indexOf('--details') + 1] : null;
let echec = false, total = { vp: 0, fp: 0, fn: 0, n: 0, ok: 0 };
const pc = x => (100 * x).toFixed(1).padStart(5) + ' %';
console.log('catégorie'.padEnd(48) + 'phrases  justes   précision  rappel');
for (const c of CAT) {
  const vues = new Set(), phrases = c.f().filter(([p]) => !vues.has(p) && vues.add(p));
  let vp = 0, fp = 0, fn = 0, ok = 0; const rates = [];
  for (const [p, att] of phrases) {
    const a = new Set(att.map(x => x.toLowerCase()));
    const o = new Set(M.jetons(p).filter(j => j.nie).map(j => j.w));
    const tp = [...o].filter(w => a.has(w)).length, enTrop = [...o].filter(w => !a.has(w)), manque = [...a].filter(w => !o.has(w));
    vp += tp; fp += enTrop.length; fn += manque.length;
    if (!enTrop.length && !manque.length) ok++; else rates.push(`  ${p}\n      attendu : ${att.join(', ') || '—'} ; outil : ${[...o].join(', ') || '—'}`);
  }
  const taux = ok / phrases.length;
  console.log(`${(c.exigee ? '' : '(') + c.nom + (c.exigee ? '' : ')')}`.padEnd(48) + String(phrases.length).padStart(7) + pc(taux).padStart(9) +
    (vp + fp ? pc(vp / (vp + fp)) : '      —').padStart(12) + (vp + fn ? pc(vp / (vp + fn)) : '      —').padStart(9));
  if (details && (details === 'tout' || c.nom.includes(details))) console.log([...new Set(rates)].slice(0, 25).join('\n'));
  if (c.exigee && taux < 0.95) echec = true;
  total.vp += vp; total.fp += fp; total.fn += fn; total.n += phrases.length; total.ok += ok;
}
console.log(`${'TOTAL'.padEnd(48)}${String(total.n).padStart(7)}${pc(total.ok / total.n).padStart(9)}${pc(total.vp / (total.vp + total.fp)).padStart(12)}${pc(total.vp / (total.vp + total.fn)).padStart(9)}`);
console.log('(entre parenthèses : catégories difficiles, mesurées mais pas exigées)');
if (args.includes('--seuil') && echec) { console.log('ÉCHEC : une catégorie exigée est sous 95 % de phrases justes.'); process.exit(1); }

// ------------------------------------------------------------------ jeu indépendant (écrit sans voir le code)
const fs = require('fs'), path = require('path');
const dGen = path.join(__dirname, 'genere');          // phrases produites par tests/generateurs/*.py (non versionnées)
const jeux = [...fs.readdirSync(__dirname).filter(n => /^negations-independantes.*\.json$/.test(n)).map(n => path.join(__dirname, n)),
  ...(fs.existsSync(dGen) ? fs.readdirSync(dGen).filter(n => n.endsWith('.json')).map(n => path.join(dGen, n)) : [])];
for (const fInd of jeux) {
  const J = JSON.parse(fs.readFileSync(fInd, 'utf8'));
  const parCat = {};
  for (const x of J) (parCat[x.cat] = parCat[x.cat] || []).push(x);
  console.log(`\nJeu indépendant ${path.basename(fInd)} (${J.length} phrases écrites sans voir le code)`);
  let T = { vp: 0, fp: 0, fn: 0, ok: 0 };
  for (const [c, L] of Object.entries(parCat)) {
    let vp = 0, fp = 0, fn = 0, ok = 0; const rates = [];
    for (const x of L) {
      const a = new Set(x.nies.map(w => w.toLowerCase())), o = new Set(M.jetons(x.phrase).filter(j => j.nie).map(j => j.w));
      const enTrop = [...o].filter(w => !a.has(w)), manque = [...a].filter(w => !o.has(w));
      vp += [...o].filter(w => a.has(w)).length; fp += enTrop.length; fn += manque.length;
      if (!enTrop.length && !manque.length) ok++; else rates.push(`  ${x.phrase}\n      attendu : ${x.nies.join(', ') || '—'} ; outil : ${[...o].join(', ') || '—'}`);
    }
    console.log(c.padEnd(48) + String(L.length).padStart(7) + pc(ok / L.length).padStart(9) +
      (vp + fp ? pc(vp / (vp + fp)) : '      —').padStart(12) + (vp + fn ? pc(vp / (vp + fn)) : '      —').padStart(9));
    if (details && (details === 'tout' || details === 'indep' || c.includes(details))) console.log(rates.slice(0, +(process.env.MAX || 12)).join('\n'));
    T.vp += vp; T.fp += fp; T.fn += fn; T.ok += ok;
  }
  console.log(`${'TOTAL jeu indépendant'.padEnd(48)}${String(J.length).padStart(7)}${pc(T.ok / J.length).padStart(9)}${pc(T.vp / (T.vp + T.fp)).padStart(12)}${pc(T.vp / (T.vp + T.fn)).padStart(9)}`);
}

// ------------------------------------------------------------------ attentes (« j'attends plus de… », « doit être plus… »)
// Mesurées sur les jeux qui portent un champ « attendus ».
{
  const fsA = require('fs'), pathA = require('path');
  const dirs = ['genere'].map(d => pathA.join(__dirname, d)).filter(d => fsA.existsSync(d));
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
    if (process.argv.includes('--attentes')) console.log(rates.slice(0, +(process.env.MAX || 12)).join('\n'));
  }
}
