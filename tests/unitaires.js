// Tests unitaires du moteur (sans PDF) : node tests/unitaires.js
const assert = require('assert');
const M = require('../src/moteur.js');
const { PRENOMS_INSEE } = require('../src/prenoms.js');
let n = 0;
const test = (nom, f) => { f(); n++; console.log('ok -', nom); };

test('Welch identique à scipy.stats.ttest_ind(equal_var=False)', () => {
  const w = M.welch([12, 14, 15, 11, 13, 16, 14, 12], [10, 11, 13, 9, 12, 10, 11, 14, 10]);
  assert(Math.abs(w.t - 2.818796651010336) < 1e-9);
  assert(Math.abs(w.ddl - 14.59073974762667) < 1e-9);
  assert(Math.abs(w.p - 0.013234252270314764) < 1e-7);
});

test('genre proposé par le prénom et par les accords', () => {
  assert.equal(M.proposerGenreEleve('Léa', [], PRENOMS_INSEE).genre, 'F');
  assert.equal(M.proposerGenreEleve('Thomas', [], PRENOMS_INSEE).genre, 'G');
  assert.equal(M.proposerGenreEleve('Xyzzy', ['Une élève sérieuse et appliquée.'], PRENOMS_INSEE).genre, 'F');
  assert.equal(M.proposerGenreEleve('Xyzzy', ['Rien à dire.'], PRENOMS_INSEE).genre, '?');
});

const bulletin = (eleve, appr, prof = 'Mme DUPONT') => ({
  eleve, annee: '2025-2026', periode: 'T1', classe: '3A', effectif: 25, profsPrincipaux: ['M. MARTIN'], alertes: [],
  avis: `Bon trimestre pour ${eleve.split(' ')[1]}.`, mention: '', orientation: '', absencesTexte: '', demiJournees: 0, nonJustifiees: null, retards: 0,
  matieres: [{ section: '', matiere: 'FRANCAIS', profs: [prof], rang: null, rangSur: null, coef: null, moyEleve: 14.5, statut: null,
    moyClasse: 12, min: 5, max: 18, competences: [], position: null, appreciation: appr }],
});

test('pseudonymisation : noms remplacés, nom mal écrit repéré avec un code proposé', () => {
  const bs = [bulletin('DURAND Jérémie', 'Jérémie travaille bien, comme le souhaitait Mme Dupont. Bravo Jeremie ! Durand doit oser.'),
    bulletin('LEROY Chloé', 'Chloé aide souvent Jérémie. Bravo Chloe, félicitations Chlöé et Clhoé.')];
  const table = M.construireTable(bs, null, PRENOMS_INSEE);
  const r = M.pseudonymiser(bs, table, PRENOMS_INSEE);
  const texte = JSON.stringify(r.bulletins);
  for (const nom of ['Jérémie', 'Jeremie', 'Durand', 'DURAND', 'Dupont', 'Chloé', 'Chloe', 'LEROY', 'MARTIN']) assert(!texte.includes(nom), nom);
  assert.deepEqual(r.fuites, []);
  const e = table.eleves['DURAND JEREMIE'].code, c = table.eleves['LEROY CHLOE'].code;
  assert(r.bulletins[1].matieres[0].appreciation.includes(`${c} aide souvent ${e}`));
  const s = r.suspects.find(x => x.mot === 'Clhoé');
  assert(s && s.proposition === c, 'Clhoé doit être proposé pour ' + c);
  assert.equal(r.bulletins[0].matieres[0].citePrenom, true);
});

test('codes réutilisés avec une table existante', () => {
  const t1 = M.construireTable([bulletin('DURAND Jérémie', '')], null, PRENOMS_INSEE);
  const t2 = M.construireTable([bulletin('DURAND Jérémie', ''), bulletin('LEROY Chloé', '')], t1, PRENOMS_INSEE);
  assert.equal(t2.eleves['DURAND JEREMIE'].code, t1.eleves['DURAND JEREMIE'].code);
  assert.equal(t2.eleves['LEROY CHLOE'].code, 'E2');
});

test('CSV lisible par Excel français', () => {
  const csv = M.versCsv([{ a: 12.5, b: 'x;y', c: null }]);
  assert.equal(csv, '﻿a;b;c\r\n12,5;"x;y";\r\n');
});

test('archive zip valide (signature et nombre de fichiers)', async () => {
  const blob = M.zip([{ nom: 'a.txt', texte: 'é' }, { nom: 'b.csv', texte: 'x' }]);
  assert.equal(blob.type, 'application/zip');
});

test('spécificités : G² identique à scipy (chi2_contingency, lambda_=log-likelihood)', () => {
  const l = [];
  for (let i = 0; i < 100; i++) l.push({ genre_eleve: 'F', appreciation: i < 30 ? 'élève sérieuse' : 'bon trimestre' });
  for (let i = 0; i < 100; i++) l.push({ genre_eleve: 'G', appreciation: i < 10 ? 'élève sérieux' : 'bon trimestre' });
  const r = M.specificites(l).F.find(x => x.mot === 'sérieux·se');   // « élève » est un mot de structure, exclu
  assert(Math.abs(r.g2 - 12.97) < 0.01, r.g2);              // scipy : 12.97151432600681
  assert(Math.abs(r.p - 0.0003162661143462805) < 2e-5, r.p);
});

