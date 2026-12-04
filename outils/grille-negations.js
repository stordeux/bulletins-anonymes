// Grille d'annotation des négations, pour mesurer la qualité du repérage automatique (sans IA).
//
// 1. Préparer la grille à partir d'un notes.csv pseudonymisé (export de l'appli) :
//      node outils/grille-negations.js preparer SORTIES/notes.csv [nombre_de_phrases_témoins]
//    → SORTIES/grille-negations.html : une page hors ligne : pour chaque phrase, Affirmation, Négation
//      (puis clic sur les mots niés) ou Autre.
//      Elle ne montre PAS la réponse de l'outil, pour ne pas influencer l'annotateur.
// 2. Annoter dans le navigateur, puis « Enregistrer » → annotations-negations.csv (Téléchargements).
// 3. Comparer à l'outil :
//      node outils/grille-negations.js comparer annotations-negations.csv
//    → précision, rappel et liste des désaccords.
//
// Les phrases viennent d'un export déjà pseudonymisé ; la grille reste sur le poste (SORTIES/ n'est pas versionné).
'use strict';
const fs = require('fs'), path = require('path');
const M = require('../src/moteur.js');

function lireCsv(fichier) {
  const t = fs.readFileSync(fichier, 'utf8').replace(/^﻿/, '');
  const lignes = []; let ligne = [], champ = '', guil = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (guil) { if (c === '"') { if (t[i + 1] === '"') { champ += '"'; i++; } else guil = false; } else champ += c; }
    else if (c === '"') guil = true;
    else if (c === ';') { ligne.push(champ); champ = ''; }
    else if (c === '\n') { ligne.push(champ.replace(/\r$/, '')); lignes.push(ligne); ligne = []; champ = ''; }
    else champ += c;
  }
  if (champ || ligne.length) { ligne.push(champ); lignes.push(ligne); }
  const tete = lignes.shift();
  return lignes.filter(l => l.length > 1).map(l => Object.fromEntries(tete.map((k, i) => [k, l[i] || ''])));
}

const MARQUES = /\b(ne|pas|sans|jamais|aucune?|rien|peu|guère|manque\w*)\b|\bn'/;
const MOTS = /[\p{L}\p{N}][\p{L}\p{N}-]*/gu;

function phrasesDe(notes) {
  const vues = new Set(), res = [];
  for (const l of notes) for (let p of String(l.appreciation || '').replace(/’/g, "'").split(/(?<=[.!?])\s+/)) {
    p = p.trim(); if (p.length < 9 || vues.has(p)) continue; vues.add(p); res.push(p);
  }
  return res;
}

function melanger(t, graine) {           // mélange reproductible
  let s = graine; const r = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  for (let i = t.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [t[i], t[j]] = [t[j], t[i]]; }
  return t;
}

function preparer(csv, nTemoins) {
  const toutes = phrasesDe(lireCsv(csv));
  const avec = toutes.filter(p => MARQUES.test(p.toLowerCase()));
  const sans = melanger(toutes.filter(p => !MARQUES.test(p.toLowerCase())), 7).slice(0, nTemoins);
  const choisies = melanger([...avec, ...sans], 11).map((p, i) => ({ id: 'P' + (i + 1), texte: p }));
  const sortie = path.join(path.dirname(csv), 'grille-negations.html');
  fs.writeFileSync(sortie, page(choisies));
  console.log(`${toutes.length} phrases distinctes ; ${avec.length} avec une marque de négation, ${sans.length} témoins sans marque.`);
  console.log(`Grille : ${path.resolve(sortie)} (${choisies.length} phrases)`);
}

