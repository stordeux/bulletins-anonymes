// Interface de l'appli « Bulletins anonymes ». Tout se passe dans le navigateur :
// aucune donnée n'est envoyée (la page interdit toute connexion réseau), aucune IA.
'use strict';

(() => {
  const M = Moteur;
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (v, n = 2) => v == null || !Number.isFinite(v) ? '—' : v.toLocaleString('fr-FR', { minimumFractionDigits: 0, maximumFractionDigits: n });
  const signe = (v, n = 2) => v == null ? '—' : (v > 0 ? '+' : '') + fmt(v, n);
  const pct = (a, b) => b ? Math.round(100 * a / b) : null;
  const ORDRE_PERIODES = p => ({ T1: 1, T2: 2, T3: 3, S1: 1, S2: 2, A: 9 }[p] || 5);

  const etat = { bruts: [], table: null, res: null, fichiers: [], erreurs: [], fusions: 0 };

  if (typeof pdfjsLib !== 'undefined') pdfjsLib.GlobalWorkerOptions.workerSrc = '';

  // ------------------------------------------------------------------ signalement de problème
  // Les erreurs techniques sont gardées en mémoire pour le rapport (jamais envoyées seules).
  const VERSION = document.querySelector('meta[name="version"]')?.content || '?';
  const ADRESSE = 'sebastien.tordeux@inria.fr';
  const erreursJs = [];
  window.addEventListener('error', e => erreursJs.push(`${e.message} (${(e.filename || '').split('/').pop()}:${e.lineno}:${e.colno})`));
  window.addEventListener('unhandledrejection', e => erreursJs.push('Promesse rejetée : ' + (e.reason && (e.reason.stack || e.reason.message) || e.reason)));

  // Retire du texte tout ce qui pourrait identifier quelqu'un : noms et prénoms de la table,
  // noms des fichiers déposés (ils contiennent souvent le nom de l'élève).
  function anonymiserRapport(t) {
    let s = String(t);
    etat.fichiers.forEach((f, i) => { s = s.split(f).join(`[fichier ${i + 1}]`); });
    if (etat.table) {
      const mots = new Set();
      for (const e of Object.values(etat.table.eleves)) (e.nom || '').split(/[\s'’-]+/).forEach(w => w.length >= 3 && mots.add(w));
      for (const p of Object.values(etat.table.profs)) (p.nom || '').replace(/^(M\.|Mme|MME|Mlle|Mr)\s*/, '').split(/[\s'’-]+/).forEach(w => w.length >= 3 && mots.add(w));
      for (const m of Object.keys(etat.table.mots || {})) mots.add(m);
      const sansAcc = x => x.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
      for (const w of [...mots].sort((a, b) => b.length - a.length)) {
        const re = new RegExp(`(?<![\\p{L}])${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}])`, 'giu');
        s = s.replace(re, '[NOM]');
        // même mot sans accent
        const w2 = sansAcc(w);
        if (w2 !== w.toLowerCase()) s = s.replace(new RegExp(`(?<![\\p{L}])${w2.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}])`, 'giu'), '[NOM]');
      }
    }
    return s;
  }

  function rapportTechnique() {
    const bs = etat.bulletins || [];
    const l = [
      `Bulletins anonymes ${VERSION}`,
      `Navigateur : ${navigator.userAgent}`,
      `Langue : ${navigator.language} ; écran : ${screen.width}×${screen.height}`,
      `Fichiers lus : ${etat.fichiers.length} ; bulletins retenus : ${bs.filter(b => b.eleve).length} ; fusions : ${etat.fusions}`,
    ];
    if (etat.erreurs.length) l.push('', 'Fichiers illisibles :', ...etat.erreurs.map(e => '  - ' + e));
    const pb = bs.filter(b => b.alertes.length || !b.matieres.length);
    if (pb.length) l.push('', 'Bulletins avec alertes :', ...pb.map(b => `  - ${b.fichier} : ${b.alertes.join(' ')} | période ${b.periode || '?'} | ${b.matieres.length} matières, ${b.matieres.filter(m => m.moyEleve != null).length} notes, ${b.matieres.filter(m => m.appreciation).length} appréciations | en-têtes : ${(b.diagnostic?.entetes || []).join(' ; ')}`));
    const lus = bs.filter(b => b.eleve), sansC = lus.filter(b => !b.classe), sansA = lus.filter(b => !b.annee);
    if (sansC.length || sansA.length) {
      const ex = sansC[0] || sansA[0];
      l.push('', `En-tête : classe non lue sur ${sansC.length}/${lus.length}, année non lue sur ${sansA.length}/${lus.length}.`,
        'Forme de l\'en-tête d\'un de ces bulletins (lettres → A/a, chiffres → 9, texte@x,y) :', ...(ex.diagnostic?.enTete || []).map(s => '  ' + s));
    }
    // une mise en page par type d'en-têtes rencontré (utile pour adapter la lecture)
    const formats = new Map();
    for (const b of bs) {
      const k = (b.diagnostic?.colonnes || []).join(',') || '(aucune colonne)';
      if (!formats.has(k)) formats.set(k, { n: 0, ex: b });
      formats.get(k).n++;
    }
    l.push('', 'Mises en page rencontrées :', ...[...formats.entries()].map(([k, v]) => `  - ${v.n} bulletin(s) : colonnes ${k} | titre « ${v.ex.diagnostic?.titre || '?'} » | en-têtes : ${(v.ex.diagnostic?.entetes || []).join(' ; ')}`));
    if (erreursJs.length) l.push('', 'Erreurs JavaScript :', ...erreursJs.slice(-10).map(e => '  - ' + e));
    if (etat.res) l.push('', `Contrôle : ${etat.res.fuites.length} nom(s) restant(s), ${etat.res.suspects.length} mot(s) suspect(s) non examiné(s)`);
    return anonymiserRapport(l.join('\n'));
  }

  function majCourriel() {
    const desc = anonymiserRapport($('#sig-texte').value.trim());
    const corps = `Bonjour,\n\nProblème rencontré avec Bulletins anonymes :\n${desc || '(décrivez le problème ici)'}\n\n--- Rapport technique (aucun nom, aucune note, aucune appréciation) ---\n${$('#sig-diag').value}\n`;
    // les liens mailto sont limités en longueur : au-delà, le rapport est à coller depuis le presse-papiers
    const max = 1800;
    const corpsLien = corps.length > max ? corps.slice(0, max) + '\n[… rapport tronqué : collez le rapport complet copié par le bouton « Copier le rapport »]' : corps;
    $('#sig-mail').href = `mailto:${ADRESSE}?subject=${encodeURIComponent(`Bulletins anonymes ${VERSION} : signalement`)}&body=${encodeURIComponent(corpsLien)}`;
    return corps;
  }

  function ouvrirSignalement() {
    const s = $('#signalement');
    s.hidden = false;
    $('#sig-diag').value = rapportTechnique();
    majCourriel();
    s.scrollIntoView({ behavior: 'smooth' });
  }

  // ------------------------------------------------------------------ étape 1 : lecture
  async function lirePdf(fichier) {
    const data = new Uint8Array(await fichier.arrayBuffer());
    const doc = await pdfjsLib.getDocument({ data, isEvalSupported: false, disableFontFace: true, useSystemFonts: false, verbosity: 0 }).promise;
    const pages = [];
    for (let i = 1; i <= doc.numPages; i++) {
      const pg = await doc.getPage(i);
      pages.push(M.elementsDepuisPdfjs(await pg.getTextContent(), M.couleursCarres(await pg.getOperatorList(), pdfjsLib.OPS)));
    }
    await doc.destroy();
    return M.lireDocument(pages, fichier.name);
  }

  // Un même élève et une même période peuvent venir de plusieurs fichiers (bulletin de notes
  // + bulletin de compétences, ou doublon) : on les fusionne en un seul bulletin.
  function fusionner(bulletins) {
    const parCle = new Map(), res = [];
    let fusions = 0;
    for (const b of bulletins) {
      if (!b.eleve) { res.push(b); continue; }
      const k = [M.cle(b.eleve), b.annee || b.fichier, b.periode || b.fichier].join('|');
      const base = parCle.get(k);
      if (!base) { parCle.set(k, b); res.push(b); continue; }
      fusions++;
      base.fichier += ' + ' + b.fichier;
      for (const m of b.matieres) {
        const mb = base.matieres.find(x => M.cle(x.matiere) === M.cle(m.matiere));
        if (!mb) { base.matieres.push(m); continue; }
        for (const f of ['moyEleve', 'moyClasse', 'min', 'max', 'rang', 'rangSur', 'statut', 'position']) if (mb[f] == null && m[f] != null) mb[f] = m[f];
        if (!mb.competences.length && m.competences.length) mb.competences = m.competences;
        if (!mb.appreciation && m.appreciation) mb.appreciation = m.appreciation;
        if (!mb.profs.length) mb.profs = m.profs;
      }
      for (const f of ['avis', 'mention', 'orientation', 'absencesTexte', 'classe', 'effectif']) if (!base[f] && b[f]) base[f] = b[f];
      for (const f of ['demiJournees', 'nonJustifiees', 'retards', 'moyenneGenerale']) if (base[f] == null && b[f] != null) base[f] = b[f];
    }
    return { bulletins: res, fusions };
  }

  async function ajouterFichiers(liste) {
    const pdfs = [...liste].filter(f => /\.pdf$/i.test(f.name));
    const json = [...liste].find(f => /\.json$/i.test(f.name));
    if (json) await importerTable(json);
    if (!pdfs.length) return;
    const prog = $('#progression');
    prog.hidden = false;
    for (let i = 0; i < pdfs.length; i++) {
      prog.textContent = `Lecture ${i + 1} / ${pdfs.length} : ${pdfs[i].name}`;
      try { etat.bruts.push(...await lirePdf(pdfs[i])); etat.fichiers.push(pdfs[i].name); }
      catch (e) { etat.erreurs.push(`${pdfs[i].name} : ${e.message || e}`); }
      await new Promise(r => setTimeout(r, 0));
    }
    prog.hidden = true;
    recalculerTout();
  }

  function recalculerTout() {
    const { bulletins, fusions } = fusionner(etat.bruts.map(b => JSON.parse(JSON.stringify(b))));
    etat.bulletins = bulletins; etat.fusions = fusions;
    etat.table = M.construireTable(bulletins, etat.table, PRENOMS_INSEE);
    pseudonymiser();
  }

  function pseudonymiser() {
    etat.res = M.pseudonymiser(etat.bulletins, etat.table, PRENOMS_INSEE);
    afficherLecture(); afficherTable(); afficherSuspects(); afficherAnalyses();
    for (const id of ['#etape2', '#etape3', '#etape4', '#etape5']) $(id).hidden = !etat.res.bulletins.length;
  }

  function afficherLecture() {
    const bs = etat.bulletins;
    const ok = bs.filter(b => b.eleve);
    const alertes = bs.filter(b => b.alertes.length);
    let h = `<p><strong>${etat.fichiers.length}</strong> fichier(s) lu(s), <strong>${ok.length}</strong> bulletin(s) retenu(s)` +
      (etat.fusions ? `, dont ${etat.fusions} fusion(s) (même élève et même période dans plusieurs fichiers : notes + compétences, ou doublon)` : '') + '.</p>';
    if (etat.erreurs.length) h += `<div class="alerte"><strong>Fichiers illisibles :</strong><ul>${etat.erreurs.map(e => `<li>${esc(e)}</li>`).join('')}</ul></div>`;
    if (alertes.length) h += `<div class="alerte"><strong>À vérifier :</strong><ul>${alertes.map(b => `<li>${esc(b.fichier)} : ${esc(b.alertes.join(' '))}</li>`).join('')}</ul></div>`;
    const sansClasse = ok.filter(b => !b.classe).length, sansAnnee = ok.filter(b => !b.annee).length;
    if (sansClasse || sansAnnee) h += `<div class="alerte"><strong>En-tête mal lu :</strong> ${[sansClasse ? `classe non lue sur ${sansClasse} bulletin(s)` : '', sansAnnee ? `année scolaire non lue sur ${sansAnnee} bulletin(s)` : ''].filter(Boolean).join(' ; ')} (sur ${ok.length}). Les filtres par classe et par année, et la colonne « Classe » des élèves à suivre, seront incomplets. Les notes et les appréciations sont lues normalement. Signaler le problème aide à adapter la lecture à cette mise en page.</div>`;
    if (alertes.length || etat.erreurs.length || sansClasse || sansAnnee) h += `<p>Un bulletin est mal lu ? <button class="signaler">Signaler le problème</button></p>`;
    h += `<details><summary>Détail des bulletins lus (codes seulement)</summary><div class="defile"><table><thead><tr><th>Code</th><th>Classe</th><th>Année</th><th>Période</th><th>Matières</th><th>Notes</th><th>Niveaux de compétences</th><th>Appréciations</th><th>Avis du conseil</th></tr></thead><tbody>` +
      etat.res.bulletins.map(b => `<tr><td>${esc(b.eleve)}</td><td>${esc(b.classe)}</td><td>${esc(b.annee)}</td><td>${esc(b.periode)}</td><td>${b.matieres.length}</td><td>${b.matieres.filter(m => m.moyEleve != null).length}</td><td>${b.matieres.filter(m => m.position != null).length}</td><td>${b.matieres.filter(m => m.appreciation).length}</td><td>${b.avis ? 'oui' : '—'}</td></tr>`).join('') +
      '</tbody></table></div></details>';
    $('#resume-lecture').innerHTML = h;
  }

  // ------------------------------------------------------------------ étape 2 : pseudonymes
  function afficherTable() {
    const t = etat.table;
    const el = Object.values(t.eleves).sort((a, b) => +a.code.slice(1) - +b.code.slice(1));
    const pr = Object.values(t.profs).sort((a, b) => +a.code.slice(1) - +b.code.slice(1));
    const sel = (type, k, v, opts) => `<select data-type="${type}" data-cle="${esc(k)}">${opts.map(([o, l]) => `<option value="${o}"${o === v ? ' selected' : ''}>${l}</option>`).join('')}</select>`;
    const cleE = e => Object.keys(t.eleves).find(k => t.eleves[k] === e);
    const cleP = p => Object.keys(t.profs).find(k => t.profs[k] === p);
    const nInc = el.filter(e => e.genre === '?').length;
    $('#table-eleves').innerHTML = (nInc ? `<p class="alerte">${nInc} élève(s) sans genre : à renseigner, sinon ils sont exclus des comparaisons filles / garçons.</p>` : '') +
      `<div class="defile"><table><thead><tr><th>Code</th><th>Nom (reste sur cet ordinateur)</th><th>Genre</th><th>D'où vient la proposition</th></tr></thead><tbody>` +
      el.map(e => `<tr${e.genre === '?' ? ' class="a-voir"' : ''}><td><strong>${esc(e.code)}</strong></td><td class="nom-reel">${esc(e.nom)}</td><td>${sel('eleve', cleE(e), e.genre, [['F', 'Fille'], ['G', 'Garçon'], ['?', '?']])}</td><td class="petit">${esc(e.sourceGenre || 'saisi à la main')}</td></tr>`).join('') + '</tbody></table></div>';
    $('#table-profs').innerHTML = `<div class="defile"><table><thead><tr><th>Code</th><th>Nom (reste sur cet ordinateur)</th><th>Genre</th></tr></thead><tbody>` +
      pr.map(p => `<tr><td><strong>${esc(p.code)}</strong></td><td class="nom-reel">${esc(p.nom)}</td><td>${sel('prof', cleP(p), p.genre, [['F', 'Femme'], ['H', 'Homme'], ['?', '?']])}</td></tr>`).join('') + '</tbody></table></div>';
  }

  document.addEventListener('change', ev => {
    const s = ev.target;
    if (s.matches('select[data-type="eleve"]')) { const e = etat.table.eleves[s.dataset.cle]; e.genre = s.value; e.sourceGenre = 'saisi à la main'; pseudonymiser(); }
    else if (s.matches('select[data-type="prof"]')) { etat.table.profs[s.dataset.cle].genre = s.value; pseudonymiser(); }
    else if (s.matches('.filtre')) afficherAnalyses();
  });

  // ------------------------------------------------------------------ étape 3 : vérification des textes
  function afficherSuspects() {
    const { suspects, fuites } = etat.res;
    let h = '';
    if (fuites.length) h += `<div class="alerte forte"><strong>Des noms de la table restent dans les données :</strong> ${esc(fuites.join(', '))}. Signalez-le : l'export est bloqué.</div>`;
    else h += '<p class="bon">✔ Contrôle automatique : aucun nom ni prénom de la table de correspondance ne reste dans les données.</p>';
    const decides = Object.entries(etat.table.mots || {});
    if (!suspects.length) h += '<p class="bon">✔ Plus aucun mot suspect à examiner.</p>';
    else {
      h += `<p>${suspects.length} mot(s) écrits avec une majuscule en milieu de phrase ou tout en majuscules : ce peut être un nom (élève, frère ou sœur, parent, lieu) ou un nom mal orthographié. Pour chacun, choisissez puis cliquez sur « Appliquer ».</p>
        <div class="defile"><table><thead><tr><th>Mot</th><th>Fois</th><th>Exemples (déjà pseudonymisés)</th><th>Décision</th></tr></thead><tbody>` +
        suspects.map((s, i) => `<tr><td><strong>${esc(s.mot)}</strong></td><td>${s.n}</td><td class="petit">${s.exemples.map(esc).join('<br>')}</td><td>
          <select data-mot="${i}">${s.proposition ? `<option value="${esc(s.proposition)}">remplacer par ${esc(s.proposition)} (ressemble à ce nom)</option>` : ''}
            <option value="">garder (ce n'est pas un nom)</option><option value="[NOM]">remplacer par [NOM]</option><option value="[LIEU]">remplacer par [LIEU]</option>
            ${s.proposition ? '' : ''}</select></td></tr>`).join('') +
        '</tbody></table></div><p><button id="appliquer-mots" class="principal">Appliquer ces décisions</button></p>';
    }
    if (decides.length) h += `<details><summary>${decides.length} décision(s) déjà prise(s)</summary><p class="petit">${decides.map(([m, c]) => `${esc(m)} → ${c ? esc(c) : 'gardé'}`).join(' · ')}</p><p><button id="oublier-mots">Tout réexaminer</button></p></details>`;
    $('#suspects').innerHTML = h;
    const b = $('#appliquer-mots');
    if (b) b.onclick = () => {
      document.querySelectorAll('select[data-mot]').forEach(s => { etat.table.mots[suspects[+s.dataset.mot].mot] = s.value; });
      pseudonymiser();
    };
    const o = $('#oublier-mots');
    if (o) o.onclick = () => { etat.table.mots = {}; pseudonymiser(); };
  }

  // ------------------------------------------------------------------ étape 4 : analyses
  function filtrees() {
    const per = $('#f-periode').value, cl = $('#f-classe').value, an = $('#f-annee').value;
    return etat.res.bulletins.filter(b => (!per || b.periode === per) && (!cl || b.classe === cl) && (!an || b.annee === an));
  }

  function remplirFiltres() {
    const bs = etat.res.bulletins;
    const opts = (id, vals, tous) => {
      const s = $(id), v = s.value;
      const u = [...new Set(vals.filter(Boolean))].sort((a, b) => ORDRE_PERIODES(a) - ORDRE_PERIODES(b) || String(a).localeCompare(b, 'fr'));
      s.innerHTML = `<option value="">${tous}</option>` + u.map(x => `<option${x === v ? ' selected' : ''}>${esc(x)}</option>`).join('');
    };
    opts('#f-annee', bs.map(b => b.annee), 'toutes les années');
    opts('#f-periode', bs.map(b => b.periode), 'toutes les périodes');
    opts('#f-classe', bs.map(b => b.classe), 'toutes les classes');
  }

  function afficherAnalyses() {
    if (!etat.res || !etat.res.bulletins.length) return;
    remplirFiltres();
    $('#analyses').innerHTML = rendreAnalyses(filtrees(), lireParams());
  }

  function lireParams() {
    return { mode: $('#f-mode').value, seuil: parseFloat($('#p-seuil').value) || 10, nSous: parseInt($('#p-nsous').value) || 3,
      baisse: parseFloat($('#p-baisse').value) || 2, effMin: parseInt($('#p-effmin').value) || 5 };
  }

  // Petit graphique : pour chaque groupe, un point filles et un point garçons sur une échelle.
  function graphiqueEcarts(lignes, min, max, unite) {
    const L = 560, H = 22, G = 170, D = 40;
    const x = v => G + (L - G - D) * (v - min) / (max - min);
    const rows = lignes.filter(r => r.moyF != null && r.moyG != null);
    if (!rows.length) return '';
    const h = rows.length * H + 30;
    let s = `<svg viewBox="0 0 ${L} ${h}" class="graphe" role="img" aria-label="Moyennes des filles et des garçons">`;
    for (let t = Math.ceil(min); t <= max; t += Math.max(1, Math.round((max - min) / 8))) s += `<line x1="${x(t)}" x2="${x(t)}" y1="0" y2="${h - 20}" class="grille"/><text x="${x(t)}" y="${h - 6}" class="axe">${fmt(t)}</text>`;
    rows.forEach((r, i) => {
      const y = i * H + 12;
      s += `<text x="${G - 8}" y="${y + 4}" class="lib" text-anchor="end">${esc(String(r.cle).slice(0, 26))}</text>
        <line x1="${x(r.moyF)}" x2="${x(r.moyG)}" y1="${y}" y2="${y}" class="lien${r.fiable ? '' : ' faible'}"/>
        <circle cx="${x(r.moyG)}" cy="${y}" r="5" class="pt-g${r.fiable ? '' : ' faible'}"><title>Garçons : ${fmt(r.moyG)}${unite} (n=${r.nG})</title></circle>
        <circle cx="${x(r.moyF)}" cy="${y}" r="5" class="pt-f${r.fiable ? '' : ' faible'}"><title>Filles : ${fmt(r.moyF)}${unite} (n=${r.nF})</title></circle>`;
    });
    return s + '</svg><p class="legende"><span class="pastille pt-f"></span> filles <span class="pastille pt-g"></span> garçons — points pâles : effectif trop faible pour conclure</p>';
  }

  function histogramme(lignesNotes) {
    const F = lignesNotes.filter(l => l.genre_eleve === 'F' && l.moyenne_eleve != null).map(l => l.moyenne_eleve);
    const G = lignesNotes.filter(l => l.genre_eleve === 'G' && l.moyenne_eleve != null).map(l => l.moyenne_eleve);
    if (!F.length && !G.length) return '';
    const bins = Array.from({ length: 10 }, (_, i) => i * 2);
    const part = (v, b) => v.length ? v.filter(x => x >= b && (b === 18 ? x <= 20 : x < b + 2)).length / v.length : 0;
    const maxP = Math.max(...bins.flatMap(b => [part(F, b), part(G, b)]), 0.01);
    const L = 560, H = 180, bw = (L - 40) / 10;
    let s = `<svg viewBox="0 0 ${L} ${H + 30}" class="graphe" role="img" aria-label="Répartition des moyennes">`;
    bins.forEach((b, i) => {
      const x0 = 30 + i * bw, hf = H * part(F, b) / maxP, hg = H * part(G, b) / maxP;
      s += `<rect x="${x0 + 3}" y="${H - hf}" width="${bw / 2 - 4}" height="${hf}" class="pt-f"><title>Filles ${b}–${b + 2} : ${Math.round(100 * part(F, b))} %</title></rect>
        <rect x="${x0 + bw / 2 + 1}" y="${H - hg}" width="${bw / 2 - 4}" height="${hg}" class="pt-g"><title>Garçons ${b}–${b + 2} : ${Math.round(100 * part(G, b))} %</title></rect>
        <text x="${x0 + bw / 2}" y="${H + 16}" class="axe">${b}–${b + 2}</text>`;
    });
    return s + `</svg><p class="legende"><span class="pastille pt-f"></span> filles (${F.length} notes) <span class="pastille pt-g"></span> garçons (${G.length} notes) — en % des notes de chaque groupe</p>`;
  }

  function tableComparaison(res, titreCle, unite, ajout, lib = 'Moyenne') {
    if (!res.length) return '<p class="petit">Aucune donnée.</p>';
    return `<div class="defile"><table><thead><tr><th>${titreCle}</th>${ajout ? `<th>${ajout.titre}</th>` : ''}<th>Filles (n)</th><th>${lib} filles</th><th>Garçons (n)</th><th>${lib} garçons</th><th>Écart F − G</th><th>Taille d'effet d</th><th>p (Welch)</th><th>Lecture</th></tr></thead><tbody>` +
      res.map(r => `<tr class="${r.fiable ? '' : 'pale'}"><td>${esc(r.cle)}</td>${ajout ? `<td>${esc(ajout.val(r))}</td>` : ''}<td>${r.nF}</td><td>${fmt(r.moyF)}</td><td>${r.nG}</td><td>${fmt(r.moyG)}</td><td><strong>${signe(r.ecart)}</strong>${unite}</td><td>${fmt(r.d)}</td><td>${r.p == null ? '—' : r.p < 0.001 ? '&lt; 0,001' : fmt(r.p, 3)}</td><td class="petit">${lecture(r)}</td></tr>`).join('') + '</tbody></table></div>';
  }

  function lecture(r) {
    if (!r.fiable) return 'effectif trop faible';
    if (r.p == null) return '—';
    const sens = r.ecart > 0 ? 'en faveur des filles' : 'en faveur des garçons';
    const taille = Math.abs(r.d) >= 0.8 ? 'grand' : Math.abs(r.d) >= 0.5 ? 'moyen' : Math.abs(r.d) >= 0.2 ? 'petit' : 'négligeable';
    return r.p < 0.05 ? `<strong>écart ${taille} ${sens}</strong>, peu probable par hasard` : `écart ${taille}, compatible avec le hasard`;
  }

  function rendreAnalyses(bs, P) {
    const notes = M.tableauNotes(bs), eleves = M.tableauEleves(bs);
    const nF = new Set(bs.filter(b => b.genre === 'F').map(b => b.eleve)).size, nG = new Set(bs.filter(b => b.genre === 'G').map(b => b.eleve)).size;
    const nI = new Set(bs.filter(b => b.genre !== 'F' && b.genre !== 'G').map(b => b.eleve)).size;
    const brut = P.mode === 'brut';
    const val = brut ? l => l.moyenne_eleve : l => l.ecart_a_la_classe;
    const unite = brut ? '' : ' pt';
    const LIB = brut ? 'Moyenne (/20)' : 'Écart à la classe';
    const parMat = M.comparerFG(notes, l => l.matiere, val, P.effMin);
    const parProf = M.comparerFG(notes, l => l.profs.split(',').filter(p => /^P\d+$/.test(p)), val, P.effMin);
    const genresProfs = {};
    for (const l of notes) l.profs.split(',').forEach((p, i) => { genresProfs[p] = (l.genres_profs.split(',')[i]) || '?'; });
    const parComp = M.comparerFG(notes, l => l.matiere, l => l.position_competences, P.effMin);
    const generale = M.comparerFG(eleves.map(e => ({ ...e, genre_eleve: e.genre })), () => 'Moyenne calculée (toutes matières)', e => e.moyenne_calculee, P.effMin);
    const periodes = [...new Set(bs.map(b => b.periode))];

    let h = `<section><h3>Vue d'ensemble</h3>
      <div class="chiffres"><div><b>${new Set(bs.map(b => b.eleve)).size}</b>élèves</div><div><b>${nF}</b>filles</div><div><b>${nG}</b>garçons</div>${nI ? `<div class="a-voir"><b>${nI}</b>genre inconnu</div>` : ''}<div><b>${bs.length}</b>bulletins</div><div><b>${notes.filter(l => l.appreciation).length}</b>appréciations</div><div><b>${new Set(notes.flatMap(l => l.profs.split(',')).filter(p => /^P/.test(p))).size}</b>professeurs</div></div>
      ${nI ? `<p class="alerte">${nI} élève(s) de genre inconnu : ${nI > 1 ? 'ils sont exclus' : 'il est exclu'} des comparaisons entre filles et garçons.${P.rapport ? '' : ' Indiquez le genre à l\'étape 2 (prénom absent de la liste INSEE et accords insuffisants dans les appréciations).'}</p>` : ''}
      ${periodes.length > 1 ? `<p class="alerte">Plusieurs périodes sont mélangées : un même élève compte une fois par période. Pour des comparaisons propres, choisissez une période dans les filtres.</p>` : ''}
      ${nF < P.effMin || nG < P.effMin ? `<p class="alerte">Moins de ${P.effMin} filles ou garçons : les comparaisons ci-dessous ne permettent aucune conclusion. Chargez les bulletins d'une classe entière, ou de plusieurs classes.</p>` : ''}
      </section>`;

    h += `<section><h3>1. Notes : filles et garçons, matière par matière</h3>
      <p class="aide">${brut ? 'Moyenne de l\'élève dans la matière.' : 'Écart entre la moyenne de l\'élève et la moyenne de sa classe dans la matière : cela neutralise les différences de difficulté entre classes et professeurs.'} « Écart F − G » positif : les filles ont plus en moyenne. La taille d'effet d (0,2 petit, 0,5 moyen, 0,8 grand) et p (probabilité d'un écart aussi grand par simple hasard) aident à juger ; un écart n'est jamais à lui seul la preuve d'une discrimination (niveau réel, orientation, effectifs…).</p>
      ${tableComparaison(generale, 'Ensemble', unite, null, LIB)}
      ${graphiqueEcarts(parMat, brut ? 0 : Math.min(-4, ...parMat.flatMap(r => [r.moyF, r.moyG]).filter(v => v != null)), brut ? 20 : Math.max(4, ...parMat.flatMap(r => [r.moyF, r.moyG]).filter(v => v != null)), unite)}
      ${tableComparaison(parMat, 'Matière', unite, null, LIB)}
      <h4>Répartition des moyennes par matière</h4>${histogramme(notes)}</section>`;

    h += `<section><h3>2. Notes : par professeur</h3>
      <p class="aide">Même comparaison, professeur par professeur (codes P). À lire avec prudence : un professeur a souvent peu d'élèves de chaque genre. L'objectif est d'ouvrir une discussion d'équipe, pas d'évaluer une personne.</p>
      ${tableComparaison(parProf.sort((a, b) => +a.cle.slice(1) - +b.cle.slice(1)), 'Professeur', unite, { titre: 'Genre du prof.', val: r => ({ F: 'femme', H: 'homme' }[genresProfs[r.cle]] || '?') }, LIB)}</section>`;

    if (parComp.length) h += `<section><h3>3. Compétences (niveau de 1 à 4)</h3>
      <p class="aide">Niveau moyen des compétences évaluées (1 : maîtrise insuffisante … 4 : très bonne maîtrise), lu sur la couleur des carrés du bulletin.</p>
      ${tableComparaison(parComp, 'Matière', '', null, 'Niveau moyen')}</section>`;

    // lexique
    const lex = M.lexiqueParGenre(notes);
    const tranches = [['toutes notes', null], ['moyenne < 10', l => l.moyenne_eleve != null && l.moyenne_eleve < 10], ['10 à 14', l => l.moyenne_eleve != null && l.moyenne_eleve >= 10 && l.moyenne_eleve < 14], ['14 et plus', l => l.moyenne_eleve != null && l.moyenne_eleve >= 14]];
    // « d'où ça vient ? » : bouton à côté de chaque mot ou famille, panneau ouvert sous lui
    const optProv = { regrouper: etat.regrouperAccords !== false, negations: etat.separerNegations !== false };
    const memeCible = c => etat.provenance && etat.provenance.type === c.type && etat.provenance.mot === c.mot && etat.provenance.cle === c.cle;
    const boutonProv = c => P.rapport ? '' : ` <button class="prov${memeCible(c) ? ' ouvert' : ''}" data-type="${c.type}"${c.mot != null ? ` data-mot="${esc(c.mot)}"` : ''}${c.cle ? ` data-cle="${esc(c.cle)}"` : ''} title="D'où ça vient ? Phrases sources et lecture de l'outil">${memeCible(c) ? '▾' : '?'} d'où ?</button>`;
    const panneau = c => {
      if (P.rapport || !memeCible(c)) return '';
      const r = M.provenance(notes, c, optProv);
      return `<div class="panneau-prov"><p><strong>${r.appreciations}</strong> appréciation(s) : ${r.F} de filles, ${r.G} de garçons${r.appreciations - r.F - r.G ? `, ${r.appreciations - r.F - r.G} de genre inconnu` : ''} ; <strong>${r.total ?? r.occurrences.length + '+'}</strong> occurrence(s). Données pseudonymisées.</p>
        ${r.occurrences.length ? `<div class="defile"><table><thead><tr><th>Élève</th><th>Classe, période</th><th>Matière, prof.</th><th>Note</th><th>Phrase</th><th>Lecture par l'outil</th><th>Fiche</th></tr></thead><tbody>${r.occurrences.map(o => `<tr><td>${esc(o.eleve)} <span class="petit">(${esc(o.genre)})</span></td><td class="petit">${esc(o.classe || '?')}<br>${esc(o.periode || '')}</td><td class="petit">${esc(o.matiere)}<br>${esc(o.profs)}</td><td>${o.note != null ? fmt(o.note) : '—'}</td><td class="conc">…${esc(o.avant)}<mark>${esc(o.mot)}</mark>${esc(o.apres)}…</td><td class="petit lecture">${esc(o.lecture)}</td><td><a href="#${o.ancre}" class="vers-bulletin" data-ancre="${o.ancre}">voir</a></td></tr>`).join('')}</tbody></table></div>` : ''}</div>`;
    };
    const ligneLex = (titre, f, g, k) => `<tr><td>${titre}</td><td>${f && f.n ? pct(f[k], f.n) + ' %' : '—'}</td><td>${g && g.n ? pct(g[k], g.n) + ' %' : '—'}</td><td>${f && g && f.n && g.n ? signe(pct(f[k], f.n) - pct(g[k], g.n), 0) + ' pts' : '—'}</td></tr>`;
    const defaut = M.estListeParDefaut();
    h += `<section><h3>4. Appréciations : les mots employés</h3>
      <h4>4a. Familles de mots</h4>
      <p class="aide">Part des appréciations qui contiennent au moins un mot de chaque famille (comptage de racines de mots, sans IA).
      ${defaut ? `<strong>Liste par défaut, provisoire</strong> : établie par l'auteur de l'outil et non validée par des chercheurs. Elle sert de point de départ : vérifiez-la avec les spécificités (4b) et le concordancier (4c), et modifiez-la si besoin.`
               : `<strong>Liste personnalisée</strong> (modifiée par l'utilisateur ; elle figure dans le dictionnaire des données).`}</p>
      <p class="aide"><strong>Mots sous une négation</strong> (« manque de sérieux », « ne participe pas », « sans difficulté ») : ${{ contraire: 'comptés dans la famille contraire (Effort, Capacités, Participation, Éloge → Critique ; Critique → Éloge ; Comportement mêle défauts et qualités : ses mots niés ne sont pas comptés)', exclus: 'non comptés', garde: 'comptés dans leur propre famille, comme un mot sans négation' }[M.negationsFamilles()]}. <strong>Attentes</strong> (« j'attends plus d'implication », « doit être plus attentif », « il faudra gagner en rigueur », « l'expression est à améliorer ») : ce sont des reproches, comptés dans la famille contraire (Critique), ou dans leur famille pour Comportement. Les règles de repérage des négations sont décrites en 4b ; le concordancier (4c) permet de vérifier, et un agent IA peut relire les cas douteux (bouton en 4c).
      ${P.rapport ? '' : `<label>Mots niés : <select id="negations-familles">${[['contraire', 'dans la famille contraire (recommandé)'], ['exclus', 'non comptés'], ['garde', 'dans leur famille (comme avant la version 1.2.1)']].map(([v, l]) => `<option value="${v}"${M.negationsFamilles() === v ? ' selected' : ''}>${l}</option>`).join('')}</select></label>`}</p>
      ${P.rapport ? '' : `<details id="edition-familles"><summary>Voir ou modifier les familles de mots</summary>
        <p class="aide">Une ligne par famille : <code>Titre : racine, racine, … &gt; Famille contraire</code>. Une racine trouve tous les mots qui commencent par elle, sans tenir compte des accents (« serieu » trouve sérieux, sérieuse). La partie <code>&gt; Famille contraire</code> est facultative : elle dit où compter un mot de la famille employé sous une négation (« manque de sérieux » → Critique).</p>
        <textarea id="familles-texte" rows="8">${esc(Object.values(M.CATEGORIES).map(c => `${c.titre} : ${c.racines.join(', ')}${c.contraire ? ' > ' + M.CATEGORIES[c.contraire].titre : ''}`).join('\n'))}</textarea>
        <p><button id="familles-appliquer" class="principal">Appliquer</button> <button id="familles-defaut">Revenir à la liste par défaut</button>
        <button id="familles-enregistrer">Enregistrer la liste (.txt)</button> <label class="bouton">Charger une liste (.txt)<input type="file" id="familles-charger" accept=".txt,text/plain"></label></p>
      </details>`}
      <div class="defile"><table><thead><tr><th>Famille de mots</th><th>Filles</th><th>Garçons</th><th>Écart</th></tr></thead><tbody>
      <tr><td>Nombre d'appréciations</td><td>${lex.F ? lex.F.n : 0}</td><td>${lex.G ? lex.G.n : 0}</td><td></td></tr>
      <tr><td>Longueur moyenne (mots)</td><td>${lex.F ? fmt(lex.F.mots / lex.F.n, 1) : '—'}</td><td>${lex.G ? fmt(lex.G.mots / lex.G.n, 1) : '—'}</td><td></td></tr>
      ${Object.entries(M.CATEGORIES).map(([k, c]) => { const cib = { type: 'famille', cle: k }; return ligneLex(c.titre + boutonProv(cib), lex.F, lex.G, k) + (memeCible(cib) ? `<tr class="ligne-prov"><td colspan="4">${panneau(cib)}</td></tr>` : ''); }).join('')}
      ${ligneLex('Tutoiement (« tu », « te »…)', lex.F, lex.G, 'tu')}
      ${ligneLex('Prénom de l\'élève cité', lex.F, lex.G, 'prenom')}
      </tbody></table></div>
      <h4>À note égale ?</h4><p class="aide">Même calcul, par tranche de moyenne dans la matière : si l'écart persiste à note égale, il ne vient pas seulement du niveau.</p>
      <div class="defile"><table><thead><tr><th>Tranche</th>${Object.values(M.CATEGORIES).map(c => `<th>${esc(c.titre)}<br><span class="petit">F / G</span></th>`).join('')}</tr></thead><tbody>
      ${tranches.map(([t, f]) => { const x = M.lexiqueParGenre(notes, f); return `<tr><td>${t} <span class="petit">(${x.F ? x.F.n : 0} F, ${x.G ? x.G.n : 0} G)</span></td>${Object.keys(M.CATEGORIES).map(k => `<td>${x.F && x.F.n ? pct(x.F[k], x.F.n) : '—'} / ${x.G && x.G.n ? pct(x.G[k], x.G.n) : '—'} %</td>`).join('')}</tr>`; }).join('')}
      </tbody></table></div>
      <h4>Mots les plus fréquents</h4>${(() => {
        const listes = ['F', 'G'].map(g => M.motsFrequents(notes, g));
        const ouvert = etat.provenance && etat.provenance.type === 'frequent' && listes.some(l => l.some(([w]) => w === etat.provenance.mot)) ? etat.provenance : null;
        return `<div class="deux">${['Filles', 'Garçons'].map((titre, i) => `<div><h5>${titre}</h5><p class="mots">${listes[i].map(([w, n]) => P.rapport ? `${esc(w)} <span>${n}</span>` : `<button class="prov mot-freq${ouvert && ouvert.mot === w ? ' ouvert' : ''}" data-type="frequent" data-mot="${esc(w)}" title="D'où ça vient ?">${esc(w)}</button> <span>${n}</span>`).join(' · ') || '—'}</p></div>`).join('')}</div>${ouvert ? panneau(ouvert) : ''}`;
      })()}`;

    // spécificités : vocabulaire propre à chaque genre, sans liste fixée à l'avance
    const regrouper = etat.regrouperAccords !== false;
    const negations = etat.separerNegations !== false;
    const spec = M.specificites(notes, { min: 3, seuil: 0.05, regrouper, negations });
    const ligneSpec = r => { const cib = { type: 'specificite', mot: r.mot }; return `<tr><td>${P.rapport ? esc(r.mot) : `<button class="lien-mot" data-mot="${esc(r.mot)}" title="${esc(r.formes.join(', '))}">${esc(r.mot)}</button>`}${boutonProv(cib)}${r.formes.length > 1 ? `<br><span class="petit">${esc(r.formes.join(', '))}</span>` : ''}</td><td>${Math.round(100 * r.partF)} % <span class="petit">(${r.nF})</span></td><td>${Math.round(100 * r.partG)} % <span class="petit">(${r.nG})</span></td><td>${fmt(r.g2, 1)}</td><td>${r.p < 0.001 ? '&lt; 0,001' : fmt(r.p, 3)}</td></tr>` + (memeCible(cib) ? `<tr class="ligne-prov"><td colspan="5">${panneau(cib)}</td></tr>` : ''); };
    const tableSpec = (l, titre) => `<div><h5>${titre}</h5>${l.length ? `<div class="defile"><table><thead><tr><th>Mot</th><th>Appr. filles</th><th>Appr. garçons</th><th>G²</th><th>p</th></tr></thead><tbody>${l.map(ligneSpec).join('')}</tbody></table></div>` : '<p class="petit">Aucun mot significativement plus fréquent.</p>'}</div>`;
    h += `<h4>4b. Spécificités : le vocabulaire propre à chaque genre (sans liste a priori)</h4>
      <p class="aide">Tous les mots des appréciations sont examinés, hors mots outils (le, de, est…) et mots de structure qui disent le type de bulletin plutôt que le jugement (trimestre, semestre, année, élève, classe, bilan, résultat, période). Pour chacun, on compare la part des appréciations des filles et des garçons qui le contiennent, avec le test du rapport de vraisemblance G² (Dunning, 1993), méthode classique de la lexicométrie. Ne sont listés que les mots présents dans au moins 3 appréciations et dont l'écart est peu probable par hasard (p &lt; 0,05), du plus au moins marqué. Avec beaucoup de mots testés, quelques-uns sortent par hasard : vérifiez-les dans le concordancier${P.rapport ? '' : ' (cliquez sur un mot)'}.</p>
      <p class="aide"><strong>Masculin et féminin ${regrouper ? 'regroupés' : 'comptés à part'}.</strong> Les professeurs accordent les adjectifs avec le genre de l'élève : « sérieuse » pour une fille, « sérieux » pour un garçon. Compter ces formes à part ne fait que retrouver le genre de l'élève et masque les vraies différences de vocabulaire. ${regrouper ? 'Les formes d\'un même mot (masculin, féminin, pluriel) sont donc comptées ensemble, sous la forme « sérieux·se » ou « investi·e » ; les formes regroupées sont indiquées sous le mot. La forme de base vient du dictionnaire Lexique 3.83 (lemme des adjectifs et des noms, masculin des participes) ; pour un mot absent du dictionnaire, des règles de terminaison (-euse/-eux, -ive/-if, -ée/-é…) ne rattachent une forme à une autre que si les deux figurent dans les appréciations. Le bouton « d\'où ? » montre la source de chaque regroupement.' : 'Ici chaque forme est comptée à part : les accords ressortent comme des spécificités sans être un choix de vocabulaire.'}</p>
      <p class="aide"><strong>Négations ${negations ? 'séparées' : 'non séparées'}.</strong> « Pas sérieux » dit le contraire de « sérieux ». ${negations ? 'Un mot employé sous une négation est donc compté à part, sous la forme « pas sérieux·se » : « n\'est pas (assez) sérieuse », « ne participe pas », « manque de rigueur », « sans difficulté », « peu investi », « aucun effort », « jamais »… La portée de la négation est le premier mot plein qui la suit (ou le verbe entre « ne » et « pas ») : les pronoms, les verbes modaux (falloir, devoir, pouvoir, laisser…), les auxiliaires et les adverbes sont sautés d\'après le dictionnaire Lexique (« il ne faut pas avoir peur » nie « peur », « sans vous laisser distraire » nie « distraire »). Elle s\'arrête à la ponctuation : « pas assez sérieuse et investie » ne nie que « sérieuse ». Vérifiez dans le concordancier.' : 'Ici « pas sérieux » est compté comme « sérieux ».'}</p>
      ${P.rapport ? '' : `<p><label><input type="checkbox" id="regrouper-accords"${regrouper ? ' checked' : ''}> Regrouper masculin et féminin (recommandé)</label>
        <label><input type="checkbox" id="separer-negations"${negations ? ' checked' : ''}> Compter à part les mots sous une négation (recommandé)</label></p>`}
      ${spec.N.F && spec.N.G ? `<div class="deux">${tableSpec(spec.F, `Plus employés pour les filles (${spec.N.F} appréciations)`)}${tableSpec(spec.G, `Plus employés pour les garçons (${spec.N.G} appréciations)`)}</div>` : '<p class="petit">Il faut des appréciations de filles et de garçons.</p>'}`;

    // concordancier
    const conc = etat.motConcordance ? M.concordance(notes, etat.motConcordance, { negations: etat.concDepuisSpec && negations ? true : null }) : [];
    const ligneConc = c => `<tr><td>${esc(c.eleve)}</td><td>${esc(c.genre)}</td><td class="petit">${esc(c.matiere)}<br>${esc(c.profs)} · ${esc(c.periode || '')}</td><td>${c.note != null ? fmt(c.note) : '—'}</td><td class="conc">…${esc(c.avant)}<mark>${esc(c.mot)}</mark>${esc(c.apres)}…</td><td>${c.nie ? 'oui' : ''}</td></tr>`;
    h += `<h4>4c. Concordancier : un mot dans son contexte</h4>
      ${P.rapport ? '' : `<p class="aide">Tapez un mot ou un début de mot (« sérieu », « bavard », « capacit ») pour voir toutes les phrases où il apparaît (un mot regroupé comme « sérieux·se » cherche toutes ses formes), avec le genre de l'élève et la note : c'est à vous de juger du sens (« pas sérieux » n'est pas « sérieux » ; la dernière colonne signale les mots repérés sous une négation).</p>
      <p><input id="conc-mot" type="search" placeholder="mot ou début de mot" value="${esc(etat.motConcordance || '')}"> <button id="conc-chercher" class="principal">Chercher</button></p>`}
      ${P.rapport ? '' : `<details id="question-ia"${etat.questionIA ? ' open' : ''}><summary>Préparer une question pour un agent IA (vérifier la lecture des négations)</summary>
        <p class="aide">L'outil repère les négations par des règles fixes, sans IA. Pour les vérifier, ce bouton prépare un texte à copier vers un agent IA de votre choix : les phrases des appréciations qui contiennent une négation, sans code d'élève ni de professeur et sans genre, avec la lecture faite par l'outil et le format de réponse attendu. <strong>L'appli n'envoie rien.</strong> Les appréciations restent des données d'élèves, même pseudonymisées : avant de les confier à un service en ligne, vérifiez que votre établissement l'autorise (RGPD).</p>
        <p><button id="question-ia-preparer" class="principal">Préparer la question</button> <button id="question-ia-copier"${etat.questionIA ? '' : ' disabled'}>Copier</button> <button id="question-ia-enregistrer"${etat.questionIA ? '' : ' disabled'}>Enregistrer (.txt)</button></p>
        ${etat.questionIA ? `<textarea id="question-ia-texte" rows="12" readonly>${esc(etat.questionIA)}</textarea>` : ''}
      </details>`}
      ${etat.motConcordance ? `<p>${conc.length} occurrence(s) de « ${esc(etat.motConcordance)} » : ${conc.filter(c => c.genre === 'F').length} pour des filles, ${conc.filter(c => c.genre === 'G').length} pour des garçons${conc.some(c => c.nie) ? `, dont ${conc.filter(c => c.nie).length} sous une négation` : ''}.${etat.concDepuisSpec && negations ? (/^pas /.test(etat.motConcordance) ? ' Seules les occurrences sous une négation sont montrées.' : ' Les occurrences sous une négation sont comptées à part (« pas … ») et ne sont pas montrées ici.') : ''}</p>
        ${conc.length ? `<div class="defile"><table><thead><tr><th>Élève</th><th>Genre</th><th>Matière, prof.</th><th>Note</th><th>Contexte</th><th>Sous une négation</th></tr></thead><tbody>${conc.map(ligneConc).join('')}</tbody></table></div>` : ''}` : ''}
      </section>`;

    // mentions et orientation
    const mentions = {};
    for (const e of eleves) { const k = e.mention || '(aucune)'; mentions[k] = mentions[k] || { F: 0, G: 0, '?': 0 }; mentions[k][e.genre === 'F' || e.genre === 'G' ? e.genre : '?']++; }
    const totF = eleves.filter(e => e.genre === 'F').length, totG = eleves.filter(e => e.genre === 'G').length;
    h += `<section><h3>5. Mentions du conseil de classe</h3><div class="defile"><table><thead><tr><th>Mention</th><th>Filles</th><th>Garçons</th></tr></thead><tbody>` +
      Object.entries(mentions).sort().map(([k, v]) => `<tr><td>${esc(k)}</td><td>${v.F} (${pct(v.F, totF) ?? '—'} %)</td><td>${v.G} (${pct(v.G, totG) ?? '—'} %)</td></tr>`).join('') + '</tbody></table></div>';
    const orient = eleves.filter(e => e.orientation);
    if (orient.length) h += `<h4>Vœux et avis d'orientation</h4><div class="defile"><table><thead><tr><th>Élève</th><th>Genre</th><th>Période</th><th>Orientation</th></tr></thead><tbody>${orient.map(e => `<tr><td>${esc(e.eleve)}</td><td>${esc(e.genre)}</td><td>${esc(e.periode)}</td><td class="petit">${esc(e.orientation)}</td></tr>`).join('')}</tbody></table></div>`;
    h += '</section>';

    // difficulté
    const diff = eleves.filter(e => (e.moyenne_calculee != null && e.moyenne_calculee < P.seuil) || e.nb_sous_10 >= P.nSous);
    const baisses = [];
    const parEleve = {};
    for (const e of eleves) (parEleve[e.eleve + '|' + e.annee] = parEleve[e.eleve + '|' + e.annee] || []).push(e);
    for (const l of Object.values(parEleve)) {
      l.sort((a, b) => ORDRE_PERIODES(a.periode) - ORDRE_PERIODES(b.periode));
      for (let i = 1; i < l.length; i++) if (l[i].moyenne_calculee != null && l[i - 1].moyenne_calculee != null && l[i - 1].moyenne_calculee - l[i].moyenne_calculee >= P.baisse)
        baisses.push({ e: l[i], avant: l[i - 1] });
    }
    h += `<section><h3>6. Élèves à suivre</h3>
      <p class="aide">Moyenne calculée (moyenne simple des matières, sans coefficient) sous ${fmt(P.seuil)}, ou au moins ${P.nSous} matières sous 10, ou baisse d'au moins ${fmt(P.baisse)} points d'une période à la suivante. Seuils réglables plus haut.</p>
      <div class="defile"><table><thead><tr><th>Élève</th><th>Genre</th><th>Classe</th><th>Période</th><th>Moy. calculée</th><th>Matières &lt; 10</th><th>Absences (demi-j.)</th></tr></thead><tbody>
      ${diff.map(e => `<tr><td>${esc(e.eleve)}</td><td>${esc(e.genre)}</td><td>${esc(e.classe)}</td><td>${esc(e.periode)}</td><td>${fmt(e.moyenne_calculee)}</td><td>${e.nb_sous_10}</td><td>${e.demi_journees_absence ?? '—'}</td></tr>`).join('') || '<tr><td colspan="7">Aucun élève sous ces seuils.</td></tr>'}
      </tbody></table></div>
      <h4>Baisses</h4><div class="defile"><table><thead><tr><th>Élève</th><th>Genre</th><th>Année</th><th>De</th><th>À</th><th>Variation</th></tr></thead><tbody>
      ${baisses.map(({ e, avant }) => `<tr><td>${esc(e.eleve)}</td><td>${esc(e.genre)}</td><td>${esc(e.annee)}</td><td>${esc(avant.periode)} : ${fmt(avant.moyenne_calculee)}</td><td>${esc(e.periode)} : ${fmt(e.moyenne_calculee)}</td><td>${signe(e.moyenne_calculee - avant.moyenne_calculee)}</td></tr>`).join('') || '<tr><td colspan="6">Aucune baisse au-delà du seuil.</td></tr>'}
      </tbody></table></div>
      <p class="aide">Répartition par genre des élèves à suivre : ${diff.filter(e => e.genre === 'F').length} fille(s), ${diff.filter(e => e.genre === 'G').length} garçon(s).</p></section>`;
    return h;
  }

  // ------------------------------------------------------------------ étape 5 : exports
  function telecharger(nom, contenu, type) {
    const blob = contenu instanceof Blob ? contenu : new Blob([contenu], { type: type || 'text/plain;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = nom;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
  }
  const horodatage = () => { const d = new Date(), z = n => String(n).padStart(2, '0'); return `${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}`; };

  // Les bulletins eux-mêmes, pseudonymisés, présentés comme un bulletin (un par élève et période).
  function vueBulletins(bs) {
    const tri = [...bs].sort((a, b) => +a.eleve.slice(1) - +b.eleve.slice(1) || String(a.annee).localeCompare(b.annee) || ORDRE_PERIODES(a.periode) - ORDRE_PERIODES(b.periode));
    const genre = g => ({ F: 'fille', G: 'garçon' }[g] || 'genre non renseigné');
    return `<h2>Bulletins pseudonymisés</h2><p class="petit">${tri.length} bulletin(s). Codes : E = élève, P = professeur ; [NOM], [LIEU] : mots retirés à l'étape 3.</p>` +
      tri.map(b => `<article class="bulletin" id="${M.ancreBulletin(b)}"><h3>${esc(b.eleve)} <span class="petit">(${genre(b.genre)})</span> — ${esc(b.classe || '?')} — ${esc(b.periode || '?')} ${esc(b.annee || '')}</h3>
        ${b.profsPrincipaux.length ? `<p class="petit">Professeur(s) principal(aux) : ${esc(b.profsPrincipaux.join(', '))}${b.effectif ? ` — ${b.effectif} élèves` : ''}</p>` : ''}
        <div class="defile"><table><thead><tr><th>Matière</th><th>Prof.</th><th>Élève</th><th>Classe</th><th>Min – max</th><th>Niveau (1-4)</th><th>Appréciation</th></tr></thead><tbody>
        ${b.matieres.map(m => `<tr><td>${esc(m.matiere)}${m.rang ? `<br><span class="petit">rang ${m.rang}${m.rangSur ? '/' + m.rangSur : ''}</span>` : ''}</td><td>${esc(m.profs.join(', '))}</td><td><strong>${m.moyEleve != null ? fmt(m.moyEleve) : esc(m.statut || '—')}</strong></td><td>${fmt(m.moyClasse)}</td><td>${m.min != null ? fmt(m.min) + ' – ' + fmt(m.max) : '—'}</td><td>${m.position != null ? fmt(m.position) : '—'}${m.competences.length ? `<details><summary class="petit">${m.competences.length} compétence(s)</summary><ul class="petit">${m.competences.map(c => `<li>${c.position != null ? fmt(c.position) : '—'} : ${esc(c.libelle)}</li>`).join('')}</ul></details>` : ''}</td><td>${esc(m.appreciation)}</td></tr>`).join('')}
        </tbody></table></div>
        ${b.avis ? `<p><strong>Avis du conseil :</strong> ${esc(b.avis)}</p>` : ''}
        ${b.mention ? `<p><strong>Mention :</strong> ${esc(b.mention)}</p>` : ''}
        ${b.orientation ? `<p><strong>Orientation :</strong> ${esc(b.orientation)}</p>` : ''}
        ${b.absencesTexte ? `<p class="petit">${esc(b.absencesTexte)}</p>` : ''}</article>`).join('');
  }

  function dictionnaire() {
    const col = (n, d) => `<tr><td><code>${n}</code></td><td>${d}</td></tr>`;
    return `<h2>Dictionnaire des données</h2>
<p>Codes : <b>E1, E2…</b> élèves ; <b>P1, P2…</b> professeurs (dans un ordre tiré au hasard, sans lien avec l'ordre alphabétique) ; <b>CNED</b> est laissé tel quel. Genre élève : F fille, G garçon, ? inconnu. Genre professeur : F femme, H homme. Dans les textes, un nom remplacé apparaît sous la forme E3, P7, [NOM] ou [LIEU]. Nombres avec virgule décimale ; séparateur de colonnes « ; » (s'ouvre directement dans Excel ou LibreOffice).</p>
<h3>notes.csv — une ligne par élève, matière et période</h3><table>${[
      ['eleve', 'code de l\'élève'], ['genre_eleve', 'F / G / ?'], ['classe', 'classe (ex. 203)'], ['annee', 'année scolaire'], ['periode', 'T1, T2, T3 (trimestres) ou S1, S2 (semestres)'],
      ['section', 'regroupement du bulletin (tronc commun, spécialités, pôle…)'], ['matiere', 'matière telle qu\'écrite sur le bulletin'], ['profs', 'code(s) du ou des professeurs'], ['genres_profs', 'F / H, dans le même ordre'],
      ['rang, rang_sur', 'rang de l\'élève dans la matière, s\'il est imprimé'], ['moyenne_eleve', 'moyenne de l\'élève sur 20'], ['statut', 'Disp (dispensé), Abs (absent), N.Not (non noté)…'],
      ['moyenne_classe, moyenne_min, moyenne_max', 'moyenne de la classe, plus basse et plus haute'], ['ecart_a_la_classe', 'moyenne_eleve − moyenne_classe'],
      ['position_competences', 'niveau moyen des compétences, de 1 (maîtrise insuffisante) à 4 (très bonne maîtrise)'], ['nb_competences', 'nombre de compétences évaluées'],
      ['appreciation', 'appréciation du professeur, noms remplacés'], ['nb_mots', 'nombre de mots de l\'appréciation'], ['cite_prenom', '1 si le prénom de l\'élève figurait dans l\'appréciation'],
      ['tutoiement, vouvoiement', '1 si l\'appréciation tutoie (« tu », « te ») / vouvoie l\'élève'],
      ...Object.entries(M.CATEGORIES).map(([k, c]) => ['mots_' + k, `nombre de mots de la famille « ${c.titre} » : ${c.racines.join(', ')}…${c.contraire ? ` (famille contraire : ${M.CATEGORIES[c.contraire].titre})` : ''}`]),
      ['mots_nies', `nombre de mots des familles employés sous une négation ; ils sont ${{ contraire: 'comptés dans la famille contraire', exclus: 'non comptés', garde: 'comptés dans leur famille' }[M.negationsFamilles()]}`],
    ].map(([a, b]) => col(a, esc(b))).join('')}</table>
<h3>eleves.csv — une ligne par élève et période</h3><table>${[
      ['moyenne_generale_bulletin', 'moyenne générale imprimée sur le bulletin (si présente)'], ['moyenne_calculee', 'moyenne simple des moyennes de matières (sans coefficient)'],
      ['nb_matieres, nb_matieres_notees, nb_sous_10', 'nombre de matières, de matières notées, de matières sous 10'], ['position_moyenne', 'niveau moyen des compétences (1 à 4)'],
      ['demi_journees_absence, non_justifiees, retards', 'vie scolaire, si imprimée'], ['mention', 'félicitations, compliments, encouragements, avertissement…'],
      ['orientation', 'vœux et avis d\'orientation'], ['avis_conseil', 'avis de l\'équipe pédagogique / appréciation globale'], ['avis_cite_prenom', '1 si le prénom figurait dans l\'avis'],
    ].map(([a, b]) => col(a, esc(b))).join('')}</table>
<h3>lectures.csv — une ligne par phrase d'appréciation</h3><table>${[['appreciation', "numéro de la ligne de notes.csv d'où vient la phrase"], ['eleve, genre_eleve, classe, annee, periode, matiere, profs', 'comme dans notes.csv'], ['num_phrase, phrase', 'numéro et texte de la phrase (pseudonymisée)'], ['mots_nies', "mots que l'outil lit sous une négation (« n'est pas attentif » → attentif)"], ['mots_attendus', "mots que l'outil lit comme une attente, donc un reproche (« doit être plus attentif » → attentif)"], ['mots_familles', "mots des familles trouvés dans la phrase, sous la forme mot>famille (familles décrites dans familles.json)"]].map(([a, b]) => col(a, esc(b))).join('')}</table>
<h3>competences.csv — une ligne par compétence évaluée</h3><table>${[['competence', 'libellé de la compétence'], ['position', 'niveau de 1 à 4 (moyenne si plusieurs évaluations)']].map(([a, b]) => col(a, esc(b))).join('')}</table>
<h3>donnees.json</h3><p>Toutes les données pseudonymisées, structurées par bulletin (pour un traitement informatique).</p>`;
  }

  const CSS_RAPPORT = () => document.getElementById('css-rapport').textContent;
  function pageAutonome(titre, corps) {
    return `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(titre)}</title><style>${CSS_RAPPORT()}</style></head><body><main>${corps}</main></body></html>`;
  }

  function fichiersExport() {
    const bs = etat.res.bulletins;
    const P = lireParams();
    const date = new Date().toLocaleDateString('fr-FR');
    const rapport = pageAutonome('Rapport — bulletins pseudonymisés', `<h1>Analyse des bulletins pseudonymisés</h1>
      <p class="petit">Rapport produit le ${date} par l'appli « Bulletins anonymes » (sans IA, sur l'ordinateur de l'utilisateur). Aucun nom réel ne figure dans ce document. Filtres : ${esc($('#f-annee').value || 'toutes années')}, ${esc($('#f-periode').value || 'toutes périodes')}, ${esc($('#f-classe').value || 'toutes classes')} ; notes ${P.mode === 'brut' ? 'brutes' : 'en écart à la moyenne de classe'}.</p>
      ${rendreAnalyses(filtrees(), { ...P, rapport: true })}<hr>${dictionnaire()}`);
    return [
      { nom: 'notes.csv', texte: M.versCsv(M.tableauNotes(bs)) },
      { nom: 'eleves.csv', texte: M.versCsv(M.tableauEleves(bs)) },
      { nom: 'competences.csv', texte: M.versCsv(M.tableauCompetences(bs)) },
      { nom: 'lectures.csv', texte: M.versCsv(M.tableauLectures(M.tableauNotes(bs))) },
      { nom: 'familles.json', texte: JSON.stringify(M.famillesExport(), null, 1) },
      { nom: 'donnees.json', texte: JSON.stringify({ produit_le: date, outil: 'Bulletins anonymes (sans IA)', bulletins: bs }, null, 1) },
      { nom: 'rapport.html', texte: rapport },
      { nom: 'dictionnaire.html', texte: pageAutonome('Dictionnaire des données', dictionnaire()) },
      { nom: 'bulletins-pseudonymises.html', texte: pageAutonome('Bulletins pseudonymisés', vueBulletins(bs)) },
      { nom: 'LISEZMOI.txt', texte: `Données de bulletins scolaires PSEUDONYMISÉES (${date}).\r\nÉlèves : E1, E2… ; professeurs : P1, P2… La table de correspondance n'est PAS dans cette archive.\r\nCe sont encore des données personnelles au sens du RGPD (réidentification possible par recoupement) :\r\nne les diffusez qu'aux personnes concernées par l'analyse, et seulement pour la finalité prévue.\r\nCommencez par rapport.html ; le sens de chaque colonne est dans dictionnaire.html.\r\n` },
    ];
  }

  function exportPossible() {
    if (etat.res.fuites.length) { alert('Export bloqué : des noms réels restent dans les données (voir étape 3).'); return false; }
    if (etat.res.suspects.length) return confirm(`${etat.res.suspects.length} mot(s) suspect(s) n'ont pas été examinés à l'étape 3. Exporter quand même ?`);
    return true;
  }

  // ------------------------------------------------------------------ table de correspondance
  async function importerTable(f) {
    try {
      const t = JSON.parse(await f.text());
      if (!t.eleves || !t.profs) throw new Error('ce fichier n\'est pas une table de correspondance');
      etat.table = t;
      $('#info-table').textContent = `Table importée : ${Object.keys(t.eleves).length} élève(s), ${Object.keys(t.profs).length} professeur(s). Les mêmes codes seront réutilisés.`;
      if (etat.bruts.length) recalculerTout();
    } catch (e) { alert('Table non lue : ' + e.message); }
  }

  // ------------------------------------------------------------------ branchements
  const zone = $('#depot');
  zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('survol'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('survol'));
  zone.addEventListener('drop', e => { e.preventDefault(); zone.classList.remove('survol'); ajouterFichiers(e.dataTransfer.files); });
  $('#choix').addEventListener('change', e => { ajouterFichiers(e.target.files); e.target.value = ''; });
  $('#choix-table').addEventListener('change', e => { if (e.target.files[0]) importerTable(e.target.files[0]); e.target.value = ''; });
  document.addEventListener('click', ev => { if (ev.target.closest('.signaler')) ouvrirSignalement(); });
  $('#sig-texte').addEventListener('input', majCourriel);
  $('#sig-diag').addEventListener('input', majCourriel);
  $('#sig-copier').onclick = async () => {
    const texte = majCourriel();
    try { await navigator.clipboard.writeText(texte); $('#sig-etat').textContent = '✔ Rapport copié : collez-le dans votre e-mail.'; }
    catch { const t = $('#sig-diag'); t.focus(); t.select(); document.execCommand('copy'); $('#sig-etat').textContent = '✔ Rapport technique sélectionné et copié.'; }
  };
  $('#vider').onclick = () => { if (confirm('Tout effacer de cette page (bulletins, codes, décisions) ?')) location.reload(); };
  document.querySelectorAll('.param').forEach(i => i.addEventListener('change', afficherAnalyses));
  // --- lexicométrie : concordancier, mots cliquables, familles de mots modifiables
  const chercherMot = (mot, depuisSpec = false) => {
    etat.motConcordance = (mot || '').trim();
    etat.concDepuisSpec = depuisSpec;
    afficherAnalyses();
    const t = document.querySelector('#conc-mot'); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };
  document.addEventListener('click', ev => {
    const b = ev.target.closest('.lien-mot'); if (b) chercherMot(b.dataset.mot, true);
    const pv = ev.target.closest('button.prov');
    if (pv) {
      const c = { type: pv.dataset.type, mot: pv.dataset.mot, cle: pv.dataset.cle };
      const ferme = etat.provenance && etat.provenance.type === c.type && etat.provenance.mot === c.mot && etat.provenance.cle === c.cle;
      etat.provenance = ferme ? null : c;
      const y = pv.getBoundingClientRect().top;
      afficherAnalyses();
      const sel = `button.prov[data-type="${c.type}"]` + (c.mot != null ? `[data-mot="${CSS.escape(c.mot)}"]` : '') + (c.cle ? `[data-cle="${CSS.escape(c.cle)}"]` : '');
      const n = document.querySelector(sel); if (n) window.scrollBy(0, n.getBoundingClientRect().top - y);
    }
    const vb = ev.target.closest('a.vers-bulletin');
    if (vb) {
      ev.preventDefault();
      const d = $('#vue-bulletins'); if (d.hidden || !d.innerHTML) { d.hidden = false; d.innerHTML = vueBulletins(etat.res.bulletins); }
      const cible = document.getElementById(vb.dataset.ancre); if (cible) { cible.scrollIntoView({ block: 'start' }); cible.classList.add('surligne'); setTimeout(() => cible.classList.remove('surligne'), 2500); }
    }
    if (ev.target.id === 'conc-chercher') chercherMot($('#conc-mot').value);
    if (ev.target.id === 'familles-appliquer') appliquerFamilles($('#familles-texte').value);
    if (ev.target.id === 'familles-defaut') { M.definirCategories(null); afficherAnalyses(); }
    if (ev.target.id === 'question-ia-preparer') { etat.questionIA = M.questionNegations(M.tableauNotes(filtrees())); afficherAnalyses(); const q = document.querySelector('#question-ia'); if (q) q.scrollIntoView({ block: 'center' }); }
    if (ev.target.id === 'question-ia-copier') { const q = $('#question-ia-texte'); q.select(); try { navigator.clipboard.writeText(q.value); } catch { document.execCommand('copy'); } ev.target.textContent = '✔ Copié'; }
    if (ev.target.id === 'question-ia-enregistrer') telecharger(`question-agent-IA-negations-${horodatage()}.txt`, etat.questionIA);
    if (ev.target.id === 'familles-enregistrer') telecharger(`familles-de-mots-${horodatage()}.txt`, $('#familles-texte').value);
  });
  document.addEventListener('keydown', ev => { if (ev.target.id === 'conc-mot' && ev.key === 'Enter') chercherMot(ev.target.value); });
  document.addEventListener('change', async ev => {
    if (ev.target.id === 'regrouper-accords') { etat.regrouperAccords = ev.target.checked; afficherAnalyses(); }
    if (ev.target.id === 'separer-negations') { etat.separerNegations = ev.target.checked; afficherAnalyses(); }
    if (ev.target.id === 'negations-familles') { M.definirNegationsFamilles(ev.target.value); etat.questionIA = null; afficherAnalyses(); }
    if (ev.target.id === 'familles-charger' && ev.target.files[0]) appliquerFamilles(await ev.target.files[0].text());
  });
  function appliquerFamilles(texte) {
    const familles = {};
    for (const ligne of String(texte).split(/\r?\n/)) {
      const m = /^\s*([^:]+?)\s*:\s*(.*)$/.exec(ligne);
      if (!m) continue;
      const [, racines, contraire] = /^(.*?)(?:\s*>\s*(.+))?$/.exec(m[2]);
      familles[m[1]] = { titre: m[1], racines: racines.split(/[,;]/).map(r => r.trim()).filter(Boolean), contraire: contraire ? contraire.trim() : null };
    }
    if (!Object.keys(familles).length) { alert('Aucune famille reconnue. Format : « Titre : racine, racine, … » (une par ligne).'); return; }
    M.definirCategories(familles);
    afficherAnalyses();
    const d = document.querySelector('#edition-familles'); if (d) d.open = true;
  }
  $('#exp-zip').onclick = () => { if (exportPossible()) telecharger(`bulletins-pseudonymises-${horodatage()}.zip`, M.zip(fichiersExport())); };
  $('#exp-rapport').onclick = () => { if (exportPossible()) { const f = fichiersExport().find(x => x.nom === 'rapport.html'); telecharger(`rapport-${horodatage()}.html`, f.texte, 'text/html;charset=utf-8'); } };
  $('#exp-notes').onclick = () => { if (exportPossible()) telecharger(`notes-${horodatage()}.csv`, M.versCsv(M.tableauNotes(etat.res.bulletins)), 'text/csv;charset=utf-8'); };
  $('#exp-table').onclick = () => telecharger(`TABLE-CORRESPONDANCE-CONFIDENTIEL-${horodatage()}.json`, JSON.stringify(etat.table, null, 1), 'application/json');
  $('#voir-bulletins').onclick = () => { const d = $('#vue-bulletins'); d.hidden = !d.hidden; if (!d.hidden) d.innerHTML = vueBulletins(etat.res.bulletins); };
  $('#voir-dico').onclick = () => { const d = $('#dico'); d.hidden = !d.hidden; if (!d.hidden) d.innerHTML = dictionnaire(); };
})();
