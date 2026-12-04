# Fidélité d'un modèle ONNX compressé par rapport au modèle ONNX float32 : part des mots où la décision
# (nié / attendu / rien) est la même, sur des phrases fictives d'apprentissage (pas une mesure de justesse).
# Usage : python onnx_fidelite.py <phrases.jsonl> <ref.onnx> <compresse.onnx> [n]
import json, sys, os, numpy as np, onnxruntime as ort
for _k, _v in (('HF_HUB_OFFLINE', '1'), ('TRANSFORMERS_OFFLINE', '1')): os.environ.setdefault(_k, _v)
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modele'))
X = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')][:int(sys.argv[4]) if len(sys.argv) > 4 else 500]
S = [ort.InferenceSession(p, providers=['CPUExecutionProvider']) for p in sys.argv[2:4]]
def decide(s, x):
    e = tok([x['mots']], is_split_into_words=True, return_tensors='np')
    z = s.run(None, {'input_ids': e['input_ids'].astype(np.int64), 'attention_mask': e['attention_mask'].astype(np.int64)})[0][0]
    d, vus = [], set()
    for t, w in enumerate(e.word_ids(0)):
        if w is None or w in vus: continue
        vus.add(w); d.append('n' if z[t, 0] > 0 else 'a' if z[t, 1] > 0 else '-')
    return d
mots = egaux = phrases = 0
for x in X:
    a, b = decide(S[0], x), decide(S[1], x)
    mots += len(a); egaux += sum(u == v for u, v in zip(a, b)); phrases += (a == b)
print(f'{len(X)} phrases : décisions identiques pour {100 * egaux / mots:.2f} % des mots et {100 * phrases / len(X):.1f} % des phrases')
