"""Fabrique src/prenoms.js à partir du fichier public INSEE des prénoms (nat2022.csv).

Pour chaque prénom donné au moins 20 fois entre 1995 et 2022, on garde la part de
naissances féminines (0 à 100). L'appli s'en sert seulement pour PROPOSER un genre,
toujours à vérifier à la main.
Usage : python outils/prenoms_insee.py chemin/vers/nat2022.csv
"""
import sys, unicodedata, collections, json, pathlib

def cle(p):
    p = unicodedata.normalize("NFD", p.upper())
    return "".join(c for c in p if unicodedata.category(c) != "Mn").replace(" ", "-")

tot = collections.defaultdict(lambda: [0, 0])  # [garçons, filles]
with open(sys.argv[1], encoding="utf-8") as f:
    next(f)
    for ligne in f:
        sexe, prenom, annee, nombre = ligne.rstrip("\n").split(";")
        if prenom.startswith("_") or not annee.isdigit() or not 1995 <= int(annee) <= 2022:
            continue
        tot[cle(prenom)][int(sexe) - 1] += int(nombre)

items = sorted((k, round(100 * f / (g + f))) for k, (g, f) in tot.items() if g + f >= 20)
texte = ",".join(f"{k}:{p}" for k, p in items)
sortie = pathlib.Path(__file__).resolve().parent.parent / "src" / "prenoms.js"
sortie.write_text(
    "// Source : INSEE, Fichier des prénoms (édition 2023, naissances 1995-2022), données publiques.\n"
    "// Format PRENOM:part de filles en %. Généré par outils/prenoms_insee.py.\n"
    f"const PRENOMS_INSEE = {json.dumps(texte)};\n"
    "if (typeof module !== 'undefined') module.exports = { PRENOMS_INSEE };\n",
    encoding="utf-8")
print(len(items), "prénoms ->", sortie, sortie.stat().st_size, "octets")