function page(phrases) {
  return `<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Grille d'annotation des négations</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:auto;padding:1rem 1.2rem;color:#222;background:#fff}
h1{font-size:1.4rem}.aide{background:#f3f6fa;border-left:4px solid #3a6ea5;padding:.6rem 1rem}
.ph{border:1px solid #ddd;border-radius:6px;padding:.7rem .9rem;margin:.7rem 0}.ph.faite{background:#f6fbf6;border-color:#9c9}
.id{color:#777;font-size:.85rem;margin-right:.5rem}
.m{border-radius:3px;padding:0 1px}.negmode .m{cursor:pointer;border-bottom:1px dotted #999}.negmode .m:hover{background:#eef}
.m.nie{background:#ffd54f;outline:1px solid #c79a00}
.choix{margin-top:.5rem;display:flex;gap:.5rem;align-items:center;flex-wrap:wrap}
.c{border:1px solid #999;border-radius:4px;background:#fafafa;cursor:pointer}
.c.affirmation.actif{background:#2e7d32;color:#fff}.c.negation.actif{background:#c62828;color:#fff}.c.autre.actif{background:#616161;color:#fff}
.aidemot{color:#c62828;font-size:.9rem}
.bandeau{position:sticky;top:0;background:#fff;padding:.5rem 0;border-bottom:2px solid #3a6ea5;display:flex;gap:1rem;align-items:center;flex-wrap:wrap;z-index:1}
button{font:inherit;padding:.3rem .8rem}
</style></head><body>
<h1>Grille d'annotation des négations</h1>
<div class="aide">
<p><b>Pour chaque phrase, choisissez une réponse :</b></p>
<ul>
<li><b>Affirmation</b> : la phrase ne nie rien (« Bon trimestre, élève sérieux »).</li>
<li><b>Négation</b> : la phrase dit qu'une qualité ou une action est absente ou refusée
(ne… pas, sans, manque de, peu…). <b>Cliquez ensuite sur le ou les mots niés</b> : ils passent en jaune.<br>
Exemples : « n'est pas <u>attentif</u> », « il ne faut pas avoir <u>peur</u> », « sans vous laisser <u>distraire</u> »,
« manque de <u>rigueur</u> ».</li>
<li><b>Autre</b> : vous hésitez, ou la phrase est ambiguë.</li>
</ul>
<p>Votre travail est gardé dans ce navigateur. À la fin, cliquez sur <b>Enregistrer</b> en haut :
le fichier <code>annotations-negations.csv</code> arrive dans Téléchargements.
La page ne montre pas la réponse de l'outil, pour que votre lecture reste indépendante.</p>
</div>
<div class="bandeau"><span id="compte"></span><button id="enr">Enregistrer</button><button id="raz">Tout effacer</button><span id="conf"></span></div>
<div id="liste"></div>
<script>
const PHRASES = ${JSON.stringify(phrases)};
const CLE = 'grille-negations-v2';
const CHOIX = [['affirmation', 'Affirmation'], ['negation', 'Négation'], ['autre', 'Autre']];
let etat = {}; try { etat = JSON.parse(localStorage.getItem(CLE) || '{}'); } catch (e) {}
const garder = () => { try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch (e) {} majCompte(); };
const liste = document.getElementById('liste');
for (const p of PHRASES) {
  const e = etat[p.id] || (etat[p.id] = { mots: [], choix: '' });
  const div = document.createElement('div'); div.className = 'ph';
  const txt = document.createElement('div'); txt.className = 'txt';
  const id = document.createElement('span'); id.className = 'id'; id.textContent = p.id; txt.append(id);
  const re = /[\\p{L}\\p{N}][\\p{L}\\p{N}-]*/gu; let m, k = 0, i = 0;
  while ((m = re.exec(p.texte))) {
    txt.append(p.texte.slice(i, m.index));
    const s = document.createElement('span'); s.className = 'm'; s.textContent = m[0]; s.dataset.k = k;
    if (e.mots.includes(k)) s.classList.add('nie');
    s.onclick = () => { if (e.choix !== 'negation') return; const kk = +s.dataset.k; const j = e.mots.indexOf(kk);
      if (j >= 0) e.mots.splice(j, 1); else e.mots.push(kk); s.classList.toggle('nie'); maj(); garder(); };
    txt.append(s); i = m.index + m[0].length; k++;
  }
  txt.append(p.texte.slice(i));
  const boutons = document.createElement('div'); boutons.className = 'choix';
  const aide = document.createElement('span'); aide.className = 'aidemot';
  const bs = CHOIX.map(([v, lib]) => { const b = document.createElement('button'); b.textContent = lib; b.className = 'c ' + v;
    b.onclick = () => { e.choix = v; if (v !== 'negation') { e.mots = []; txt.querySelectorAll('.nie').forEach(x => x.classList.remove('nie')); } maj(); garder(); };
    boutons.append(b); return [v, b]; });
  boutons.append(aide);
  function maj() {
    for (const [v, b] of bs) b.classList.toggle('actif', e.choix === v);
    div.classList.toggle('faite', !!e.choix && !(e.choix === 'negation' && !e.mots.length));
    div.classList.toggle('negmode', e.choix === 'negation');
    aide.textContent = e.choix === 'negation' ? (e.mots.length ? e.mots.length + ' mot(s) nié(s) marqué(s)' : '→ cliquez maintenant sur le ou les mots niés') : '';
  }
  maj(); div.append(txt, boutons); liste.append(div);
}
function majCompte() { document.getElementById('compte').textContent =
  Object.values(etat).filter(e => e.choix).length + ' / ' + PHRASES.length + ' phrases faites'; }
majCompte();
document.getElementById('enr').onclick = () => {
  const q = s => '"' + String(s).replace(/"/g, '""') + '"';
  const lignes = ['id;choix;mots_nies;phrase'];
  for (const p of PHRASES) { const e = etat[p.id]; const mots = p.texte.match(/[\\p{L}\\p{N}][\\p{L}\\p{N}-]*/gu) || [];
    lignes.push([p.id, e.choix, q(e.mots.sort((a, b) => a - b).map(k => mots[k]).join(' | ')), q(p.texte)].join(';')); }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['\\uFEFF' + lignes.join('\\r\\n')], { type: 'text/csv' }));
  a.download = 'annotations-negations.csv'; a.click();
  document.getElementById('conf').textContent = 'Fichier enregistré dans Téléchargements.';
};
document.getElementById('raz').onclick = () => {
  const c = document.getElementById('conf');
  if (c.dataset.sur !== '1') { c.textContent = 'Cliquez encore une fois pour tout effacer.'; c.dataset.sur = '1'; return; }
  etat = {}; garder(); location.reload();
};
</script></body></html>`;
}

