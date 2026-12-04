// Moteur de l'appli « Bulletins anonymes » : lecture des bulletins Pronote, pseudonymisation,
// statistiques et exports. Aucune IA : uniquement des règles fixes (positions dans la page,
// expressions régulières, listes de mots) et des calculs statistiques classiques.
// Ce fichier sert à la fois dans la page HTML et dans les tests Node (tests/tester.js).
'use strict';

const Moteur = (() => {
  // ---------------------------------------------------------------- outils texte
  const sansAccents = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '');
  const cle = s => sansAccents(String(s)).toUpperCase().replace(/\s+/g, ' ').trim();
  const nombreFr = s => {
    const m = /^-?\d{1,3}(?:[.,]\d{1,3})?$/.test(s) ? parseFloat(s.replace(',', '.')) : NaN;
    return Number.isFinite(m) ? m : null;
  };
  const arrondi = (v, n = 2) => (v == null || !Number.isFinite(v)) ? null : Math.round(v * 10 ** n) / 10 ** n;
  const nettoyerEspaces = s => s.replace(/\s+/g, ' ').replace(/\s+([,.])(?=\s|$)/g, '$1').trim();
  const estMajuscules = s => /\p{L}/u.test(s) && !/\p{Ll}/u.test(s);
  const echapperRegex = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  // motif qui reconnaît une lettre avec ou sans accent
  const ACCENTS = { a: 'aàâä', e: 'eéèêë', i: 'iîï', o: 'oôö', u: 'uùûü', c: 'cç', y: 'yÿ', n: 'nñ' };
  const motifSouple = mot => [...sansAccents(mot).toLowerCase()].map(ch => {
    if (ACCENTS[ch]) return `[${ACCENTS[ch]}${ACCENTS[ch].toUpperCase()}]`;
    if (ch === '-' || ch === ' ') return "[-\\s]";
    if (ch === "'") return "['’]";
    return /[a-z]/.test(ch) ? `[${ch}${ch.toUpperCase()}]` : echapperRegex(ch);
  }).join('');
  const motEntier = corps => new RegExp(`(?<![\\p{L}\\p{N}])(?:${corps})(?![\\p{L}\\p{N}])`, 'gu');

  // ---------------------------------------------------------------- éléments de texte
  // Pronote dessine les niveaux de compétence avec un carré (caractère privé U+E9AC d'une
  // police de symboles) dont seule la COULEUR dit le niveau. pdf.js donne la position des
  // caractères (getTextContent) et, séparément, la couleur de chaque tracé (getOperatorList) :
  // on relève dans l'ordre la couleur de chaque carré tracé, puis on l'associe au n-ième
  // carré du texte.
  const CARRE = '\uE9AC';
  function couleursCarres(opList, OPS) {
    const res = [];
    let couleur = '0,0,0';
    for (let i = 0; i < opList.fnArray.length; i++) {
      const fn = opList.fnArray[i], a = opList.argsArray[i];
      if (fn === OPS.setFillRGBColor) couleur = typeof a[0] === 'string' ? hexVersRvb(a[0]) : Array.from(a).slice(0, 3).join(',');
      else if (fn === OPS.showText || fn === OPS.showSpacedText) {
        for (const g of a[0] || []) if (g && g.unicode === CARRE) res.push(couleur);
      }
    }
    return res;
  }
  const hexVersRvb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(',');
  const estGris = c => { const [r, g, b] = c.split(',').map(Number); return Math.abs(r - g) < 12 && Math.abs(g - b) < 12; };

  // Convertit le résultat de page.getTextContent() de pdf.js en liste simple. Les carrés de
  // couleur (s'il y en a) sont rangés à part dans la propriété « carres » de la liste.
  function elementsDepuisPdfjs(textContent, couleurs) {
    const els = [], carres = [];
    let k = 0;
    const nCarres = textContent.items.reduce((s, it) => s + ((it.str || '').split(CARRE).length - 1), 0);
    const assez = !!couleurs && couleurs.length === nCarres;
    for (const it of textContent.items) {
      const brut = it.str || '';
      const [a, b, , , e, f] = it.transform;
      for (let n = brut.split(CARRE).length - 1; n > 0; n--, k++) {
        const c = assez ? couleurs[k] : null;
        if (c && !estGris(c)) carres.push({ x: e, y: f, w: it.width, couleur: c });
      }
      // autres symboles privés (contours, croix…) et caractères de contrôle : retirés
      const str = brut.replace(/[\uE000-\uF8FF\u0000-\u001F]/g, '');
      if (!str.trim()) continue;
      els.push({ s: str.replace(/\s+/g, ' ').trim(), x: e, y: f, w: it.width, h: it.height || Math.abs(a), rot: Math.abs(b) > 0.01 });
    }
    const res = fusionnerVoisins(els);
    res.carres = carres;
    res.couleursIncompletes = nCarres > 0 && !assez;
    return res;
  }

  // Recolle les morceaux d'une même ligne séparés de moins de 3 points.
  function fusionnerVoisins(els) {
    const tries = [...els].sort((p, q) => (Math.abs(p.y - q.y) < 0.8 ? p.x - q.x : q.y - p.y));
    const res = [];
    for (const e of tries) {
      const d = res[res.length - 1];
      if (d && !d.rot && !e.rot && Math.abs(d.y - e.y) < 0.8) {
        const ecart = e.x - (d.x + d.w);
        if (ecart > -1 && ecart < 3) {
          d.s = d.s + (ecart > 1 ? ' ' : '') + e.s;
          d.w = e.x + e.w - d.x;
          continue;
        }
      }
      res.push({ ...e });
    }
    return res;
  }

  // Regroupe des éléments en lignes (même hauteur à 1,5 pt près), du haut vers le bas.
  function lignes(els) {
    const tries = [...els].sort((p, q) => q.y - p.y || p.x - q.x);
    const res = [];
    for (const e of tries) {
      const l = res[res.length - 1];
      if (l && Math.abs(l.y - e.y) < 1.5) l.els.push(e); else res.push({ y: e.y, els: [e] });
    }
    for (const l of res) { l.els.sort((p, q) => p.x - q.x); l.texte = nettoyerEspaces(l.els.map(e => e.s).join(' ')); }
    return res;
  }

  // ---------------------------------------------------------------- reconnaissance
  const RE_PROF = /^(?:(?:M\.|MM\.|Mme|MME|Mmes|Mlle|MLLE|Mr|Me)\s+\S.*|CNED)$/;
  const RE_SECTION = /^(TRONC COMMUN|OPTIONS?(?: FACULTATIVES?| OBLIGATOIRES?)?|SP[ÉE]CIALIT[ÉE]S?|ENSEIGNEMENTS?(?: .*)?|LANGUES?(?: VIVANTES?)?|P[ÔO]LES?(?: .*)?|DISCIPLINES?(?: .*)?|AUTRES?(?: .*)?|MATI[ÈE]RES?(?: .*)?)$/;
  const RE_PIED = /^(Avis de l'[ée]quipe|Appr[ée]ciation (globale|g[ée]n[ée]rale)|Avis du (conseil|chef)|Intentions d'orientation|Mentions?\s*:|Aucune absence|Absences?\b|Retards?\b|\d+\s*(demi-journ[ée]es?|absences?|retards?)\b|Vie scolaire|Le (chef d'[ée]tablissement|proviseur|principal)|Tr[èe]s bonne ma[îi]trise|Non [ée]valu[ée]|©)/i;
  const RE_NUM = /^(\d{1,3}\/\d{1,3}|\d{1,2}[.,]\d{1,2}|\d{1,2}|Disp\.?|Dispens[ée]|Abs\.?|Absent|N\.?\s?[Nn]ot\.?|NN|N\.E\.?|NE|Inapte)$/;

  function typeEnTete(s) {
    if (/^Rang/i.test(s)) return 'rang';
    if (/^[TS][1-3]$/.test(s)) return 'prec';   // moyenne de la période précédente
    if (/^[ÉE]vol/i.test(s)) return 'evol';
    if (/^Coef/i.test(s)) return 'coef';
    if (/^(É|E)l[èe]ve$|^Moy\.?\s*[ée]l/i.test(s)) return 'eleve';
    if (/^Clas|^Moy\.?\s*cl/i.test(s)) return 'classe';
    if (/^-$|^Min|Plus basse|^Inf/i.test(s)) return 'min';
    if (/^\+$|^Max|Plus haute|^Sup/i.test(s)) return 'max';
    if (/Comp[ée]tences/i.test(s)) return 'comp';
    if (/D[ée]tail/i.test(s)) return 'detail';
    if (/^Pos/i.test(s)) return 'pos';
    if (/^Appr[ée]ciation|^Acquisitions/i.test(s)) return 'appr';
    if (/Principaux [ée]l[ée]ments|programme/i.test(s)) return 'prog';
    return null;
  }

  function periodeNormalisee(t) {
    let m = /(\d)\s*(?:er|[èe]me|e|nd)?\s*trimestre|trimestre\s*(\d)/i.exec(t);
    if (m) return 'T' + (m[1] || m[2]);
    m = /(\d)\s*(?:er|[èe]me|e|nd)?\s*semestre|semestre\s*(\d)/i.exec(t);
    if (m) return 'S' + (m[1] || m[2]);
    if (/ann[ée]e/i.test(t)) return 'A';
    return t.trim();
  }

  // Sépare « DURAND Léa » en nom de famille (majuscules) et prénom.
  function decouperNom(nomComplet) {
    const mots = nomComplet.trim().split(/\s+/);
    const fam = [], pre = [];
    for (const m of mots) (pre.length === 0 && estMajuscules(m) ? fam : pre).push(m);
    if (!pre.length && fam.length > 1) pre.push(fam.pop());
    return { nom: fam.join(' '), prenom: pre.join(' ') };
  }

  // ---------------------------------------------------------------- lecture d'une page
  // Noms de classe usuels : 3A, 3EME A, 3ème 2, 4E2, 5°1, 6B, 2NDE 3, 1ERE G3, TLE 2, TERM S1…
  const RE_CLASSE = /^(?:[3-6]\s*(?:[èe]me|EME|ÈME|e|E|°)?|2\s*(?:nde|NDE|de|DE)|1\s*(?:[èe]re|ERE|ÈRE|re|RE)|T(?:le|LE|erm|ERM)?)\s*[-\s]?\s*[A-Z0-9]{1,3}$|^(?:[3-6]\s*(?:[èe]me|EME|ÈME)|2\s*(?:nde|NDE)|1\s*(?:[èe]re|ERE|ÈRE)|T(?:le|LE|erm|ERM))$/u;
  // Quand la classe n'est pas sous le nom : « Classe : 3A », texte avant « (30 élèves) », ou un nom
  // de classe usuel n'importe où au-dessus du tableau.
  function classeAilleurs(els, eff, nomEl) {
    const propre = s => s.replace(/\s+/g, ' ').trim();
    for (const e of els) { const m = /\bClasse\s*:\s*([\p{L}\p{N}][\p{L}\p{N} .°-]{0,14}?)\s*(?:\(|$)/u.exec(e.s); if (m) return propre(m[1]); }
    if (eff) {
      const avant = propre(eff.s.slice(0, eff.s.search(/\(\s*\d+\s*[ÉE]l[èe]ves?/i)));
      if (avant && RE_CLASSE.test(avant)) return avant;
      const voisin = els.filter(e => e !== eff && e !== nomEl && Math.abs(e.y - eff.y) < 3 && e.x < eff.x && eff.x - (e.x + (e.w || 0)) < 40 && RE_CLASSE.test(propre(e.s)))
        .sort((p, q) => q.x - p.x)[0];
      if (voisin) return propre(voisin.s);
    }
    const matH = els.find(e => /^Mati[èe]res?$/i.test(e.s));
    const c = els.filter(e => e !== nomEl && (!matH || e.y > matH.y) && RE_CLASSE.test(propre(e.s)));
    return c.length === 1 ? propre(c[0].s) : null;   // plusieurs candidats : on ne devine pas
  }

  // Forme de l'en-tête, pour les signalements : lettres remplacées par A ou a, chiffres par 9 (sauf
  // l'année scolaire), mots usuels gardés. Aucun nom, aucune date de naissance, aucun INE ne passe.
  const MOTS_ENTETE = new Set('annee scolaire classe classes eleve eleves bulletin bilan periodique du de des la le les trimestre semestre periode er eme e nde ere re tle term professeur professeure professeurs principal principale principaux e ne nee le ine college lycee'.split(' '));
  function formeEnTete(s) {
    return s.replace(/\s+/g, ' ').trim().slice(0, 80).replace(/(?<!\d)(20\d\d\s*[\/-]\s*20\d\d)(?!\d)|(\p{L}+)|(\d+)/gu, (x, an, mot, nb) =>
      an ? an : mot ? (MOTS_ENTETE.has(sansAccents(mot).toLowerCase()) ? mot : (/\p{Lu}/u.test(mot[0]) ? 'A' : 'a')) : '9'.repeat(Math.min(nb.length, 2)));
  }

  function lirePage(els) {
    const alertes = [];
    const b = { eleve: null, annee: null, periode: null, classe: null, effectif: null, profsPrincipaux: [],
      matieres: [], avis: '', mention: '', absencesTexte: '', demiJournees: null, nonJustifiees: null, retards: null,
      orientation: '', alertes };

    // --- en-tête
    const titre = els.find(e => /^(Bulletin|Bilan)\b/i.test(e.s));
    if (titre) b.periode = periodeNormalisee(titre.s.replace(/^(Bulletin|Bilan p[ée]riodique)\s+(du|de|des)?\s*/i, ''));
    const an = els.find(e => /Ann[ée]e scolaire/i.test(e.s));
    if (an) { const m = /(\d{4})\s*[\/-]\s*(\d{4})/.exec(an.s); if (m) b.annee = `${m[1]}-${m[2]}`; }
    if (!b.annee) {   // ailleurs dans la page : deux années qui se suivent (« 2025/2026 », « 2025-2026 »)
      for (const e of els) {
        const m = /(?<!\d)(20\d\d)\s*[\/-]\s*(20\d\d)(?!\d)/.exec(e.s);
        if (m && +m[2] === +m[1] + 1) { b.annee = `${m[1]}-${m[2]}`; break; }
      }
    }
    const ne = els.find(e => /^N[ée]e?\s*(\(e\))?\s*le\b/i.test(e.s));
    let nomEl = null;
    if (ne) nomEl = els.filter(e => e !== ne && Math.abs(e.x - ne.x) < 4 && e.y > ne.y && e.y - ne.y < 25 && /\p{Lu}{2,}/u.test(e.s) && !/^(Bulletin|Bilan)/i.test(e.s))
      .sort((p, q) => p.y - q.y)[0];
    if (!nomEl && titre) nomEl = els.filter(e => Math.abs(e.x - titre.x) < 4 && e.y < titre.y && titre.y - e.y < 30).sort((p, q) => q.y - p.y)[0];
    if (nomEl) b.eleve = nettoyerEspaces(nomEl.s);
    if (nomEl) {
      const cand = els.filter(e => Math.abs(e.x - nomEl.x) < 4 && e.y < nomEl.y && nomEl.y - e.y < 60
        && /^[\p{L}\p{N}][\p{L}\p{N} .°-]{0,14}$/u.test(e.s) && !/^(N[ée]|INE|Professeur|Bulletin)/i.test(e.s) && e !== nomEl);
      cand.sort((p, q) => q.h - p.h || q.y - p.y);
      if (cand[0]) b.classe = cand[0].s;
    }
    const eff = els.find(e => /\((\d+)\s*[ÉE]l[èe]ves?\)/i.test(e.s));
    if (eff) b.effectif = +/\((\d+)/.exec(eff.s)[1];
    if (!b.classe) b.classe = classeAilleurs(els, eff, nomEl);
    const pp = els.find(e => /Professeur(s|\(e\))?\s+principa/i.test(e.s));
    if (pp) b.profsPrincipaux = pp.s.replace(/^.*?:\s*/, '').split(',').map(s => s.trim()).filter(Boolean);

    // --- en-têtes du tableau et colonnes
    const matH = els.find(e => /^Mati[èe]res?$/i.test(e.s));
    if (!matH) { alertes.push("Tableau des matières introuvable (pas d'en-tête « Matières »)."); return b; }
    const NUM = new Set(['rang', 'coef', 'eleve', 'classe', 'min', 'max', 'prec', 'evol']);
    const cols = els.filter(e => Math.abs(e.y - matH.y) < 8 && e !== matH && e.x > matH.x)
      .map(e => ({ type: typeEnTete(e.s), x: e.x, w: e.w, c: e.x + e.w / 2, s: e.s })).filter(e => e.type)
      .sort((p, q) => p.x - q.x);
    // pour les signalements de problème : libellés des en-têtes (jamais de donnée d'élève)
    b.diagnostic = {
      titre: titre ? titre.s.replace(/\s+/g, ' ').slice(0, 60) : null,
      enTete: els.filter(e => e.y > matH.y).sort((p, q) => q.y - p.y || p.x - q.x).slice(0, 30).map(e => `${formeEnTete(e.s)}@${Math.round(e.x)},${Math.round(e.y)}`),
      entetes: els.filter(e => Math.abs(e.y - matH.y) < 8 && e.x > matH.x).sort((p, q) => p.x - q.x).map(e => `${e.s.slice(0, 40)}@${Math.round(e.x)}`),
      colonnes: cols.map(c => c.type),
    };
    if (!cols.length) { alertes.push('Colonnes du tableau non reconnues.'); return b; }
    cols.forEach((col, i) => {
      const prev = cols[i - 1];
      if (!prev) col.from = NUM.has(col.type) ? col.c - 12 : col.x - 3;
      else if (NUM.has(col.type) && NUM.has(prev.type)) col.from = (prev.c + col.c) / 2;
      else if (NUM.has(col.type)) col.from = Math.max(col.c - 10, prev.x + 1);
      else if (col.type === 'pos') col.from = col.x - 6;
      else if (NUM.has(prev.type) || prev.type === 'pos') col.from = Math.max(prev.x + prev.w + 1.5, prev.c + 6);
      else col.from = prev.x + prev.w + 1;
    });
    const zone = x => { let z = null; for (const c of cols) if (c.from <= x) z = c; return z; };
    const xGauche = cols[0].from;
    const colComp = cols.find(c => c.type === 'comp');
    const colAppr = cols.find(c => c.type === 'appr');
    const haut = Math.min(...els.filter(e => Math.abs(e.y - matH.y) < 8).map(e => e.y)) - 1;

    // --- bas du tableau : premier élément de pied de page sous les en-têtes
    const pieds = els.filter(e => e.y < haut && e.x < xGauche && RE_PIED.test(e.s));
    const bas = pieds.length ? Math.max(...pieds.map(e => e.y)) + 1 : -Infinity;

    // --- matières (colonne de gauche) et lignes de regroupement (pôles, sections)
    const gauche = els.filter(e => e.y < haut && e.y > bas && e.x < xGauche && !e.rot);
    const matieresEl = gauche.filter(e => estMajuscules(e.s) && !RE_PROF.test(e.s) && /\p{L}{2,}/u.test(e.s));
    const xMat = matieresEl.length ? Math.min(...matieresEl.map(e => e.x)) : matH.x;
    const sectionsEl = gauche.filter(e => !matieresEl.includes(e) && !RE_PROF.test(e.s) && e.x < xMat + 4 && /\p{L}{3,}/u.test(e.s));
    const lignesG = [...matieresEl.map(e => ({ e, sec: false })), ...sectionsEl.map(e => ({ e, sec: true }))]
      .sort((p, q) => q.e.y - p.e.y)
      .filter((l, i, t) => !(i && Math.abs(t[i - 1].e.y - l.e.y) < 1 && t[i - 1].e.s === l.e.s));
    const droite = els.filter(e => e.y < haut && e.y > bas && e.x >= xGauche && !e.rot);
    const niveau = niveauxDeLegende(els);
    const carres = (els.carres || []).filter(q => q.y < haut && q.y > bas && (!colAppr || q.x < colAppr.x - 15))
      .map(q => ({ ...q, niveau: niveau(q.couleur) }));
    if (els.couleursIncompletes) alertes.push('Couleurs des carrés de compétences non lues.');
    let section = '';
    lignesG.forEach((l, i) => {
      const c = l.e, top = c.y + 3, bot = i + 1 < lignesG.length ? lignesG[i + 1].e.y + 3 : bas;
      const dans = e => e.y <= top && e.y > bot;
      if (l.sec) { section = nettoyerEspaces(c.s); return; }
      const profsEl = gauche.filter(e => dans(e) && RE_PROF.test(e.s));
      const autresG = gauche.filter(e => dans(e) && e !== c && !RE_PROF.test(e.s) && e.x >= c.x + 40);
      const droits = droite.filter(dans);
      if (RE_SECTION.test(c.s) || (!profsEl.length && !droits.length)) { section = c.s; return; }
      const m = lireDroite(droits, cols, zone, colComp ? autresG : [], colAppr, carres.filter(dans));
      if (/MOYENNE/.test(cle(c.s))) { b.moyenneGenerale = m.eleve; return; }
      b.matieres.push({
        section, matiere: nettoyerEspaces(c.s),
        profs: profsEl.flatMap(e => e.s.split(',')).map(s => nettoyerEspaces(s)).filter(Boolean),
        rang: m.rang, rangSur: m.rangSur, coef: m.coef, moyEleve: m.eleve, statut: m.statut,
        moyClasse: m.classe, min: m.min, max: m.max,
        competences: m.competences, position: m.position, appreciation: m.appreciation,
      });
    });

    // --- pied de page
    let champ = null;
    for (const l of lignes(els.filter(e => e.y <= bas && !e.rot))) {
      let t = l.texte;
      if (/^©|Index Education/i.test(t) || /ma[îi]trise/i.test(t) && /Tr[èe]s bonne|insuffisante/i.test(t) || /^Non [ée]valu/i.test(t) || /^Dispens[ée]$/i.test(t)) continue;
      let m;
      if ((m = /^(Avis de l'[ée]quipe p[ée]dagogique|Appr[ée]ciation (?:globale|g[ée]n[ée]rale)|Avis du conseil de classe|Avis du chef d'[ée]tablissement)\s*:?\s*(.*)$/i.exec(t))) { champ = 'avis'; b.avis = nettoyerEspaces((b.avis ? b.avis + ' ' : '') + m[2]); continue; }
      if ((m = /^Mentions?\s*:\s*(.*)$/i.exec(t))) { champ = null; b.mention = m[1].trim(); continue; }
      if (/^Intentions d'orientation/i.test(t)) { champ = 'orientation'; continue; }
      if (/absence|retard|demi-journ/i.test(t) && t.length < 200 && champ !== 'avis') {
        b.absencesTexte = nettoyerEspaces((b.absencesTexte ? b.absencesTexte + ' ' : '') + t);
        if (/Aucune absence/i.test(t)) b.demiJournees = 0;
        if (/Aucun retard/i.test(t)) b.retards = 0;
        if ((m = /(\d+)\s*(?:demi-journ[ée]es?|absences?)/i.exec(t))) b.demiJournees = +m[1];
        if ((m = /(\d+)\s*non justifi/i.exec(t))) b.nonJustifiees = +m[1];
        if ((m = /(\d+)\s*retards?/i.exec(t)) || (m = /retards?\s*:\s*(\d+)/i.exec(t))) b.retards = +m[1];
        champ = null; continue;
      }
      if (champ === 'avis') b.avis = nettoyerEspaces(b.avis + ' ' + t);
      else if (champ === 'orientation') b.orientation = nettoyerEspaces(b.orientation + ' ' + t.replace(/^-\s*/, ''));
    }
    // signature et adresse de l'établissement parfois collées à la fin de l'avis : coupées
    const RE_SIGNATURE = /\s*\b(Le|La) (chef d'[ée]tablissement|proviseure?|principale?|directeur|directrice)\b.*$/i;
    for (const k of ['avis', 'orientation']) b[k] = b[k].replace(RE_SIGNATURE, '').replace(/\s*\b(COLLEGE|COLL[ÈE]GE|LYC[ÉE]E)\b.*(T[ée]l|Email|@).*$/i, '').trim();
    if (!b.matieres.length) alertes.push('Aucune matière lue.');
    return b;
  }

  // Légende des niveaux : libellé -> valeur, et couleur du carré placé juste à gauche du libellé.
  const NIVEAUX = [[/tr[èe]s bonne ma[îi]trise/i, 4], [/ma[îi]trise satisfaisante/i, 3], [/presque ma[îi]tris/i, 2.5],
    [/ma[îi]trise fragile/i, 2], [/d[ée]but de ma[îi]trise/i, 1.5], [/ma[îi]trise insuffisante/i, 1]];
  // Couleurs par défaut de Pronote, si la légende n'est pas lisible.
  const PALETTE = { '0,128,0': 4, '69,184,81': 3, '173,222,31': 2.5, '255,218,1': 2, '255,136,15': 1.5, '248,10,10': 1 };
  function niveauxDeLegende(els) {
    const table = {};
    for (const e of els) for (const [re, v] of NIVEAUX) {
      if (!re.test(e.s) || e.s.length > 40) continue;
      const q = (els.carres || []).filter(q => Math.abs(q.y - e.y) < 4 && q.x < e.x && e.x - q.x < 30).sort((a, b) => b.x - a.x)[0];
      if (q) table[q.couleur] = v;
    }
    const ref = Object.keys(table).length ? table : PALETTE;
    const dist = (a, b) => { const p = a.split(',').map(Number), q = b.split(',').map(Number); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
    return c => {
      if (c in ref) return ref[c];
      const [best] = Object.keys(ref).sort((a, b) => dist(a, c) - dist(b, c));
      return best && dist(best, c) < 80 ? ref[best] : null;
    };
  }

  // Lit la partie droite d'une ligne de matière : nombres, compétences, appréciation.
  function lireDroite(els, cols, zone, compsGauche, colAppr, carres = []) {
    const NUM = new Set(['rang', 'coef', 'eleve', 'classe', 'min', 'max', 'prec', 'evol']);
    const r = { rang: null, rangSur: null, coef: null, eleve: null, statut: null, classe: null, min: null, max: null,
      competences: [], position: null, appreciation: '' };
    const appr = [], comps = compsGauche.map(e => ({ y: e.y, s: e.s })), positions = [], chiffres = [];
    const aCompetences = cols.some(c => c.type === 'comp' || c.type === 'pos') || carres.length > 0;
    const versTexte = (z, s, y) => {
      if (!z || z.type === 'appr') { if (!/^[\d\s.,\/+-]+$/.test(s)) appr.push(s); }  // nombre isolé : jamais dans l'appréciation
      else if (z.type === 'comp') comps.push({ y, s });
      // 'prog' (éléments du programme) et 'detail' (détail des évaluations) : ignorés
    };
    const tries = [...els].sort((p, q) => q.y - p.y || p.x - q.x);
    for (const e of tries) {
      // chiffre seul devant un carré de couleur : nombre d'évaluations à ce niveau
      if (aCompetences && /^\d{1,2}$/.test(e.s) && (!colAppr || e.x < colAppr.x - 15)) { chiffres.push({ x: e.x, y: e.y, w: e.w, v: +e.s }); continue; }
      const z = zone(e.x);
      if (!z || !NUM.has(z.type)) { versTexte(z, e.s, e.y); continue; }
      // morceau qui commence dans la zone des nombres : jetons numériques puis texte éventuel
      const mots = e.s.split(' ');
      let pos = 0, k = -1;
      for (let i = 0; i < mots.length; i++) {
        const mot = mots[i];
        const xm = e.x + e.w * (pos + mot.length / 2) / e.s.length;
        pos += mot.length + 1;
        if (RE_NUM.test(mot)) {
          if (k < 0) { const zm = zone(xm); k = cols.indexOf(zm && NUM.has(zm.type) ? zm : z); }
          else { do k++; while (k < cols.length && !NUM.has(cols[k].type)); }
          if (k < cols.length) { ranger(r, cols[k].type, mot); continue; }
        }
        let j = Math.max(k, cols.indexOf(z)) + 1;
        while (j < cols.length && NUM.has(cols[j].type)) j++;
        versTexte(cols[j] || colAppr, mots.slice(i).join(' '), e.y);
        break;
      }
    }
    // Niveaux : chaque carré de couleur = un niveau ; le chiffre juste à sa gauche = nombre
    // d'évaluations à ce niveau (1 s'il n'y en a pas). Sans carré, un chiffre 1-4 seul dans la
    // colonne « Pos. » est pris comme niveau.
    if (carres.length) {
      for (const q of carres) {
        if (q.niveau == null) continue;
        const ch = chiffres.find(d => !d.pris && Math.abs(d.y - q.y) < 2.5 && d.x < q.x && q.x - (d.x + d.w) < 4);
        if (ch) ch.pris = true;
        positions.push({ y: q.y, v: q.niveau, n: ch ? ch.v : 1 });
      }
    } else {
      const colPos = cols.find(c => c.type === 'pos');
      for (const d of chiffres) if (colPos && d.x >= colPos.from && d.v >= 1 && d.v <= 4) positions.push({ y: d.y, v: d.v, n: 1 });
    }
    const moyPond = ps => { const n = ps.reduce((s, p) => s + p.n, 0); return n ? arrondi(ps.reduce((s, p) => s + p.v * p.n, 0) / n) : null; };
    comps.sort((p, q) => q.y - p.y);
    for (const c of comps) {
      const ps = positions.filter(q => !q.pris && Math.abs(q.y - c.y) < 2.5);
      const prec = r.competences[r.competences.length - 1];
      if (!ps.length && prec && !/^(D\d|-|•)/.test(c.s)) { prec.libelle = nettoyerEspaces(prec.libelle + ' ' + c.s); continue; }
      r.competences.push({ libelle: nettoyerEspaces(c.s), position: moyPond(ps), evaluations: ps.reduce((s, p) => s + p.n, 0) });
      ps.forEach(p => { p.pris = true; });
    }
    const seules = positions.filter(p => !p.pris);
    if (seules.length) r.position = moyPond(seules);
    else {
      const ps = r.competences.filter(c => c.position != null).map(c => ({ v: c.position, n: c.evaluations || 1 }));
      r.position = moyPond(ps);
    }
    // les chiffres non rattachés à un carré retournent dans l'appréciation (cas rare)
    for (const d of chiffres) if (!d.pris && !positions.some(p => p.y === d.y && p.v === d.v)) appr.push(String(d.v));
    r.appreciation = nettoyerEspaces(appr.join(' '));
    return r;
  }

  function ranger(r, type, mot) {
    if (type === 'rang') { const m = /^(\d+)\/(\d+)$/.exec(mot); if (m) { r.rang = +m[1]; r.rangSur = +m[2]; } else if (nombreFr(mot) != null) r.rang = nombreFr(mot); return; }
    const v = nombreFr(mot);
    if (type === 'eleve' && v == null) { r.statut = mot.replace(/\.$/, ''); return; }
    if (v == null) return;
    if (type === 'prec') r.precedente = v;
    else if (type in r) r[type] = v;
  }

  // Lit tout un PDF : liste de pages (chacune = liste d'éléments) -> liste de bulletins.
  function lireDocument(pages, nomFichier) {
    const res = [];
    // PDF scanné (photocopieuse, photo) : des images de pages, sans aucun texte à lire
    if (pages.every(els => els.length === 0)) {
      const b = lirePage([]);
      b.alertes.length = 0;
      b.alertes.push(`PDF scanné (${pages.length} page${pages.length > 1 ? 's' : ''} en image, aucun texte) : il ne peut pas être lu. ` +
        'Demandez le bulletin exporté directement depuis Pronote (impression en PDF), pas une copie scannée.');
      b.scanne = true; b.fichier = nomFichier;
      return [b];
    }
    for (const els of pages) {
      const b = lirePage(els);
      if (!b.eleve && res.length) {          // page de suite : on ajoute les matières au bulletin précédent
        const prec = res[res.length - 1];
        prec.matieres.push(...b.matieres);
        for (const k of ['avis', 'mention', 'absencesTexte', 'orientation']) if (b[k] && !prec[k]) prec[k] = b[k];
        continue;
      }
      if (!b.eleve) b.alertes.push("Nom de l'élève introuvable.");
      b.fichier = nomFichier;
      res.push(b);
    }
    return res;
  }

  // ---------------------------------------------------------------- genre
  const ADJ = [['serieux', 'serieuse'], ['applique', 'appliquee'], ['motive', 'motivee'], ['investi', 'investie'],
    ['implique', 'impliquee'], ['attentif', 'attentive'], ['discret', 'discrete'], ['travailleur', 'travailleuse'],
    ['studieux', 'studieuse'], ['curieux', 'curieuse'], ['consciencieux', 'consciencieuse'], ['bavard', 'bavarde'],
    ['dissipe', 'dissipee'], ['distrait', 'distraite'], ['actif', 'active'], ['assidu', 'assidue'], ['interesse', 'interessee'],
    ['concentre', 'concentree'], ['precis', 'precise'], ['rigoureux', 'rigoureuse'], ['reserve', 'reservee'],
    ['agite', 'agitee'], ['passif', 'passive'], ['brillant', 'brillante'], ['doue', 'douee'], ['timide', null],
    ['organise', 'organisee'], ['soigneux', 'soigneuse'], ['perseverant', 'perseverante'], ['volontaire', null], ['pertinent', 'pertinente']];
  const ADJ_M = new Set(ADJ.map(a => a[0])), ADJ_F = new Set(ADJ.map(a => a[1]).filter(Boolean));
  const RE_ACCORD = /\b(?:eleve|est|es|etes|soit|sois|soyez|reste|restez|semble|parait|il|elle|vous|tu)\s+(?:(?:tres|trop|assez|plus|bien|peu|vraiment|toujours|souvent|un peu|parfois|encore|si|particulierement)\s+)*([a-z]+)/g;

  function indicesGenreTexte(textes) {
    let f = 0, g = 0;
    for (const t0 of textes) {
      const t = sansAccents(t0).toLowerCase();
      f += (t.match(/\bune eleve\b/g) || []).length * 2 + (t.match(/\belle (est|a|doit|peut|devra|devrait|travaille|participe|fait|se|reste|semble|progresse|montre)\b/g) || []).length;
      g += (t.match(/\bun eleve\b/g) || []).length * 2 + (t.match(/\bil (est|a|doit|devra|devrait|travaille|participe|fait|reste|progresse|montre)\b/g) || []).length;
      for (const m of t.matchAll(RE_ACCORD)) { if (ADJ_F.has(m[1])) f++; else if (ADJ_M.has(m[1])) g++; }
    }
    return { f, g };
  }

  let tablePrenoms = null;
  function partFillesPrenom(prenom, source) {
    if (!tablePrenoms) {
      tablePrenoms = new Map();
      for (const p of (source || '').split(',')) { const i = p.lastIndexOf(':'); if (i > 0) tablePrenoms.set(p.slice(0, i), +p.slice(i + 1)); }
    }
    const k = cle(prenom).replace(/ /g, '-');
    if (tablePrenoms.has(k)) return tablePrenoms.get(k);
    const premier = k.split('-')[0];
    return tablePrenoms.has(premier) ? tablePrenoms.get(premier) : null;
  }

  function proposerGenreEleve(prenom, textes, prenomsInsee) {
    const p = partFillesPrenom(prenom, prenomsInsee);
    const { f, g } = indicesGenreTexte(textes);
    if (p != null && p >= 90) return { genre: 'F', source: `prénom (${p} % de filles, INSEE)` + (g > f ? ' — ⚠ accords du texte au masculin' : '') };
    if (p != null && p <= 10) return { genre: 'G', source: `prénom (${100 - p} % de garçons, INSEE)` + (f > g ? ' — ⚠ accords du texte au féminin' : '') };
    if (f > g) return { genre: 'F', source: `accords des appréciations (${f} indices F / ${g} G)` + (p != null ? `, prénom mixte (${p} % F)` : '') };
    if (g > f) return { genre: 'G', source: `accords des appréciations (${g} indices G / ${f} F)` + (p != null ? `, prénom mixte (${p} % F)` : '') };
    return { genre: '?', source: 'indéterminé : à renseigner' };
  }

  const genreProf = nom => /^(Mme|MME|Mmes|Mlle|MLLE)\b/.test(nom) ? 'F' : /^(M\.|Mr|MM\.)/.test(nom) ? 'H' : '?';
  const estOrganisme = nom => /^CNED$/i.test(nom.trim());
  const cleProf = nom => cle(nom).replace(/^(M\.|MME|MLLE|MR|MMES|MM\.)\s*/, '');

  // ---------------------------------------------------------------- pseudonymisation
  function melanger(t, graine) {
    let s = graine >>> 0 || 1;
    const alea = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
    for (let i = t.length - 1; i > 0; i--) { const j = Math.floor(alea() * (i + 1)); [t[i], t[j]] = [t[j], t[i]]; }
    return t;
  }

  // Construit (ou complète) la table de correspondance. Les codes sont donnés dans un ordre
  // aléatoire, pour que E1 ne soit pas le premier de la liste alphabétique.
  function construireTable(bulletins, tableExistante, prenomsInsee) {
    const table = { version: 1, eleves: {}, profs: {}, mots: {}, ...(tableExistante ? JSON.parse(JSON.stringify(tableExistante)) : {}) };
    const max = (obj, l) => Math.max(0, ...Object.values(obj).map(v => +String(v.code).slice(l.length) || 0));
    const nouveauxE = [], nouveauxP = [];
    const textesEleve = {};
    for (const b of bulletins) {
      if (!b.eleve) continue;
      const k = cle(b.eleve);
      (textesEleve[k] = textesEleve[k] || []).push(...b.matieres.map(m => m.appreciation), b.avis);
      if (!table.eleves[k] && !nouveauxE.includes(k)) nouveauxE.push(k);
      for (const m of b.matieres) for (const p of m.profs) {
        if (estOrganisme(p)) continue;
        const kp = cleProf(p);
        if (!table.profs[kp] && !nouveauxP.includes(kp)) { nouveauxP.push(kp); table.profs[kp] = { nom: p, code: null, genre: genreProf(p) }; }
      }
      for (const p of b.profsPrincipaux) {
        const kp = cleProf(p);
        if (!estOrganisme(p) && !table.profs[kp] && !nouveauxP.includes(kp)) { nouveauxP.push(kp); table.profs[kp] = { nom: p, code: null, genre: genreProf(p) }; }
      }
    }
    const graine = Date.now() ^ (Math.random() * 1e9);
    let n = max(table.eleves, 'E');
    for (const k of melanger(nouveauxE, graine)) {
      const b = bulletins.find(x => x.eleve && cle(x.eleve) === k);
      const { nom, prenom } = decouperNom(b.eleve);
      const prop = proposerGenreEleve(prenom, textesEleve[k], prenomsInsee);
      table.eleves[k] = { nom: b.eleve, nomFamille: nom, prenom, code: 'E' + (++n), genre: prop.genre, sourceGenre: prop.source };
    }
    let q = max(table.profs, 'P');
    for (const k of melanger(nouveauxP, graine + 7)) table.profs[k].code = 'P' + (++q);
    return table;
  }

  const MOTS_COURANTS = new Set(['LE', 'LA', 'LES', 'DE', 'DU', 'DES', 'ET', 'EN', 'UN', 'UNE', 'AU', 'AUX', 'BON', 'BIEN', 'TRES', 'ART', 'ROSE', 'ANGE', 'NOEL', 'MAI', 'AVRIL']);

  // Liste des remplacements nom réel -> code, du plus long au plus court.
  function remplacements(table) {
    const r = [];
    for (const e of Object.values(table.eleves)) {
      r.push([e.nom, e.code]);
      if (e.prenom) r.push([`${e.prenom} ${e.nomFamille}`, e.code], [e.prenom, e.code]);
      for (const part of (e.prenom || '').split(/[-\s]/)) if (part.length >= 3 && !MOTS_COURANTS.has(cle(part))) r.push([part, e.code]);
      for (const part of (e.nomFamille || '').split(/[-\s]/)) if (part.length >= 3 && !MOTS_COURANTS.has(cle(part))) r.push([part, e.code]);
    }
    for (const p of Object.values(table.profs)) {
      const nom = p.nom.replace(/^(M\.|Mme|MME|Mlle|MLLE|Mr|Mmes|MM\.)\s*/, '');
      r.push([`(?:M\\.|Mme|Mlle|Mr|Monsieur|Madame)\\s*${motifSouple(nom)}`, p.code, true]);
      for (const part of nom.split(/[-\s]/)) if (part.length >= 3 && !MOTS_COURANTS.has(cle(part))) r.push([part, p.code]);
    }
    for (const [mot, code] of Object.entries(table.mots || {})) if (code) r.push([mot, code]);
    r.sort((a, b) => b[0].length - a[0].length);
    return r.map(([s, code, brut]) => ({ re: motEntier(brut ? s : motifSouple(s)), code }));
  }

  const appliquer = (texte, reps) => reps.reduce((t, { re, code }) => t.replace(re, code), texte || '');

  // Mots restants qui ressemblent à des noms propres : majuscule en milieu de phrase,
  // ou mot tout en majuscules inconnu, ou prénom connu de l'INSEE écrit avec majuscule.
  const SIGLES = new Set(['CNED', 'EPS', 'LV1', 'LV2', 'LV3', 'SVT', 'SES', 'NSI', 'SNT', 'SPC', 'EDS', 'HG', 'HGGSP', 'HLP', 'LLCE', 'DNL', 'EMC', 'AP', 'PPRE', 'PAP', 'PAI', 'CDI', 'CPE', 'TP', 'TD', 'DS', 'DM', 'QCM', 'BAC', 'DNB', 'OK', 'ULIS', 'SEGPA', 'UPE2A', 'FLE', 'TICE', 'PIX', 'ASSR', 'PSC1', 'CAP', 'BTS', 'STMG', 'STI2D', 'ST2S', 'STL', 'LCA', 'LVA', 'LVB', 'UNSS', 'CM', 'CE', 'CP', 'TFE', 'II', 'III', 'IV', 'VI',
    // vocabulaire de l'orientation et des matières, souvent écrit en majuscules
    'GENERALE', 'GENERAL', 'PREMIERE', 'SECONDE', 'TERMINALE', 'FAVORABLE', 'DEFAVORABLE', 'RESERVE', 'RESERVES', 'MATHS',
    'MATEX', 'NSINF', 'SC-IG', 'PH-CH', 'SVT', 'SPC', 'HGGSP', 'SES', 'LLCER', 'HLP', 'TECHNOLOGIQUE', 'PROFESSIONNELLE',
    'VOIE', 'OPTION', 'SPECIALITE', 'SPECIALITES', 'EXPERTES', 'COMPLEMENTAIRES', 'ANGLAIS', 'ESPAGNOL', 'ALLEMAND', 'RUSSE',
    'ITALIEN', 'LATIN', 'GREC', 'PHYSIQUE', 'CHIMIE', 'SCIENCES', 'HISTOIRE', 'GEOGRAPHIE', 'FRANCAIS', 'PHILOSOPHIE']);
  // Distance d'édition (Damerau-Levenshtein), pour repérer un nom mal orthographié (« Clhoé » pour « Chloé »).
  function distance(a, b) {
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++)
      { d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1); }  // lettres interverties
    return d[a.length][b.length];
  }
  // Code proposé si le mot ressemble à un prénom ou un nom de la table (sinon null).
  function procheDeNom(mot, table) {
    const m = cle(mot);
    if (m.length < 4) return null;
    let best = null;
    const essayer = (nom, code) => {
      for (const part of cle(nom || '').split(/[-\s]/)) {
        if (part.length < 4) continue;
        const d = distance(m, part);
        if (d <= (part.length >= 7 ? 2 : 1) && (!best || d < best.d)) best = { d, code };
      }
    };
    for (const e of Object.values(table.eleves)) { essayer(e.prenom, e.code); essayer(e.nomFamille, e.code); }
    for (const p of Object.values(table.profs)) essayer(p.nom.replace(/^(M\.|Mme|MME|Mlle|MLLE|Mr|MM\.)\s*/, ''), p.code);
    return best ? best.code : null;
  }

  function motsSuspects(texte, prenomsInsee) {
    const res = [];
    if (!texte) return res;
    const re = /(?<![\p{L}\p{N}])(\p{Lu}[\p{L}'’-]*)/gu;
    let m;
    while ((m = re.exec(texte))) {
      const mot = m[1].replace(/['’-]+$/, '');
      if (/^[EP]\d+$/.test(mot) || SIGLES.has(cle(mot))) continue;
      if (texte[m.index - 1] === '[' && texte[m.index + m[1].length] === ']') continue;  // [NOM], [LIEU] : déjà remplacés
      const avant = texte.slice(0, m.index).trimEnd();
      const debutPhrase = !avant || /[.!?:;…«"(]$/.test(avant) || /\b(CNED|^)$/.test(avant);
      const toutMaj = mot.length >= 3 && estMajuscules(mot);
      const p = partFillesPrenom(mot, prenomsInsee);
      if ((!debutPhrase && mot.length >= 2) || toutMaj || (p != null && mot.length >= 3 && !debutPhrase)) res.push(mot);
    }
    return res;
  }

  // Applique la table : renvoie les bulletins pseudonymisés (aucun nom réel) et la liste
  // des mots suspects à faire vérifier.
  function pseudonymiser(bulletins, table, prenomsInsee) {
    const reps = remplacements(table);
    const codeProf = p => estOrganisme(p) ? p.trim().toUpperCase() : (table.profs[cleProf(p)] || {}).code || 'P?';
    const genreDeProf = p => estOrganisme(p) ? '' : (table.profs[cleProf(p)] || {}).genre || '?';
    const suspects = new Map();
    const noter = (texte, ou) => {
      for (const w of motsSuspects(texte, prenomsInsee)) {
        if (table.mots && w in table.mots) continue;
        const s = suspects.get(w) || { mot: w, n: 0, exemples: [], proposition: procheDeNom(w, table) };
        s.n++;
        if (s.exemples.length < 3) s.exemples.push(ou + ' : « ' + texte.slice(0, 160) + (texte.length > 160 ? '…' : '') + ' »');
        suspects.set(w, s);
      }
    };
    const sortie = [];
    for (const b of bulletins) {
      if (!b.eleve) continue;
      const e = table.eleves[cle(b.eleve)];
      const prenomRe = e.prenom ? motEntier(motifSouple(e.prenom)) : null;
      const pb = {
        eleve: e.code, genre: e.genre, classe: b.classe, effectif: b.effectif, annee: b.annee, periode: b.periode,
        profsPrincipaux: b.profsPrincipaux.map(codeProf),
        moyenneGeneraleBulletin: b.moyenneGenerale ?? null,
        avis: appliquer(b.avis, reps), mention: b.mention, orientation: appliquer(b.orientation, reps),
        absencesTexte: appliquer(b.absencesTexte, reps), demiJournees: b.demiJournees, nonJustifiees: b.nonJustifiees, retards: b.retards,
        avisCitePrenom: !!(prenomRe && b.avis && prenomRe.test(b.avis)),
        matieres: b.matieres.map(m => {
          const a = appliquer(m.appreciation, reps);
          if (prenomRe) prenomRe.lastIndex = 0;
          return { ...m, profs: m.profs.map(codeProf), genresProfs: m.profs.map(genreDeProf), appreciation: a,
            citePrenom: !!(prenomRe && m.appreciation && (prenomRe.lastIndex = 0, prenomRe.test(m.appreciation))),
            competences: m.competences.map(c => ({ ...c, libelle: appliquer(c.libelle, reps) })) };
        }),
      };
      for (const m of pb.matieres) noter(m.appreciation, `${pb.eleve} ${pb.periode || ''} ${m.matiere}`);
      noter(pb.avis, `${pb.eleve} ${pb.periode || ''} avis`);
      noter(pb.orientation, `${pb.eleve} ${pb.periode || ''} orientation`);
      sortie.push(pb);
    }
    // contrôle final : aucun nom de la table ne doit rester
    const fuites = verifierFuites(sortie, table);
    return { bulletins: sortie, suspects: [...suspects.values()].sort((a, b) => b.n - a.n), fuites };
  }

  function verifierFuites(donnees, table) {
    const texte = sansAccents(JSON.stringify(donnees)).toUpperCase();
    const fuites = [];
    const tester = (mot, qui) => {
      if (!mot || mot.length < 3 || MOTS_COURANTS.has(cle(mot))) return;
      if (motEntier(echapperRegex(cle(mot))).test(texte)) fuites.push(`${qui} : « ${mot} »`);
    };
    for (const e of Object.values(table.eleves)) { tester(e.nomFamille, e.code); for (const p of (e.prenom || '').split(/[-\s]/)) tester(p, e.code); }
    for (const p of Object.values(table.profs)) for (const part of p.nom.replace(/^(M\.|Mme|MME|Mlle|MLLE|Mr|MM\.)\s*/, '').split(/[-\s]/)) tester(part, p.code);
    return fuites;
  }

  // ---------------------------------------------------------------- lexique des appréciations
  // Catégories de mots (racines, sans accents). Elles servent à compter, pas à juger.
  // LISTE PAR DÉFAUT PROVISOIRE : établie par l'auteur de l'outil, non validée par des chercheurs.
  // Elle est modifiable dans l'appli (definirCategories) ; l'analyse des spécificités et le
  // concordancier permettent de la vérifier sans a priori.
  const CATEGORIES = {
    comportement: { titre: 'Comportement, discipline', racines: ['bavard', 'agite', 'agitation', 'dissip', 'turbul', 'bruy', 'insolen', 'perturb', 'impertin', 'distrai', 'dispers', 'inattenti', 'desinvol', 'comportement', 'excit', 'insupport', 'irrespect', 'bavardage', 'calme', 'sage'], contraire: null },
    effort: { titre: 'Effort, sérieux, travail', racines: ['serieu', 'travail', 'regul', 'applique', 'application', 'consciencieu', 'studieu', 'assidu', 'effort', 'investi', 'implique', 'implication', 'rigoureu', 'rigueur', 'perseve', 'volontaire', 'motiv', 'soign', 'organis', 'bonne volonte'], contraire: 'critique' },
    capacites: { titre: 'Capacités, talent, potentiel', racines: ['brillant', 'doue', 'capacite', 'capable', 'potentiel', 'facilite', 'talent', 'intuiti', 'aptitude', 'qualite', 'pertinen', 'vivacite', 'intelligen', 'finesse', 'maturite', 'esprit', 'aise', 'niveau'], contraire: 'critique' },
    participation: { titre: 'Participation, oral', racines: ['particip', 'oral', 'intervien', 'intervention', 'discret', 'reserve', 'timide', 'parole', 'exprim', 'impliquez-vous', 'imposez'], contraire: 'critique' },
    eloge: { titre: 'Éloge, encouragement', racines: ['bravo', 'felicit', 'excellent', 'remarquable', 'continuez', 'continue', 'poursuiv', 'encourag', 'tres bon', 'tres bien', 'solide', 'satisfaisant'], contraire: 'critique' },
    critique: { titre: 'Critique, insuffisance', racines: ['insuffisan', 'decevant', 'decoit', 'faible', 'difficulte', 'lacune', 'manque', 'fragile', 'inquiet', 'alarmant', 'attention', 'dommage', 'perfectible', 'irregul', 'passif', 'superficiel', 'trop peu', 'en baisse'], contraire: 'eloge' },
  };
  const CATEGORIES_DEFAUT = JSON.parse(JSON.stringify(CATEGORIES));
  const compilerCategories = () => Object.fromEntries(Object.entries(CATEGORIES).filter(([, c]) => c.racines.length)
    .map(([k, c]) => [k, new RegExp(`(?<![a-z])(?:${c.racines.map(r => echapperRegex(sansAccents(r).toLowerCase().trim())).join('|')})`, 'g')]));
  let RE_CAT = compilerCategories();
  // Remplace les familles de mots (objet {cle: {titre, racines: [...]}}) ; null = liste par défaut.
  // L'objet CATEGORIES est modifié sur place, pour que les autres modules voient la nouvelle liste.
  function definirCategories(nouvelles) {
    const src = nouvelles || CATEGORIES_DEFAUT;
    for (const k of Object.keys(CATEGORIES)) delete CATEGORIES[k];
    const slug = s => sansAccents(String(s)).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
    for (const [k, c] of Object.entries(src)) {
      const cle = slug(k) || 'famille';
      CATEGORIES[cle] = { titre: String(c.titre || k), racines: (c.racines || []).map(r => String(r).trim()).filter(Boolean), contraire: c.contraire || null };
    }
    // famille contraire donnée par sa clé ou par son titre ; inconnue = aucune
    for (const c of Object.values(CATEGORIES)) {
      const v = c.contraire ? slug(c.contraire) : '';
      c.contraire = Object.keys(CATEGORIES).find(k => k === v || slug(CATEGORIES[k].titre) === v) || null;
    }
    RE_CAT = compilerCategories();
    return CATEGORIES;
  }
  const estListeParDefaut = () => JSON.stringify(CATEGORIES) === JSON.stringify(CATEGORIES_DEFAUT);

  // Mots niés dans les familles (« manque de sérieux », « sans difficulté ») :
  // 'contraire' = comptés dans la famille contraire (Effort -> Critique, Critique -> Éloge…), non comptés
  // si la famille n'a pas de contraire ; 'exclus' = non comptés ; 'garde' = comptés dans leur famille.
  let NEG_FAMILLES = 'contraire';
  function definirNegationsFamilles(mode) { if (['contraire', 'exclus', 'garde'].includes(mode)) NEG_FAMILLES = mode; return NEG_FAMILLES; }
  const negationsFamilles = () => NEG_FAMILLES;
  // Chaque mot d'une famille trouvé dans le texte : { famille, mot, nie, compteDans } (compteDans : clé ou null).
  function motsDesFamilles(t, mode = NEG_FAMILLES) {
    const tn = String(t || '').normalize('NFC'), n = sansAccents(tn).toLowerCase(), js = jetons(tn), res = [];
    for (const k of Object.keys(CATEGORIES)) {
      if (!RE_CAT[k]) continue;
      const re = new RegExp(RE_CAT[k].source, 'g');
      let m;
      while ((m = re.exec(n))) {
        const j = js.find(x => x.debut <= m.index && m.index < x.fin), nie = !!(j && j.nie), attente = !!(j && j.attente && !j.nie);
        const jf = js.find(x => x.debut < m.index + m[0].length && m.index + m[0].length <= x.fin) || j;   // racine de plusieurs mots : « en baisse »
        const compteDans = attente ? (CATEGORIES[k].contraire || k) : !nie || mode === 'garde' ? k : mode === 'contraire' ? CATEGORIES[k].contraire : null;
        res.push({ famille: k, racine: m[0], mot: j ? tn.slice(j.debut, Math.max(j.fin, jf ? jf.fin : 0)) : m[0], nie, attente, regle: j && (j.regle || j.regleAttente) || null, debut: m.index, compteDans });
      }
    }
    return res;
  }
  function analyseTexte(t) {
    const n = sansAccents(t || '').toLowerCase();
    const res = { mots: (t || '').split(/\s+/).filter(w => /\p{L}/u.test(w)).length, tu: /(?<![a-z])(tu|te|toi|ton|ta|tes|t')(?![a-z])/.test(n.replace(/’/g, "'")), vous: /(?<![a-z])(vous|votre|vos)(?![a-z])/.test(n), nies: 0 };
    for (const k of Object.keys(CATEGORIES)) res[k] = 0;
    for (const x of motsDesFamilles(t)) { if (x.nie) res.nies++; if (x.compteDans) res[x.compteDans]++; }
    return res;
  }

  // ---------------------------------------------------------------- question pour un agent IA
  // Prépare un texte à copier vers un agent IA (au choix de l'utilisateur ; l'appli n'envoie rien) pour
  // vérifier la lecture des négations : phrases des appréciations qui contiennent un mot de négation,
  // sans code d'élève ni de professeur, avec la lecture faite par l'outil et le format de réponse attendu.
  const RE_NEG = /(?<![a-z])(ne|n'|pas|plus|jamais|aucun|aucune|sans|peu|ni|manque\w*|insuffisamment|guere|nullement|rien|point)(?![a-z])/;
  function questionNegations(lignesNotes, { max = 150 } = {}) {
    const vues = new Set(), phrases = [];
    for (const l of lignesNotes) {
      for (const p of String(l.appreciation || '').split(/(?<=[.!?])\s+/)) {
        const s = p.replace(/\b[EP]\d+\b/g, '[X]').replace(/\s+/g, ' ').trim();
        const k = sansAccents(s).toLowerCase().replace(/’/g, "'");
        if (!s || vues.has(k) || !RE_NEG.test(k)) continue;
        vues.add(k); phrases.push(s);
      }
    }
    const titre = k => k ? CATEGORIES[k].titre : 'aucune';
    const lignes = phrases.slice(0, max).map((s, i) => {
      const nies = jetons(s).filter(j => j.nie).map(j => j.w);
      const fam = motsDesFamilles(s).map(x => `${x.mot} → ${titre(x.compteDans)}${x.nie ? ' (nié)' : ''}`);
      return `${i + 1}. « ${s} »\n   Lecture de l'outil : mots niés = ${nies.length ? nies.join(', ') : 'aucun'} ; familles = ${fam.length ? fam.join(' ; ') : 'aucune'}`;
    });
    return [
      'Tu es linguiste. Voici des phrases tirées d\'appréciations de bulletins scolaires, en français. Les noms ont été retirés ([X]).',
      'Un outil sans IA y repère les mots niés par des règles fixes, puis classe les mots dans des familles. Un mot nié est compté selon la règle : '
        + { contraire: 'dans la famille contraire (indiquée ci-dessous), ou nulle part si la famille n\'a pas de contraire', exclus: 'nulle part', garde: 'dans sa propre famille' }[NEG_FAMILLES] + '.',
      '',
      'Familles (racines ; famille contraire) :',
      ...Object.values(CATEGORIES).map(c => `- ${c.titre} : ${c.racines.join(', ')} ; contraire : ${titre(c.contraire)}`),
      '',
      'Pour chaque phrase, dis si la lecture de l\'outil est juste. Attention aux tournures comme « n\'hésite pas à », « non seulement », « ne … que »,',
      '« pas assez … et … » (la négation porte-t-elle sur les deux mots ?), « peu » contre « un peu », et aux doubles négations.',
      'Réponds UNIQUEMENT par un tableau CSV, séparateur « ; », une ligne par phrase, avec l\'en-tête :',
      'numero;lecture_juste(oui/non);mots_reellement_nies;familles_a_compter(mot → famille ; …);remarque',
      'Puis, en 5 lignes au plus, les règles à ajouter ou corriger dans l\'outil.',
      '',
      `Phrases (${Math.min(max, phrases.length)}${phrases.length > max ? ' sur ' + phrases.length : ''}) :`,
      ...lignes,
    ].join('\n');
  }

  // ---------------------------------------------------------------- tableaux à plat
  function tableauNotes(donnees) {
    const lignes = [];
    for (const b of donnees) for (const m of b.matieres) {
      const a = analyseTexte(m.appreciation);
      lignes.push({
        eleve: b.eleve, genre_eleve: b.genre, classe: b.classe, annee: b.annee, periode: b.periode,
        section: m.section, matiere: m.matiere, profs: m.profs.join(','), genres_profs: m.genresProfs.join(','),
        rang: m.rang, rang_sur: m.rangSur, moyenne_eleve: m.moyEleve, statut: m.statut || '',
        moyenne_classe: m.moyClasse, moyenne_min: m.min, moyenne_max: m.max,
        ecart_a_la_classe: m.moyEleve != null && m.moyClasse != null ? arrondi(m.moyEleve - m.moyClasse) : null,
        position_competences: m.position, nb_competences: m.competences.length,
        appreciation: m.appreciation, nb_mots: a.mots, cite_prenom: m.citePrenom ? 1 : 0,
        tutoiement: a.tu ? 1 : 0, vouvoiement: a.vous ? 1 : 0, mots_nies: a.nies,
        ...Object.fromEntries(Object.keys(CATEGORIES).map(k => ['mots_' + k, a[k]])),
      });
    }
    return lignes;
  }

  function moyenneCalculee(b) {
    const v = b.matieres.map(m => m.moyEleve).filter(v => v != null);
    return v.length ? arrondi(v.reduce((s, x) => s + x, 0) / v.length) : null;
  }

  function tableauEleves(donnees) {
    return donnees.map(b => ({
      eleve: b.eleve, genre: b.genre, classe: b.classe, annee: b.annee, periode: b.periode,
      moyenne_generale_bulletin: b.moyenneGeneraleBulletin, moyenne_calculee: moyenneCalculee(b),
      nb_matieres: b.matieres.length, nb_matieres_notees: b.matieres.filter(m => m.moyEleve != null).length,
      nb_sous_10: b.matieres.filter(m => m.moyEleve != null && m.moyEleve < 10).length,
      position_moyenne: (() => { const v = b.matieres.map(m => m.position).filter(v => v != null); return v.length ? arrondi(v.reduce((s, x) => s + x, 0) / v.length) : null; })(),
      demi_journees_absence: b.demiJournees, non_justifiees: b.nonJustifiees, retards: b.retards,
      mention: b.mention, orientation: b.orientation, avis_conseil: b.avis, avis_cite_prenom: b.avisCitePrenom ? 1 : 0,
    }));
  }

  function tableauCompetences(donnees) {
    const l = [];
    for (const b of donnees) for (const m of b.matieres) for (const c of m.competences)
      l.push({ eleve: b.eleve, genre_eleve: b.genre, classe: b.classe, periode: b.periode, matiere: m.matiere, profs: m.profs.join(','), competence: c.libelle, position: c.position });
    return l;
  }

  // ---------------------------------------------------------------- statistiques
  const moy = v => v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
  const variance = v => { const m = moy(v); return v.length > 1 ? v.reduce((a, b) => a + (b - m) ** 2, 0) / (v.length - 1) : null; };
  const mediane = v => { if (!v.length) return null; const s = [...v].sort((a, b) => a - b); const k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };

  // Fonction bêta incomplète régularisée (Numerical Recipes), pour la loi de Student.
  function lnGamma(z) {
    const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    let x = z, y = z, t = x + 5.5; t -= (x + 0.5) * Math.log(t);
    let s = 1.000000000190015; for (const ci of c) s += ci / ++y;
    return -t + Math.log(2.5066282746310005 * s / x);
  }
  function betacf(a, b, x) {
    let qab = a + b, qap = a + 1, qam = a - 1, c = 1, d = 1 - qab * x / qap;
    if (Math.abs(d) < 1e-30) d = 1e-30; d = 1 / d; let h = d;
    for (let m = 1; m <= 200; m++) {
      const m2 = 2 * m;
      let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
      d = 1 + aa * d; if (Math.abs(d) < 1e-30) d = 1e-30; c = 1 + aa / c; if (Math.abs(c) < 1e-30) c = 1e-30; d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
      d = 1 + aa * d; if (Math.abs(d) < 1e-30) d = 1e-30; c = 1 + aa / c; if (Math.abs(c) < 1e-30) c = 1e-30; d = 1 / d;
      const del = d * c; h *= del; if (Math.abs(del - 1) < 3e-12) break;
    }
    return h;
  }
  function betai(a, b, x) {
    if (x <= 0) return 0; if (x >= 1) return 1;
    const bt = Math.exp(lnGamma(a + b) - lnGamma(a) - lnGamma(b) + a * Math.log(x) + b * Math.log(1 - x));
    return x < (a + 1) / (a + b + 2) ? bt * betacf(a, b, x) / a : 1 - bt * betacf(b, a, 1 - x) / b;
  }
  // Test de Welch (moyennes de deux groupes, variances différentes) : p bilatéral.
  function welch(v1, v2) {
    if (v1.length < 2 || v2.length < 2) return null;
    const s1 = variance(v1) / v1.length, s2 = variance(v2) / v2.length;
    if (s1 + s2 === 0) return { t: 0, ddl: v1.length + v2.length - 2, p: 1 };
    const t = (moy(v1) - moy(v2)) / Math.sqrt(s1 + s2);
    const ddl = (s1 + s2) ** 2 / (s1 ** 2 / (v1.length - 1) + s2 ** 2 / (v2.length - 1));
    return { t, ddl, p: betai(ddl / 2, 0.5, ddl / (ddl + t * t)) };
  }
  // Écart standardisé (d de Cohen) : 0,2 petit, 0,5 moyen, 0,8 grand.
  function cohenD(v1, v2) {
    if (v1.length < 2 || v2.length < 2) return null;
    const sp = Math.sqrt(((v1.length - 1) * variance(v1) + (v2.length - 1) * variance(v2)) / (v1.length + v2.length - 2));
    return sp > 0 ? (moy(v1) - moy(v2)) / sp : null;
  }

  // Compare filles et garçons pour une valeur, groupé par une clé (matière, prof…).
  function comparerFG(lignes, cleGroupe, valeur, effectifMin = 5) {
    const groupes = new Map();
    for (const l of lignes) {
      const v = valeur(l);
      if (v == null || !Number.isFinite(v) || (l.genre_eleve !== 'F' && l.genre_eleve !== 'G')) continue;
      for (const k of [].concat(cleGroupe(l))) {
        if (!k) continue;
        const g = groupes.get(k) || { cle: k, F: [], G: [] };
        g[l.genre_eleve].push(v); groupes.set(k, g);
      }
    }
    return [...groupes.values()].map(g => {
      const w = welch(g.F, g.G);
      return { cle: g.cle, nF: g.F.length, nG: g.G.length, moyF: arrondi(moy(g.F)), moyG: arrondi(moy(g.G)),
        medF: arrondi(mediane(g.F)), medG: arrondi(mediane(g.G)),
        ecart: g.F.length && g.G.length ? arrondi(moy(g.F) - moy(g.G)) : null,
        d: arrondi(cohenD(g.F, g.G)), p: w ? arrondi(w.p, 3) : null,
        fiable: g.F.length >= effectifMin && g.G.length >= effectifMin };
    }).sort((a, b) => String(a.cle).localeCompare(String(b.cle), 'fr'));
  }

  // Fréquence des catégories de mots selon le genre (et selon une tranche de moyenne).
  function lexiqueParGenre(lignesNotes, tranche) {
    const res = {};
    for (const l of lignesNotes) {
      if (!l.appreciation || (l.genre_eleve !== 'F' && l.genre_eleve !== 'G')) continue;
      if (tranche && !tranche(l)) continue;
      const g = res[l.genre_eleve] = res[l.genre_eleve] || { n: 0, mots: 0, tu: 0, prenom: 0, ...Object.fromEntries(Object.keys(CATEGORIES).map(k => [k, 0])) };
      g.n++; g.mots += l.nb_mots; g.tu += l.tutoiement; g.prenom += l.cite_prenom;
      for (const k of Object.keys(CATEGORIES)) if (l['mots_' + k] > 0) g[k]++;
    }
    return res;
  }

  // Mots les plus fréquents des appréciations, par genre (mots de 4 lettres ou plus, hors outils).
  const VIDES = new Set('avec dans pour plus mais tout tous toute toutes sont cette celle ceux elle elles nous vous votre vos leur leurs etre avoir fait faire bien tres trop peut doit encore aussi ainsi alors donc comme sans sous entre lors dont quel quelle quels quelles meme memes autre autres trimestre trimestres semestre ensemble resultats resultat eleve eleves classe cours notes note travail'.split(' '));
  function motsFrequents(lignesNotes, genre, n = 25) {
    const c = new Map();
    for (const l of lignesNotes) {
      if (l.genre_eleve !== genre || !l.appreciation) continue;
      for (const w of sansAccents(l.appreciation).toLowerCase().match(/[a-z]{4,}/g) || []) if (!VIDES.has(w)) c.set(w, (c.get(w) || 0) + 1);
    }
    return [...c.entries()].sort((a, b) => b[1] - a[1]).slice(0, n);
  }

  // ---------------------------------------------------------------- spécificités (sans liste a priori)
  // Mots outils exclus de l'analyse des spécificités (articles, pronoms, prépositions, auxiliaires).
  const OUTILS = new Set(('le la les l un une des du de d au aux a à et ou mais donc or ni car que qu qui quoi dont où ce cet cette ces ' +
    'se s sa son ses leur leurs il elle ils elles on nous vous je j tu te t toi me m moi lui y en ne n pas plus moins très tres trop ' +
    'est sont été etre être avoir a ai as avons avez ont fait faire peut doit pour par sur sous dans avec sans entre vers chez ' +
    'comme si aussi ainsi encore bien tout tous toute toutes votre vos ton ta tes mon ma mes notre nos même cela ça ceci').split(' '));
  // ---------------------------------------------------------------- mots et négations
  // Découpe une appréciation en mots (minuscules, élisions retirées, codes E1/P3/[NOM] exclus), avec leur
  // position dans le texte et un drapeau « nié » : le mot est sous une négation (« n'est pas sérieux »,
  // « ne participe pas », « manque de rigueur », « sans difficulté », « peu investie », « aucun effort »).
  // Règles fixes, sans IA :
  // - « ne … pas / plus / jamais / guère / point / rien / aucun » : sont niés les mots pleins placés entre
  //   « ne » et l'adverbe (« ne participe pas ») ; s'il n'y en a pas (« n'est pas »), le premier mot plein
  //   qui suit, en sautant assez, suffisamment, très, de… (« n'est pas assez sérieuse ») ;
  // - « pas », « jamais », « aucun », « sans », « peu » (pas « un peu »), « ni », « insuffisamment »,
  //   « manque de » : le premier mot plein qui suit ;
  // - pas de négation dans « non seulement », « pas seulement », « pas que », « pas uniquement » ;
  //   « plus » sans « ne » est un comparatif (« plus sérieux »), pas une négation ;
  // - la portée s'arrête à la ponctuation. Le concordancier permet de vérifier chaque cas.
  const ELISIONS = new Set(['l', 's', 'd', 'j', 'm', 'n', 't', 'c', 'qu', 'jusqu', 'lorsqu', 'puisqu', 'quoiqu']);
  const APRES_NE = new Set(['pas', 'plus', 'jamais', 'guere', 'point', 'rien', 'aucun', 'aucune', 'nullement', 'ni', 'personne']);
  const DE = new Set(['de', 'du', 'des']);
  const MANQUE = new Set(['manque', 'manques', 'manquent', 'manquez', 'manquons', 'manquait', 'manquaient', 'manquer', 'manquera', 'manque', 'manquant']);
  // mots que Lexique range aussi parmi les adverbes (« au dépourvu », « bien sûr ») mais qui portent le sens ici
  const TOUJOURS_PLEIN = new Set(['depourvu', 'depourvue', 'depourvus', 'depourvues', 'denue', 'denuee', 'denues', 'denuees', 'sûr', 'sûre', 'sûrs', 'sûres']);
  // verbes d'état qui laissent passer la négation (« ne se montre pas respectueuse ») ; adjectifs placés avant le nom
  const COPULES = new Set(['montre', 'montres', 'montrez', 'montrent', 'montrer', 'montre', 'revele', 'revelent', 'avere', 'averent', 'semble', 'semblent', 'parait', 'paraissent', 'reste', 'restent', 'devient', 'deviennent']);
  const ADJ_AVANT = new Set(['reel', 'reelle', 'reels', 'reelles', 'vrai', 'vraie', 'vrais', 'vraies', 'veritable', 'veritables', 'grand', 'grande', 'grands', 'grandes', 'reelle', 'quelconque', 'total', 'totale', 'franc', 'franche', 'bon', 'bonne', 'meilleur', 'meilleure']);
  const NEGATEURS = new Set(['aucun', 'aucune', 'rien', 'personne', 'nul', 'nulle', 'moindre']);
  const CESSER = new Set(['cesse', 'cesses', 'cessent', 'cessez', 'cessait', 'cessera']);
  const SEULS = new Set(['pas', 'jamais', 'aucun', 'aucune', 'sans', 'peu', 'ni', 'insuffisamment', 'nullement']);
  const SAUTES = new Set('assez suffisamment trop tres toujours encore vraiment bien tout du de d des la le les l un une son sa ses leur leurs ce cet cette ces a au aux en y se s sur pour par preuve faire fait est es suis sommes etes as ai avons avez ont etais etait etiez etions etaient soit sois soyez soient serait sera avait avais aviez avaient aurait ait ayez aie ayons etre ete sont etait vos votre ton ta tes'.split(' '));
  // Mots sautés par la portée d'une négation (« il ne faut pas avoir peur », « sans vous laisser distraire ») :
  // pronoms, verbes modaux et semi-auxiliaires, auxiliaires, adverbes (dictionnaire Lexique ; listes de repli).
  const PRONOMS = new Set('je j me m moi te t toi se s soi il ils elle elles lui leur eux nous vous on y en'.split(' '));
  const MODAUX_REPLI = new Set(('faut falloir fallait faudra faudrait doit dois doivent devez devons devrait devraient devra devoir ' +
    'peut peux peuvent pouvez pouvons pourra pourrait pourraient pouvoir sait sais savent savez savoir laisse laisser laissez ' +
    'laissent faire fait faites font fera va vas vont allez aller veut veux veulent voulez vouloir').split(' '));
  const INTENSIFS = new Set('assez suffisamment trop tres toujours encore vraiment tout si aussi plus moins autant tellement'.split(' '));

  // ---------------------------------------------------------------- dictionnaire Lexique 3.83 (CC BY-SA 4.0)
  // Décodé à la première utilisation (src/lexique.js, format dans outils/lexique.py) : forme -> { n: nature
  // (A adjectif, N nom, V verbe, D adverbe, X auxiliaire, P pronom, O autre), m: marques, b: forme de base }.
  let LEX = null;
  function lexique(w) {
    if (LEX === null) {
      LEX = new Map();
      let src = typeof LEXIQUE_FR !== 'undefined' ? LEXIQUE_FR : null;
      if (!src && typeof require === 'function') { try { src = require('./lexique.js').LEXIQUE_FR; } catch { src = null; } }
      if (src) {
        let prec = '';
        for (const e of src.split('|')) {
          const k = e.charCodeAt(0) - 48, t = e.indexOf('~');
          const forme = prec.slice(0, k) + e.slice(1, t);
          const info = e.slice(t + 1), eg = info.indexOf('=');
          const tags = eg < 0 ? info : info.slice(0, eg);
          const b = eg < 0 ? null : forme.slice(0, forme.length - (info.charCodeAt(eg + 1) - 48)) + info.slice(eg + 2);
          LEX.set(forme, { n: tags[0], m: tags.slice(1), b });
          prec = forme;
        }
      }
    }
    return LEX.get(w) || null;
  }
  const lexiqueCharge = () => (lexique(''), LEX.size > 0);

  function jetons(texte) {
    const src = String(texte || '').toLowerCase().replace(/’/g, "'");
    const brut = [];
    const re = /\[\p{L}+\]|[\p{L}\p{N}][\p{L}\p{N}-]*|[.,;:!?()«»"]/gu;
    let m;
    while ((m = re.exec(src))) {
      const h = /^(.+)-(vous|toi|nous|moi|le|la|les|lui|leur|en|y)$/u.exec(m[0]);
      if (h && !/-t$/.test(h[1])) { brut.push({ w: h[1], debut: m.index, fin: m.index + h[1].length }); brut.push({ w: h[2], debut: m.index + h[1].length + 1, fin: m.index + m[0].length }); }
      else brut.push({ w: m[0], debut: m.index, fin: m.index + m[0].length });
    }
    const res = [];
    let elide = '', apresCode = false;                                        // mot élidé juste avant : « manque d'attention », « n'a plus qu'à »
    for (const j of brut) {
      if (/^[.,;:!?()«»"]$/.test(j.w)) { res.push({ ...j, ponct: true }); elide = ''; continue; }
      if (src[j.fin] === "'" && ELISIONS.has(j.w)) { if (j.w === 'n') res.push({ ...j, w: 'ne', elision: true }); elide = j.w; continue; }
      if (/^\[|\d/.test(j.w)) { apresCode = true; continue; }   // [NOM], codes E1/P3, nombres
      res.push({ ...j, ...(elide === 'd' ? { apresD: true } : elide === 'qu' ? { apresQu: true } : elide === 'l' ? { apresL: true } : {}), ...(apresCode ? { apresCode: true } : {}) }); elide = ''; apresCode = false;
    }
    // négations : chaque mot nié reçoit « regle », la règle appliquée (affichée dans « d'où ça vient ? »)
    const nature = j => lexique(j.w);
    const modal = j => { const e = nature(j); return e ? e.m.includes('m') : MODAUX_REPLI.has(sansAccents(j.w)); };
    const pronom = j => PRONOMS.has(sansAccents(j.w)) || !!(nature(j) && nature(j).m.includes('p'));
    const adverbe = j => !!(nature(j) && nature(j).m.includes('d'));
    const auxiliaire = j => !!(nature(j) && nature(j).n === 'X');
    const plein = j => !j.ponct && !j.saute && !COPULES.has(sansAccents(j.w)) && !/-(t-)?(il|elle|on|ils|elles)$/.test(j.w) && (TOUJOURS_PLEIN.has(sansAccents(j.w)) || TOUJOURS_PLEIN.has(j.w) || !OUTILS.has(j.w) && !NEGATEURS.has(sansAccents(j.w)) && !SAUTES.has(sansAccents(j.w)) && !pronom(j) && !modal(j) && !adverbe(j) && !auxiliaire(j));
    const secours = j => !j.ponct && (modal(j) || (adverbe(j) && !INTENSIFS.has(sansAccents(j.w))));
    const sautes = l => { const s = l.filter(x => !x.ponct && (modal(x) || PRONOMS.has(sansAccents(x.w)))).map(x => x.w); return s.length ? ` ; sautés : ${s.join(', ')}` : ''; };
    const marquer = (x, regle) => { x.nie = true; x.regle = regle; };
    // « de X et de Y », « de X et d'Y » : la négation s'étend au second nom
    const etendre = (k0, regle) => {
      let k = res.findIndex((x, n) => n >= k0 && x.nie);
      while (k >= 0 && res[k + 1] && sansAccents(res[k + 1].w) === 'et' && res[k + 2] && !res[k + 2].ponct) {
        const d = DE.has(sansAccents(res[k + 2].w)) ? k + 3 : res[k + 2].apresD ? k + 2 : -1;
        if (d < 0 || !res[d] || !plein(res[d])) break;
        marquer(res[d], regle + ' (coordonné par « et »)'); k = d;
      }
    };
    // premier mot plein après la position i ; à défaut, le premier modal ou adverbe non intensif
    const nier = (i, regle) => {
      let sec = null;
      for (let k = i; k < res.length && !res[k].ponct; k++) {
        if (plein(res[k])) {
          const x = ADJ_AVANT.has(sansAccents(res[k].w)) && res[k + 1] && plein(res[k + 1]) ? res[k + 1] : res[k];
          marquer(x, regle + sautes(res.slice(i, k))); return true; }
        if (!sec && secours(res[k])) sec = res[k];
      }
      if (sec) marquer(sec, regle.replace(/ \(premier mot plein après[^)]*\)/, '') + ' (aucun mot plein après : adverbe ou verbe sauté gardé)');
      return !!sec;
    };
    for (let i = 0; i < res.length; i++) {             // « pas une fois », « quelque peu », « plus que jamais », « peu après »
      const a = res[i].w, b = res[i + 1] && res[i + 1].w, c = res[i + 2] && res[i + 2].w;
      if (a === 'pas' && b === 'une' && c === 'fois') { res[i + 1].saute = res[i + 2].saute = true; }
      if (a === 'quelque' && b === 'peu') res[i + 1].locution = true;
      if (a === 'que' && b === 'jamais') res[i + 1].locution = true;
      if (a === 'peu' && ['après', 'avant'].includes(b)) res[i].locution = true;
    }
    let ne = -1, debutClause = 0;
    for (let i = 0; i < res.length; i++) {
      const j = res[i], w = sansAccents(j.w), suiv = res[i + 1] ? sansAccents(res[i + 1].w) : '';
      if (j.ponct) { ne = -1; debutClause = i + 1; continue; }
      if (j.locution) continue;
      if (w === 'ne') {
        // sujet négatif : « Rien n'est perdu », « Personne ne peut travailler à ta place »
        const prec = res[i - 1] ? sansAccents(res[i - 1].w) : '';
        if (res[debutClause] && sansAccents(res[debutClause].w) === 'ni') {
          res.slice(debutClause, i).forEach(x => { if (x.nie) { x.nie = false; x.regle = undefined; } }); res.slice(debutClause, i).forEach(x => { x.niVu = true; });
          nier(i + 1, '« ni … ni … ne » (sujets négatifs)'); ne = -1; continue; }
        const aucunAvant = res.slice(Math.max(0, i - 6), i).findIndex(x => ['aucun', 'aucune', 'nul', 'nulle'].includes(sansAccents(x.w)));
        const ka = Math.max(0, i - 6) + aucunAvant, avantA = res[ka - 1];
        if (aucunAvant >= 0 && !res.slice(ka, i).some(x => x.ponct) && (!avantA || avantA.ponct || ['et', 'mais', 'toujours', 'encore'].includes(sansAccents(avantA.w)) || /^e\d/.test(avantA.w))) { res.slice(ka + 1, i).forEach(x => { if (x.nie) { x.nie = false; x.regle = undefined; } }); nier(i + 1, '« aucun … ne » (sujet négatif)'); ne = -1; continue; }
        if (['rien', 'personne', 'nul', 'aucun', 'aucune'].includes(prec)) { nier(i + 1, `« ${res[i - 1].w} ne » (sujet négatif)`); ne = -1; continue; }
        ne = i; continue;
      }
      // locutions sans négation : « sans cesse », « sans arrêt », « pas à pas », « à peu près », « si jamais »,
      // « pas » nom (« le pas chassé », « les pas de base »)
      if (w === 'sans' && ['cesse', 'arret', 'relache', 'doute', 'faute', 'conteste', 'detour', 'encombre'].includes(suiv)) { i++; continue; }
      if (w === 'pas' && suiv === 'a' && res[i + 2] && res[i + 2].w === 'pas') { i += 2; continue; }
      if (w === 'peu' && res[i - 1] && ['à', 'a'].includes(res[i - 1].w) && suiv === 'pres') { i++; continue; }
      if (w === 'peu' && res[i - 1] && ['depuis', 'avant', 'sous', 'pour'].includes(res[i - 1].w)) continue;
      if (w === 'jamais' && res[i - 1] && res[i - 1].w === 'si') continue;
      if (w === 'pas' && ne < 0 && res[i - 1] && ['le', 'les', 'un', 'des', 'du', 'au', 'aux', 'ce', 'ces', 'premier', 'premiers', 'faux', 'petits', 'grands', 'bons', 'mauvais'].includes(res[i - 1].w)) continue;
      if (ne >= 0 && (j.apresQu || w === 'que')) ne = -1;
      if (ne >= 0 && CESSER.has(w) && !APRES_NE.has(suiv)) { marquer(j, '« ne cesser » sans « pas »'); ne = -1; continue; }
      if (w === 'non' && suiv === 'seulement') continue;
      if (w === 'non' && res[i + 1] && !res[i + 1].ponct) { nier(i + 1, '« non »'); continue; }    // « non rendu », « non négligeable »
      if (w === 'loin' && res[i + 1] && res[i + 1].apresD) { nier(i + 1, "« loin d'être »"); continue; }
      if (w === 'faute' && (suiv === 'de' || (res[i + 1] && res[i + 1].apresD))) { nier(suiv === 'de' ? i + 2 : i + 1, '« faute de »'); continue; }
      if (w === 'rien' && suiv === 'a' && ne < 0) { nier(i + 2, '« rien à »'); continue; }
      if (w === 'pas' && suiv === 'mal' && ne < 0) { i++; continue; }                               // « pas mal » : positif
      if (ne >= 0 && APRES_NE.has(w)) {
        const entreQ = res.slice(ne + 1, i);
        if ((suiv === 'que' || (res[i + 1] && res[i + 1].apresQu)) && entreQ.some(x => /^dout/.test(sansAccents(x.w)))) { entreQ.filter(x => /^dout/.test(sansAccents(x.w))).forEach(x => marquer(x, '« ne douter pas que »')); ne = -1; continue; }
        if ((suiv === 'que' || (res[i + 1] && res[i + 1].apresQu)) && entreQ.some(x => /^(faut|faudr|veu|voudr)/.test(sansAccents(x.w)))) {
          const v = res.find((x, n) => n > i && plein(x) && nature(x) && nature(x).n === 'V') || res.find((x, n) => n > i && plein(x));
          if (v && !res.slice(i, res.indexOf(v)).some(x => x.ponct)) marquer(v, '« il ne faut pas que » (verbe de la subordonnée)'); ne = -1; continue; }
        if (w === 'pas' && ['seulement', 'que', 'uniquement'].includes(suiv)) { ne = -1; continue; }
        if (res[i + 1] && res[i + 1].apresQu) { ne = -1; continue; }                     // « n'a plus qu'à confirmer » : restriction
        if (res.slice(ne + 1, i).some(x => sansAccents(x.w) === 'agit')) { ne = -1; continue; }   // « il ne s'agit pas de… »
        // « ne montre aucun effort », « ne fait pas de progrès », « ne montre ni intérêt ni motivation » :
        // la négation porte sur le nom qui suit, pas sur le verbe
        let kd = i + 1;                                   // « pas encore assez de questions »
        while (res[kd] && !res[kd].ponct && (INTENSIFS.has(sansAccents(res[kd].w)) || res[kd].w === 'beaucoup') && kd - i <= 3) kd++;
        if (['pas', 'plus', 'jamais', 'guere', 'point'].includes(w) && !res.slice(ne + 1, i).some(x => ['est', 'sont', 'es', 'etait', 'sera'].includes(sansAccents(x.w))) && res[kd] && res[kd + 1] && plein(res[kd]) && !MANQUE.has(sansAccents(res[kd].w)) && nature(res[kd]) && nature(res[kd]).n === 'V' && !res.slice(ne + 1, i).some(plein) && (res[kd + 1].w === 'de' || res[kd + 1].apresD)) kd++;   // « n'a pas fourni d'efforts »
        // le mot après « de » doit être un nom : pas un infinitif (« n'oubliez pas de réviser »), pas un déterminant
        // (« ne doute pas de ses capacités ») ; sinon c'est le verbe qui est nié
        const apresDe = res[kd] && (res[kd].apresD ? res[kd] : res[kd + 1]);
        const nomApresDe = apresDe && !apresDe.ponct && plein(apresDe) && apresDe.w !== 'vue' && !(nature(apresDe) && nature(apresDe).n === 'V' && /(er|ir|re)$/.test(apresDe.w));
        const deNeg = res[kd] && !res[kd].ponct && (res[kd].w === 'de' || res[kd].apresD) && !MANQUE.has(sansAccents(res[kd].w)) && nomApresDe;
        const deSuit = deNeg && !res.slice(ne + 1, i).some(x => MANQUE.has(sansAccents(x.w)))
          || (res[i + 1] && !res[i + 1].ponct && (DE.has(suiv) || res[i + 1].apresD) && !res.slice(ne + 1, i).some(plein));   // seulement si aucun verbe plein entre « ne » et « pas » (« ne fait pas de progrès ») ;
                                                  // « ne vous contentez pas du minimum », « ne manque pas de qualités » : c'est le verbe   // « ne manque pas de qualités » : c'est « manque » qui est nié
        if (w === 'ni' && res[i + 1] && !res[i + 1].ponct && suiv !== 'de' && !res[i + 1].apresD && (suiv === 'ne' || !plein(res[i + 1]) || (nature(res[i + 1]) && nature(res[i + 1]).n === 'O') || ['seul', 'seule', 'seuls', 'seules', 'ensemble'].includes(suiv))) {
          const v = res.slice(ne + 1, i).filter(plein);
          if (v.length) { v.forEach(x => marquer(x, '« ne … ni » (le verbe)')); ne = -1;
            // « tu ne lis ni ne relis » : le second verbe aussi
            for (let k = i; k < res.length && !res[k].ponct; k++) if (sansAccents(res[k].w) === 'ni' && res[k + 1] && res[k + 1].w === 'ne') { const x = res.slice(k + 2).find(plein); if (x) marquer(x, '« ni ne »'); }
            for (let k = i + 1; k < res.length && !res[k].ponct; k++) if (sansAccents(res[k].w) === 'ni') res[k].niVu = true;
            continue; }
        }
        if (w === 'aucun' || w === 'aucune' || w === 'ni' || (['pas', 'plus', 'jamais', 'guere', 'point'].includes(w) && deSuit)) {
          if (nier(deNeg ? (res[kd].apresD ? kd : kd + 1) : i + 1, `ne … ${j.w}${deSuit ? ' de' : ''} (nom qui suit)`)) { ne = -1; continue; }
        }
        const entreTous = res.slice(ne + 1, i), entre = entreTous.filter(plein);
        if (entre.length && i - ne <= 5) entre.forEach(x => marquer(x, `ne … ${j.w} (mot entre « ne » et « ${j.w} »)`));
        else if (!nier(i + 1, `ne … ${j.w} (premier mot plein après « ${j.w} »)` + sautes(entreTous))) {
          const m = entreTous.find(x => modal(x) || auxiliaire(x) === false && secours(x));   // « il ne sait pas »
          if (m) marquer(m, `ne … ${j.w} (aucun mot plein : verbe entre « ne » et « ${j.w} » gardé)`);
        }
        ne = -1; continue;
      }
      if (MANQUE.has(w)) {                                // « manque (encore, parfois…) de rigueur », « manque d'attention »
        if (ne >= 0 || j.nie) continue;                   // « ne manque pas de… », « n'a pas manqué de… » : réglé par « ne … pas »
        let k = i + 1;
        while (res[k] && !res[k].ponct && !res[k].apresD && !DE.has(sansAccents(res[k].w)) && !['plusieurs', 'certains', 'quelques'].includes(sansAccents(res[k].w)) && k - i <= 3 && (adverbe(res[k]) || INTENSIFS.has(sansAccents(res[k].w)) || ['un', 'peu', 'cruellement', 'parfois', 'souvent', 'neanmoins', 'cependant', 'toutefois', 'pourtant', 'quand', 'meme', 'beaucoup', 'vraiment', 'nettement'].includes(sansAccents(res[k].w)))) k++;
        if (res[k] && !res[k].ponct) {
          if (DE.has(sansAccents(res[k].w))) { nier(k + 1, `« ${j.w} de »`); etendre(k + 1, `« ${j.w} de »`); }
          else if (res[k].apresD) { nier(k, `« ${j.w} d' »`); etendre(k, `« ${j.w} d' »`); }
          else if (['plusieurs', 'certains', 'certaines', 'quelques', 'un', 'une', 'deux', 'trois'].includes(sansAccents(res[k].w))) nier(k + 1, `« il ${j.w} … »`);
        }
        continue;
      }
      if (w === 'peu' && (res[i - 1] && sansAccents(res[i - 1].w) === 'un' || suiv === 'a' && res[i + 2] && res[i + 2].w === 'peu' || res[i - 2] && res[i - 2].w === 'peu')) continue;   // « un peu », « peu à peu »
      if (w === 'peu' && (!res[i + 1] || res[i + 1].ponct || ['a', 'en', 'au', 'aux', 'dans', 'pendant', 'lors', 'ce', 'cette', 'et', 'mais', 'pour', 'car', 'ses', 'sa', 'son', 'les', 'le', 'la', 'tes', 'ta', 'ton', 'vos', 'votre', 'leurs', 'depuis', 'durant'].includes(suiv))) {
        let k = i - 1;
        while (k >= 0 && !res[k].ponct && (INTENSIFS.has(sansAccents(res[k].w)) || res[k].w === 'bien')) k--;
        const v = res[k];
        const prep = ['a', 'en', 'au', 'aux', 'dans', 'pendant', 'pour', 'sur', 'avec', 'lors', 'chez', 'depuis'].includes(suiv);
        const apresSujet = v && (!res[k - 1] || res[k - 1].ponct || ['il', 'elle', 'on', 'tu', 'je', 'nous', 'vous', 'ils', 'elles'].includes(res[k - 1].w));
        if (v && !v.ponct && plein(v) && (prep || apresSujet || (nature(v) ? nature(v).n === 'V' : true))) { marquer(v, '« peu » après le verbe'); continue; }
      }
      if (j.niVu) continue;
      if (w === 'sans') {                                 // « sans demander d'aide », « sans prendre de notes » : le nom
        const k = res.findIndex((x, n) => n > i && plein(x)), v = res[k];
        if (v && !res.slice(i + 1, k).some(x => x.ponct) && nature(v) && nature(v).n === 'V' && /(er|ir|re)$/.test(v.w) && res[k + 1]
          && (res[k + 1].w === 'de' ? res[k + 2] && plein(res[k + 2]) : res[k + 1].apresD && plein(res[k + 1]))) {
          marquer(res[k + 1].w === 'de' ? res[k + 2] : res[k + 1], '« sans » + verbe + « de » (le nom)'); continue;
        }
      }
      if (SEULS.has(w) && !(w === 'pas' && ['seulement', 'que', 'uniquement'].includes(suiv))) nier(i + 1, `« ${j.w} »`);
    }
    attentes(res, { plein, nature, sansAccents });
    return res.filter(j => !j.ponct && !j.elision);
  }

  // ---------------------------------------------------------------- attentes (reproches formulés comme une demande)
  // « J'attends plus d'implication », « il faudra plus de rigueur », « doit être plus attentif », « Soyez plus concentrée »,
  // « doit s'investir davantage », « doit mieux s'organiser », « doit gagner en autonomie », « l'expression est à améliorer ».
  // Le mot visé reçoit attente = true et regleAttente ; il est compté comme un reproche (famille contraire) dans les familles.
  const MARQUES_ATTENTE = /^(attends|attend|attendrais|attendrait|attendrions|attendons|attendait|attendrait|faut|faudra|faudrait|falloir|doit|dois|devra|devras|devrait|devrais|devriez|devrez|devez|devons|devront|devraient|souhaitable|souhaite|souhaitons|souhaiterais|souhaiterait|necessaire|necessaires|indispensable|conviendrait|convient|conviendra|gagnerait|gagnerais|gagneriez|pourrait|pourrais|pourriez|pourra|pourras|pourrez|serait|seraient|attendu|attendue|attendus|attendues|exige|exigee|requis|requise|bienvenu|bienvenue|bienvenus|bienvenues|appreciable|appreciables|permettrait|permettra|permettraient|aiderait|aidera|utile|utiles|profitable|benefique|encourager|encourage|encourageons|inviter|invite|invitons|conseille|conseiller|conseillons|recommande|recommandons|essayez|essayer|aimerais|aimerait|aimerions|hesite|hesitez|voudrais|voudrait|voudrions|tache|tachez|apprendre|apprends|apprenez|veiller|veillez|veille)$/;
  const VERBES_AMELIORER = /^(ameliorer|renforcer|consolider|approfondir|travailler|retravailler|revoir|developper|enrichir|affiner|soigner|perfectionner|corriger|accentuer|intensifier|preciser|structurer|accroitre|augmenter|etoffer|fortifier|elargir|diversifier|muscler|densifier|asseoir|stabiliser|construire|acquerir)$/;
  function attentes(res, { plein, nature, sansAccents: sa }) {
    const marquer = (x, regle) => { if (x && !x.nie && !x.ponct) { x.attente = true; x.regleAttente = regle; } };
    const estNom = x => x && plein(x) && (!nature(x) || nature(x).n === 'N');
    const sujetAvant = (cl, ws, m) => {           // m : dernier indice avant le verbe ; nom précédé d'un déterminant, ou en tête
      let nom = null;
      for (let q = m; q >= 0 && !cl[q].ponct && (plein(cl[q]) || ['de', 'du', 'des', 'd', 'en', 'soi', 'la', 'le', 'les', 'l', 'a', 'au', 'aux', 'son', 'sa', 'ses', 'votre', 'vos', 'ton', 'ta', 'tes', 'leur', 'leurs', 'un', 'une', 'cette', 'ce', 'ces'].includes(ws[q])); q--)
        if (plein(cl[q]) && !/^(neanmoins|cependant|toutefois|mais|donc|pourtant|alors|enfin|bilan|ensemble)$/.test(ws[q]) && (q === 0 || /^(votre|vos|son|sa|ses|ton|ta|tes|leur|leurs|la|le|les|l|une|un|des|cette|ce|ces)$/.test(ws[q - 1] || '') || cl[q].apresL) && ws[q - 1] !== 'sans') nom = cl[q];
      return nom;
    };
    const etendre = (cl, x, regle) => {           // « plus de rapidité et de sobriété »
      let k = cl.indexOf(x);
      while (k >= 0 && cl[k + 1] && sa(cl[k + 1].w) === 'et' && cl[k + 2]) {
        const d = ['de', 'du', 'des'].includes(sa(cl[k + 2].w)) ? k + 3 : cl[k + 2].apresD ? k + 2 : -1;
        if (d < 0 || !cl[d] || !plein(cl[d])) break;
        marquer(cl[d], regle + ' (coordonné par « et »)'); k = d;
      }
    };
    // découpe en propositions
    const clauses = []; let c = [];
    for (const j of res) { if (j.ponct && /[.;:!?(),]/.test(j.w)) { if (c.length) clauses.push(c); c = []; } else c.push(j); }
    if (c.length) clauses.push(c);
    for (const cl of clauses) {
      const ws = cl.map(x => x.ponct ? x.w : sa(x.w));
      const i0 = cl.findIndex(x => !/^(mais|toutefois|cependant|neanmoins|donc|alors|et|puis|enfin|pourtant|revanche|en|desormais|maintenant|surtout|aussi)$/.test(sa(x.w)));
      const c0 = cl[i0] || cl[0], w0 = c0 ? sa(c0.w) : '';
      const imperatif = cl.length && c0 && !c0.ponct && (/^(soyez|sois|soyons|montrez|montrons|faites|travaillez|participez|impliquez|investissez|soignez|concentrez|appliquez|essayez|tachez|cherchez|pensez|veillez)$/.test(w0) || !c0.apresCode && i0 === cl.indexOf(c0) && nature(c0) && nature(c0).n === 'V' && !/(er|ir|re)$/.test(w0) && (/(ez|ons)$/.test(w0) || /e$/.test(w0)) || cl.some(x => /^(soyez|sois)$/.test(sa(x.w))));
      const gerondif = ws.some((w, k) => w === 'en' && ws[k + 1] === 'etant');
      const contexte = imperatif || gerondif || cl.slice(0, 2).some(x => x.apresQu) || ws.some(w => MARQUES_ATTENTE.test(w));
      for (let k = 0; k < cl.length; k++) {
        const w = ws[k], prec = ws[k - 1] || '', suiv = ws[k + 1] || '';
        if (cl[k].ponct || cl[k].nie) continue;
        // « gagner en autonomie », « progresser en orthographe » (avec un verbe d'attente)
        if (/^gagn/.test(w) && suiv === 'en' && (contexte || /^gagner/.test(w) || /^gagn(ez|ons)$/.test(w)) && !(cl[k - 1] && /^(a|as|avez|ont|avons|avait|avaient|aviez|avais|ai)$/.test(cl[k - 1].w))) { marquer(cl.slice(k + 2).find(plein), `« ${cl[k].w} en »`); continue; }
        if (contexte && /^progress/.test(w)) { let e = k + 1; while (cl[e] && /^(encore|davantage|nettement|beaucoup|vraiment)$/.test(ws[e])) e++;
          if (ws[e] === 'en' && estNom(cl[e + 1])) { marquer(cl[e + 1], `« ${cl[k].w} en » (attente)`); continue; } }
        if (contexte && /^progres$/.test(w) && ws[k - 1] === 'des' && suiv === 'en' && estNom(cl[k + 2])) { marquer(cl[k + 2], '« faire des progrès en » (attente)'); continue; }
        if (/^progres$/.test(w) && [ws[k + 1], ws[k + 2]].some(x => /^(attendus?|souhaites?|necessaires?|esperes?|indispensables?)$/.test(x || ''))) {
          const e = ws.indexOf('en', k); if (e > k && estNom(cl[e + 1])) { marquer(cl[e + 1], '« des progrès sont attendus en »'); continue; } }
        // « l'organisation doit être améliorée », « l'articulation doit progresser »
        if (/^(ameliore|amelioree|ameliores|amelioreees|amelioreees|renforce|renforcee|renforces|renforcees|consolide|consolidee|consolides|consolidees|approfondi|approfondie|approfondis|approfondies|retravaille|retravaillee|developpe|developpee|soigne|soignee|soignes|soignees|revu|revue|revus|revues|travaille|travaillee|travailles|travaillees)$/.test(w)
            && ws[k - 1] === 'etre' && /^(doit|doivent|devra|devront|devrait|devraient|meriterait|merite|gagnerait)$/.test(ws[k - 2] || '')) {
          const nom = sujetAvant(cl, ws, k - 3); if (nom) { marquer(nom, `« doit être ${cl[k].w} »`); continue; } }
        if (w === 'progresser' && /^(doit|doivent|devra|devront|devrait|devraient)$/.test(prec) && !(cl[k + 1] && plein(cl[k + 1]))) {
          let e = k + 1; while (cl[e] && /^(encore|davantage|nettement|beaucoup|vraiment)$/.test(ws[e])) e++;
          if (ws[e] !== 'en') { const nom = sujetAvant(cl, ws, k - 2); if (nom) { marquer(nom, '« doit progresser »'); continue; } } }
        // « l'expression écrite est à améliorer », « des bases à consolider »
        if (w === 'a' && cl[k].w === 'à' && VERBES_AMELIORER.test(suiv)) {
          let m = k - 1;
          while (m >= 0 && /^(est|sont|reste|restent|demeure|demeurent|encore|toujours|tout|aussi|egalement)$/.test(ws[m])) m--;
          const nom = sujetAvant(cl, ws, m);
          if (nom) marquer(nom, `« à ${cl[k + 1].w} »`);
          continue;
        }
        const enTete = cl.slice(0, k).every(x => ['encore', 'un', 'peu', 'bien', 'beaucoup', 'nettement', 'toujours'].includes(sa(x.w)));
        if (!contexte && !(enTete && (w === 'plus' || w === 'davantage') && cl[k + 1] && (suiv === 'de' || cl[k + 1].apresD))) continue;
        if (w !== 'plus' && w !== 'davantage' && w !== 'mieux') continue;
        // exclusions : « de plus en plus », « plus que », « le plus », « en plus », « non plus », « ne … plus », « plus tard »
        if (w === 'plus' && (prec === 'de' && suiv === 'en' || prec === 'en' && ws[k - 2] === 'plus' || ['le', 'la', 'les', 'en', 'non', 'au', 'du'].includes(prec)
          || ['que', 'qu', 'tard', 'tot', 'loin', 'haut', 'jamais'].includes(suiv) || cl[k].apresQu || (cl[k + 1] && cl[k + 1].apresQu))) continue;
        const iNe = cl.slice(0, k).map(x => x.w === 'ne').lastIndexOf(true);
        if (w === 'plus' && iNe >= 0 && !cl.slice(iNe + 1, k).some(x => /^(pas|jamais|rien|point|guere|personne)$/.test(sa(x.w)))) continue;
        if (['que', 'qu', 'depuis'].includes(suiv) || (cl[k + 1] && cl[k + 1].apresQu)) continue;
        // « plus de N », « davantage d'N »
        if (cl[k + 1] && (suiv === 'de' || cl[k + 1].apresD)) { const x = cl.slice(cl[k + 1].apresD ? k + 1 : k + 2).find(plein); marquer(x, `« ${cl[k].w} de » (attente)`); etendre(cl, x, `« ${cl[k].w} de » (attente)`); continue; }
        // « se mobiliser davantage au prochain trimestre », « chercher davantage à l'oral » : le verbe d'avant
        const vAvant = cl.slice(0, k).reverse().find(x => plein(x));
        const finOuPrep = !cl[k + 1] || cl[k + 1].apresL || /^(a|au|aux|en|dans|pour|lors|ce|cette|ces|sans|et|afin|avec|pendant|durant|avant|apres|des|le|la|les|l|ses|son|sa|vos|votre|tes|ton|ta|leurs?)$/.test(suiv) || /ment$/.test(suiv);
        if (finOuPrep && vAvant && (nature(vAvant) && nature(vAvant).n === 'V' || (imperatif && vAvant === c0)) && cl.indexOf(vAvant) >= k - 3) { marquer(vAvant, `« ${cl[k].w} » après le verbe (attente)`); continue; }
        // « plus attentif », « mieux s'organiser », « plus régulièrement » → mot plein suivant (adverbe en -ment : le verbe d'avant)
        const apres = cl.slice(k + 1).find(x => plein(x) || /ment$/.test(x.w));
        if (apres && !/ment$/.test(apres.w) && cl.indexOf(apres) - k <= 3) { marquer(apres, `« ${cl[k].w} » (attente)`); continue; }
        // « s'investir davantage », « participer plus », « apprendre plus régulièrement » → verbe d'avant
        const avant = cl.slice(0, k).reverse().find(x => plein(x));
        if (avant && nature(avant) && nature(avant).n === 'V') marquer(avant, `« ${cl[k].w} » après le verbe (attente)`);
      }
    }
  }
  const motsDe = texte => jetons(texte).map(j => j.w);
  // Probabilité qu'une loi du khi-deux à 1 degré de liberté dépasse x (p du test).
  function pKhi2un(x) {
    const z = Math.sqrt(Math.max(x, 0) / 2), t = 1 / (1 + 0.3275911 * z);
    const erfc = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-z * z);
    return Math.min(1, Math.max(0, erfc));
  }
  // Pour chaque mot : part des appréciations des filles et des garçons qui le contiennent, et test
  // du rapport de vraisemblance G² (Dunning, 1993) sur le tableau 2×2 (contient / ne contient pas).
  // Renvoie les mots sur-employés pour chaque genre, du plus au moins marqué.
  // ---------------------------------------------------------------- accords (masculin, féminin, pluriel)
  // Les professeurs accordent les adjectifs avec le genre de l'élève (« sérieuse », « sérieux ») :
  // compter ces formes à part ne fait que retrouver le genre de l'élève. On regroupe donc les formes
  // d'un même mot, par des règles de terminaison fixes, guidées par le corpus : une forme n'est
  // rattachée à une autre que si cette autre forme est présente elle aussi (« partie » seul reste tel quel).
  const FEMININ = [['euse', 'eux'], ['euse', 'eur'], ['ive', 'if'], ['ée', 'é'], ['ie', 'i'], ['ue', 'u'], ['ète', 'et'],
    ['ette', 'et'], ['enne', 'en'], ['onne', 'on'], ['ère', 'er'], ['elle', 'el'], ['ale', 'al'], ['e', '']];
  // paires qui ne sont pas le même mot (« la moyenne » n'est pas le féminin de « moyen »)
  const PAS_ACCORD = new Set(['moyenne']);
  const singuliers = w => {
    const r = [];
    if (w.length > 3 && /aux$/.test(w)) r.push(w.slice(0, -3) + 'al');
    if (w.length > 3 && /[sx]$/.test(w)) r.push(w.slice(0, -1));
    return r;
  };
  const masculins = w => PAS_ACCORD.has(w) ? [] : FEMININ.filter(([f]) => w.endsWith(f)).map(([f, m]) => w.slice(0, -f.length) + m).filter(m => m.length >= 3);
  // formes : ensemble des mots du corpus -> Map forme -> forme de base (masculin singulier si présent)
  // Une forme compte comme présente si elle figure dans le corpus, ou son pluriel (« impliqués » atteste
  // « impliqué »). Les formes liées (pluriel -> singulier, féminin -> masculin présent) forment un groupe ;
  // sa forme de base est le masculin singulier s'il y en a un, sinon la forme la plus courte du corpus.
  function regrouperParRegles(formesCorpus, corpusEntier = formesCorpus) {
    const presentes = new Set(corpusEntier);
    for (const w of corpusEntier) for (const s of singuliers(w)) presentes.add(s);
    const parent = new Map();
    const racine = x => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); } return x; };
    const unir = (a, b) => { for (const x of [a, b]) if (!parent.has(x)) parent.set(x, x); parent.set(racine(a), racine(b)); };
    const masc = new Set();
    for (const w of formesCorpus) {
      if (!parent.has(w)) parent.set(w, w);
      for (const s of singuliers(w)) unir(w, s);
      for (const x of [w, ...singuliers(w)]) for (const m of masculins(x)) if (m !== x && presentes.has(m)) { unir(x, m); masc.add(m); }
    }
    const comps = new Map();
    for (const x of parent.keys()) { const r = racine(x); (comps.get(r) || comps.set(r, []).get(r)).push(x); }
    const plusCourte = l => l.sort((a, b) => a.length - b.length || (a < b ? -1 : 1))[0];
    const base = new Map();
    for (const l of comps.values()) {
      const reelles = l.filter(x => formesCorpus.has(x)), m = l.filter(x => masc.has(x));
      const b = m.length ? plusCourte(m.filter(x => formesCorpus.has(x)).length ? m.filter(x => formesCorpus.has(x)) : m) : plusCourte(reelles);
      for (const x of reelles) base.set(x, b);
    }
    return base;
  }
  // Avec le dictionnaire Lexique : la forme de base vient du dictionnaire (lemme des adjectifs et des noms,
  // masculin singulier des participes), même si elle est absente du corpus. Les mots absents du
  // dictionnaire suivent les règles de terminaison ci-dessus, guidées par le corpus. La Map renvoyée
  // porte aussi .sources : forme -> d'où vient le regroupement (affiché dans « d'où ça vient ? »).
  const NATURES = { A: 'adjectif', N: 'nom', V: 'verbe (participe)', D: 'adverbe', X: 'auxiliaire', P: 'pronom', O: 'autre' };
  function regrouperAccords(formesCorpus, { dictionnaire = true } = {}) {
    const connues = new Map(), inconnues = new Set();
    for (const w of formesCorpus) {
      const e = dictionnaire && !PAS_ACCORD.has(w) ? lexique(w) : null;
      if (e) connues.set(w, e); else inconnues.add(w);
    }
    const base = regrouperParRegles(inconnues.size === formesCorpus.size ? formesCorpus : new Set(inconnues), formesCorpus);
    const sources = new Map();
    for (const [w, e] of connues) {
      base.set(w, e.b || w);
      sources.set(w, e.b ? `dictionnaire Lexique : ${NATURES[e.n] || e.n}, forme de base « ${e.b} »` : `dictionnaire Lexique : ${NATURES[e.n] || e.n}, déjà sous sa forme de base`);
    }
    for (const w of inconnues) {
      const b = base.get(w);
      const eb = b !== w ? lexique(b) : null;               // rattachée par règle à une forme du dictionnaire
      if (eb && eb.b) base.set(w, eb.b);
      sources.set(w, base.get(w) !== w ? 'règle de terminaison (mot absent du dictionnaire)' : PAS_ACCORD.has(w) ? 'exception : pas un accord (« la moyenne »)' : 'absent du dictionnaire, aucune règle applicable');
    }
    base.sources = sources;
    return base;
  }
  // Libellé d'un groupe : « sérieux·se », « investi·e », « attentif·ve » ; « difficulté » s'il n'y a que des pluriels.
  function libelleGroupe(b, membres) {
    const fem = membres.filter(w => w !== b && !singuliers(w).includes(b) && !(w.endsWith('s') && w.slice(0, -1) === b));
    if (!fem.length) return b;
    const f = fem.map(w => (/s$/.test(w) && membres.includes(w.slice(0, -1))) ? w.slice(0, -1) : w).sort((x, y) => x.length - y.length)[0].replace(/s$/, '');
    let i = 0;
    while (i < b.length && i < f.length && b[i] === f[i]) i++;
    return f.length > i ? `${b}·${f.slice(i)}` : b;
  }
  // Groupes de formes d'un corpus d'appréciations : Map forme -> { libelle, formes }
  function groupesDeFormes(lignesNotes) {
    const formes = new Set();
    for (const l of lignesNotes) for (const w of motsDe(l.appreciation)) formes.add(w);
    const base = regrouperAccords(formes), membres = new Map();
    for (const [w, b] of base) (membres.get(b) || membres.set(b, []).get(b)).push(w);
    const res = new Map();
    for (const [b, ms] of membres) {
      const g = { libelle: libelleGroupe(b, ms), base: b, formes: ms.sort(), sources: Object.fromEntries(ms.map(w => [w, base.sources.get(w)])) };
      for (const w of ms) res.set(w, g);
    }
    return res;
  }

  // Mots de structure : ils disent le type de bulletin (trimestres ou semestres, collège ou lycée), pas le jugement porté.
  const STRUCTURE = new Set('trimestre semestre annee eleve classe bilan resultat periode'.split(' '));
  const motDeStructure = w => STRUCTURE.has(sansAccents(w).replace(/s$/, ''));
  function specificites(lignesNotes, { min = 3, seuil = 0.05, max = 40, regrouper = true, negations = true } = {}) {
    const N = { F: 0, G: 0 }, c = new Map();
    const groupes = regrouper ? groupesDeFormes(lignesNotes) : null;
    for (const l of lignesNotes) {
      if (!l.appreciation || (l.genre_eleve !== 'F' && l.genre_eleve !== 'G')) continue;
      N[l.genre_eleve]++;
      const vus = new Set();
      for (const j of jetons(l.appreciation)) {
        const w = j.w;
        if (w.length < 3 || OUTILS.has(w)) continue;
        const g = groupes && groupes.get(w);
        if (motDeStructure(w) || (g && motDeStructure(g.base))) continue;
        const nie = negations && !!j.nie;
        const k = (nie ? 'pas ' : '') + (g ? g.libelle : w);
        if (vus.has(k)) continue;
        vus.add(k);
        const e = c.get(k) || { mot: k, formes: g ? g.formes : [w], nie, F: 0, G: 0 };
        e[l.genre_eleve]++; c.set(k, e);
      }
    }
    if (!N.F || !N.G) return { N, F: [], G: [] };
    const xlx = x => x > 0 ? x * Math.log(x) : 0;
    const res = [];
    for (const e of c.values()) {
      if (e.F + e.G < min) continue;
      const a = e.F, b = e.G, cc = N.F - a, d = N.G - b, n = N.F + N.G;
      const g2 = 2 * (xlx(a) + xlx(b) + xlx(cc) + xlx(d) + xlx(n) - xlx(a + b) - xlx(cc + d) - xlx(a + cc) - xlx(b + d));
      res.push({ mot: e.mot, formes: e.formes, nie: e.nie, nF: a, nG: b, partF: a / N.F, partG: b / N.G, g2: arrondi(g2, 2), p: arrondi(pKhi2un(g2), 4) });
    }
    const tri = (x, y) => y.g2 - x.g2;
    return {
      N,
      F: res.filter(r => r.partF > r.partG && r.p < seuil).sort(tri).slice(0, max),
      G: res.filter(r => r.partG > r.partF && r.p < seuil).sort(tri).slice(0, max),
    };
  }

  // ---------------------------------------------------------------- provenance (« d'où ça vient ? »)
  // Toutes les occurrences d'un mot affiché par l'appli, avec la lecture faite par l'outil.
  // cible : { type: 'specificite', mot: 'sérieux·se' | 'pas sérieux·se' } (mêmes clés que specificites),
  //         { type: 'famille', cle } (mots comptés dans la famille, ou repérés par ses racines et comptés ailleurs),
  //         { type: 'frequent', mot } (mot sans accent de « Mots les plus fréquents »).
  // Renvoie { occurrences, appreciations, F, G } ; F et G comptent les appréciations.
  const ancreBulletin = l => 'bulletin-' + [l.eleve, l.periode, l.annee].map(x => sansAccents(String(x || '')).replace(/[^A-Za-z0-9]+/g, '')).join('-');
  function provenance(lignesNotes, cible, { regrouper = true, negations = true, max = 500 } = {}) {
    const groupes = cible.type === 'specificite' && regrouper ? groupesDeFormes(lignesNotes) : null;
    const titre = k => k ? CATEGORIES[k].titre : null;
    const occ = [], vues = new Set();
    for (const l of lignesNotes) {
      const t = l.appreciation || '';
      if (!t) continue;
      const trouves = [];
      if (cible.type === 'famille') {
        for (const x of motsDesFamilles(t)) {
          if (x.famille !== cible.cle && x.compteDans !== cible.cle) continue;
          const lecture = [`racine « ${x.racine} » de la famille « ${titre(x.famille)} »`];
          if (x.nie) lecture.push(`sous une négation (${x.regle})`);
          if (x.attente) lecture.push(`attente, comptée comme un reproche (${x.regle})`);
          lecture.push(x.compteDans ? `compté dans « ${titre(x.compteDans)} »` : 'non compté');
          trouves.push({ debut: x.debut, fin: x.debut + x.mot.length, nie: x.nie, lecture: lecture.join(' ; ') });
        }
      } else {
        for (const j of jetons(t)) {
          let ok;
          if (cible.type === 'frequent') ok = sansAccents(j.w) === cible.mot;
          else {
            const g = groupes && groupes.get(j.w);
            ok = ((negations && j.nie ? 'pas ' : '') + (g ? g.libelle : j.w)) === cible.mot;
          }
          if (!ok) continue;
          const g = groupes && groupes.get(j.w);
          const lecture = [];
          if (cible.type === 'specificite') lecture.push(g && g.formes.length > 1 ? `forme « ${j.w} » du groupe ${g.formes.join(', ')} — ${g.sources[j.w]}` : `forme « ${j.w} »${g ? ' — ' + g.sources[j.w] : ''}`);
          lecture.push(j.nie ? `sous une négation : ${j.regle}` : j.attente ? `attente, comptée comme un reproche : ${j.regleAttente}` : "pas de négation ni d'attente repérée");
          const fam = motsDesFamilles(t).filter(x => x.debut >= j.debut && x.debut < j.fin);
          for (const x of fam) lecture.push(`famille : racine « ${x.racine} » (${titre(x.famille)}) → ${x.compteDans ? 'compté dans « ' + titre(x.compteDans) + ' »' : 'non compté'}`);
          if (!fam.length) lecture.push('dans aucune famille de mots');
          trouves.push({ debut: j.debut, fin: j.fin, nie: !!j.nie, lecture: lecture.join(' ; ') });
        }
      }
      trouves.sort((a, b) => a.debut - b.debut);
      for (const x of trouves) {
        vues.add(l);
        if (occ.length < max) occ.push({ eleve: l.eleve, genre: l.genre_eleve, classe: l.classe, periode: l.periode, annee: l.annee, matiere: l.matiere,
          profs: l.profs, note: l.moyenne_eleve, avant: t.slice(Math.max(0, x.debut - 70), x.debut), mot: t.slice(x.debut, x.fin),
          apres: t.slice(x.fin, x.fin + 70), nie: x.nie, lecture: x.lecture, ancre: ancreBulletin(l) });
      }
    }
    const app = [...vues];
    return { occurrences: occ, total: occ.length < max ? occ.length : null, appreciations: app.length,
      F: app.filter(l => l.genre_eleve === 'F').length, G: app.filter(l => l.genre_eleve === 'G').length };
  }

  // ---------------------------------------------------------------- concordancier
  // Toutes les appréciations où apparaît un mot (ou un début de mot : « sérieu » trouve
  // sérieux, sérieuse), sans tenir compte des accents ni des majuscules. Le texte est déjà
  // pseudonymisé. Renvoie le contexte découpé en [avant, mot, après] pour l'affichage.
  // Un libellé de groupe (« sérieux·se », ou plusieurs formes séparées par « | ») cherche exactement
  // toutes les formes du groupe (sérieux, sérieuse, sérieuses), et rien d'autre.
  // « pas sérieux·se » (mot nié, cliqué dans les spécificités) ne garde que les occurrences sous une
  // négation, et « sérieux·se » seul celles qui n'y sont pas ; un mot tapé les montre toutes. Chaque
  // occurrence porte le drapeau « nie ».
  function concordance(lignesNotes, motif, { max = 300, negations = null } = {}) {
    motif = String(motif || '').trim();
    if (/^pas\s+\S/.test(motif) && (motif.includes('·') || negations === true)) { negations = 'nie'; motif = motif.replace(/^pas\s+/, ''); }
    else if (negations === true) negations = 'non-nie';
    let formes = null;
    if (motif.includes('·')) {
      const g = [...groupesDeFormes(lignesNotes).values()].find(x => x.libelle === motif.toLowerCase());
      formes = g ? g.formes : [motif.split('·')[0]];
    } else if (motif.includes('|')) formes = motif.split('|').map(s => s.trim()).filter(Boolean);
    const m = formes ? null : sansAccents(motif).toLowerCase();
    if (m != null && m.length < 2) return [];
    const corps = formes ? `(?:${formes.map(f => echapperRegex(sansAccents(f).toLowerCase())).sort((a, b) => b.length - a.length).join('|')})(?![a-z0-9-])` : null;
    const res = [];
    for (const l of lignesNotes) {
      const t = l.appreciation || '';
      const n = sansAccents(t).toLowerCase();   // même longueur que t : les positions se correspondent
      const re = new RegExp(`(?<![a-z0-9])${corps || echapperRegex(m) + '[a-z-]*'}`, 'g');
      let x, js = null;
      while ((x = re.exec(n))) {
        js = js || jetons(t);
        const jt = js.find(j => j.debut === x.index), nie = !!(jt && jt.nie);
        if ((negations === 'nie' && !nie) || (negations === 'non-nie' && nie)) continue;
        res.push({ nie, eleve: l.eleve, genre: l.genre_eleve, periode: l.periode, matiere: l.matiere, profs: l.profs, note: l.moyenne_eleve,
          avant: t.slice(Math.max(0, x.index - 70), x.index), mot: t.slice(x.index, x.index + x[0].length), apres: t.slice(x.index + x[0].length, x.index + x[0].length + 70) });
        if (res.length >= max) return res;
      }
    }
    return res;
  }

  // ---------------------------------------------------------------- exports
  // Lecture phrase par phrase des appréciations (lectures.csv) : mots niés et mots attendus selon les règles de l'appli.
  // Sert à vérifier la lecture, à la main ou avec un relecteur séparé (voir relecteur/ dans le dépôt).
  // Familles de mots en vigueur (titre, famille contraire) et réglage des mots niés : pour refaire les comptes ailleurs.
  const famillesExport = () => ({ negations: NEG_FAMILLES, familles: Object.fromEntries(Object.entries(CATEGORIES).map(([k, c]) => [k, { titre: c.titre, contraire: c.contraire, racines: c.racines }])) });
  function tableauLectures(lignesNotes) {
    const res = [];
    lignesNotes.forEach((l, n) => {
      const phrases = String(l.appreciation || '').replace(/\s+/g, ' ').split(/(?<=[.!?])\s+/).map(s => s.trim()).filter(s => /\p{L}/u.test(s));
      phrases.forEach((s, i) => {
        const js = jetons(s);
        res.push({ appreciation: n + 1, eleve: l.eleve, genre_eleve: l.genre_eleve, classe: l.classe, annee: l.annee, periode: l.periode, matiere: l.matiere, profs: l.profs,
          num_phrase: i + 1, phrase: s,
          mots_nies: js.filter(j => j.nie).map(j => j.w).join(' | '),
          mots_attendus: js.filter(j => j.attente && !j.nie).map(j => j.w).join(' | '),
          mots_familles: motsDesFamilles(s).map(x => `${x.mot.toLowerCase()}>${x.famille}`).join(' | ') });
      });
    });
    return res;
  }
  function versCsv(lignes, colonnes) {
    if (!lignes.length) return '﻿';
    colonnes = colonnes || Object.keys(lignes[0]);
    const champ = v => {
      if (v == null) return '';
      if (typeof v === 'number') return String(v).replace('.', ',');
      const s = String(v);
      return /[;"\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
    };
    return '﻿' + [colonnes.join(';'), ...lignes.map(l => colonnes.map(c => champ(l[c])).join(';'))].join('\r\n') + '\r\n';
  }

  // Archive .zip sans compression (format « stored »), pour tout télécharger d'un coup.
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = u => { let c = 0xFFFFFFFF; for (const x of u) c = CRC[(c ^ x) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  function zip(fichiers) { // fichiers : [{nom, texte}]
    const enc = new TextEncoder(), parts = [], centr = [];
    let off = 0;
    const d = new Date(), dt = ((d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1)) & 0xFFFF,
      dd = (((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate()) & 0xFFFF;
    for (const f of fichiers) {
      const nom = enc.encode(f.nom), data = enc.encode(f.texte), crc = crc32(data);
      const loc = new DataView(new ArrayBuffer(30));
      [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, dt, 2], [12, dd, 2], [14, crc, 4], [18, data.length, 4], [22, data.length, 4], [26, nom.length, 2], [28, 0, 2]]
        .forEach(([o, v, n]) => n === 4 ? loc.setUint32(o, v, true) : loc.setUint16(o, v, true));
      const cen = new DataView(new ArrayBuffer(46));
      [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, dt, 2], [14, dd, 2], [16, crc, 4], [20, data.length, 4], [24, data.length, 4], [28, nom.length, 2], [30, 0, 2], [32, 0, 2], [34, 0, 2], [36, 0, 2], [38, 0, 4], [42, off, 4]]
        .forEach(([o, v, n]) => n === 4 ? cen.setUint32(o, v, true) : cen.setUint16(o, v, true));
      parts.push(new Uint8Array(loc.buffer), nom, data); centr.push(new Uint8Array(cen.buffer), nom);
      off += 30 + nom.length + data.length;
    }
    const tailleC = centr.reduce((s, p) => s + p.length, 0);
    const fin = new DataView(new ArrayBuffer(22));
    [[0, 0x06054b50, 4], [8, fichiers.length, 2], [10, fichiers.length, 2], [12, tailleC, 4], [16, off, 4]]
      .forEach(([o, v, n]) => n === 4 ? fin.setUint32(o, v, true) : fin.setUint16(o, v, true));
    return new Blob([...parts, ...centr, new Uint8Array(fin.buffer)], { type: 'application/zip' });
  }

  return { elementsDepuisPdfjs, couleursCarres, lireDocument, lirePage, decouperNom, construireTable, pseudonymiser, verifierFuites,
    tableauNotes, tableauEleves, tableauCompetences, tableauLectures, famillesExport, comparerFG, lexiqueParGenre, motsFrequents, analyseTexte,
    CATEGORIES, definirCategories, estListeParDefaut, definirNegationsFamilles, negationsFamilles, motsDesFamilles, questionNegations, specificites, concordance, regrouperAccords, groupesDeFormes, motsDe, jetons, lexique, lexiqueCharge, provenance, ancreBulletin, pKhi2un, welch, cohenD, moy, mediane, arrondi, versCsv, zip, cle, partFillesPrenom, proposerGenreEleve, motsSuspects };
})();

if (typeof module !== 'undefined') module.exports = Moteur;
