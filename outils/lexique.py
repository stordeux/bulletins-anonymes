"""Fabrique src/lexique.js à partir de la base lexicale publique Lexique 3.83 (Lexique383.tsv).

Lexique 3.83 — New, B., Pallier, C. et al., http://www.lexique.org — licence CC BY-SA 4.0.
L'extrait produit est une adaptation de cette base : il reste sous CC BY-SA 4.0 (en-tête du fichier).

Pour chaque forme écrite, on garde seulement ce que l'appli consulte (dictionnaire, sans IA) :
- la nature de la lecture la plus fréquente (A adjectif, N nom, V verbe, D adverbe, X auxiliaire,
  P pronom personnel, O autre) ;
- des marques : m = forme d'un verbe modal ou semi-auxiliaire (falloir, devoir, pouvoir, savoir,
  laisser, faire, aller, vouloir), p = pronom personnel, x = auxiliaire être/avoir, d = adverbe ;
- la forme de base pour regrouper masculin, féminin et pluriel : lemme des adjectifs et des noms,
  masculin singulier des participes passés (impliquées -> impliqué).
Format : formes triées, codage par préfixe commun (1 caractère = longueur du préfixe partagé avec la
forme précédente, + 48), puis « ~ », la nature, les marques, et éventuellement « = » + nombre de
lettres à retirer (+ 48) + lettres à ajouter pour obtenir la forme de base. Entrées séparées par « | ».
Usage : python3 -I outils/lexique.py chemin/vers/Lexique383.tsv
"""
import sys, csv, json, hashlib, pathlib, collections, re

SOURCE = pathlib.Path(sys.argv[1])
SHA = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
MODAUX = {"falloir", "devoir", "pouvoir", "savoir", "laisser", "faire", "aller", "vouloir"}
NATURE = {"ADJ": "A", "NOM": "N", "VER": "V", "ADV": "D", "AUX": "X", "PRO:per": "P"}

freq = lambda r: float(r["freqfilms2"] or 0) + float(r["freqlivres"] or 0)
lignes = list(csv.DictReader(open(SOURCE, encoding="utf-8", newline=""), delimiter="\t"))
formes = collections.defaultdict(list)
for r in lignes:
    formes[r["ortho"]].append(r)

# masculin singulier du participe passé de chaque verbe
part = {}
for r in lignes:
    if r["cgram"] == "VER" and "par:pas" in r["infover"] and r["genre"] in ("m", "") and r["nombre"] in ("s", ""):
        if r["lemme"] not in part or freq(r) > freq(part[r["lemme"]]):
            part[r["lemme"]] = r
part = {k: r["ortho"] for k, r in part.items()}

def meilleure(rs):
    best = max(rs, key=freq)
    # un nom dont la forme est son propre lemme l'emporte s'il est presque aussi fréquent (« moyenne »)
    noms = [r for r in rs if r["cgram"] == "NOM" and r["lemme"] == r["ortho"]]
    if noms and best["cgram"] != "NOM" and freq(noms[0]) >= 0.5 * freq(best):
        return noms[0]
    return best

entrees = []
for w, rs in formes.items():
    if not re.fullmatch(r"[^\W\d_]+(?:-[^\W\d_]+)*", w):
        continue
    b = meilleure(rs)
    nature = NATURE.get(b["cgram"], "O")
    marques = ""
    if any(r["cgram"] in ("VER", "AUX") and r["lemme"] in MODAUX for r in rs): marques += "m"
    if any(r["cgram"] == "PRO:per" for r in rs): marques += "p"
    if any(r["cgram"] == "AUX" for r in rs): marques += "x"
    if b["cgram"] == "ADV": marques += "d"
    base = None
    if b["cgram"] in ("ADJ", "NOM"):
        base = b["lemme"]
    elif b["cgram"] == "VER" and "par:pas" in b["infover"]:
        base = part.get(b["lemme"])
    info = nature + marques
    if base and base != w and re.fullmatch(r"[^\W\d_]+(?:-[^\W\d_]+)*", base):
        k = 0
        while k < min(len(w), len(base)) and w[k] == base[k]:
            k += 1
        if len(w) - k <= 40:
            info += "=" + chr(48 + len(w) - k) + base[k:]
    entrees.append((w, info))

entrees.sort()
morceaux, prec = [], ""
for w, info in entrees:
    k = 0
    while k < min(len(prec), len(w), 60) and prec[k] == w[k]:
        k += 1
    morceaux.append(chr(48 + k) + w[k:] + "~" + info)
    prec = w
texte = "|".join(morceaux)
sortie = pathlib.Path(__file__).resolve().parent.parent / "src" / "lexique.js"
sortie.write_text(
    "// Extrait de Lexique 3.83 (New, B., Pallier, C., Ferrand, L., Matos, R. et al., http://www.lexique.org),\n"
    "// base lexicale du français sous licence Creative Commons BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.fr).\n"
    "// Cet extrait est une adaptation de cette base (nature, forme de base, marques) : il est diffusé sous la même\n"
    "// licence CC BY-SA 4.0. Le reste de l'appli garde sa propre licence (LICENCE.txt).\n"
    f"// Généré par outils/lexique.py à partir de Lexique383.tsv (sha256 {SHA}).\n"
    "// Format : voir outils/lexique.py.\n"
    f"const LEXIQUE_FR = {json.dumps(texte, ensure_ascii=False)};\n"
    "if (typeof module !== 'undefined') module.exports = { LEXIQUE_FR };\n",
    encoding="utf-8")
print(f"{len(entrees)} formes, {round(sortie.stat().st_size / 1024)} Ko -> {sortie}")
print("sha256 de la source :", SHA)
