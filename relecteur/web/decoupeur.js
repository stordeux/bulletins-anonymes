// Découpeur de mots de CamemBERT (modèle « Unigram » de SentencePiece), recodé en JavaScript, sans dépendance.
// Reproduit AutoTokenizer(...)(mots, is_split_into_words=True) : chaque mot devient « ▁mot » (normalisé NFKC),
// découpé en morceaux du vocabulaire par l'algorithme de Viterbi (somme des scores maximale) ; <s> … </s> autour.
// Vérifié contre la bibliothèque Python sur des milliers de phrases (relecteur/web/verifier_decoupeur.js).
'use strict';
function Decoupeur(vocab) {
  const index = new Map();
  vocab.pieces.forEach((p, i) => { if (!index.has(p) && !/^<.*>/.test(p)) index.set(p, i); });
  let maxLong = 0, minScore = Infinity;
  for (const [p, i] of index) { maxLong = Math.max(maxLong, [...p].length); minScore = Math.min(minScore, vocab.scores[i]); }
  const scoreInconnu = minScore - 10;
  const cache = new Map();
  function morceaux(mot) {
    const deja = cache.get(mot); if (deja) return deja;
    const c = [...('▁' + mot.normalize('NFKC'))], n = c.length;
    const meilleur = new Float64Array(n + 1).fill(-Infinity), debut = new Int32Array(n + 1), id = new Int32Array(n + 1);
    meilleur[0] = 0;
    for (let i = 0; i < n; i++) {
      if (meilleur[i] === -Infinity) continue;
      let trouve = false;
      for (let l = 1; l <= maxLong && i + l <= n; l++) {
        const p = c.slice(i, i + l).join(''), k = index.get(p);
        if (k === undefined) continue;
        if (l === 1) trouve = true;
        const s = meilleur[i] + vocab.scores[k];
        if (s > meilleur[i + l]) { meilleur[i + l] = s; debut[i + l] = i; id[i + l] = k; }
      }
      if (!trouve) {                                       // caractère absent du vocabulaire : <unk>
        const s = meilleur[i] + scoreInconnu;
        if (s > meilleur[i + 1]) { meilleur[i + 1] = s; debut[i + 1] = i; id[i + 1] = vocab.unk; }
      }
    }
    const res = [];
    for (let j = n; j > 0; j = debut[j]) res.push(id[j]);
    res.reverse();
    const fus = res.filter((x, k) => !(x === vocab.unk && res[k - 1] === vocab.unk));   // <unk> consécutifs fusionnés
    if (cache.size < 50000) cache.set(mot, fus);
    return fus;
  }
  // mots → { ids, motDe } ; motDe[t] = indice du mot du jeton t (ou -1 pour <s>, </s>)
  this.encoder = (mots, max = 256) => {
    const ids = [vocab.bos], motDe = [-1];
    mots.forEach((w, k) => { for (const x of morceaux(w)) { if (ids.length < max - 1) { ids.push(x); motDe.push(k); } } });
    ids.push(vocab.eos); motDe.push(-1);
    return { ids, motDe };
  };
}
if (typeof module !== 'undefined') module.exports = Decoupeur;
