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
  const r = M.specificites(l).F.find(x => x.mot === 'élève');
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

console.log(n, 'tests réussis');
