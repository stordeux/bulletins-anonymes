// Vérifie qu'aucun nom réel (élève, professeur) lu dans des bulletins PDF locaux ne figure
// dans les fichiers suivis par git, ni dans les archives de dist/. Sert avant chaque push
// (crochet .git/hooks/pre-push), puisque le dépôt est public.
// Usage : node outils/verifier-noms.js <dossier de PDF> [autre dossier…]
// Sortie : code 0 si rien n'est trouvé, 1 sinon (les noms trouvés ne sont affichés qu'en local).
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const pdfjs = require(path.join(__dirname, 'node_modules', 'pdfjs-dist', 'legacy', 'build', 'pdf.js'));
const M = require('../src/moteur.js');
const racine = path.join(__dirname, '..');
const lister = d => fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? lister(path.join(d, e.name)) : /\.pdf$/i.test(e.name) ? [path.join(d, e.name)] : []) : [];
const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase();

(async () => {
  const noms = new Set();
  for (const f of process.argv.slice(2).flatMap(lister)) {
    const doc = await pdfjs.getDocument({ data: new Uint8Array(fs.readFileSync(f)), verbosity: 0 }).promise;
    const pages = [];
    for (let i = 1; i <= doc.numPages; i++) pages.push(M.elementsDepuisPdfjs(await (await doc.getPage(i)).getTextContent()));
    for (const b of M.lireDocument(pages, f)) {
      const ajouter = s => s.replace(/^(M\.|Mme|MME|Mlle|Mr)\s*/, '').split(/[\s,-]+/).forEach(w => { if (w.length >= 3 && w !== 'CNED') noms.add(norm(w)); });
      if (b.eleve) ajouter(b.eleve);
      b.matieres.forEach(m => m.profs.forEach(ajouter));
      b.profsPrincipaux.forEach(ajouter);
    }
  }
  if (!noms.size) { console.log('verifier-noms : aucun bulletin local lu, vérification impossible.'); process.exit(1); }
  const fichiers = execSync('git ls-files', { cwd: racine, encoding: 'utf8' }).split('\n').filter(Boolean).map(f => path.join(racine, f));
  const textes = fichiers.filter(f => /\.(js|html|txt|md|cmd|json|py)$/i.test(f)).map(f => [f, fs.readFileSync(f, 'utf8')]);
  // archives de dist/ : texte des fichiers (format zip non compressé, lisible directement)
  for (const z of fs.existsSync(path.join(racine, 'dist')) ? fs.readdirSync(path.join(racine, 'dist')).filter(n => n.endsWith('.zip')) : [])
    textes.push([path.join('dist', z), fs.readFileSync(path.join(racine, 'dist', z), 'utf8')]);
  let trouves = 0;
  // Exclus de la recherche : le code de pdf.js (bibliothèque de tiers, dont des noms de variables
  // ressemblent à des noms), la liste publique des prénoms INSEE, et le nom complet de l'auteur
  // tel qu'il est écrit dans LICENCE.txt (« Copyright (c) <année> <Prénom Nom>. »).
  // La ligne de données de Lexique (LEXIQUE_FR, mots du français publics, codés par préfixe) est exclue de même :
  // des noms de famille qui sont aussi des mots courants y figurent.
  const SANS_PDFJS = t => t.replace(/<script>\/\* outils\/node_modules\/[\s\S]*?<\/script>/g, '');
  const AUTEUR = norm(/Copyright \(c\) \d{4} ([^.\r\n]+)\./.exec(fs.readFileSync(path.join(racine, 'LICENCE.txt'), 'utf8'))[1].trim());
  const pageBrute = fs.readFileSync(path.join(racine, 'bulletins.html'));
  for (const [f, t0] of textes) {
    let t1 = t0;
    if (f.endsWith('.zip')) t1 = t1.split(pageBrute.toString('utf8')).join(SANS_PDFJS(pageBrute.toString('utf8')));
    // + relecteur : vocabulaire public de CamemBERT (vocab.json, « const VOCAB = ») et lignes base64 (modèle,
    //   WebAssembly), où des suites de lettres peuvent ressembler à un nom.
    t1 = SANS_PDFJS(t1).split('\n').filter(l => !/(PRENOMS_INSEE|LEXIQUE_FR) = "|^\{"pieces":|const VOCAB = \{"pieces"|^RELECTEUR_MODELE\.push\(|ORT_WASM_B64 = "/.test(l)).join('\n');
    const t = norm(t1).split(AUTEUR).join('').split(AUTEUR.replace(/ /g, '.') + '@').join('@');  // et son adresse prenom.nom@
    for (const w of noms) if (new RegExp(`(?<![A-Z0-9])${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![A-Z0-9])`).test(t)) { trouves++; console.log(`NOM TROUVÉ : ${w} dans ${path.relative(racine, f)}`); }
  }
  console.log(`verifier-noms : ${noms.size} noms cherchés dans ${textes.length} fichiers, ${trouves} trouvé(s).`);
  process.exit(trouves ? 1 : 0);
})();
