// Compare le découpeur JavaScript à la bibliothèque Python (fichier de référence produit par transformers).
// Usage : node verifier_decoupeur.js <tok_ref.jsonl>
const fs = require('fs'), D = require('./decoupeur.js');
const d = new D(JSON.parse(fs.readFileSync(__dirname + '/vocab.json', 'utf8')));
let ok = 0, n = 0; const ex = [];
for (const l of fs.readFileSync(process.argv[2], 'utf8').trim().split('\n')) {
  const r = JSON.parse(l), e = d.encoder(r.mots, 100000);
  n++; if (JSON.stringify(e.ids) === JSON.stringify(r.ids)) ok++; else if (ex.length < 5) ex.push([r.mots.join(' '), r.ids.slice(0, 20), e.ids.slice(0, 20)]);
}
console.log(`${ok}/${n} phrases découpées à l'identique`); ex.forEach(x => console.log(JSON.stringify(x)));
