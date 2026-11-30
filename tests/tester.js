// Teste la lecture des bulletins sous Node, sur un dossier de PDF (récursif).
// Usage : node tests/tester.js <dossier> [--detail motif] [--json]
// Nécessite pdfjs-dist (chemin donné par la variable PDFJS, sinon ../lib/node_modules).
const fs = require('fs'), path = require('path');
const PDFJS = process.env.PDFJS || path.join(__dirname, '..', 'outils', 'node_modules', 'pdfjs-dist', 'legacy', 'build', 'pdf.js');
const pdfjs = require(PDFJS);
const Moteur = require('../src/moteur.js');
const { PRENOMS_INSEE } = require('../src/prenoms.js');

const args = process.argv.slice(2);
const dossier = args[0];
const detail = args.includes('--detail') ? args[args.indexOf('--detail') + 1] : null;
const enJson = args.includes('--json');

function lister(d) { return fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? lister(path.join(d, e.name)) : /\.pdf$/i.test(e.name) ? [path.join(d, e.name)] : []); }

async function lirePdf(f) {
  const doc = await pdfjs.getDocument({ data: new Uint8Array(fs.readFileSync(f)), disableFontFace: true, isEvalSupported: false, verbosity: 0 }).promise;
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) { const pg = await doc.getPage(i); pages.push(Moteur.elementsDepuisPdfjs(await pg.getTextContent(), Moteur.couleursCarres(await pg.getOperatorList(), pdfjs.OPS))); }
  return Moteur.lireDocument(pages, path.basename(f));
}

(async () => {
  const tous = [];
  for (const f of lister(dossier)) {
    let bs;
    try { bs = await lirePdf(f); } catch (e) { console.log('ERREUR', path.basename(f), e.message); continue; }
    for (const b of bs) {
      tous.push(b);
      const nNotes = b.matieres.filter(m => m.moyEleve != null).length;
      const nPos = b.matieres.filter(m => m.position != null).length;
      const nComp = b.matieres.reduce((s, m) => s + m.competences.length, 0);
      const nAppr = b.matieres.filter(m => m.appreciation).length;
      const nProf = b.matieres.filter(m => m.profs.length).length;
      console.log(`${path.basename(f).slice(0, 60).padEnd(60)} | ${b.periode || '?'} ${b.annee || '?'} cl=${b.classe || '?'} | mat=${b.matieres.length} notes=${nNotes} pos=${nPos} comp=${nComp} appr=${nAppr} prof=${nProf} | avis=${b.avis ? 'oui' : 'NON'} abs=${b.demiJournees ?? '?'} ${b.alertes.join(' ')}`);
      if (detail && f.includes(detail)) console.log(JSON.stringify(b, null, 1));
    }
  }
  if (enJson) {
    const table = Moteur.construireTable(tous, null, PRENOMS_INSEE);
    const ps = Moteur.pseudonymiser(tous, table, PRENOMS_INSEE);
    console.log('ELEVES', Object.values(table.eleves).map(e => `${e.code}:${e.genre} (${e.sourceGenre})`).join(' | '));
    console.log('PROFS', Object.keys(table.profs).length);
    console.log('FUITES', ps.fuites);
    console.log('SUSPECTS', ps.suspects.map(s => `${s.mot}×${s.n}`).join(', '));
  }
})();
// --chercher MOT : affiche les champs (après lecture) qui contiennent MOT
if (process.argv.includes('--chercher')) {
  const mot = process.argv[process.argv.indexOf('--chercher') + 1];
  (async () => {
    for (const f of lister(dossier)) {
      const bs = await lirePdf(f);
      for (const b of bs) {
        for (const [k, v] of Object.entries(b)) if (typeof v === 'string' && v.includes(mot)) console.log('TROUVE', path.basename(f), k, '|', v.slice(0, 160));
        for (const m of b.matieres) if (m.appreciation.includes(mot)) console.log('TROUVE', path.basename(f), m.matiere, '|', m.appreciation.slice(0, 160));
      }
    }
  })();
}
