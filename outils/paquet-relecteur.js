// Fabrique l'archive du relecteur à publier : dist/BulletinsAnonymes-Relecteur-<version>.zip (et la même sous le nom
// fixe BulletinsAnonymes-Relecteur.zip), qui contient relecteur.html, relecteur-modele/NN.js, la notice, les licences,
// installer.cmd et desinstaller.cmd.
// Usage (depuis le dossier du projet) : node outils/construire-relecteur.js && node outils/paquet-relecteur.js
const fs = require('fs'), path = require('path');
const Moteur = require('../src/moteur.js');
const racine = path.join(__dirname, '..');
const version = JSON.parse(fs.readFileSync(path.join(__dirname, 'package.json'), 'utf8')).versionAppli;
const crlf = t => t.replace(/\r?\n/g, '\r\n');   // les .cmd et .txt Windows veulent CRLF
const dossier = `BulletinsAnonymes-Relecteur-${version}`;
const D = path.join(racine, 'dist', 'relecteur');
const fichiers = [
  ['relecteur.html', path.join(D, 'relecteur.html'), false],
  ['LISEZMOI-relecteur.html', path.join(racine, 'relecteur', 'web', 'LISEZMOI-relecteur.html'), false],
  ['LICENCE.txt', path.join(racine, 'LICENCE.txt'), true],
  ['LICENCES-relecteur.txt', path.join(racine, 'installeur-relecteur', 'LICENCES-relecteur.txt'), true],
  ['installer.cmd', path.join(racine, 'installeur-relecteur', 'installer.cmd'), true],
  ['desinstaller.cmd', path.join(racine, 'installeur-relecteur', 'desinstaller.cmd'), true],
  ...fs.readdirSync(path.join(D, 'relecteur-modele')).sort().map(n => [`relecteur-modele/${n}`, path.join(D, 'relecteur-modele', n), false]),
].map(([nom, src, w]) => { const t = fs.readFileSync(src, 'utf8'); return { nom: `${dossier}/${nom}`, texte: w ? crlf(t) : t }; });
if (!fichiers.some(f => f.nom.endsWith('relecteur.html') && f.texte.includes(`Bulletins anonymes ${version}`)))
  throw new Error(`relecteur.html n'est pas de la version ${version} : relancer node outils/construire-relecteur.js`);
(async () => {
  const sortie = path.join(racine, 'dist', `${dossier}.zip`);
  fs.writeFileSync(sortie, Buffer.from(await Moteur.zip(fichiers).arrayBuffer()));
  console.log(sortie, Math.round(fs.statSync(sortie).size / 1e6), 'Mo,', fichiers.length, 'fichiers');
  fs.copyFileSync(sortie, path.join(racine, 'dist', 'BulletinsAnonymes-Relecteur.zip'));
})();
