// Relecteur dans le navigateur : lit l'archive exportée par l'appli (lectures.csv, familles.json), fait tourner le
// modèle (ONNX Runtime Web, WebAssembly, un seul fil, hors ligne) et affiche les désaccords et le tableau des familles.
'use strict';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const b64 = s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; };

// ---------------------------------------------------------------- modèle
let session = null;
const decoupeur = new Decoupeur(VOCAB);
async function chargerModele() {
  const t0 = performance.now();
  ort.env.wasm.numThreads = 1;
  ort.env.wasm.wasmPaths = { mjs: URL.createObjectURL(new Blob([ORT_GLUE], { type: 'text/javascript' })) };
  ort.env.wasm.wasmBinary = b64(ORT_WASM_B64);
  const morceaux = RELECTEUR_MODELE.map(b64), n = morceaux.reduce((a, m) => a + m.length, 0), modele = new Uint8Array(n);
  let p = 0; for (const m of morceaux) { modele.set(m, p); p += m.length; }
  RELECTEUR_MODELE.length = 0;
  session = await ort.InferenceSession.create(modele, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' });
  $('#etatModele').textContent = `Modèle prêt (${(n / 1e6).toFixed(0)} Mo, chargé en ${((performance.now() - t0) / 1000).toFixed(1)} s).`;
}

const MOT = /[\p{L}\p{N}][\p{L}\p{N}\p{M}_-]*|[.,;:!?()]/gu, TRAIT = /^(.+)-(vous|toi|nous|moi|le|la|les|lui|leur|en|y)$/u;
function mots(phrase) {
  const res = [];
  for (const w of phrase.replace(/’/g, "'").match(MOT) || []) {
    const h = TRAIT.exec(w);
    if (h && !h[1].endsWith('-t')) res.push(h[1], h[2]); else res.push(w);
  }
  return res.length ? res : ['.'];
}

async function lire(phrases, avancer) {
  const res = [], LOT = 8;
  for (let i = 0; i < phrases.length; i += LOT) {
    const paquet = phrases.slice(i, i + LOT).map(p => { const w = mots(p); return { w, e: decoupeur.encoder(w) }; });
    const L = Math.max(...paquet.map(x => x.e.ids.length));
    const ids = new BigInt64Array(paquet.length * L).fill(1n), masque = new BigInt64Array(paquet.length * L);
    paquet.forEach((x, b) => x.e.ids.forEach((v, t) => { ids[b * L + t] = BigInt(v); masque[b * L + t] = 1n; }));
    const out = await session.run({ input_ids: new ort.Tensor('int64', ids, [paquet.length, L]), attention_mask: new ort.Tensor('int64', masque, [paquet.length, L]) });
    const z = out.logits.data;
    paquet.forEach((x, b) => {
      const nies = [], att = [], vus = new Set(), zn = [], za = [];
      x.e.motDe.forEach((k, t) => {
        if (k < 0 || vus.has(k)) return; vus.add(k);
        zn[k] = z[(b * L + t) * 2]; za[k] = z[(b * L + t) * 2 + 1];
        if (zn[k] > 0) nies.push(x.w[k]); else if (za[k] > 0) att.push(x.w[k]);
      });
      res.push({ nies, att, mots: x.w, zn, za });
    });
    avancer(Math.min(i + LOT, phrases.length));
    await new Promise(r => setTimeout(r, 0));
  }
  return res;
}

// Lecture combinée règles + modèle (seuils réglés sur un jeu de réglage, relecteur/combinaison.json) : un mot que les
// règles lisent comme nié (attendu) le reste sauf si le modèle est très sûr du contraire ; un mot que les règles ne
// lisent pas l'est si le modèle est assez sûr.
const COMBINAISON = { n_oui: -6, n_non: 4, a_oui: -4, a_non: 0 };
function combiner(r, regles) {
  const S = COMBINAISON, nies = [], att = [];
  r.mots.forEach((m, k) => {
    const w = m.toLowerCase(), zn = r.zn[k] ?? -99, za = r.za[k] ?? -99;
    if (regles.nies.has(w) ? zn > S.n_oui : zn > S.n_non) nies.push(m);
    else if (regles.att.has(w) ? za > S.a_oui : za > S.a_non) att.push(m);
  });
  return { nies, att };
}

// ---------------------------------------------------------------- archive de l'appli (zip « stocké », sans compression)
function lireZip(buf) {
  const v = new DataView(buf), u = new Uint8Array(buf), fichiers = {}, td = new TextDecoder('utf-8');
  let p = 0;
  while (p + 30 <= u.length && v.getUint32(p, true) === 0x04034b50) {
    const methode = v.getUint16(p + 8, true), taille = v.getUint32(p + 18, true), ln = v.getUint16(p + 26, true), le = v.getUint16(p + 28, true);
    const nom = td.decode(u.subarray(p + 30, p + 30 + ln)), d = p + 30 + ln + le;
    if (methode !== 0) throw new Error("archive compressée : utilisez l'archive exportée telle quelle par l'appli");
    fichiers[nom] = td.decode(u.subarray(d, d + taille)); p = d + taille;
  }
  return fichiers;
}
function lireCsv(t) {
  t = t.replace(/^﻿/, ''); const L = []; let l = [], c = '', g = false;
  for (let i = 0; i < t.length; i++) {
    const x = t[i];
    if (g) { if (x === '"') { if (t[i + 1] === '"') { c += '"'; i++; } else g = false; } else c += x; }
    else if (x === '"') g = true; else if (x === ';') { l.push(c); c = ''; }
    else if (x === '\n') { l.push(c.replace(/\r$/, '')); L.push(l); l = []; c = ''; } else c += x;
  }
  if (c || l.length) { l.push(c); L.push(l); }
  const h = L.shift(); return L.filter(r => r.length > 1).map(r => Object.fromEntries(h.map((k, i) => [k, r[i] || ''])));
}
const ens = s => new Set(String(s || '').split('|').map(x => x.trim().toLowerCase()).filter(Boolean));

// ---------------------------------------------------------------- familles de mots par genre (comme le tableau 4a de l'appli)
function compteFamilles(lignes, lectures, fam) {
  const F = fam.familles, mode = fam.negations || 'contraire', app = new Map();
  lignes.forEach((l, i) => {
    const g = l.genre_eleve; if (g !== 'F' && g !== 'G') return;
    const cle = l.appreciation || [l.eleve, l.classe, l.annee, l.periode, l.matiere, l.profs].join('|');
    if (!app.has(cle)) app.set(cle, { g, k: new Set() });
    const a = app.get(cle), { nies, att } = lectures[i];
    for (const e of String(l.mots_familles || '').split('|').map(x => x.trim()).filter(Boolean)) {
      const j = e.lastIndexOf('>'), mot = e.slice(0, j), k = e.slice(j + 1); if (!F[k]) continue;
      const dans = att.has(mot) ? (F[k].contraire || k) : nies.has(mot) ? (mode === 'garde' ? k : mode === 'contraire' ? F[k].contraire : null) : k;
      if (dans) a.k.add(dans);
    }
  });
  const n = { F: 0, G: 0 }, c = Object.fromEntries(Object.keys(F).map(k => [k, { F: 0, G: 0 }]));
  for (const a of app.values()) { n[a.g]++; for (const k of a.k) c[k][a.g]++; }
  return { n, c };
}

async function traiter(fichier) {
  $('#resultat').innerHTML = '';
  let lignes, fam = null;
  try {
    if (/\.zip$/i.test(fichier.name)) {
      const z = lireZip(await fichier.arrayBuffer());
      const nl = Object.keys(z).find(n => n.endsWith('lectures.csv')), nf = Object.keys(z).find(n => n.endsWith('familles.json'));
      if (!nl) throw new Error("cette archive ne contient pas lectures.csv : exportez à nouveau avec l'appli 1.5.1 ou plus récente");
      lignes = lireCsv(z[nl]); if (nf) fam = JSON.parse(z[nf]);
    } else lignes = lireCsv(await fichier.text());
  } catch (e) { $('#resultat').innerHTML = `<p class="alerte">Lecture impossible : ${esc(e.message)}</p>`; return; }
  if (!session) await chargementModele;
  $('#progression').hidden = false;
  const t0 = performance.now();
  const R = await lire(lignes.map(l => l.phrase), k => {
    $('#jauge').style.width = (100 * k / lignes.length) + '%';
    const s = (performance.now() - t0) / 1000, reste = k ? s * (lignes.length - k) / k : 0;
    $('#texteProgression').textContent = `${k} phrases relues sur ${lignes.length}… (encore environ ${Math.ceil(reste)} s)`;
  });
  $('#texteProgression').textContent = `${lignes.length} phrases relues en ${((performance.now() - t0) / 1000).toFixed(0)} s.`;
  afficher(lignes, R, fam);
}

function afficher(lignes, R, fam) {
  const lecA = lignes.map(l => ({ nies: ens(l.mots_nies), att: ens(l.mots_attendus) }));
  R = R.map((r, i) => combiner(r, lecA[i]));
  const lecR = R.map(r => ({ nies: new Set(r.nies.map(w => w.toLowerCase())), att: new Set(r.att.map(w => w.toLowerCase())) }));
  const egal = (a, b) => a.size === b.size && [...a].every(x => b.has(x));
  const desac = [], st = { F: [0, 0], G: [0, 0], '?': [0, 0] };
  lignes.forEach((l, i) => {
    const g = st[l.genre_eleve] ? l.genre_eleve : '?'; st[g][0]++;
    if (!egal(lecA[i].nies, lecR[i].nies) || !egal(lecA[i].att, lecR[i].att)) { st[g][1]++; desac.push(i); }
  });
  const pc = (a, b) => b ? (100 * a / b).toFixed(1) + ' %' : '—';
  let h = '';
  if (fam && lignes[0] && 'mots_familles' in lignes[0]) {
    const A = compteFamilles(lignes, lecA, fam), B = compteFamilles(lignes, lecR, fam);
    const p = (a, b) => b ? 100 * a / b : 0, ec = (X, k) => p(X.c[k].F, X.n.F) - p(X.c[k].G, X.n.G), sg = x => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(0) + ' pts';
    h += `<h2>Vos familles de mots : filles et garçons, selon l'appli et selon le relecteur</h2>
<p>Part des appréciations (${A.n.F} de filles, ${A.n.G} de garçons) où au moins un mot compte dans la famille ; un mot nié ou attendu compte dans
la famille contraire, comme dans l'appli. La dernière colonne dit de combien l'écart filles − garçons change avec la lecture du relecteur.</p>
<table><tr><th>Famille</th><th>Filles (appli)</th><th>Garçons (appli)</th><th>Écart (appli)</th><th>Filles (relecteur)</th><th>Garçons (relecteur)</th><th>Écart (relecteur)</th><th>Différence</th></tr>
${Object.entries(fam.familles).map(([k, v]) => `<tr><td>${esc(v.titre)}</td><td>${p(A.c[k].F, A.n.F).toFixed(0)} %</td><td>${p(A.c[k].G, A.n.G).toFixed(0)} %</td><td>${sg(ec(A, k))}</td>
<td>${p(B.c[k].F, B.n.F).toFixed(0)} %</td><td>${p(B.c[k].G, B.n.G).toFixed(0)} %</td><td>${sg(ec(B, k))}</td><td><b>${sg(ec(B, k) - ec(A, k))}</b></td></tr>`).join('')}</table>`;
  }
  const surl = (ph, rouges, bleus) => ph.split(/([\p{L}\p{N}][\p{L}\p{N}\p{M}_-]*)/u).map((w, j) => {
    if (j % 2 === 0) return esc(w); const k = w.toLowerCase();
    return rouges.has(k) ? `<mark class="n">${esc(w)}</mark>` : bleus.has(k) ? `<mark class="a">${esc(w)}</mark>` : esc(w); }).join('');
  h += `<h2>Phrases en désaccord</h2><p><b>${lignes.length}</b> phrases relues ; <b>${desac.length}</b> désaccords (${pc(desac.length, lignes.length)}).
Filles : ${st.F[1]} sur ${st.F[0]} (${pc(st.F[1], st.F[0])}) ; garçons : ${st.G[1]} sur ${st.G[0]} (${pc(st.G[1], st.G[0])}).
En <mark class="n">rouge</mark> un mot lu comme nié, en <mark class="a">bleu</mark> un mot lu comme attendu (un reproche), par l'un ou par l'autre.</p>
<table><tr><th>Élève</th><th>Matière</th><th>Phrase</th><th>Appli (règles)</th><th>Relecteur</th></tr>${desac.map(i => { const l = lignes[i];
    return `<tr><td>${esc(l.eleve)} (${esc(l.genre_eleve || '?')})</td><td>${esc(l.matiere)}<br><span class="petit">${esc(l.periode)}</span></td>
<td>${surl(l.phrase, new Set([...lecA[i].nies, ...lecR[i].nies]), new Set([...lecA[i].att, ...lecR[i].att]))}</td>
<td>${esc([...lecA[i].nies].join(', ')) || '—'}<br><span class="att">${esc([...lecA[i].att].join(', '))}</span></td>
<td>${esc(R[i].nies.join(', ')) || '—'}<br><span class="att">${esc(R[i].att.join(', '))}</span></td></tr>`; }).join('')}</table>`;
  $('#resultat').innerHTML = h;
}

// ---------------------------------------------------------------- page
const chargementModele = chargerModele().catch(e => { $('#etatModele').innerHTML = `<span class="alerte">Le modèle n'a pas pu être chargé : ${esc(e.message)}</span>`; throw e; });
$('#fichier').onchange = e => e.target.files[0] && traiter(e.target.files[0]);
const d = $('#depot');
d.ondragover = e => { e.preventDefault(); d.classList.add('survol'); };
d.ondragleave = () => d.classList.remove('survol');
d.ondrop = e => { e.preventDefault(); d.classList.remove('survol'); e.dataTransfer.files[0] && traiter(e.dataTransfer.files[0]); };
window.relecteurTest = { mots, lire, combiner, lireZip, lireCsv, pret: () => chargementModele };
