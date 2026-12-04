// Construit le relecteur pour le navigateur :
//   relecteur.html        page autonome (ONNX Runtime Web, découpeur, vocabulaire, code), hors ligne
//   relecteur-modele/NN.js  le modèle ONNX compressé (8 bits), en morceaux base64 chargés par <script>
//                           (une page ouverte en double-clic ne peut pas lire un fichier voisin autrement)
// Usage : node outils/construire-relecteur.js [modèle .onnx] [dossier de sortie]
'use strict';
const fs = require('fs'), path = require('path');
const R = path.join(__dirname, '..');
const onnx = process.argv[2] || path.join(R, 'relecteur', 'onnx', 'relecteur-int8pc.onnx');
const SORTIE = process.argv[3] || path.join(R, 'dist', 'relecteur');
const ORT = path.join(__dirname, 'node_modules', 'onnxruntime-web', 'dist');
const version = require('./package.json').versionAppli;
const MORCEAU = 8 * 1024 * 1024;

fs.rmSync(SORTIE, { recursive: true, force: true });
fs.mkdirSync(path.join(SORTIE, 'relecteur-modele'), { recursive: true });
const m = fs.readFileSync(onnx), scripts = [];
for (let i = 0, k = 0; i < m.length; i += MORCEAU, k++) {
  const nom = `relecteur-modele/${String(k).padStart(2, '0')}.js`;
  fs.writeFileSync(path.join(SORTIE, nom), `RELECTEUR_MODELE.push("${m.subarray(i, i + MORCEAU).toString('base64')}");\n`);
  scripts.push(`<script src="${nom}"></script>`);
}
const lire = f => fs.readFileSync(f, 'utf8');
let page = lire(path.join(R, 'relecteur', 'web', 'page.html'));
const remplacer = (cle, valeur) => { page = page.split(cle).join(valeur); };
remplacer('@ORT_JS@', lire(path.join(ORT, 'ort.wasm.min.js')).replace(/\/\/# sourceMappingURL=.*$/m, ''));
remplacer('@ORT_GLUE@', JSON.stringify(lire(path.join(ORT, 'ort-wasm-simd-threaded.mjs')).replace(/\/\/# sourceMappingURL=.*$/m, '')).replace(/<\/script/gi, '<\\/script'));
remplacer('@ORT_WASM@', fs.readFileSync(path.join(ORT, 'ort-wasm-simd-threaded.wasm')).toString('base64'));
remplacer('@VOCAB@', lire(path.join(R, 'relecteur', 'web', 'vocab.json')));
remplacer('@DECOUPEUR@', lire(path.join(R, 'relecteur', 'web', 'decoupeur.js')).replace("if (typeof module !== 'undefined') module.exports = Decoupeur;", ''));
remplacer('@MODELE_SCRIPTS@', scripts.join('\n'));
remplacer('@APP@', lire(path.join(R, 'relecteur', 'web', 'relecteur.js')));
remplacer('@VERSION@', version);
fs.writeFileSync(path.join(SORTIE, 'relecteur.html'), page);
console.log(`relecteur.html : ${(page.length / 1e6).toFixed(1)} Mo ; modèle : ${scripts.length} morceaux, ${(m.length / 1e6).toFixed(0)} Mo (${onnx})`);
