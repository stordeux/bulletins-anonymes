// Teste relecteur.html (construit par outils/construire-relecteur.js) dans un vrai navigateur sans fenêtre, ouvert en
// file:// comme par un double-clic : chargement du modèle, aucune requête réseau, lecture d'une archive exportée,
// et (facultatif) accord avec le relecteur Python phrase par phrase.
// Usage : node tests/relecteur-navigateur.js <chrome|edge|firefox> <archive .zip exportée> [référence .json] [dossier de travail]
'use strict';
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const [nav, archive, reference, travail0] = process.argv.slice(2);
const travail = path.resolve(travail0 || path.join(require('os').tmpdir(), 'relecteur-' + nav));
const EXE = process.env.NAV_EXE || {
  chrome: 'C:/Program Files/Google/Chrome/Application/chrome.exe', edge: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  firefox: 'C:/Program Files/Mozilla Firefox/firefox.exe' }[nav];
// RELECTEUR_PAGE : autre relecteur.html à tester (par exemple la copie installée par installer.cmd)
const PAGE = require('url').pathToFileURL(path.resolve(process.env.RELECTEUR_PAGE || path.join(__dirname, '..', 'dist', 'relecteur', 'relecteur.html'))).href;
const pause = ms => new Promise(r => setTimeout(r, ms));
const res = []; const verifier = (nom, ok, d = '') => { res.push(ok); console.log(`${ok ? 'OK  ' : 'ÉCHEC'} ${nom}${d ? ' — ' + d : ''}`); };

