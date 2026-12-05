// Parcours utilisateur complet de bulletins.html, dans un vrai navigateur sans fenêtre, sur les
// faux bulletins de tests/faux_bulletins.py. Navigateurs : chrome, edge (protocole DevTools),
// firefox (WebDriver BiDi). Tout est local : la page ne fait aucune connexion.
// Usage : node tests/parcours.js <chrome|edge|firefox> <dossier des faux bulletins> <dossier de sortie>
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const [nav, faux, sortie0] = process.argv.slice(2);
const sortie = path.resolve(sortie0, nav);
// Navigateur : variable NAV_EXE, sinon emplacement habituel (Windows ou Linux).
const EXE = process.env.NAV_EXE || (process.platform === 'win32' ? {
  chrome: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  edge: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  firefox: 'C:/Program Files/Mozilla Firefox/firefox.exe',
} : { chrome: 'chromium', edge: 'microsoft-edge', firefox: 'firefox' })[nav];
const PAGE = require('url').pathToFileURL(process.env.PAGE || path.resolve(__dirname, '..', 'bulletins.html')).href;
const pause = ms => new Promise(r => setTimeout(r, ms));
const pdfs = d => fs.readdirSync(d).filter(f => f.endsWith('.pdf')).map(f => path.resolve(d, f));
const resultats = [];
const verifier = (nom, ok, detail = '') => { resultats.push({ nom, ok }); console.log(`${ok ? 'OK  ' : 'ÉCHEC'} ${nom}${detail ? ' — ' + detail : ''}`); };