function comparer(csv) {
  const lignes = lireCsv(csv);
  const faites = lignes.filter(l => l.choix === 'affirmation' || l.choix === 'negation');
  const pc = x => (100 * x).toFixed(0) + ' %';
  const nb = c => lignes.filter(l => l.choix === c).length;
  // 1. Phrase par phrase : négation ou non
  const t = { nn: 0, na: 0, an: 0, aa: 0 };        // (vous n/a) × (outil n/a)
  for (const l of faites) { const o = M.jetons(l.phrase).some(j => j.nie); t[(l.choix === 'negation' ? 'n' : 'a') + (o ? 'n' : 'a')]++; }
  console.log(`Phrases : ${lignes.length} ; affirmation ${nb('affirmation')}, négation ${nb('negation')}, autre ${nb('autre')}, sans réponse ${nb('')}`);
  console.log(`Phrase par phrase (hors « autre ») : accord ${t.nn + t.aa}/${faites.length} (${pc((t.nn + t.aa) / (faites.length || 1))})`);
  console.log(`  négation vue par vous et par l'outil : ${t.nn} ; par vous seul : ${t.na} ; par l'outil seul : ${t.an}`);
  // 2. Mot par mot
  let vp = 0, fp = 0, fn = 0; const desaccords = [];
  for (const l of faites) {
    const humain = new Set(l.choix === 'negation' ? l.mots_nies.split('|').map(s => s.trim().toLowerCase()).filter(Boolean) : []);
    const outil = new Set(M.jetons(l.phrase).filter(j => j.nie).map(j => j.w));
    const enTrop = [...outil].filter(w => !humain.has(w)), manques = [...humain].filter(w => !outil.has(w));
    vp += [...outil].filter(w => humain.has(w)).length; fp += enTrop.length; fn += manques.length;
    if (enTrop.length || manques.length) desaccords.push(`${l.id} (${l.choix}) : ${l.phrase}\n     outil en trop : ${enTrop.join(', ') || '—'} ; oubliés par l'outil : ${manques.join(', ') || '—'}`);
  }
  console.log(`Mots niés : justes ${vp}, en trop ${fp}, oubliés ${fn}`);
  console.log(`Précision (mots marqués par l'outil qui le sont aussi à la main) : ${pc(vp / ((vp + fp) || 1))}`);
  console.log(`Rappel (mots marqués à la main que l'outil trouve) : ${pc(vp / ((vp + fn) || 1))}`);
  if (desaccords.length) console.log('\nDésaccords :\n  ' + desaccords.join('\n  '));
}

const [cmd, fichier, n] = process.argv.slice(2);
if (cmd === 'preparer' && fichier) preparer(fichier, n ? +n : 30);
else if (cmd === 'comparer' && fichier) comparer(fichier);
else console.log("Usage : node outils/grille-negations.js preparer SORTIES/notes.csv [témoins]\n        node outils/grille-negations.js comparer annotations-negations.csv");