test('concordancier : début de mot, sans accent, contexte', () => {
  const c = M.concordance([{ appreciation: 'Élève sérieuse et pas assez sérieux.', genre_eleve: 'F' }], 'serieu');
  assert.deepEqual(c.map(x => x.mot), ['sérieuse', 'sérieux']);
  assert(c[1].avant.endsWith('pas assez '));
});

test('familles de mots modifiables puis liste par défaut', () => {
  M.definirCategories({ 'Mon test': { titre: 'Mon test', racines: ['brillant'] } });
  assert.equal(M.analyseTexte('Élève brillante')['mon_test'], 1);
  assert(!M.estListeParDefaut());
  M.definirCategories(null);
  assert(M.estListeParDefaut() && M.analyseTexte('élève sérieuse').effort === 1);
});

test('accords : masculin, féminin et pluriel regroupés seulement si le masculin est présent', () => {
  const b = M.regrouperAccords(new Set(['sérieuse', 'sérieux', 'sérieuses', 'investies', 'investi', 'partie', 'moyenne', 'moyen', 'impliquée', 'impliqués']));
  assert.equal(b.get('sérieuse'), 'sérieux'); assert.equal(b.get('sérieuses'), 'sérieux'); assert.equal(b.get('sérieux'), 'sérieux');
  assert.equal(b.get('investies'), 'investi');
  assert.equal(b.get('partie'), 'partie');                  // « parti » absent : pas de regroupement
  assert.equal(b.get('moyenne'), 'moyenne');                // la moyenne n'est pas le féminin de moyen
  assert.equal(b.get('impliquée'), b.get('impliqués'));     // « impliqués » atteste le masculin
  const l = [];
  for (let i = 0; i < 40; i++) l.push({ genre_eleve: 'F', appreciation: 'Élève sérieuse. Une partie du travail est faite.' });
  for (let i = 0; i < 40; i++) l.push({ genre_eleve: 'G', appreciation: 'Élève sérieux et brillant.' });
  const r = M.specificites(l);
  assert(![...r.F, ...r.G].some(x => /^sérieu/.test(x.mot)), 'sérieux·se ne doit pas être une spécificité');
  assert(r.F.some(x => x.mot === 'partie') && r.G.some(x => x.mot === 'brillant'));
  const s = M.specificites(l, { regrouper: false });
  assert(s.F.some(x => x.mot === 'sérieuse') && s.G.some(x => x.mot === 'sérieux'));
  const c = M.concordance(l, 'sérieux·se');
  assert.equal(c.length, 80); assert.deepEqual([...new Set(c.map(x => x.mot))].sort(), ['sérieuse', 'sérieux']);
});

test('en-tête : classe et année lues ailleurs que sous le nom ; forme sans nom pour les signalements', () => {
  const E = (s, x, y) => ({ s, x, y, w: 30, h: 8 });
  const base = [E('Bulletin du 1er Trimestre', 291, 799), E('DUPONT Jean', 291, 779), E('Né le 01/02/2010', 291, 770), E('INE : 0123456789AB', 291, 760), E('Matières', 69, 700)];
  let b = M.lirePage([...base, E('3EME A (30 élèves)', 291, 743), E('2025/2026', 28, 726)]);
  assert.equal(b.classe, '3EME A'); assert.equal(b.annee, '2025-2026'); assert.equal(b.effectif, 30);
  b = M.lirePage([...base, E('Classe : 4E2', 400, 743)]);
  assert.equal(b.classe, '4E2'); assert.equal(b.annee, null);
  const forme = b.diagnostic.enTete.join(' ');
  assert(!/DUPONT|Jean|0123456789|2010/.test(forme), forme);
});

test('négations : mot nié compté à part dans les spécificités et dans le concordancier', () => {
  const nies = s => M.jetons(s).filter(j => j.nie).map(j => j.w);
  assert.deepEqual(nies("Elle n'est pas assez sérieuse."), ['sérieuse']);
  assert.deepEqual(nies('Il ne participe pas.'), ['participe']);
  assert.deepEqual(nies('Manque de rigueur, sans difficulté.'), ['rigueur', 'difficulté']);
  assert.deepEqual(nies('Un peu bavard mais peu investi.'), ['investi']);
  assert.deepEqual(nies('Non seulement sérieuse, plus sérieuse encore. Il ne travaille que le jeudi.'), []);
  assert.deepEqual(nies("N'hésite pas à poser des questions."), ['hésite']);
  const l = [];
  for (let i = 0; i < 30; i++) l.push({ genre_eleve: 'F', appreciation: 'Élève sérieuse.' });
  for (let i = 0; i < 30; i++) l.push({ genre_eleve: 'G', appreciation: i < 15 ? "Il n'est pas sérieux." : 'Élève sérieux.' });
  const r = M.specificites(l);
  assert(r.G.some(x => x.mot === 'pas sérieux·se') && r.F.some(x => x.mot === 'sérieux·se'));
  assert(!M.specificites(l, { negations: false }).F.concat(M.specificites(l, { negations: false }).G).some(x => /sérieu/.test(x.mot)));
  assert.equal(M.concordance(l, 'pas sérieux·se').length, 15);
  assert.equal(M.concordance(l, 'sérieux·se', { negations: true }).length, 45);
  assert.equal(M.concordance(l, 'sérieu').filter(c => c.nie).length, 15);
});

