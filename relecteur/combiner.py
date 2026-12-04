# Combinaison des règles de l'appli et du relecteur (modèle ONNX compressé, celui du navigateur), mot par mot :
#   mot attendu  si  (les règles le disent et logit_att > s_oui)  ou  (les règles ne le disent pas et logit_att > s_non)
# (de même pour « nié »). Les seuils sont choisis sur un jeu de RÉGLAGE (jamais sur le jeu de test final).
# Usage : python combiner.py regler <reglage.jsonl> <pred_regles.jsonl>          → écrit combinaison.json (seuils)
#         python combiner.py mesurer <test.jsonl> <pred_regles.jsonl> [combinaison.json]
import json, os, sys
import numpy as np, onnxruntime as ort
for k, v in (('HF_HUB_OFFLINE', '1'), ('TRANSFORMERS_OFFLINE', '1'), ('USE_HUB_KERNELS', '0')): os.environ.setdefault(k, v)
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI); sys.path.insert(0, os.path.join(ICI, '..', 'tests', 'reseau'))
from relecteur import mots
from transformers import AutoTokenizer

def logits(X):
    tok = AutoTokenizer.from_pretrained(os.path.join(ICI, 'modele'))
    s = ort.InferenceSession(os.path.join(ICI, 'onnx', 'relecteur-int8pc.onnx'), providers=['CPUExecutionProvider'])
    res = []
    for x in X:
        w = mots(x['phrase']); e = tok([w], is_split_into_words=True, return_tensors='np')
        z = s.run(None, {'input_ids': e['input_ids'].astype(np.int64), 'attention_mask': e['attention_mask'].astype(np.int64)})[0][0]
        zn, za, vus = [0.0] * len(w), [0.0] * len(w), set()
        for t, k in enumerate(e.word_ids(0)):
            if k is None or k in vus: continue
            vus.add(k); zn[k], za[k] = float(z[t, 0]), float(z[t, 1])
        res.append((w, zn, za))
    return res

def decider(L, R, s):
    out = []
    for (w, zn, za), r in zip(L, R):
        rn, ra = set(x.lower() for x in r['nies']), set(x.lower() for x in r['att'])
        n = [m for m, z in zip(w, zn) if (z > s['n_oui'] if m.lower() in rn else z > s['n_non'])]
        a = [m for m, z in zip(w, za) if m not in n and (z > s['a_oui'] if m.lower() in ra else z > s['a_non'])]
        out.append({'nies': n, 'att': a})
    return out

def score(G, P, champ):
    ok = 0
    for g, p in zip(G, P):
        a = set(g['gold_nies'] if champ == 'nies' else g['gold_att']); o = set(w.lower() for w in p[champ]); ok += (a == o)
    return ok / len(G)

cmd, f, fr = sys.argv[1:4]
G = [json.loads(l) for l in open(f, encoding='utf-8')]
R = [json.loads(l) for l in open(fr, encoding='utf-8')]
L = logits(G)
if cmd == 'regler':
    grille = [-6, -4, -3, -2, -1, 0, 1, 2, 3, 4, 6, 99]
    best = {}
    for champ, pre in (('nies', 'n'), ('att', 'a')):
        meilleur = (-1, None)
        for so in grille:
            for sn in grille:
                s = {'n_oui': 0, 'n_non': 0, 'a_oui': 0, 'a_non': 0}; s.update(best); s[pre + '_oui'], s[pre + '_non'] = so, sn
                sc = score(G, decider(L, R, s), champ)
                if sc > meilleur[0]: meilleur = (sc, (so, sn))
        best[pre + '_oui'], best[pre + '_non'] = meilleur[1]
        print(f'{champ} : seuils oui={meilleur[1][0]} non={meilleur[1][1]} → {100 * meilleur[0]:.1f} % (réglage)')
    json.dump(best, open(os.path.join(ICI, 'combinaison.json'), 'w'), indent=1)
else:
    s = json.load(open(sys.argv[4] if len(sys.argv) > 4 else os.path.join(ICI, 'combinaison.json')))
    from mesure import afficher, mesurer
    P = decider(L, R, s)
    tmp = os.path.join(os.environ.get('TEMP', '.'), 'pred_combinaison.jsonl')
    with open(tmp, 'w', encoding='utf-8') as o:
        for p in P: o.write(json.dumps(p, ensure_ascii=False) + '\n')
    afficher(mesurer(f, tmp), f'Combinaison règles + relecteur (seuils {s})')