// ------------------------------------------------------------------ pilotes
async function piloteCdp(port) {
  let cibles;
  for (let i = 0; i < 60; i++) { try { cibles = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (cibles.some(c => c.type === 'page')) break; } catch { } await pause(250); }
  const ws = new WebSocket(cibles.find(c => c.type === 'page').webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  let id = 0; const att = new Map(), journal = [];
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && att.has(m.id)) { att.get(m.id)(m); att.delete(m.id); return; }
    if (m.method === 'Runtime.exceptionThrown') journal.push('EXCEPTION ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') journal.push('ERREUR ' + m.params.args.map(a => a.value ?? a.description).join(' '));
    if (m.method === 'Network.requestWillBeSent' && !/^(file|data|blob):/.test(m.params.request.url)) journal.push('RÉSEAU ' + m.params.request.url);
    if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') journal.push('LOG ' + m.params.entry.text);
  };
  const env = (method, params = {}) => new Promise(r => { const i = ++id; att.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  for (const d of ['Runtime', 'Log', 'Page', 'Network', 'DOM']) await env(d + '.enable');
  await env('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: sortie });
  return {
    journal,
    async aller(url) { await env('Page.navigate', { url }); await pause(1500); },
    async eval(expr) { const r = await env('Runtime.evaluate', { expression: `JSON.stringify((() => { ${expr} })())`, returnByValue: true, awaitPromise: true }); const v = r.result?.result?.value; return v === undefined ? undefined : JSON.parse(v); },
    async fichiers(sel, files) {
      const doc = await env('DOM.getDocument'); const n = await env('DOM.querySelector', { nodeId: doc.result.root.nodeId, selector: sel });
      await env('DOM.setFileInputFiles', { nodeId: n.result.nodeId, files });
    },
    fermer() { ws.close(); },
  };
}

async function piloteBidi(port) {
  let ws;
  for (let i = 0; i < 80; i++) { try { ws = new WebSocket(`ws://127.0.0.1:${port}/session`); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; }); break; } catch { ws = null; await pause(300); } }
  let id = 0; const att = new Map(), journal = [];
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && att.has(m.id)) { att.get(m.id)(m); att.delete(m.id); return; }
    if (m.method === 'log.entryAdded' && m.params.level === 'error') journal.push('ERREUR ' + m.params.text);
    if (m.method === 'network.beforeRequestSent' && !/^(file|data|blob|about|resource|chrome):/.test(m.params.request.url)) journal.push('RÉSEAU ' + m.params.request.url);
  };
  const env = (method, params = {}) => new Promise(r => { const i = ++id; att.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await env('session.new', { capabilities: {} });
  await env('session.subscribe', { events: ['log.entryAdded', 'network.beforeRequestSent'] });
  const ctx = (await env('browsingContext.getTree', {})).result.contexts[0].context;
  return {
    journal,
    async aller(url) { await env('browsingContext.navigate', { context: ctx, url, wait: 'complete' }); await pause(1500); },
    async eval(expr) {
      const r = await env('script.evaluate', { expression: `JSON.stringify((() => { ${expr} })())`, target: { context: ctx }, awaitPromise: true });
      if (r.result?.type === 'exception') { journal.push('EXCEPTION ' + r.result.exceptionDetails.text); return undefined; }
      const v = r.result?.result?.value; return v === undefined ? undefined : JSON.parse(v);
    },
    async fichiers(sel, files) {
      const r = await env('script.evaluate', { expression: `document.querySelector(${JSON.stringify(sel)})`, target: { context: ctx }, awaitPromise: false, resultOwnership: 'root' });
      const res = await env('input.setFiles', { context: ctx, element: { sharedId: r.result.result.sharedId }, files });
      if (res.error) journal.push('setFiles : ' + res.message);
    },
    fermer() { ws.close(); },
  };
}

// WebKit (moteur de Safari) : piloté par Playwright, dont le chemin est donné par PLAYWRIGHT_CORE
// (dossier node_modules/playwright-core). Utile pour approcher Safari depuis Linux.
async function piloteWebkit() {
  const { webkit } = require(process.env.PLAYWRIGHT_CORE);
  const navigateur = await webkit.launch();
  const ctx = await navigateur.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();
  const journal = [];
  page.on('pageerror', e => journal.push('EXCEPTION ' + e.message));
  page.on('console', m => { if (m.type() === 'error') journal.push('ERREUR ' + m.text()); });
  page.on('request', r => { if (!/^(file|data|blob|about):/.test(r.url())) journal.push('RÉSEAU ' + r.url()); });
  page.on('download', d => d.saveAs(path.join(sortie, d.suggestedFilename())));
  return {
    journal,
    async aller(url) { await page.goto(url); await pause(1000); },
    async eval(expr) { const v = await page.evaluate(`JSON.stringify((() => { ${expr} })())`); return v === undefined ? undefined : JSON.parse(v); },
    async fichiers(sel, files) { await page.setInputFiles(sel, files); },
    fermer() { navigateur.close(); },
    kill() { },
  };
}

// ------------------------------------------------------------------ parcours
(async () => {
  fs.rmSync(sortie, { recursive: true, force: true }); fs.mkdirSync(sortie, { recursive: true });
  const profil = path.join(sortie, 'profil'); fs.mkdirSync(profil);
  const port = { chrome: 9341, edge: 9342, firefox: 9343, webkit: 0 }[nav];
  let proc;
  if (nav === 'firefox') {
    fs.writeFileSync(path.join(profil, 'user.js'), [
      ['browser.download.folderList', 2], ['browser.download.dir', sortie], ['browser.download.useDownloadDir', true],
      ['browser.download.always_ask_before_handling_new_types', false], ['browser.helperApps.neverAsk.saveToDisk', 'application/zip,application/json,text/html,text/csv'],
      ['browser.download.manager.showWhenStarting', false], ['browser.shell.checkDefaultBrowser', false], ['datareporting.policy.dataSubmissionEnabled', false],
      ['toolkit.telemetry.enabled', false], ['app.update.enabled', false], ['browser.startup.homepage_override.mstone', 'ignore'],
    ].map(([k, v]) => `user_pref(${JSON.stringify(k)}, ${JSON.stringify(v)});`).join('\n'));
    proc = spawn(EXE, ['--headless', '--no-remote', '--profile', profil, `--remote-debugging-port=${port}`, 'about:blank'], { stdio: 'ignore' });
  } else if (nav === 'webkit') {
    proc = { kill() { } };
  } else {
    proc = spawn(EXE, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profil}`, '--no-first-run', '--no-default-browser-check', ...(process.env.NAV_ARGS || '').split(' ').filter(Boolean), 'about:blank'], { stdio: 'ignore' });
  }
  const p = nav === 'firefox' ? await piloteBidi(port) : nav === 'webkit' ? await piloteWebkit() : await piloteCdp(port);
  const noms = JSON.parse(fs.readFileSync(path.join(faux, 'noms.json'), 'utf8'));
  const attendre = async (expr, s = 120) => { for (let i = 0; i < s * 4; i++) { if (await p.eval(expr)) return true; await pause(250); } return false; };
  const telecharges = () => fs.readdirSync(sortie).filter(f => /\.(zip|json)$/.test(f));
  const attendreFichier = async motif => { for (let i = 0; i < 80; i++) { const f = telecharges().find(x => motif.test(x)); if (f && fs.statSync(path.join(sortie, f)).size > 0) return f; await pause(250); } return null; };
  const t0 = Date.now();
  try {
    // 1. ouverture
    await p.aller(PAGE);
    verifier('1. La page s\'ouvre', await p.eval("return document.title") === 'Bulletins anonymes');
    await p.eval("window.confirm = () => true; window.alert = m => console.error('ALERTE ' + m); return 1");

    // 2. dépôt des bulletins du 1er trimestre
    await p.fichiers('#choix', pdfs(path.join(faux, 'T1')));
    const lu = await attendre("return !document.querySelector('#etape4').hidden && document.querySelector('#progression').hidden");
    const resume = await p.eval("return document.querySelector('#resume-lecture p')?.innerText");
    verifier('2. Lecture des 24 bulletins du T1', lu && /24 bulletin/.test(resume || ''), resume);

    // 3. codes et genres
    const eleves = await p.eval("return [...document.querySelectorAll('#table-eleves tbody tr')].map(r => ({ code: r.cells[0].innerText, nom: r.cells[1].innerText, genre: r.cells[2].querySelector('select').value }))");
    const faux_g = noms.eleves.filter(([n, g]) => (eleves.find(e => e.nom === n) || {}).genre !== g);
    verifier('3. Genre proposé juste pour les 24 élèves (dont Camille, Dominique)', eleves.length === 24 && !faux_g.length, faux_g.map(x => x[0]).join(', '));
    verifier('3b. Noms accentués lus correctement', ['ŒUVRARD Léonie', "D'ALMEIDA Anaïs", 'GARCÍA Iñaki', 'FRANÇOIS Gaëtan'].every(n => eleves.some(e => e.nom === n)));
    await p.eval("const s = [...document.querySelectorAll('#table-eleves tbody tr')].find(r => r.cells[1].innerText === 'ROUSSEL Dominique').querySelector('select'); s.value = 'F'; s.dispatchEvent(new Event('change', { bubbles: true })); return 1");
    await pause(300);
    const modif = await p.eval("const r = [...document.querySelectorAll('#table-eleves tbody tr')].find(r => r.cells[1].innerText === 'ROUSSEL Dominique'); return [r.cells[2].querySelector('select').value, r.cells[3].innerText]");
    verifier('3c. Correction manuelle du genre prise en compte', modif[0] === 'F' && /main/.test(modif[1]), modif.join(' / '));
    await p.eval("const s = [...document.querySelectorAll('#table-eleves tbody tr')].find(r => r.cells[1].innerText === 'ROUSSEL Dominique').querySelector('select'); s.value = 'G'; s.dispatchEvent(new Event('change', { bubbles: true })); return 1");
    await pause(300);

    // 4. contrôle des textes
    const susp = await p.eval("return [...document.querySelectorAll('#suspects tbody tr')].map(r => r.cells[0].innerText)");
    verifier('4. Mots suspects = les 2 pièges (Margaux, TARDIEU)', JSON.stringify([...susp].sort()) === JSON.stringify(['Margaux', 'TARDIEU']), susp.join(', '));
    await p.eval("document.querySelectorAll('#suspects select[data-mot]').forEach(s => { s.value = '[NOM]'; }); document.querySelector('#appliquer-mots').click(); return 1");
    await pause(500);
    verifier('4b. Après décision : plus aucun mot suspect, aucun nom restant', await p.eval("const t = document.querySelector('#suspects').innerText; return /Plus aucun mot suspect/.test(t) && /aucun nom ni prénom/.test(t)"));

    // 5. analyses
    await p.eval("const s = document.querySelector('#f-periode'); s.value = 'T1'; s.dispatchEvent(new Event('change', { bubbles: true })); return 1");
    await pause(500);
    const maths = await p.eval("const r = [...document.querySelectorAll('#analyses table tr')].find(r => r.cells[0] && r.cells[0].innerText === 'MATHEMATIQUES'); return r ? [...r.cells].map(c => c.innerText) : null");
    verifier('5. Biais volontaire en maths détecté (écart F − G négatif, peu probable par hasard)', maths && /^-/.test(maths[5].replace('−', '-')) && /peu probable/.test(maths[8]), maths && maths.join(' | '));
    const lex = await p.eval("const rows = [...document.querySelectorAll('#analyses table tr')]; const l = t => { const r = rows.find(r => r.cells[0] && r.cells[0].innerText.startsWith(t)); return r ? [parseInt(r.cells[1].innerText), parseInt(r.cells[2].innerText)] : null; }; return { effort: l('Effort'), capacites: l('Capacités'), comportement: l('Comportement') }");
    verifier('5b. Vocabulaire : effort plus fréquent chez les filles, capacités et comportement chez les garçons',
      lex.effort && lex.capacites && lex.effort[0] > lex.effort[1] && lex.capacites[1] > lex.capacites[0] && lex.comportement[1] > lex.comportement[0], JSON.stringify(lex));
    verifier('5c. Les 6 sections d\'analyse sont affichées', (await p.eval("return document.querySelectorAll('#analyses h3').length")) >= 6);

    // 5d. lexicométrie : spécificités, concordancier, familles modifiables
    const spec = await p.eval("const t = [...document.querySelectorAll('#analyses h5')]; const f = t.find(h => h.innerText.startsWith('Plus employés pour les filles')), g = t.find(h => h.innerText.startsWith('Plus employés pour les garçons')); const mots = h => h ? [...h.parentElement.querySelectorAll('button.lien-mot')].map(b => b.innerText) : []; return { F: mots(f), G: mots(g) }");
    verifier('5d. Spécificités : biais placé exprès retrouvé (« brillant », « capacités », « facilités » côté garçons ; « travailleuse », « efforts » côté filles)',
      spec.G.some(m => /^(brillant|capacités|facilités)/.test(m)) && spec.F.some(m => /^(travailleu|efforts|persévérer|consciencieu)/.test(m)), 'F : ' + spec.F.slice(0, 6).join(', ') + ' | G : ' + spec.G.slice(0, 6).join(', '));
    verifier('5d2. Accords regroupés : « sérieux·se » et « impliqué·e » ne sont pas des spécificités (option cochée par défaut)',
      await p.eval("return document.querySelector('#regrouper-accords').checked") && ![...spec.F, ...spec.G].some(m => /^(sérieu|impliqu)/.test(m)), 'F : ' + spec.F.join(', ') + ' | G : ' + spec.G.join(', '));
    verifier('5d4. Négation : « pas apprend » côté garçons (« n\'apprend pas ses leçons »), option cochée par défaut',
      await p.eval("return document.querySelector('#separer-negations').checked") && spec.G.includes('pas apprend') && !spec.F.concat(spec.G).includes('apprend'), 'G : ' + spec.G.join(', '));
    await p.eval("const b = [...document.querySelectorAll('button.lien-mot')].find(b => b.innerText === 'pas apprend'); b.click(); return 1"); await pause(400);
    const concNeg = await p.eval("const r = [...document.querySelectorAll('#analyses td.conc')].map(td => td.parentElement); return { n: r.length, nies: r.filter(x => x.cells[5].innerText === 'oui').length }");
    verifier('5d5. Concordancier de « pas apprend » : seules les phrases niées', concNeg.n > 0 && concNeg.n === concNeg.nies, JSON.stringify(concNeg));
    await p.eval("const c = document.querySelector('#regrouper-accords'); c.checked = false; c.dispatchEvent(new Event('change', { bubbles: true })); return 1"); await pause(400);
    const spec2 = await p.eval("const t = [...document.querySelectorAll('#analyses h5')]; const f = t.find(h => h.innerText.startsWith('Plus employés pour les filles')), g = t.find(h => h.innerText.startsWith('Plus employés pour les garçons')); const mots = h => h ? [...h.parentElement.querySelectorAll('button.lien-mot')].map(b => b.innerText) : []; return { F: mots(f), G: mots(g) }");
    verifier('5d3. Option décochée : l\'accord seul ressort (« sérieuse » côté filles, « sérieux » côté garçons)', spec2.F.includes('sérieuse') && spec2.G.includes('sérieux'), 'F : ' + spec2.F.slice(0, 6).join(', ') + ' | G : ' + spec2.G.slice(0, 6).join(', '));
    await p.eval("const c = document.querySelector('#regrouper-accords'); c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); return 1"); await pause(400);
    await p.eval("const b = [...document.querySelectorAll('button.lien-mot')].find(b => b.innerText === 'brillant') || document.querySelector('button.lien-mot'); b.click(); return 1"); await pause(400);
    const conc = await p.eval("const l = [...document.querySelectorAll('#analyses td.conc mark')]; const g = [...document.querySelectorAll('#analyses td.conc')].map(td => td.parentElement.cells[1].innerText); return { n: l.length, genres: [...new Set(g)], mot: document.querySelector('#conc-mot').value }");
    verifier('5e. Concordancier : clic sur un mot, phrases affichées avec le mot surligné', conc.n > 0 && !!conc.mot, `« ${conc.mot} » : ${conc.n} occurrences, genres ${conc.genres.join('/')}`);
    const negFam = await p.eval("const s = document.querySelector('#negations-familles'); const v0 = s.value; const eff = () => { const r = [...document.querySelectorAll('#analyses table tr')].find(r => r.cells[0] && r.cells[0].innerText.startsWith('Effort')); return r.cells[1].innerText + '/' + r.cells[2].innerText; }; const e0 = eff(); s.value = 'garde'; s.dispatchEvent(new Event('change', { bubbles: true })); const s2 = document.querySelector('#negations-familles'); const r = { v0, e0, e1: eff(), v1: s2.value, texte: /comptés dans leur propre famille/.test(document.querySelector('#analyses').innerText) }; s2.value = 'contraire'; s2.dispatchEvent(new Event('change', { bubbles: true })); r.ok = /famille contraire/.test(document.querySelector('#analyses').innerText) && document.querySelector('#familles-texte').value.includes('> Critique'); return r");
    verifier('5g. Familles : mots niés dans la famille contraire par défaut, choix modifiable', negFam.v0 === 'contraire' && negFam.v1 === 'garde' && negFam.texte && negFam.ok, JSON.stringify(negFam));
    await p.eval("document.querySelector('#question-ia-preparer').click(); return 1"); await pause(400);
    const qia = await p.eval("const t = document.querySelector('#question-ia-texte'); return t ? t.value : ''");
    const fuitesQ = noms.noms.filter(n => new RegExp(`(?<![\\p{L}])${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}])`, 'u').test(qia));
    verifier('5h. Question pour un agent IA : phrases niées avec la lecture de l\'outil, sans nom ni code', /n'apprend pas ses leçons/.test(qia) && /mots niés = apprend/.test(qia) && /mots niés = peur/.test(qia) && !/\b[EP]\d+\b/.test(qia) && !fuitesQ.length, fuitesQ.length ? 'noms : ' + fuitesQ.join(', ') : qia.split('\n').slice(-2).join(' | '));
    // « d'où ça vient ? » : 4b (spécificité), mot nié, 4a (famille), mots les plus fréquents, lien vers la fiche
    const prov = async sel => {
      await p.eval(`document.querySelector(${JSON.stringify(sel)}).click(); return 1`); await pause(400);
      return p.eval("const d = document.querySelector('.panneau-prov'); if (!d) return null; const m = /(\\d+) appréciation\\(s\\) : (\\d+) de filles, (\\d+) de garçons/.exec(d.innerText); return { n: m ? +m[1] : -1, f: m ? +m[2] : -1, g: m ? +m[3] : -1, lignes: d.querySelectorAll('tbody tr').length, occ: +((/; (\\d+) occurrence/.exec(d.innerText) || [])[1] || -1), liens: [...d.querySelectorAll('a.vers-bulletin')].map(a => a.dataset.ancre), texte: d.innerText }");
    };
    const attendu = await p.eval("const b = [...document.querySelectorAll('button.prov[data-type=specificite]')].find(b => b.dataset.mot.startsWith('brillant')) || document.querySelector('button.prov[data-type=specificite]'); const r = b.closest('tr'); return { mot: b.dataset.mot, f: parseInt(r.cells[1].innerText.split('(')[1]), g: parseInt(r.cells[2].innerText.split('(')[1]) }");
    const p1 = await prov(`button.prov[data-type=specificite][data-mot="${attendu.mot}"]`);
    verifier('5i. « D\'où ? » sur une spécificité (4b) : panneau ouvert, nombres d\'appréciations justes, lien vers la fiche', p1 && p1.f === attendu.f && p1.g === attendu.g && p1.occ > 0 && p1.liens.length === p1.occ, `${attendu.mot} : attendu ${attendu.f} F / ${attendu.g} G, panneau ${p1 && p1.f} F / ${p1 && p1.g} G, ${p1 && p1.occ} occurrences, ${p1 && p1.liens.length} liens`);
    const p2 = await prov('button.prov[data-type=specificite][data-mot="pas apprend"]');
    verifier('5j. Mot nié : le panneau montre la règle de négation appliquée', p2 && /sous une négation : ne … pas/.test(p2.texte), p2 && p2.texte.slice(0, 200));
    const p3 = await prov('button.prov[data-type=famille][data-cle=capacites]');
    verifier('5k. « D\'où ? » sur une famille (4a) : phrases avec la racine et la famille où le mot est compté', p3 && p3.n > 0 && p3.g > 0 && /racine « (brillant|capacite|facilite|potentiel) »/.test(p3.texte) && /compté dans « Capacités/.test(p3.texte), p3 && `${p3.n} appréciations`);
    const freq = await p.eval("const b = document.querySelector('button.prov.mot-freq'); return { mot: b.dataset.mot, n: parseInt(b.nextElementSibling.innerText), fille: !!b.closest('div').querySelector('h5').innerText.startsWith('Filles') }");
    const p4 = await prov(`button.prov.mot-freq[data-mot="${freq.mot}"]`);
    const occF = p4 ? await p.eval("return [...document.querySelectorAll('.panneau-prov tbody tr')].filter(r => /\\(F\\)/.test(r.cells[0].innerText)).length") : -1;
    verifier('5l. « D\'où ? » sur un mot fréquent : autant d\'occurrences de filles que le nombre affiché', p4 && freq.fille && occF === freq.n, `${freq.mot} : affiché ${freq.n}, panneau ${occF}`);
    const fiche = await p.eval(`document.querySelector('.panneau-prov a.vers-bulletin').click(); const a = document.querySelector('.panneau-prov a.vers-bulletin').dataset.ancre; const el = document.getElementById(a); return { a, ok: !!el && !document.querySelector('#vue-bulletins').hidden }`);
    verifier('5m. Le lien « voir » ouvre la fiche du bulletin dans la vue pseudonymisée', fiche.ok, fiche.a);
    await p.eval("document.querySelector('#vue-bulletins').hidden = true; document.querySelector('#vue-bulletins').innerHTML = ''; return 1");
    await p.eval("document.querySelector('#familles-texte').value = 'Mot test : brillant'; document.querySelector('#familles-appliquer').click(); return 1"); await pause(400);
    const fam = await p.eval("return { lignes: [...document.querySelectorAll('#analyses table tr')].some(r => r.cells[0] && r.cells[0].innerText.startsWith('Mot test')), perso: /Liste personnalisée/.test(document.querySelector('#analyses').innerText) }");
    await p.eval("document.querySelector('#familles-defaut').click(); return 1"); await pause(400);
    const retour = await p.eval("return /Liste par défaut, provisoire/.test(document.querySelector('#analyses').innerText)");
    verifier('5f. Familles de mots modifiables, puis retour à la liste par défaut', fam.lignes && fam.perso && retour, JSON.stringify(fam) + ' retour=' + retour);

    // 6. vue des bulletins pseudonymisés
    await p.eval("document.querySelector('#voir-bulletins').click(); return 1"); await pause(400);
    const vue = await p.eval("return { n: document.querySelectorAll('#vue-bulletins article').length, texte: document.querySelector('#vue-bulletins').innerText }");
    const fuiteVue = noms.noms.filter(n => new RegExp(`(?<![\\p{L}])${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}])`, 'u').test(vue.texte));
    verifier('6. Vue des 24 bulletins pseudonymisés, sans aucun nom', vue.n === 24 && !fuiteVue.length, fuiteVue.join(', '));

    // 7. exports
    await p.eval("document.querySelector('#exp-zip').click(); return 1");
    const zip = await attendreFichier(/^bulletins-pseudonymises.*\.zip$/);
    await p.eval("document.querySelector('#exp-table').click(); return 1");
    const table1 = await attendreFichier(/^TABLE-CORRESPONDANCE.*\.json$/);
    verifier('7. Téléchargement du .zip et de la table de correspondance', !!zip && !!table1, `${zip} ; ${table1}`);
    let fuitesZip = ['zip absent'];
    if (zip) {
      const brut = fs.readFileSync(path.join(sortie, zip)).toString('utf8');
      fuitesZip = noms.noms.filter(n => new RegExp(`(?<![\\p{L}])${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}])`, 'u').test(brut));
      const fichiersZip = [...brut.matchAll(/PK\x01\x02[\s\S]{42}([a-z\-]+\.(csv|json|html|txt))/g)].map(m => m[1]);
      verifier('7b. Le .zip contient les 8 fichiers attendus', ['notes.csv', 'eleves.csv', 'competences.csv', 'donnees.json', 'rapport.html', 'dictionnaire.html', 'bulletins-pseudonymises.html', 'LISEZMOI.txt'].every(f => brut.includes(f)), fichiersZip.join(' '));
    }
    verifier('7c. Aucun nom réel (élève, prof, proche) dans le .zip', !fuitesZip.length, fuitesZip.join(', '));

    // 8. nouvelle session : on efface tout, on reprend la table et on charge le T2
    await p.eval("document.querySelector('#vider').click(); return 1"); await pause(1500);
    await p.eval("window.confirm = () => true; return 1");
    verifier('8. « Tout effacer » vide la page', await p.eval("return document.querySelector('#etape2').hidden && !document.querySelector('#resume-lecture').innerText"));
    await p.fichiers('#choix-table', [path.join(sortie, table1)]); await pause(500);
    verifier('8b. Table de correspondance rechargée', /24 élève/.test(await p.eval("return document.querySelector('#info-table').innerText") || ''));
    await p.fichiers('#choix', pdfs(path.join(faux, 'T2')));
    await attendre("return !document.querySelector('#etape4').hidden && document.querySelector('#progression').hidden");
    const eleves2 = await p.eval("return [...document.querySelectorAll('#table-eleves tbody tr')].map(r => ({ code: r.cells[0].innerText, nom: r.cells[1].innerText }))");
    const differents = eleves.filter(e => (eleves2.find(x => x.nom === e.nom) || {}).code !== e.code);
    verifier('8c. T2 (autre mise en page) : mêmes codes qu\'au T1 pour les 24 élèves', eleves2.length === 24 && !differents.length, differents.map(e => e.nom).join(', '));
    const entete2 = await p.eval("return { lignes: [...document.querySelectorAll('#resume-lecture tbody tr')].map(r => r.cells[1].textContent + '|' + r.cells[2].textContent), alerte: /En-tête mal lu/.test(document.querySelector('#resume-lecture').innerText) }");
    verifier('8e. T2 (classe collée à l\'effectif, année sans libellé) : classe et année lues', entete2.lignes.length === 24 && entete2.lignes.every(x => x === '2NDE 3|2025-2026') && !entete2.alerte, [...new Set(entete2.lignes)].join(', ') + (entete2.alerte ? ' ; alerte affichée' : ''));
    verifier('8d. Décisions de l\'étape 3 reprises (pas de nouveau mot suspect)', await p.eval("return /Plus aucun mot suspect/.test(document.querySelector('#suspects').innerText)"));

    // 8f. « À propos » en bas de page : installation expliquée, version affichée
    const aPropos = await p.eval("const d = document.querySelector('footer details#a-propos'); if (!d) return null; d.open = true; const v = document.querySelector('meta[name=\"version\"]').content; return { visible: d.querySelector('ol').offsetHeight > 0, texte: d.textContent, v }");
    verifier('8f. « À propos » en bas de page : installer.cmd, Extraire tout, sans installation, mise à jour, version', !!aPropos && aPropos.visible && ['installer.cmd', 'Extraire tout', 'Sans installation', 'Mettre à jour', 'desinstaller.cmd', 'BulletinsAnonymes.zip', aPropos.v].every(m => aPropos.texte.includes(m)), aPropos ? 'version ' + aPropos.v : 'absent');

    // 10. signalement d'un problème : rapport et e-mail préparé, sans aucun nom
    await p.eval("document.querySelector('footer .signaler').click(); return 1"); await pause(400);
    await p.eval("const t = document.querySelector('#sig-texte'); t.value = 'Le bulletin de Zoé ÉLIE (fichier ÉLIE Zoé-Trimestre 2-2NDE3-N.pdf) est mal lu, prof Mme LÉVÊQUE'; t.dispatchEvent(new Event('input', { bubbles: true })); return 1");
    const sig = await p.eval("return { diag: document.querySelector('#sig-diag').value, href: decodeURIComponent(document.querySelector('#sig-mail').getAttribute('href')), visible: !document.querySelector('#signalement').hidden }");
    const fuitesSig = noms.noms.filter(n => new RegExp(`(?<![\\p{L}])${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}])`, 'u').test(sig.diag + sig.href));
    verifier('10. Signalement : rapport et e-mail vers sebastien.tordeux@inria.fr, sans aucun nom (même tapé par l\'utilisateur)',
      sig.visible && sig.href.startsWith('mailto:sebastien.tordeux@inria.fr?') && /Bulletins anonymes \d/.test(sig.diag) && /Mises en page rencontrées/.test(sig.diag) && !fuitesSig.length && /\[NOM\]/.test(sig.href),
      fuitesSig.length ? 'noms : ' + fuitesSig.join(', ') : sig.href.slice(0, 160).replace(/\n/g, ' '));
  } catch (e) { verifier('Parcours sans erreur de pilotage', false, e.stack); }
  const journal = p.journal.filter(l => !/ALERTE/.test(l) || true);
  verifier('9. Ni erreur JavaScript, ni requête réseau', !journal.length, journal.slice(0, 8).join(' | '));
  const ok = resultats.filter(r => r.ok).length;
  console.log(`\n${nav} : ${ok}/${resultats.length} vérifications réussies en ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  p.fermer(); proc.kill();
  await pause(500);
  process.exit(ok === resultats.length ? 0 : 1);
})();
