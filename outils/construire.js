// Assemble la page unique bulletins.html à partir de src/page.html : chaque ligne
// « <!-- @inclure chemin --> » est remplacée par le script correspondant, mis en ligne.
// Usage (depuis le dossier du projet) : node outils/construire.js
const fs = require('fs'), path = require('path');
const racine = path.join(__dirname, '..');
const version = JSON.parse(fs.readFileSync(path.join(__dirname, 'package.json'), 'utf8')).versionAppli;
const page = fs.readFileSync(path.join(racine, 'src', 'page.html'), 'utf8').replace(/@VERSION@/g, version);
const sortie = page.replace(/<!-- @inclure (\S+) -->/g, (_, f) => {
  const js = fs.readFileSync(path.join(racine, f), 'utf8').replace(/<\/script/gi, '<\\/script');
  return `<script>/* ${f} */\n${js}\n</script>`;
});
fs.writeFileSync(path.join(racine, 'bulletins.html'), sortie);
console.log('bulletins.html :', Math.round(sortie.length / 1024), 'Ko');
