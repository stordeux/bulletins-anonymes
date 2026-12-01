// Grille d'annotation des négations, pour mesurer la qualité du repérage automatique (sans IA).
//
// 1. Préparer la grille à partir d'un notes.csv pseudonymisé (export de l'appli) :
//      node outils/grille-negations.js preparer SORTIES/notes.csv [nombre_de_phrases_témoins]
//    → SORTIES/grille-negations.html : une page hors ligne où l'on clique sur les mots niés.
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
.ph{border-bottom:1px solid #ddd;padding:.7rem 0}.ph.faite{background:#f6fbf6}
.id{color:#777;font-size:.85rem;margin-right:.5rem}
.m{cursor:pointer;border-radius:3px;padding:0 1px}.m:hover{background:#eef}
.m.nie{background:#ffd54f;outline:1px solid #c79a00}
label{font-size:.9rem;color:#444;margin-left:.6rem}
.bandeau{position:sticky;top:0;background:#fff;padding:.5rem 0;border-bottom:2px solid #3a6ea5;display:flex;gap:1rem;align-items:center;flex-wrap:wrap}
button{font:inherit;padding:.3rem .8rem}
</style></head><body>
<h1>Grille d'annotation des négations</h1>
<div class="aide">
<p><b>Consigne.</b> Pour chaque phrase, cliquez sur les mots dont le sens est <b>nié, refusé ou dit absent</b>
(un second clic annule). Exemples : « n'est pas <u>attentif</u> » → <i>attentif</i> ;
« il ne faut pas avoir <u>peur</u> » → <i>peur</i> (pas « faut ») ;
« sans vous laisser <u>distraire</u> » → <i>distraire</i> ; « manque de <u>rigueur</u> » → <i>rigueur</i> ;
« peu <u>investi</u> » → <i>investi</i> ; « pas toujours <u>attentif</u> » → <i>attentif</i>.
Ne cliquez ni sur les petits mots (ne, pas, de, vous…) ni sur les verbes comme faut, doit, laisser.</p>
<p>Cochez « phrase relue » même s'il n'y a rien à marquer : c'est ce qui permet de compter les phrases sans négation.
Votre travail est gardé dans ce navigateur ; à la fin, cliquez sur <b>Enregistrer</b> (fichier
<code>annotations-negations.csv</code> dans Téléchargements) et donnez-le à Claude.</p>
<p>La page ne montre pas ce que l'outil a trouvé : c'est voulu, pour que votre lecture reste indépendante.</p>
</div>
<div class="bandeau"><span id="compte"></span><button id="enr">Enregistrer</button><button id="raz">Tout effacer</button><span id="conf"></span></div>
<div id="liste"></div>
<script>
const PHRASES = ${JSON.stringify(phrases)};
const CLE = 'grille-negations-v1';
let etat = {}; try { etat = JSON.parse(localStorage.getItem(CLE) || '{}'); } catch (e) {}
const garder = () => { try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch (e) {} majCompte(); };
const liste = document.getElementById('liste');
for (const p of PHRASES) {
  const e = etat[p.id] || (etat[p.id] = { mots: [], relue: false });
  const div = document.createElement('div'); div.className = 'ph' + (e.relue ? ' faite' : '');
  const id = document.createElement('span'); id.className = 'id'; id.textContent = p.id; div.append(id);
  const re = /[\\p{L}\\p{N}][\\p{L}\\p{N}-]*/gu; let m, k = 0, i = 0;
  while ((m = re.exec(p.texte))) {
    div.append(p.texte.slice(i, m.index));
    const s = document.createElement('span'); s.className = 'm'; s.textContent = m[0]; s.dataset.k = k;
    if (e.mots.includes(k)) s.classList.add('nie');
    s.onclick = () => { const kk = +s.dataset.k; const j = e.mots.indexOf(kk);
      if (j >= 0) e.mots.splice(j, 1); else e.mots.push(kk); s.classList.toggle('nie'); garder(); };
    div.append(s); i = m.index + m[0].length; k++;
  }
  div.append(p.texte.slice(i));
  const lab = document.createElement('label'); const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = e.relue;
  cb.onchange = () => { e.relue = cb.checked; div.classList.toggle('faite', cb.checked); garder(); };
  lab.append(cb, ' phrase relue'); div.append(lab); liste.append(div);
}
function majCompte() { document.getElementById('compte').textContent =
  Object.values(etat).filter(e => e.relue).length + ' / ' + PHRASES.length + ' phrases relues'; }
majCompte();
document.getElementById('enr').onclick = () => {
  const q = s => '"' + String(s).replace(/"/g, '""') + '"';
  const lignes = ['id;relue;mots_nies;phrase'];
  for (const p of PHRASES) { const e = etat[p.id]; const mots = p.texte.match(/[\\p{L}\\p{N}][\\p{L}\\p{N}-]*/gu) || [];
    lignes.push([p.id, e.relue ? 'oui' : 'non', q(e.mots.sort((a, b) => a - b).map(k => mots[k]).join(' | ')), q(p.texte)].join(';')); }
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
  const lignes = lireCsv(csv).filter(l => l.relue === 'oui');
  let vp = 0, fp = 0, fn = 0, accord = 0;
  const desaccords = [];
  for (const l of lignes) {
    const humain = new Set(l.mots_nies.split('|').map(s => s.trim().toLowerCase()).filter(Boolean));
    const outil = new Set(M.jetons(l.phrase).filter(j => j.nie).map(j => j.w));
    const enTrop = [...outil].filter(w => !humain.has(w)), manques = [...humain].filter(w => !outil.has(w));
    vp += [...outil].filter(w => humain.has(w)).length; fp += enTrop.length; fn += manques.length;
    if (!enTrop.length && !manques.length) accord++;
    else desaccords.push(`${l.id} : ${l.phrase}\n     outil en trop : ${enTrop.join(', ') || '—'} ; oubliés par l'outil : ${manques.join(', ') || '—'}`);
  }
  const pc = x => (100 * x).toFixed(0) + ' %';
  console.log(`Phrases relues : ${lignes.length} ; phrases où l'outil et l'annotateur sont d'accord : ${accord} (${pc(accord / (lignes.length || 1))})`);
  console.log(`Mots niés : justes ${vp}, en trop ${fp}, oubliés ${fn}`);
  console.log(`Précision (mots marqués par l'outil qui le sont aussi à la main) : ${pc(vp / ((vp + fp) || 1))}`);
  console.log(`Rappel (mots marqués à la main que l'outil trouve) : ${pc(vp / ((vp + fn) || 1))}`);
  if (desaccords.length) console.log('\nDésaccords :\n  ' + desaccords.join('\n  '));
}

const [cmd, fichier, n] = process.argv.slice(2);
if (cmd === 'preparer' && fichier) preparer(fichier, n ? +n : 30);
else if (cmd === 'comparer' && fichier) comparer(fichier);
else console.log("Usage : node outils/grille-negations.js preparer SORTIES/notes.csv [témoins]\n        node outils/grille-negations.js comparer annotations-negations.csv");