async function cdp(port) {
  let c; for (let i = 0; i < 60; i++) { try { c = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (c.some(x => x.type === 'page')) break; } catch { } await pause(500); }
  const ws = new WebSocket(c.find(x => x.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0; const att = new Map(), journal = [];
  ws.onmessage = ev => { const m = JSON.parse(ev.data);
    if (m.id && att.has(m.id)) { att.get(m.id)(m); att.delete(m.id); return; }
    if (m.method === 'Runtime.exceptionThrown') journal.push('EXCEPTION ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') journal.push('ERREUR ' + m.params.args.map(a => a.value ?? a.description).join(' '));
    if (m.method === 'Network.requestWillBeSent' && !/^(file|data|blob):/.test(m.params.request.url)) journal.push('RÉSEAU ' + m.params.request.url);
    if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') journal.push('LOG ' + m.params.entry.text); };
  const env = (method, params = {}) => new Promise(r => { const i = ++id; att.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  for (const d of ['Runtime', 'Log', 'Page', 'Network', 'DOM']) await env(d + '.enable');
  return { journal,
    aller: async url => { await env('Page.navigate', { url }); await pause(1500); },
    eval: async e => { const r = await env('Runtime.evaluate', { expression: `(async () => JSON.stringify(await (async () => { ${e} })()))()`, returnByValue: true, awaitPromise: true });
      if (r.result?.exceptionDetails) { journal.push('EXCEPTION ' + (r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text)); return undefined; }
      const v = r.result?.result?.value; return v === undefined ? undefined : JSON.parse(v); },
    fichiers: async (sel, files) => { const d = await env('DOM.getDocument'); const n = await env('DOM.querySelector', { nodeId: d.result.root.nodeId, selector: sel });
      await env('DOM.setFileInputFiles', { nodeId: n.result.nodeId, files }); },
    fermer: () => ws.close() };
}
async function bidi(port) {
  let ws; for (let i = 0; i < 80; i++) { try { ws = new WebSocket(`ws://127.0.0.1:${port}/session`); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; }); break; } catch { await pause(500); } }
  let id = 0; const att = new Map(), journal = [];
  ws.onmessage = ev => { const m = JSON.parse(ev.data);
    if (m.id && att.has(m.id)) { att.get(m.id)(m); att.delete(m.id); return; }
    if (m.method === 'log.entryAdded' && m.params.level === 'error') journal.push('ERREUR ' + m.params.text);
    if (m.method === 'network.beforeRequestSent' && !/^(file|data|blob|about|resource|chrome):/.test(m.params.request.url)) journal.push('RÉSEAU ' + m.params.request.url); };
  const env = (method, params = {}) => new Promise(r => { const i = ++id; att.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await env('session.new', { capabilities: {} }); await env('session.subscribe', { events: ['log.entryAdded', 'network.beforeRequestSent'] });
  const ctx = (await env('browsingContext.getTree', {})).result.contexts[0].context;
  return { journal,
    aller: async url => { await env('browsingContext.navigate', { context: ctx, url, wait: 'complete' }); await pause(1500); },
    eval: async e => { const r = await env('script.evaluate', { expression: `(async () => JSON.stringify(await (async () => { ${e} })()))()`, target: { context: ctx }, awaitPromise: true });
      if (r.result?.type === 'exception') { journal.push('EXCEPTION ' + r.result.exceptionDetails.text); return undefined; }
      const v = r.result?.result?.value; return v === undefined ? undefined : JSON.parse(v); },
    fichiers: async (sel, files) => { const r = await env('script.evaluate', { expression: `document.querySelector(${JSON.stringify(sel)})`, target: { context: ctx }, awaitPromise: false, resultOwnership: 'root' });
      await env('input.setFiles', { context: ctx, element: { sharedId: r.result.result.sharedId }, files }); },
    fermer: () => ws.close() };
}

(async () => {
  fs.rmSync(travail, { recursive: true, force: true }); fs.mkdirSync(travail, { recursive: true });
  const port = { chrome: 9351, edge: 9352, firefox: 9353 }[nav];
  let proc;
  if (nav === 'firefox') proc = spawn(EXE, ['--headless', '--no-remote', '--profile', travail, `--remote-debugging-port=${port}`, 'about:blank'], { stdio: 'ignore' });
  else proc = spawn(EXE, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${travail}`, '--no-first-run', '--no-default-browser-check'], { stdio: 'ignore' });
  const p = nav === 'firefox' ? await bidi(port) : await cdp(port);
  const t0 = Date.now();
  try {
    await p.aller(PAGE);
    let pret = false;
    for (let i = 0; i < 600 && !pret; i++) { pret = await p.eval(`return /Modèle prêt/.test(document.querySelector('#etatModele').textContent) || /pas pu/.test(document.querySelector('#etatModele').textContent)`); if (!pret) await pause(500); }
    const etat = await p.eval(`return document.querySelector('#etatModele').textContent`);
    verifier('1. Le modèle se charge depuis la page ouverte en file://', /Modèle prêt/.test(etat || ''), `${etat} (${((Date.now() - t0) / 1000).toFixed(0)} s depuis l'ouverture)`);
    if (reference) {
      const R = JSON.parse(fs.readFileSync(reference, 'utf8'));
      const t1 = Date.now();
      const js = await p.eval(`return await window.relecteurTest.lire(${JSON.stringify(R.map(x => x.phrase))}, () => {})`);
      const s = (Date.now() - t1) / 1000;
      const norm = a => [...new Set(a.map(w => w.toLowerCase()))].sort().join('|');
      let ok = 0; const ex = [];
      R.forEach((x, i) => { const same = norm(x.nies) === norm(js[i].nies) && norm(x.att) === norm(js[i].att); if (same) ok++; else if (ex.length < 5) ex.push(`${x.phrase.slice(0, 80)} | python ${x.nies}/${x.att} | js ${js[i].nies}/${js[i].att}`); });
      verifier('2. Mêmes lectures que le relecteur Python', ok / R.length >= 0.99, `${ok}/${R.length} phrases identiques ; ${s.toFixed(0)} s, ${(1000 * s / R.length).toFixed(0)} ms par phrase`);
      ex.forEach(e => console.log('     ' + e));
    }
    if (archive) {
      const t2 = Date.now();
      await p.fichiers('#fichier', [path.resolve(archive)]);
      let fini = false; for (let i = 0; i < 1200 && !fini; i++) { fini = await p.eval(`return !!document.querySelector('#resultat h2') || !!document.querySelector('#resultat .alerte')`); if (!fini) await pause(500); }
      const r = await p.eval(`return { titres: [...document.querySelectorAll('#resultat h2')].map(h => h.textContent), lignes: document.querySelectorAll('#resultat table tr').length, texte: document.querySelector('#texteProgression').textContent }`);
      verifier('3. Archive exportée lue : tableau des familles et désaccords', r && r.titres.length === 2, `${r && r.texte} ; ${((Date.now() - t2) / 1000).toFixed(0)} s`);
    }
    verifier('4. Aucune erreur, aucune requête réseau', p.journal.length === 0, p.journal.slice(0, 4).join(' ; '));
  } finally { p.fermer(); proc.kill(); }
  console.log(`\n${nav} : ${res.filter(Boolean).length}/${res.length} vérifications réussies en ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  process.exit(0);
})();
