// Fabrique l'archive à publier : dist/BulletinsAnonymes-<version>.zip, qui contient
// bulletins.html, LISEZMOI.html, LICENCES.txt, installer.cmd et desinstaller.cmd.
// Usage (depuis le dossier du projet) : node outils/construire.js && node outils/paquet.js
const fs = require('fs'), path = require('path');
const Moteur = require('../src/moteur.js');
const racine = path.join(__dirname, '..');
const version = JSON.parse(fs.readFileSync(path.join(__dirname, 'package.json'), 'utf8')).versionAppli;
const crlf = t => t.replace(/\r?\n/g, '\r\n');   // les .cmd et .txt Windows veulent CRLF
const fichiers = [
  ['bulletins.html', 'bulletins.html', false],
  ['LISEZMOI.html', 'LISEZMOI.html', false],
  ['LICENCE.txt', 'LICENCE.txt', true],
  ['LICENCES.txt', 'installeur/LICENCES.txt', true],
  ['installer.cmd', 'installeur/installer.cmd', true],
  ['desinstaller.cmd', 'installeur/desinstaller.cmd', true],
].map(([nom, src, w]) => { const t = fs.readFileSync(path.join(racine, src), 'utf8'); return { nom: `BulletinsAnonymes-${version}/${nom}`, texte: w ? crlf(t) : t }; });
(async () => {
  fs.mkdirSync(path.join(racine, 'dist'), { recursive: true });
  const sortie = path.join(racine, 'dist', `BulletinsAnonymes-${version}.zip`);
  fs.writeFileSync(sortie, Buffer.from(await Moteur.zip(fichiers).arrayBuffer()));
  console.log(sortie, Math.round(fs.statSync(sortie).size / 1024), 'Ko');
  // même archive sous un nom fixe : le lien …/releases/latest/download/BulletinsAnonymes.zip
  // reste valable d'une version à l'autre
  fs.copyFileSync(sortie, path.join(racine, 'dist', 'BulletinsAnonymes.zip'));
})();
