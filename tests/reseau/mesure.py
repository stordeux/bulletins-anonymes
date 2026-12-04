# Mesure commune (même définition que tests/negations-test.js) : pour chaque phrase, ensemble des mots niés
# (resp. attendus) prédits contre attendus ; phrase juste si les deux ensembles sont égaux.
import json

def mesurer(gold_path, pred_path):
    G = [json.loads(l) for l in open(gold_path, encoding='utf-8')]
    P = [json.loads(l) for l in open(pred_path, encoding='utf-8')]
    assert len(G) == len(P)
    res = {}
    for cle, champ in [('négations', 'nies'), ('attentes', 'att')]:
        n = ok = vp = fp = fn = 0
        for g, p in zip(G, P):
            a = g['gold_nies'] if champ == 'nies' else g['gold_att']
            if a is None: continue
            a = set(a); o = set(w.lower() for w in p[champ])
            tp = len(a & o); vp += tp; fp += len(o) - tp; fn += len(a) - tp; n += 1
            ok += (o == a)
        res[cle] = {'phrases': n, 'justes': ok / n, 'precision': vp / max(vp + fp, 1), 'rappel': vp / max(vp + fn, 1)}
    return res

def afficher(res, titre):
    print(titre)
    for k, r in res.items():
        print(f"  {k:10s} justes {100*r['justes']:5.1f} %  précision {100*r['precision']:5.1f} %  rappel {100*r['rappel']:5.1f} %  ({r['phrases']} phrases)")