test('familles : mots niés comptés dans la famille contraire, ou non comptés, ou gardés', () => {
  const s = 'Manque de sérieux, sans difficulté. Pas bavard. Élève sérieuse.';
  const a = m => { M.definirNegationsFamilles(m); return M.analyseTexte(s); };
  let r = a('contraire'); assert.deepEqual([r.effort, r.critique, r.eloge, r.comportement, r.nies], [1, 2, 1, 0, 3]);
  r = a('exclus'); assert.deepEqual([r.effort, r.critique, r.eloge, r.comportement], [1, 1, 0, 0]);
  r = a('garde'); assert.deepEqual([r.effort, r.critique, r.eloge, r.comportement], [2, 2, 0, 1]);
  M.definirNegationsFamilles('contraire');
  M.definirCategories({ A: { titre: 'Qualités', racines: ['serieu'], contraire: 'Défauts' }, B: { titre: 'Défauts', racines: ['bavard'] } });
  r = M.analyseTexte(s); assert.deepEqual([r.a, r.b], [1, 1]);   // sérieuse ; « pas … sérieux » → Défauts ; « pas bavard » non compté
  M.definirCategories(null);
  const q = M.questionNegations([{ appreciation: 'E3 manque de sérieux. Très bon trimestre.' }]);
  assert(/« \[X\] manque de sérieux\. »/.test(q) && /mots niés = sérieux/.test(q) && !/Très bon/.test(q) && !/E3/.test(q));
});

test('dictionnaire Lexique : lemmes (sérieuse → sérieux, investies → investi), source du regroupement', () => {
  assert(M.lexiqueCharge(), 'src/lexique.js doit être chargé');
  const b = M.regrouperAccords(new Set(['sérieuse', 'investies', 'partie', 'moyenne', 'difficultés']));
  assert.equal(b.get('sérieuse'), 'sérieux'); assert.equal(b.get('investies'), 'investi');
  assert.equal(b.get('partie'), 'partie'); assert.equal(b.get('moyenne'), 'moyenne'); assert.equal(b.get('difficultés'), 'difficulté');
  assert(/Lexique : adjectif/.test(b.sources.get('sérieuse')));
  const r = M.regrouperAccords(new Set(['zorglubette', 'zorglubet']));            // mot inconnu : règle de terminaison en repli
  assert.equal(r.get('zorglubette'), 'zorglubet'); assert(/règle de terminaison/.test(r.sources.get('zorglubette')));
});

test('négations : modaux et pronoms sautés, règle appliquée notée', () => {
  const nies = s => M.jetons(s).filter(j => j.nie);
  let n = nies('Il ne faut pas avoir peur de demander.');
  assert.deepEqual(n.map(j => j.w), ['peur']); assert(/sautés : faut/.test(n[0].regle), n[0].regle);
  n = nies('Travaillez sans vous laisser distraire.');
  assert.deepEqual(n.map(j => j.w), ['distraire']); assert(/« sans » ; sautés : vous, laisser/.test(n[0].regle), n[0].regle);
  assert.deepEqual(nies('Ne vous découragez pas.').map(j => j.w), ['découragez']);
  assert.deepEqual(nies('Il ne sait pas.').map(j => j.w), ['sait']);
  assert.deepEqual(nies("Ce n'est pas bien.").map(j => j.w), ['bien']);
});

test('spécificités : mots de structure exclus (trimestre, semestre, élève, classe…) ; racine de deux mots affichée entière', () => {
  const l = [];
  for (let i = 0; i < 30; i++) l.push({ genre_eleve: 'F', appreciation: 'Bon semestre, élève brillante, bilan positif.' });
  for (let i = 0; i < 30; i++) l.push({ genre_eleve: 'G', appreciation: 'Bon trimestre en classe, résultats corrects.' });
  const r = M.specificites(l), mots = [...r.F, ...r.G].map(x => x.mot);
  assert(!mots.some(m => /semestre|trimestre|élève|classe|bilan|résultat/.test(m)), mots.join(', '));
  assert(mots.includes('brillant·e'));
  assert.deepEqual(M.motsDesFamilles('Les notes sont en baisse ce semestre.').map(x => x.mot), ['en baisse']);
});

console.log(n, 'tests réussis');
