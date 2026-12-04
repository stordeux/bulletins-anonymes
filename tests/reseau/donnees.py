# Prépare les données de l'essai « réseau de neurones » (hors de l'appli).
# Apprentissage : tests/genere/*.json et tests/negations-independantes*.json ; test : tests/genere-test/*.json.
# Chaque phrase devient une liste de mots avec deux étiquettes par mot : nie (0/1) et att (0/1, ou None si le jeu
# n'étiquette pas les attentes). Découpage des mots proche de celui de l'appli (src/moteur.js, jetons()).
# Usage : python -I tests/reseau/donnees.py <dossier de sortie>
import json, glob, os, re, random, sys

MOT = re.compile(r"[^\W_][\w-]*|[.,;:!?()]")
HYPHEN = re.compile(r"^(.+)-(vous|toi|nous|moi|le|la|les|lui|leur|en|y)$")

def mots(phrase):
    p = phrase.replace("’", "'")
    res = []
    for m in MOT.finditer(p):
        w = m.group(0)
        h = HYPHEN.match(w)
        if h and not h.group(1).endswith('-t'):
            res += [h.group(1), h.group(2)]
        else:
            res.append(w)
    return res

def convertir(x):
    ws = mots(x['phrase'])
    low = [w.lower() for w in ws]
    nies = set(w.lower() for w in x['nies'])
    att = set(w.lower() for w in x['attendus']) if 'attendus' in x else None
    return {'phrase': x['phrase'], 'mots': ws,
            'nie': [1 if w in nies else 0 for w in low],
            'att': None if att is None else [1 if w in att else 0 for w in low],
            'gold_nies': sorted(nies), 'gold_att': None if att is None else sorted(att)}

def main(sortie):
    racine = os.path.join(os.path.dirname(__file__), '..')
    app = sorted(glob.glob(os.path.join(racine, 'genere', '*.json'))) + sorted(glob.glob(os.path.join(racine, 'negations-independantes*.json')))
    test = sorted(glob.glob(os.path.join(racine, 'genere-test', '*.json')))
    os.makedirs(sortie, exist_ok=True)
    A = [convertir(x) for f in app for x in json.load(open(f, encoding='utf-8'))]
    random.Random(2026).shuffle(A)
    nval = len(A) // 20                                   # 5 % de validation, tirés de l'apprentissage
    for nom, L in [('apprentissage', A[nval:]), ('validation', A[:nval]),
                   ('test', [convertir(x) for f in test for x in json.load(open(f, encoding='utf-8'))])]:
        with open(os.path.join(sortie, nom + '.jsonl'), 'w', encoding='utf-8') as o:
            for x in L: o.write(json.dumps(x, ensure_ascii=False) + '\n')
        print(nom, len(L), 'phrases ;', sum(x['att'] is not None for x in L), 'avec attentes étiquetées')

if __name__ == '__main__':
    main(sys.argv[1])
