// Test de bout en bout de bulletins.html dans Chrome sans fenêtre (piloté en local par le
// protocole DevTools, aucune connexion extérieure) : dépôt des PDF, analyses, export .zip,
// relevé des erreurs de la console et des violations de la règle « aucun réseau ».
// Usage : node tests/navigateur.js <dossier de PDF> <dossier de sortie>
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const [dossier, sortie] = process.argv.slice(2);
const lister = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? lister(path.join(d, e.name)) : /\.pdf$/i.test(e.name) ? [path.resolve(d, e.name)] : []);
const pause = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  fs.mkdirSync(sortie, { recursive: true });
  const profil = path.join(sortie, 'profil-chrome');
  const port = 9333;
  const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profil}`, '--no-first-run', '--window-size=1280,2000',
    'file:///' + path.resolve(__dirname, '..', 'bulletins.html').replace(/\\/g, '/')], { stdio: 'ignore' });
  let cibles;
  for (let i = 0; i < 50; i++) { try { cibles = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (cibles.some(c => c.type === 'page')) break; } catch { } await pause(200); }
  const ws = new WebSocket(cibles.find(c => c.type === 'page').webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  let id = 0; const attentes = new Map(); const journal = [];
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && attentes.has(m.id)) { attentes.get(m.id)(m); attentes.delete(m.id); return; }
    if (m.method === 'Runtime.exceptionThrown') journal.push('EXCEPTION ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) journal.push(m.params.type.toUpperCase() + ' ' + m.params.args.map(a => a.value ?? a.description).join(' '));
    if (m.method === 'Log.entryAdded') journal.push('LOG ' + m.params.entry.level + ' ' + m.params.entry.text);
    if (m.method === 'Network.requestWillBeSent' && !/^(file|data|blob):/.test(m.params.request.url)) journal.push('RESEAU ' + m.params.request.url);
    if (m.method === 'Page.javascriptDialogOpening') { journal.push('DIALOGUE ' + m.params.message); envoyer('Page.handleJavaScriptDialog', { accept: true }); }
  };
  const envoyer = (method, params = {}) => new Promise(r => { const i = ++id; attentes.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const evaluer = async expr => (await envoyer('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result?.result?.value;
  for (const d of ['Runtime', 'Log', 'Page', 'Network', 'DOM']) await envoyer(d + '.enable');
  await envoyer('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: path.resolve(sortie) });
  await envoyer('Page.reload'); await pause(1500);

  const fichiers = lister(dossier);
  const doc = await envoyer('DOM.getDocument');
  const input = await envoyer('DOM.querySelector', { nodeId: doc.result.root.nodeId, selector: '#choix' });
  const t0 = Date.now();
  await envoyer('DOM.setFileInputFiles', { nodeId: input.result.nodeId, files: fichiers });
  for (let i = 0; i < 600; i++) { if (await evaluer("!document.querySelector('#etape4').hidden && document.querySelector('#progression').hidden")) break; await pause(500); }
  console.log(`${fichiers.length} PDF lus en ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  console.log('Lecture :', await evaluer("document.querySelector('#resume-lecture p').innerText"));
  console.log('Élèves :', await evaluer("[...document.querySelectorAll('#table-eleves tbody tr')].map(r=>r.cells[0].innerText+':'+r.cells[2].querySelector('select').value).join(' ')"));
  console.log('Profs :', await evaluer("document.querySelectorAll('#table-profs tbody tr').length"));
  console.log('Contrôle :', await evaluer("document.querySelector('#suspects').innerText.slice(0,300)"));
  console.log('Sections d\'analyse :', await evaluer("[...document.querySelectorAll('#analyses h3')].map(h=>h.innerText).join(' | ')"));
  // rapport de signalement (pour vérifier qu'il ne contient aucun nom réel)
  await evaluer("document.querySelector('footer .signaler').click()"); await pause(300);
  fs.writeFileSync(path.join(sortie, 'signalement.txt'), await evaluer("document.querySelector('#sig-diag').value + '\\n' + decodeURIComponent(document.querySelector('#sig-mail').getAttribute('href'))"));
  const png = await envoyer('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
  fs.writeFileSync(path.join(sortie, 'ecran.png'), Buffer.from(png.result.data, 'base64'));
  await evaluer("document.querySelector('#exp-zip').click()");
  await pause(3000);
  console.log('Téléchargés :', fs.readdirSync(sortie).filter(f => /\.(zip|json|html|csv)$/.test(f)).join(', '));
  console.log('Journal :', journal.length ? '\n  ' + journal.slice(0, 30).join('\n  ') : 'rien (ni erreur, ni requête réseau)');
  ws.close(); chrome.kill();
  process.exit(0);
})();
