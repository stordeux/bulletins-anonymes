#!/usr/bin/env python3
"""Générateur de phrases de test « pièges et variété de forme » pour le détecteur
de négations des appréciations de bulletins.

Usage : python -I tests/generateurs/gen_pieges.py <sortie.json>

Écrit un tableau JSON d'objets {"phrase", "nies", "cat"} (environ 10 000 phrases
distinctes), de façon déterministe. Écrit sans lire le code testé.

Convention de « nies » : mots pleins (nom, adjectif, verbe, participe) dont le
sens est nié, refusé ou dit absent, écrits comme dans la phrase, en minuscules ;
jamais les petits mots, modaux, semi-auxiliaires, auxiliaires, adverbes
d'intensité ni les mots négatifs eux-mêmes.
"""
import json
import random
import re
import sys
import unicodedata

GRAINE = 20261204
R = random.Random(GRAINE)

# ---------------------------------------------------------------- élisions
VOY = "aeiouyhéèêëàâîïôûœAEIOUYHÉÈÊËÀÂÎÏÔÛŒ"
ELI = re.compile(r"\b(ne|de|que|le|la|se|je|me|te)\s+(?=[%s])(?!E\d)" % VOY, re.I)


def eli(s):
    s = ELI.sub(lambda m: m.group(1)[:-1] + "'", s)
    s = re.sub(r"\b([Ss])i\s+(ils?)\b", r"\1'\2", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([,.…])", r"\1", s)
    return s


def cap(s):
    return s[:1].upper() + s[1:] if s else s


# ---------------------------------------------------------------- sujets
def sujet_nom():
    """Sujet utilisable après une préposition (jamais il / elle)."""
    g = R.choice("mf")
    pr = "il" if g == "m" else "elle"
    if R.random() < 0.85:
        return {"t": "E%d" % R.randint(1, 40), "p": 3, "g": g, "pr": pr}
    return {"t": "l'élève", "p": 3, "g": g, "pr": pr}


def sujet(p_vous=0.2, vous=True):
    g = R.choice("mf")
    if vous and R.random() < p_vous:
        return {"t": "vous", "p": 5, "g": g, "pr": "vous"}
    r = R.random()
    pr = "il" if g == "m" else "elle"
    if r < 0.45:
        return {"t": "E%d" % R.randint(1, 40), "p": 3, "g": g, "pr": pr}
    if r < 0.7:
        return {"t": "il", "p": 3, "g": "m", "pr": "il"}
    if r < 0.9:
        return {"t": "elle", "p": 3, "g": "f", "pr": "elle"}
    return {"t": "l'élève", "p": 3, "g": g, "pr": pr}


IRR = {
    "être": ("est", "êtes"), "avoir": ("a", "avez"), "prendre": ("prend", "prenez"),
    "apprendre": ("apprend", "apprenez"), "comprendre": ("comprend", "comprenez"),
    "faire": ("fait", "faites"), "confondre": ("confond", "confondez"), "rendre": ("rend", "rendez"), "fournir": ("fournit", "fournissez"),
    "réussir": ("réussit", "réussissez"), "investir": ("investit", "investissez"),
    "suivre": ("suit", "suivez"), "construire": ("construit", "construisez"),
    "pouvoir": ("peut", "pouvez"), "devoir": ("doit", "devez"), "relire": ("relit", "relisez"),
    "servir": ("sert", "servez"), "finir": ("finit", "finissez"), "approfondir": ("approfondit", "approfondissez"),
    "agir": ("agit", "agissez"), "réfléchir": ("réfléchit", "réfléchissez"), "remplir": ("remplit", "remplissez"),
    "maintenir": ("maintient", "maintenez"), "obtenir": ("obtient", "obtenez"),
    "mettre": ("met", "mettez"), "produire": ("produit", "produisez"), "savoir": ("sait", "savez"),
    "vouloir": ("veut", "voulez"), "acquérir": ("acquiert", "acquérez"),
    "pourra": ("pourra", "pourrez"),
}
PP = {
    "apprendre": "appris", "rendre": "rendu", "relire": "relu", "comprendre": "compris",
    "approfondir": "approfondi", "finir": "fini", "fournir": "fourni", "investir": "investi",
    "prendre": "pris", "suivre": "suivi", "faire": "fait", "mettre": "mis", "réussir": "réussi",
    "réfléchir": "réfléchi", "remplir": "rempli", "acquérir": "acquis", "produire": "produit",
}


def conj(inf, p):
    if inf in IRR:
        return IRR[inf][0 if p == 3 else 1]
    assert inf.endswith("er"), inf
    return inf[:-2] + ("e" if p == 3 else "ez")


def subj(inf, p):
    """Subjonctif présent, verbes en -er seulement."""
    assert inf.endswith("er"), inf
    return inf[:-2] + ("e" if p == 3 else "iez")


def pp(inf):
    if inf in PP:
        return PP[inf]
    assert inf.endswith("er"), inf
    return inf[:-2] + "é"


def acc(part, g):
    if g == "f":
        return part if part.endswith("e") else part + "e"
    return part


def adj(a, S):
    return a[1] if S["g"] == "f" else a[0]


def sub(S, s):
    v = S["p"] == 5
    rep = {
        "{ses}": "vos" if v else "ses", "{son}": "votre" if v else "son", "{sa}": "votre" if v else "sa",
        "{se}": "vous" if v else "se", "{lui}": "vous" if v else ("lui" if S["g"] == "m" else "elle"),
        "{pr}": S["pr"], "{S}": S["t"], "{le}": "vous" if v else ("le" if S["g"] == "m" else "la"),
        "{coi}": "vous" if v else "lui",
    }
    for k, x in rep.items():
        s = s.replace(k, x)
    return s


def aux(S, verbe="avoir", temps="pr"):
    t = {("avoir", "pr"): ("a", "avez"), ("être", "pr"): ("est", "êtes"),
         ("avoir", "imp"): ("avait", "aviez"), ("être", "imp"): ("était", "étiez")}[(verbe, temps)]
    return t[0] if S["p"] == 3 else t[1]


# ---------------------------------------------------------------- lexiques
VERBES = [
    ("travailler", ["", "à la maison", "en classe", "{ses} leçons"]),
    ("participer", ["", "à l'oral", "en classe", "aux échanges"]),
    ("apprendre", ["{ses} leçons", "{son} vocabulaire", "{ses} cours", "{ses} formules"]),
    ("écouter", ["les consignes", "en classe", "les conseils donnés"]),
    ("rendre", ["{ses} devoirs", "{ses} exercices", "{ses} travaux"]),
    ("relire", ["{ses} copies", "{son} travail", "{ses} réponses"]),
    ("respecter", ["les consignes", "les délais", "les règles de vie de la classe"]),
    ("soigner", ["{sa} présentation", "{ses} copies", "{son} écriture"]),
    ("réviser", ["", "{ses} contrôles", "{ses} leçons"]),
    ("organiser", ["{son} travail", "{son} classeur"]),
    ("exploiter", ["{ses} capacités", "{son} potentiel"]),
    ("terminer", ["{ses} exercices", "{son} travail"]),
    ("approfondir", ["{ses} connaissances", "les notions vues en classe"]),
    ("justifier", ["{ses} réponses", "{ses} calculs"]),
    ("argumenter", ["", "{ses} réponses"]),
    ("comprendre", ["les consignes", "les notions abordées"]),
    ("accepter", ["les remarques", "les conseils"]),
    ("utiliser", ["{ses} outils", "le vocabulaire adapté", "les méthodes vues en cours"]),
    ("appliquer", ["les méthodes vues en cours", "les conseils donnés"]),
    ("écrire", []),  # placeholder retiré plus bas
    ("étudier", ["", "{ses} leçons", "à la maison"]),
    ("approfondir", ["{son} travail"]),
    ("entretenir", []),
]
VERBES = [v for v in VERBES if v[1]]
REFL = [
    ("investir", ["", "dans le travail", "en classe"]),
    ("impliquer", ["", "dans les activités", "à l'oral"]),
    ("appliquer", ["", "dans {son} travail"]),
    ("concentrer", ["", "en classe", "sur les consignes"]),
    ("organiser", ["", "pour réviser"]),
    ("exprimer", ["à l'oral", ""]),
    ("entraîner", ["", "à la maison"]),
    ("engager", ["", "dans les activités proposées"]),
]
ADV_PAS = ["", "", "", "assez", "suffisamment", "toujours", "encore", "vraiment", "encore assez", "toujours assez"]
ADJ = [("attentif", "attentive"), ("appliqué", "appliquée"), ("assidu", "assidue"), ("impliqué", "impliquée"),
       ("investi", "investie"), ("organisé", "organisée"), ("autonome", "autonome"), ("actif", "active"),
       ("efficace", "efficace"), ("concentré", "concentrée"), ("motivé", "motivée"), ("sérieux", "sérieuse"),
       ("régulier", "régulière"), ("rigoureux", "rigoureuse"), ("soigneux", "soigneuse"), ("ponctuel", "ponctuelle"),
       ("studieux", "studieuse"), ("persévérant", "persévérante"), ("méthodique", "méthodique"), ("précis", "précise"),
       ("calme", "calme"), ("discipliné", "disciplinée"), ("enthousiaste", "enthousiaste"), ("curieux", "curieuse")]
ADJ_POS = ADJ + [("agréable", "agréable"), ("volontaire", "volontaire"), ("dynamique", "dynamique"),
                 ("à l'écoute", "à l'écoute"), ("travailleur", "travailleuse")]
ADV_ADJ = ["", "", "assez", "toujours", "suffisamment", "très", "encore assez", "vraiment", "toujours assez"]
PAS_DE = {"faire": ["efforts", "progrès"], "fournir": ["efforts", "travail"],
          "montrer": ["intérêt", "motivation", "curiosité", "volonté", "rigueur", "application", "implication", "envie"],
          "manifester": ["intérêt", "motivation", "curiosité", "volonté", "enthousiasme", "envie"],
          "poser": ["questions"], "prendre": ["initiatives", "notes"]}
ADV_PAS_DE = ["", "", "assez", "suffisamment", "encore assez", "vraiment"]
AUCUN = {"faire": [("effort", "m"), ("progrès", "m")], "fournir": [("effort", "m"), ("travail", "m")],
         "montrer": [("intérêt", "m"), ("motivation", "f"), ("curiosité", "f"), ("volonté", "f"), ("implication", "f"),
                     ("envie", "f"), ("rigueur", "f"), ("application", "f")],
         "manifester": [("intérêt", "m"), ("enthousiasme", "m"), ("motivation", "f"), ("curiosité", "f")]}
MANQUE = ["rigueur", "méthode", "attention", "motivation", "concentration", "régularité", "investissement",
          "application", "soin", "curiosité", "organisation", "volonté", "persévérance", "confiance", "maturité",
          "autonomie", "assiduité", "précision", "implication", "concentration"]
ADV_MANQUE = ["", "", "encore", "parfois", "un peu", "beaucoup", "souvent", "nettement"]
MATIERES = ["en mathématiques", "en français", "à l'oral", "en anglais", "en histoire-géographie", "en sciences",
            "à l'écrit", "en calcul mental", "en grammaire", "en orthographe", "en physique-chimie", "en technologie",
            "en SVT", "en espagnol", "en allemand", "en éducation musicale", "en arts plastiques"]

OUVERTURES = ["Bon trimestre.", "Trimestre satisfaisant.", "Ensemble correct.", "Bilan encourageant.",
              "Des progrès ce trimestre.", "Résultats solides.", "Trimestre sérieux.", "Bon ensemble.",
              "Trimestre honorable.", "Résultats en hausse !", "Trimestre contrasté :", "Bilan mitigé ;",
              "Ensemble fragile…", "Trimestre irrégulier.", "Résultats corrects,", "Trimestre en demi-teinte :",
              "Bilan globalement positif.", "Ensemble convenable ;", "Trimestre encourageant !", "Résultats moyens."]
CLOTURES = ["Continuez ainsi.", "Bravo !", "Poursuivez vos efforts.", "Il faut persévérer.", "Courage !",
            "Bonne continuation.", "Félicitations.", "Encouragements.", "Gardez cette dynamique.", "Persévérez !",
            "Il faut maintenir ce cap…", "Restez mobilisé.", "Au travail !", "Il faut se ressaisir.",
            "Un sursaut est attendu.", "Le prochain trimestre doit confirmer ces progrès.", "Courage pour la suite !",
            "C'est encourageant.", "C'est un bon début."]
FINS = [".", ".", ".", ".", " !", "!", "…", " !", "."]


def habiller(core, p_ouv=0.35, p_clo=0.35, fin=None):
    """Ajoute ouverture, ponctuation finale et clôture ; élisions et majuscules."""
    core = eli(core)
    out = ""
    if R.random() < p_ouv:
        o = R.choice(OUVERTURES)
        out = o + " " + (core if o[-1] in ",:;" else cap(core))
    else:
        out = cap(core)
    out += fin if fin is not None else R.choice(FINS)
    if R.random() < p_clo:
        out += " " + R.choice(CLOTURES)
    return out


# ---------------------------------------------------------------- propositions positives
def prop_pos(S=None):
    S = S or sujet()
    k = R.randrange(11)
    if k == 0:
        return sub(S, "{S} %s %s %s" % (conj("être", S["p"]), R.choice(["", "", "très", "toujours"]),
                                         adj(R.choice(ADJ_POS), S)))
    if k == 1:
        return sub(S, "{S} %s %s" % (conj("participer", S["p"]),
                                     R.choice(["activement", "volontiers", "avec pertinence", "régulièrement", "avec plaisir"])))
    if k == 2:
        return sub(S, "{S} %s un travail %s" % (conj("fournir", S["p"]),
                                               R.choice(["sérieux", "régulier", "soigné", "de qualité", "approfondi"])))
    if k == 3:
        return sub(S, "{S} %s de %s" % (conj("avoir", S["p"]),
                                       R.choice(["bonnes capacités", "bons résultats", "réelles qualités", "bonnes bases",
                                                 "solides connaissances"])))
    if k == 4:
        return sub(S, "{S} %s %s" % (conj("progresser", S["p"]),
                                     R.choice(["nettement", "régulièrement", "bien", "avec constance"])))
    if k == 5:
        return "les résultats sont " + R.choice(["solides", "encourageants", "en hausse", "satisfaisants", "très bons"])
    if k == 6:
        return "le travail est " + R.choice(["sérieux", "soigné", "régulier", "rigoureux", "approfondi"])
    if k == 7:
        return "l'attitude en classe est " + R.choice(["positive", "exemplaire", "agréable", "constructive"])
    if k == 8:
        return sub(S, "{S} {se} %s %s" % (conj("investir", S["p"]),
                                         R.choice(["avec sérieux", "pleinement", "volontiers", "avec énergie"])))
    if k == 9:
        return "c'est " + R.choice(["un trimestre encourageant", "un bon trimestre", "un travail de qualité",
                                    "un ensemble solide", "une belle progression"])
    return sub(S, "{S} %s %s" % (conj("réussir", S["p"]), R.choice(["bien", "très bien", "avec régularité"])) +
               " " + R.choice(MATIERES))


def prop_imp():
    return R.choice(["les résultats sont corrects", "les résultats sont en hausse", "le travail est rendu",
                     "le travail est correct", "la moyenne est satisfaisante", "les notes progressent",
                     "l'ensemble est correct", "le bilan est honorable", "les évaluations sont réussies",
                     "la moyenne est en hausse", "les résultats sont encourageants"])


ITEMS_POS = ["de bons résultats à l'oral", "une participation régulière", "un travail soigné",
             "une bonne compréhension des notions", "des devoirs rendus avec soin", "une attitude positive",
             "une écoute de qualité", "des progrès sensibles à l'écrit", "un cahier bien tenu",
             "une réelle curiosité", "des évaluations réussies", "une bonne entente avec ses camarades",
             "un oral de qualité", "des efforts visibles", "une méthode qui se met en place",
             "des connaissances solides", "une bonne implication en travaux de groupe"]


# ---------------------------------------------------------------- propositions négatives
def neg_clause(S=None, kinds=None):
    S = S or sujet()
    kinds = kinds or ["v", "v", "v", "refl", "adj", "adj", "pasde", "aucun", "manque", "pc", "pc", "pcrefl"]
    k = R.choice(kinds)
    p = S["p"]
    if k == "v":
        inf, comps = R.choice(VERBES)
        part = R.choice(["pas", "pas", "pas", "pas", "jamais", "plus", "pas du tout"])
        adv = R.choice(ADV_PAS) if part == "pas" else ""
        v = conj(inf, p)
        return sub(S, "{S} ne %s %s %s %s" % (v, part, adv, R.choice(comps))), [v]
    if k == "refl":
        inf, comps = R.choice(REFL)
        part = R.choice(["pas", "pas", "pas", "jamais", "plus", "guère"])
        adv = R.choice(ADV_PAS) if part == "pas" else ""
        v = conj(inf, p)
        return sub(S, "{S} ne {se} %s %s %s %s" % (v, part, adv, R.choice(comps))), [v]
    if k == "adj":
        a = adj(R.choice(ADJ), S)
        part = R.choice(["pas", "pas", "pas", "jamais", "plus"])
        adv = R.choice(ADV_ADJ) if part == "pas" else R.choice(["", "", "vraiment", "très"])
        return sub(S, "{S} ne %s %s %s %s" % (conj("être", p), part, adv, a)), [a]
    if k == "pasde":
        v = R.choice(list(PAS_DE))
        n = R.choice(PAS_DE[v])
        return sub(S, "{S} ne %s pas %s de %s" % (conj(v, p), R.choice(ADV_PAS_DE), n)), [n]
    if k == "aucun":
        v = R.choice(list(AUCUN))
        n, g = R.choice(AUCUN[v])
        return sub(S, "{S} ne %s %s %s" % (conj(v, p), "aucun" if g == "m" else "aucune", n)), [n]
    if k == "manque":
        n = R.choice(MANQUE)
        return sub(S, "{S} %s %s de %s" % (conj("manquer", p), R.choice(ADV_MANQUE), n)), [n]
    if k == "pc":
        inf, comps = R.choice(VERBES)
        part = R.choice(["pas", "pas", "pas", "jamais", "pas toujours"])
        adv = R.choice(["", "", "", "assez", "vraiment", "suffisamment"]) if part == "pas" else ""
        q = pp(inf)
        return sub(S, "{S} ne %s %s %s %s %s" % (aux(S), part, adv, q, R.choice(comps))), [q]
    if k == "pcrefl":
        inf, comps = R.choice(REFL)
        part = R.choice(["pas", "pas", "jamais", "jamais vraiment", "pas assez", "pas suffisamment"])
        q = acc(pp(inf), S["g"])
        return sub(S, "{S} ne {se} %s %s %s %s" % (aux(S, "être"), part, q, R.choice(comps))), [q]
    raise ValueError(k)


# ---------------------------------------------------------------- catégories
def c_peu_a_peu():
    S = sujet()
    t = R.choice([
        "peu à peu, {S} %s confiance" % conj("prendre", S["p"]),
        "{S} %s peu à peu confiance en {lui}" % conj("prendre", S["p"]),
        "{S} %s peu à peu" % conj("progresser", S["p"]),
        "les résultats s'améliorent peu à peu",
        "{S} %s peu à peu en %s" % (conj("gagner", S["p"]), R.choice(["assurance", "autonomie", "aisance", "rigueur", "efficacité"])),
        "peu à peu, la méthode se met en place",
        "peu à peu, {S} %s %s" % (conj("trouver", S["p"]), R.choice(["sa place", "ses repères", "le bon rythme"])),
        "{S} %s peu à peu %s" % (conj("acquérir", S["p"]), R.choice(["les automatismes", "une méthode efficace", "de bonnes habitudes"])),
    ])
    return habiller(sub(S, t)), []


def c_pas_a_pas():
    S = sujet()
    t = R.choice([
        "{S} %s pas à pas" % conj("avancer", S["p"]),
        "pas à pas, {S} %s une méthode solide" % conj("construire", S["p"]),
        "une progression pas à pas, mais réelle",
        "{S} %s la démarche pas à pas" % conj("suivre", S["p"]),
        "{S} %s pas à pas les étapes du raisonnement" % conj("respecter", S["p"]),
        "pas à pas, les progrès %s" % R.choice(["se confirment", "sont là", "deviennent visibles"]),
        "{S} %s pas à pas %s" % (conj("progresser", S["p"]), R.choice(MATIERES)),
    ])
    return habiller(sub(S, t)), []


def c_sans_locution():
    S = sujet()
    p = S["p"]
    loc = R.choice(["sans cesse", "sans arrêt", "sans relâche", "sans relâche", "sans cesse"])
    t = R.choice([
        "{S} %s %s" % (conj(R.choice(["travailler", "progresser"]), p), loc),
        "{S} %s %s" % (conj("bavarder", p), R.choice(["sans cesse", "sans arrêt"])),
        "{S} %s %s %s" % (conj("progresser", p), loc, R.choice(MATIERES)),
        "{S} {se} %s %s pour progresser" % (conj("investir", p), loc),
        "{S} %s %s {sa} curiosité" % (conj("manifester", p), loc),
        "{S} %s %s la parole" % (conj("demander", p), R.choice(["sans cesse", "sans arrêt"])),
        "{S} %s sans doute viser plus haut" % IRR["pourra"][0 if p == 3 else 1],
        "c'est sans doute le meilleur trimestre de l'année",
        "{S} %s sans doute de %s qualités" % (conj("avoir", p), R.choice(["grandes", "réelles", "belles"])),
        "{S} %s sans doute progresser encore %s" % (IRR["pourra"][0 if p == 3 else 1], R.choice(MATIERES)),
        "{S} %s %s, avec une belle énergie" % (conj("travailler", p), loc),
    ])
    return habiller(sub(S, t)), []


def c_sans_faute():
    S = sujet_nom()
    t = R.choice([
        "{S} a réalisé un sans-faute %s" % R.choice(MATIERES),
        "un sans-faute à la dernière %s" % R.choice(["dictée", "évaluation", "interrogation", "épreuve"]),
        "%s : un sans-faute pour {S}" % R.choice(["dictée", "évaluation de grammaire", "test de vocabulaire", "contrôle de calcul"]),
        "le devoir de %s devra être rendu sans faute %s" % (R.choice(["français", "mathématiques", "sciences", "histoire"]),
                                                         R.choice(["lundi", "mardi", "jeudi", "vendredi", "à la rentrée"])),
        "le carnet sera signé sans faute avant %s" % R.choice(["lundi", "vendredi", "la fin de la semaine"]),
        "{S} enchaîne les sans-fautes %s" % R.choice(MATIERES),
    ])
    return habiller(sub(S, t)), []


def c_non_seulement():
    S = sujet()
    p = S["p"]
    a1, a2 = R.sample(ADJ_POS, 2)
    t = R.choice([
        "non seulement {S} %s %s, mais {pr} %s aussi %s" % (conj("participer", p), R.choice(["activement", "volontiers"]),
                                                          conj("aider", p), R.choice(["ses camarades" if p == 3 else "vos camarades", "les autres"])),
        "{S} %s non seulement %s, mais aussi %s" % (conj("être", p), adj(a1, S), adj(a2, S)),
        "non seulement les résultats sont %s, mais l'attitude est %s" % (R.choice(["bons", "solides", "en hausse"]),
                                                                       R.choice(["exemplaire", "positive", "constructive"])),
        "{S} %s non seulement %s, mais %s" % (conj("progresser", p), R.choice(MATIERES), R.choice(MATIERES)),
        "non seulement {S} %s, mais {pr} %s %s" % (conj("comprendre", p), conj("savoir", p), "expliquer aux autres"),
    ])
    return habiller(sub(S, t)), []


def c_ne_que():
    S = sujet()
    N = sujet_nom()
    p = S["p"]
    t = R.choice([
        "je ne peux que {le} %s" % R.choice(["encourager à continuer", "féliciter", "encourager", "féliciter pour ce trimestre"]),
        "on ne peut que se réjouir de %s" % R.choice(["ces résultats", "ces progrès", "cet investissement", "cette attitude"]),
        "{S} n'%s fait que progresser %s" % (aux(S), R.choice(["", "ce trimestre", R.choice(MATIERES)])),
        "il ne reste qu'à confirmer %s" % R.choice(["ces bons résultats", "ces progrès", "cette dynamique"]),
        "{S} ne %s qu'à progresser" % conj("demander", p),
        "on ne peut qu'encourager %s à poursuivre" % N["t"],
        "on ne peut qu'être satisfait de ce trimestre",
        "{S} n'%s eu que des éloges %s" % ("a" if p == 3 else "avez", R.choice(["", "ce trimestre", "de l'équipe"])),
        "il ne tient qu'à %s de %s" % (N["t"], R.choice(["continuer ainsi", "confirmer ces progrès", "viser plus haut"])),
        "ce trimestre ne fait que confirmer %s" % R.choice(["les progrès", "les qualités", "le sérieux"]) + (" de E%d" % R.randint(1, 40)),
    ])
    return habiller(sub(S, t)), []


def c_ne_expletif():
    S = sujet()
    p = S["p"]
    pre = R.choice(["il faut réagir", "il faut se mettre au travail", "un sursaut est nécessaire", "il faut se ressaisir",
                    "il faut reprendre les bases", "il faut s'organiser"])
    t = R.choice([
        "%s avant qu'il ne soit trop tard" % pre,
        "%s avant que les difficultés ne %s" % (pre, R.choice(["s'accumulent", "s'installent", "s'aggravent"])),
        "révisez régulièrement avant que les lacunes ne s'installent",
        "je crains que {S} ne {se} %s" % subj(R.choice(["décourager", "disperser", "démobiliser"]), p),
        "%s avant que {S} ne %s du retard" % (pre, "prenne" if p == 3 else "preniez"),
        "les résultats sont meilleurs %s ne le %s" % (R.choice(["que je", "qu'on", "que nous"]), R.choice(["pensais", "craignais", "prévoyais"])),
        "{S} %s mieux qu'{pr} ne le %s" % (conj("réussir", p), "croit" if p == 3 else "croyez"),
        "le travail est plus sérieux qu'il ne l'était au trimestre précédent",
        "{S} %s plus de capacités qu'{pr} ne le pense" % conj("avoir", p) if p == 3 else
        "vous avez plus de capacités que vous ne le pensez",
    ])
    return habiller(sub(S, t)), []


def c_plus_que():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "un trimestre plus que %s" % R.choice(["satisfaisant", "honorable", "correct", "encourageant"]),
        "des résultats plus que %s" % R.choice(["satisfaisants", "honorables", "corrects", "encourageants"]),
        "{S} %s plus que %s" % (conj("être", p), adj(R.choice(ADJ_POS), S)),
        "{S} %s plus que doublé {sa} moyenne" % ("a" if p == 3 else "avez"),
        "un travail plus que sérieux %s" % R.choice(MATIERES),
        "{S} %s un investissement plus que remarquable" % conj("montrer", p),
    ])
    return habiller(sub(S, t)), []


def c_de_plus_en_plus():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "{S} %s de plus en plus %s" % (conj("être", p), adj(R.choice(ADJ_POS), S)),
        "{S} %s de plus en plus %s" % (conj("participer", p), R.choice(["", "à l'oral", "en classe"])),
        "{S} %s de plus en plus à l'aise %s" % (conj("être", p), R.choice(MATIERES)),
        "les résultats sont de plus en plus %s" % R.choice(["solides", "réguliers", "encourageants"]),
        "{S} {se} %s de plus en plus" % conj(R.choice(["investir", "impliquer", "affirmer"]), p),
        "{S} %s de plus en plus confiance en {lui}" % conj("prendre", p),
    ])
    return habiller(sub(S, t)), []


def c_un_peu():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "des résultats un peu %s" % R.choice(["justes", "fragiles", "irréguliers", "décevants"]),
        "{S} %s être un peu plus %s" % (conj("devoir", p), adj(R.choice(ADJ_POS), S)),
        "un peu de bavardage %s" % R.choice(["", "en fin d'heure", "à surveiller"]),
        "un peu plus de %s serait bienvenu" % R.choice(["rigueur", "soin", "régularité", "concentration", "méthode"]),
        "{S} %s un peu %s" % (conj("être", p), adj(R.choice([("timide", "timide"), ("bavard", "bavarde"), ("dissipé", "dissipée"),
                                                          ("tendu", "tendue"), ("lent", "lente"), ("dispersé", "dispersée")]), S)),
        "un peu juste %s" % R.choice(MATIERES),
        "{S} %s participer un peu plus" % conj("devoir", p),
    ])
    return habiller(sub(S, t)), []


def c_depuis_peu():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "{S} %s à peu près %s" % (conj("maîtriser", p), R.choice(["les fractions", "les accords", "le programme", "les bases", "les notions du trimestre"])),
        "depuis peu, {S} %s davantage" % conj("participer", p),
        "{S} %s plus %s depuis peu" % (conj("être", p), adj(R.choice(ADJ_POS), S)),
        "la moyenne est à peu près stable",
        "depuis peu, les résultats %s" % R.choice(["remontent", "se stabilisent", "sont meilleurs"]),
        "{S} %s à peu près tous {ses} devoirs %s" % ("a rendu" if p == 3 else "avez rendu", R.choice(["", "à temps"])),
        "{S} {se} %s davantage depuis peu" % conj(R.choice(["investir", "impliquer", "concentrer"]), p),
    ])
    return habiller(sub(S, t)), []


def c_pas_mal():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "{S} %s fait pas mal de progrès %s" % ("a" if p == 3 else "avez", R.choice(["", "ce trimestre", R.choice(MATIERES)])),
        "pas mal de bonnes idées %s" % R.choice(["à l'oral", "dans les rédactions", "en travaux de groupe"]),
        "{S} %s pas mal de connaissances %s" % (conj("avoir", p), R.choice(MATIERES)),
        "{S} %s pas mal de choses ce trimestre" % ("a appris" if p == 3 else "avez appris"),
        "pas mal de progrès %s" % R.choice(MATIERES),
    ])
    return habiller(sub(S, t)), []


def c_point_fort():
    S = sujet_nom() if R.random() < 0.6 else sujet()
    t = R.choice([
        "l'oral est un point fort",
        "%s : un vrai point fort pour %s" % (R.choice(["le calcul mental", "la rédaction", "l'expression orale", "la lecture"]), sujet_nom()["t"]),
        "la rigueur est {son} point fort",
        "le travail de groupe reste un point fort",
        "%s, c'est le point fort de " % R.choice(["l'écrit", "la grammaire", "le raisonnement", "la géométrie"]) + sujet_nom()["t"],
        "{son} point fort : %s" % R.choice(["la régularité", "la curiosité", "l'investissement", "l'écoute"]),
    ])
    return habiller(sub(S, t)), []


def c_pas_eps():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "bonne maîtrise du pas chassé",
        "le pas de bourrée est bien exécuté",
        "{S} %s correctement le pas de base en danse" % conj("réaliser", p),
        "le pas de course est efficace",
        "{S} %s le pas %s" % ("a allongé" if p == 3 else "avez allongé", R.choice(["sur les haies", "en demi-fond", "en fin de course"])),
        "en danse, le pas est %s" % R.choice(["précis", "assuré", "bien rythmé", "élégant"]),
        "{S} %s bien le pas %s" % (conj("travailler", p), R.choice(["chassé", "croisé", "de valse"])),
    ])
    return habiller(sub(S, t)), []


def c_personne_ressource():
    S = sujet()
    p = S["p"]
    t = R.choice([
        "{S} %s une personne ressource pour %s" % (conj("être", p), R.choice(["la classe", "le groupe", "ses camarades" if p == 3 else "vos camarades"])),
        "véritable personne ressource %s" % R.choice(MATIERES),
        "{S} %s devenu%s une personne ressource" % (conj("être", p), "e" if S["g"] == "f" else ""),
        "une personne ressource appréciée de tous",
    ])
    return habiller(sub(S, t)), []


def c_rien_de_tel():
    t = R.choice([
        "rien de tel que %s pour progresser" % R.choice(["la régularité", "un travail régulier", "la pratique", "une bonne relecture",
                                                        "l'entraînement", "la lecture quotidienne"]),
        "rien de tel qu'un %s pour %s" % (R.choice(["travail régulier", "bon entraînement", "effort soutenu"]),
                                          R.choice(["réussir", "progresser", "gagner en confiance"])),
    ])
    return habiller(t), []


def c_positif():
    S = sujet()
    t = prop_pos(S)
    if R.random() < 0.5:
        t += R.choice([", et ", " ; ", " : "]) + prop_pos(dict(S, t=S["pr"]))
    return habiller(t), []


# ----- mixtes (positifs à mots niés par convention)
def c_ne_cesse():
    S = sujet()
    p = S["p"]
    suite = R.choice(["progresser", "s'améliorer" if p == 3 else "vous améliorer", "nous surprendre", "s'investir" if p == 3 else "vous investir",
                      "bavarder", "progresser %s" % R.choice(MATIERES), "gagner en assurance"])
    k = R.randrange(3)
    if k == 0:
        v = conj("cesser", p)
        t = "{S} ne %s de %s" % (v, suite)
    elif k == 1:
        v = "cessé"
        t = "{S} n'%s cessé de %s %s" % ("a" if p == 3 else "avez", suite, R.choice(["", "ce trimestre", "depuis septembre"]))
    else:
        v = "cesse"
        t = "c'est %s qui ne cesse de %s" % (R.choice(["un élève", "une élève"]),
                                            R.choice(["progresser", "s'améliorer", "s'investir", "bavarder", "gagner en assurance"]))
    return habiller(sub(S, t)), [v]


def c_aucune_difficulte():
    S = sujet()
    p = S["p"]
    k = R.randrange(7)
    if k == 0:
        return habiller(sub(S, "{S} n'%s aucune difficulté %s" % ("a" if p == 3 else "avez", R.choice(MATIERES)))), ["difficulté"]
    if k == 1:
        return habiller(sub(S, "{S} ne %s aucune difficulté %s" % (conj("rencontrer", p), R.choice(["", "particulière"] + MATIERES)))), ["difficulté"]
    if k == 2:
        return habiller("aucune difficulté à signaler " + R.choice(["", "ce trimestre"] + MATIERES)), ["difficulté"]
    if k == 3:
        v = R.choice(["comprendre", "réussir", "réaliser les exercices", "suivre"])
        vv = v.split()[0]
        return habiller(sub(S, "{S} %s sans peine %s" % (conj(vv, p) + v[len(vv):], R.choice(["", "les notions du trimestre"] + MATIERES)))), ["peine"]
    if k == 4:
        return habiller(sub(S, "{S} %s sans difficulté %s" % (conj("réussir", p), R.choice(MATIERES)))), ["difficulté"]
    if k == 5:
        return habiller(sub(S, R.choice(["rien à redire sur {son} comportement", "rien à redire %s" % R.choice(MATIERES),
                                         "il n'y a rien à redire", "rien à redire, c'est parfait"]))), ["redire"]
    return habiller(sub(S, "aucun souci %s" % R.choice(["de comportement", "à signaler", "pour la suite"] + MATIERES))), ["souci"]


# ----- négations
def c_neg_elision():
    for _ in range(50):
        S = sujet()
        t, n = neg_clause(S)
        t = eli(t)
        if re.search(r"\b[nds]'", t, re.I):
            return habiller(t), n
    raise RuntimeError


def c_neg_simple():
    S = sujet()
    t, n = neg_clause(S)
    return habiller(t), n


def c_neg_pronoms():
    S = sujet()
    p = S["p"]
    k = R.randrange(9)
    if k == 0:
        v = conj("apprendre", p)
        return habiller(sub(S, "les leçons sont importantes, mais {S} ne les %s pas %s" % (v, R.choice(ADV_PAS)))), [v]
    if k == 1:
        v = conj(R.choice(["relire", "vérifier"]), p)
        return habiller(sub(S, "le travail est fait, mais {S} ne le %s pas %s" % (v, R.choice(["", "assez", "toujours"])))), [v]
    if k == 2:
        q = R.choice(["rendus", "terminés", "corrigés", "recopiés"])
        return habiller(sub(S, "des exercices étaient à faire : {S} ne les %s pas %s" % (aux(S), q))), [q]
    if k == 3:
        v = conj("servir", p)
        return habiller(sub(S, "{S} %s de bons outils mais ne {se} en %s pas" % (conj("avoir", p), v))), [v]
    if k == 4:
        v = conj(R.choice(["intéresser", "impliquer", "investir"]), p)
        return habiller(sub(S, "%s : {S} ne {se} y %s %s" % (R.choice(["le cours d'histoire", "l'oral", "la lecture", "le travail de groupe"]),
                                                            v, R.choice(["pas", "pas assez", "guère", "jamais"])))), [v]
    if k == 5:
        q = acc(pp(R.choice(["intéresser", "impliquer", "investir"])), S["g"])
        return habiller(sub(S, "%s : {S} ne {se} y %s pas %s" % (R.choice(["le projet", "l'atelier", "le club", "le cours"]), aux(S, "être"), q))), [q]
    if k == 6:
        q = acc(pp(R.choice(["soucier", "préoccuper", "inquiéter"])), S["g"])
        return habiller(sub(S, "les devoirs manquaient, et {S} ne {se} en %s pas %s" % (aux(S, "être"), q))), [q]
    if k == 7:
        v = R.choice(["distraire", "décourager", "déborder", "déconcentrer"])
        return habiller("ne vous laissez pas %s" % v), [v]
    v = R.choice(["contentez", "satisfaites"])
    return habiller("les résultats sont %s : ne vous en %s pas" % (R.choice(["corrects", "honorables", "moyens"]), v)), [v]


def c_neg_temps():
    S = sujet()
    p = S["p"]
    k = R.randrange(6)
    if k == 0:
        return (lambda t: (habiller(t[0]), t[1]))(neg_clause(S, ["pc"]))
    if k == 1:
        return (lambda t: (habiller(t[0]), t[1]))(neg_clause(S, ["pcrefl"]))
    if k == 2:
        inf, comps = R.choice(VERBES)
        q = pp(inf)
        t = sub(S, "{S} n'%s pas %s %s %s" % (aux(S, "avoir", "imp"), R.choice(["", "assez", "vraiment"]), q, R.choice(comps)))
        return habiller(t + R.choice(["", " avant l'évaluation", " pour ce contrôle"])), [q]
    if k == 3:
        inf, comps = R.choice(REFL)
        q = acc(pp(inf), S["g"])
        return habiller(sub(S, "{S} ne {se} %s pas %s %s" % (aux(S, "être", "imp"), q, R.choice(comps)))), [q]
    if k == 4:
        mod = R.choice(["su", "pu", "voulu"])
        if R.random() < 0.5:
            inf, comps = R.choice(VERBES)
            return habiller(sub(S, "{S} n'%s pas %s %s %s" % (aux(S), mod, inf, R.choice(comps)))), [inf]
        inf, comps = R.choice(REFL)
        return habiller(sub(S, "{S} n'%s pas %s {se} %s %s" % (aux(S), mod, inf, R.choice(comps)))), [inf]
    a = adj(R.choice(ADJ), S)
    return habiller(sub(S, "{S} n'%s %s été %s %s" % (aux(S), R.choice(["pas", "jamais", "pas toujours", "pas assez", "pas vraiment"]),
                                                    a, R.choice(["", "ce trimestre", "en classe"])))), [a]


INF_NEG = [("oublier", ["le matériel", "de relire les copies", "les leçons", "le cahier de textes"]),
           ("négliger", ["l'oral", "les leçons", "la présentation", "les devoirs"]),
           ("relâcher", ["les efforts", "l'attention"]),
           ("baisser", ["les bras"]),
           ("hésiter", ["à poser des questions", "à participer", "à demander de l'aide"]),
           ("confondre", ["vitesse et précipitation"]),
           ("bavarder", ["en classe", "pendant les consignes"]),
           ("décourager", None), ("disperser", None), ("précipiter", None),
           ("laisser distraire", None), ("laisser aller", None)]


def inf_neg(refl):
    while True:
        inf, comps = R.choice(INF_NEG)
        if comps is not None:
            return inf + " " + R.choice(comps), inf
        if inf == "laisser aller":
            continue
        if inf == "laisser distraire":
            return refl + " laisser distraire", "distraire"
        return refl + " " + inf + R.choice(["", "", " lors des évaluations", " face aux difficultés"]), inf


def c_neg_infinitif():
    S = sujet()
    p = S["p"]
    k = R.randrange(9)
    ti, n = inf_neg(sub(S, "{se}") if k in (2, 6, 8) else "se")
    if k == 0:
        t = "il faut veiller à ne pas " + ti
    elif k == 1:
        t = "attention à ne pas " + ti
    elif k == 2:
        t = sub(S, "{S} %s veiller à ne plus " % conj("devoir", p)) + ti
    elif k == 3:
        t = "il est important de ne jamais " + ti
    elif k == 4:
        t = "il ne faut %s " % R.choice(["pas", "surtout pas", "jamais"]) + ti
    elif k == 5:
        t = "mieux vaut ne pas " + ti
    elif k == 6:
        t = sub(S, "je {coi} conseille de ne pas ") + ti
    elif k == 7:
        t = "il ne faut pas avoir peur de " + R.choice(["se tromper", "participer", "demander de l'aide", "prendre la parole"])
        n = "peur"
    else:
        t = sub(S, "{S} %s apprendre à ne pas " % conj("devoir", p)) + ti
    return habiller(t), [n]


def c_neg_double():
    S = sujet()
    p = S["p"]
    k = R.randrange(9)
    if k == 0:
        v = conj("manquer", p)
        return habiller(sub(S, "{S} ne %s pas de %s" % (v, R.choice(["qualités", "ressources", "idées", "potentiel", "talent",
                                                                   "bonne volonté", "atouts", "capacités"])))), [v]
    if k == 1:
        return habiller(sub(S, "{S} n'%s pas manqué de %s" % (aux(S), R.choice(["progresser", "participer", "s'investir" if p == 3 else "vous investir",
                                                                             "faire des efforts"])))), ["manqué"]
    if k == 2:
        a = "dépourvue" if S["g"] == "f" else "dépourvu"
        return habiller(sub(S, "{S} n'%s pas %s de %s" % (conj("être", p), a, R.choice(["qualités", "talent", "bon sens", "ressources", "idées"])))), [a]
    if k == 3:
        v = conj("hésiter", p)
        return habiller(sub(S, "{S} n'%s pas à %s" % (v, R.choice(["participer", "poser des questions", "aider ses camarades" if p == 3 else "aider vos camarades",
                                                                "prendre la parole"])))), [v]
    if k == 4:
        v = conj("négliger", p)
        return habiller(sub(S, "{S} ne %s jamais {son} travail" % v)), [v]
    if k == 5:
        v = conj("refuser", p)
        return habiller(sub(S, "{S} ne %s jamais de %s" % (v, R.choice(["participer", "passer au tableau", "lire à voix haute"])))), [v]
    if k == 6:
        v = conj("oublier", p)
        return habiller(sub(S, "{S} n'%s jamais {son} matériel" % v)), [v]
    if k == 7:
        v = conj(R.choice(["décourager", "démobiliser"]), p)
        return habiller(sub(S, "{S} ne {se} %s jamais %s" % (v, R.choice(["", "face aux difficultés", "devant un exercice difficile"])))), [v]
    v = conj(R.choice(["renoncer", "abandonner"]), p)
    return habiller(sub(S, "{S} n'%s jamais devant la difficulté" % v if v.startswith("a") else "{S} ne %s jamais devant la difficulté" % v)), [v]


def c_neg_subordonnee():
    S = sujet()
    p = S["p"]
    k = R.randrange(12)
    if k == 0:
        t, n = neg_clause(S)
        return habiller("%s, même si %s" % (prop_pos(S), t)), n
    if k == 1:
        a = adj(R.choice(ADJ), S)
        return habiller(sub(S, "%s, bien que {S} ne %s pas %s %s" % (prop_imp(), "soit" if p == 3 else "soyez",
                                                                     R.choice(ADV_ADJ), a))), [a]
    if k == 2:
        t, n = neg_clause(S)
        return habiller("c'est dommage %s %s" % (R.choice(["car", "parce que", "puisque"]), t)), n
    if k == 3:
        inf = R.choice(["participer", "travailler", "réviser", "écouter"])
        v = subj(inf, p)
        return habiller(sub(S, "il est regrettable que {S} ne %s pas %s" % (v, R.choice(["davantage", "plus", "assez", "en classe"])))), [v]
    if k == 4:
        v = conj("exploiter", p)
        return habiller(sub(S, "{S} %s des capacités %s {pr} n'%s pas %s" % (conj("avoir", p), "que", v, R.choice(["encore", "assez", "toujours", ""])))), [v]
    if k == 5:
        obj, q = R.choice([("les exercices", "terminés"), ("les leçons", "apprises"), ("les devoirs", "rendus"),
                           ("les erreurs", "corrigées"), ("les fiches", "relues")])
        return habiller(sub(S, "%s que {S} n'%s pas %s %s" % (obj, aux(S), q, R.choice(["pèsent sur la moyenne", "expliquent ces résultats",
                                                                                     "font baisser la moyenne"])))), [q]
    if k == 6:
        inf, comps = R.choice(VERBES)
        v = conj(inf, 3)
        g = "une élève" if S["g"] == "f" else "un élève"
        return habiller(sub(S, "{S} %s %s qui ne %s pas %s %s" % (conj("être", p), g, v, R.choice(ADV_PAS), R.choice(comps).replace("{ses}", "ses").replace("{son}", "son").replace("{sa}", "sa")))), [v]
    if k == 7:
        a = R.choice(["soigné", "régulier", "rigoureux", "approfondi"])
        return habiller("le travail, qui n'est pas toujours %s, doit gagner en %s" % (a, R.choice(["qualité", "régularité", "précision"]))), [a]
    if k == 8:
        t, n = neg_clause(S, ["v", "refl"])
        return habiller(t.replace(S["t"], "si " + S["t"], 1) + ", " + R.choice(["les résultats risquent de baisser", "la moyenne en pâtira",
                                                                             "le trimestre prochain sera difficile"])), n
    if k == 9:
        t, n = neg_clause(S)
        return habiller("%s, %s %s" % (prop_pos(S), R.choice(["mais", "cependant", "toutefois", "en revanche"]), t)), n
    if k == 10:
        v = R.choice(["suffit", "suffira"])
        return habiller("%s, mais %s ne %s pas %s" % (prop_pos(S), R.choice(["cela", "ça", "ça"]), v, R.choice(["", "encore", "toujours"]))), [v]
    t, n = neg_clause(S)
    return habiller("je remarque que " + t), n


def c_neg_ni():
    S = sujet()
    p = S["p"]
    k = R.randrange(5)
    if k == 0:
        ns = R.sample(["rigueur", "méthode", "motivation", "curiosité", "application", "envie", "volonté", "intérêt", "implication"],
                      R.choice([2, 2, 3]))
        return habiller(sub(S, "{S} ne %s %s" % (conj(R.choice(["montrer", "manifester"]), p), " ".join("ni " + x for x in ns)))), ns
    if k == 1:
        as_ = [adj(a, S) for a in R.sample(ADJ, R.choice([2, 2, 3]))]
        if len(as_) == 3 and R.random() < 0.5:
            t = "{S} n'%s ni %s, ni %s, ni %s" % (conj("être", p), *as_)
        else:
            t = "{S} n'%s %s" % (conj("être", p), " ".join("ni " + x for x in as_))
        return habiller(sub(S, t)), as_
    if k == 2:
        ns = R.sample(["rigueur", "méthode", "soin", "organisation", "régularité", "conviction", "attention"], 2)
        return habiller(sub(S, "{S} %s sans %s ni %s" % (conj("travailler", p), *ns))), ns
    if k == 3:
        a, b = R.sample(["travailler", "participer", "écouter", "réviser", "progresser"], 2)
        va, vb = conj(a, p), conj(b, p)
        return habiller(sub(S, "{S} ne %s ni ne %s %s" % (va, vb, R.choice(["", "en classe", "vraiment"])))), [va, vb]
    ns = R.sample(["rigueur", "méthode", "soin", "régularité", "attention", "concentration"], 2)
    if p == 3:
        return habiller("ni %s ni %s dans le travail de %s" % (ns[0], ns[1], sujet_nom()["t"])), ns
    return habiller("ni %s ni %s dans votre travail" % tuple(ns)), ns


def c_neg_longue():
    for _ in range(100):
        S = sujet()
        t, n = neg_clause(S)
        items = R.sample(ITEMS_POS, R.choice([2, 3]))
        enum = ", ".join(items[:-1]) + " et " + items[-1]
        if R.random() < 0.6:
            core = "%s dans l'ensemble, avec %s %s %s, %s" % (
                R.choice(["trimestre correct", "bilan satisfaisant", "travail sérieux", "bilan honorable"]),
                enum, R.choice([";", ";", ":", ","]),
                R.choice(["cependant", "toutefois", "en revanche", "néanmoins", "pourtant"]), t)
            core += R.choice(["", " pendant les séances de travail en autonomie", " lors des évaluations écrites",
                              " depuis le début du mois de novembre"])
        else:
            core = "%s, ce qui est dommage car {pr} %s %s" % (t, "a" if S["p"] == 3 else "avez", enum)
            core = sub(S, core)
            core += R.choice(["", " qui pourraient %s" % R.choice(["être mieux mis en valeur", "porter leurs fruits"])])
        if len(core.split()) >= 20:
            return habiller(core), n
    raise RuntimeError


def c_neg_tete():
    k = R.randrange(4)
    if k == 0:
        inf, comps = R.choice([x for x in INF_NEG if x[1]])
        return habiller("ne pas %s %s" % (inf, R.choice(comps)), p_ouv=0.3), [inf]
    if k == 1:
        inf = R.choice(["décourager", "disperser", "précipiter"])
        return habiller("ne pas se %s %s" % (inf, R.choice(["", "lors des évaluations", "face aux difficultés"])), p_ouv=0.3), [inf]
    if k == 2:
        inf, comps = R.choice([x for x in INF_NEG if x[1]])
        v = conj(inf, 5)
        return habiller("ne %s pas %s" % (v, R.choice(comps).replace("les efforts", "vos efforts")), p_ouv=0.3), [v]
    v = conj(R.choice(["décourager", "disperser", "précipiter", "relâcher", "démobiliser"]), 5)
    return habiller("ne vous %s pas %s" % (v, R.choice(["", "", "maintenant", "face aux difficultés", "en fin de trimestre"])), p_ouv=0.3), [v]


def c_neg_rien_personne():
    ctx = R.choice(["le trimestre est difficile", "les résultats sont fragiles", "les bases sont là", "le début d'année est délicat",
                    "la moyenne a baissé", "le travail reste irrégulier", "des progrès sont visibles", "l'année est encore longue",
                    "la marge de progression est réelle", "les efforts commencent à payer"])
    k = R.randrange(3)
    if k == 0:
        a = R.choice(["perdu", "joué", "acquis", "impossible", "définitif", "figé"])
        core = R.choice(["rien n'est %s", "rien n'est encore %s"]) % a
        n = [a]
    elif k == 1:
        S = sujet(vous=True)
        v = R.choice(["doute", "conteste"])
        core = sub(S, "personne ne %s de {ses} capacités" % v if v == "doute" else "personne ne %s {ses} progrès" % v)
        n = [v]
    else:
        a = R.choice(["perdu", "joué", "acquis"])
        core = "pour l'instant, rien n'est %s" % a
        n = [a]
    sep = R.choice([", mais ", " : ", " ; ", ". "])
    core = ctx + sep + (cap(core) if sep == ". " else core)
    return habiller(core), n


GENS = {
    # pièges sans négation
    "piege_peu_a_peu": (c_peu_a_peu, 300), "piege_pas_a_pas": (c_pas_a_pas, 200),
    "piege_sans_cesse_doute": (c_sans_locution, 500), "piege_sans_faute": (c_sans_faute, 150),
    "piege_non_seulement": (c_non_seulement, 350), "piege_ne_que": (c_ne_que, 400),
    "piege_ne_expletif": (c_ne_expletif, 450), "piege_plus_que": (c_plus_que, 300),
    "piege_de_plus_en_plus": (c_de_plus_en_plus, 300), "piege_un_peu": (c_un_peu, 300),
    "piege_peu_a_peu_pres": (c_depuis_peu, 250), "piege_pas_mal": (c_pas_mal, 200),
    "piege_point_fort": (c_point_fort, 200), "piege_pas_eps": (c_pas_eps, 150),
    "piege_personne_ressource": (c_personne_ressource, 150), "piege_rien_de_tel": (c_rien_de_tel, 100),
    "positif_simple": (c_positif, 300),
    # positifs à mot nié par convention
    "conv_ne_cesse_de": (c_ne_cesse, 300), "conv_aucune_difficulte": (c_aucune_difficulte, 400),
    # négations
    "neg_elision": (c_neg_elision, 600), "neg_simple": (c_neg_simple, 450), "neg_pronoms": (c_neg_pronoms, 450),
    "neg_temps": (c_neg_temps, 450), "neg_infinitif": (c_neg_infinitif, 400), "neg_double": (c_neg_double, 350),
    "neg_subordonnee": (c_neg_subordonnee, 450), "neg_ni": (c_neg_ni, 400), "neg_longue": (c_neg_longue, 450),
    "neg_tete": (c_neg_tete, 300), "neg_rien_personne": (c_neg_rien_personne, 200),
}


# ---------------------------------------------------------------- fautes courantes
def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def fautes(phrase, nies):
    for _ in range(10):
        p, n = phrase, list(nies)
        ts = R.sample(["acc", "cest", "ca", "min", "fin", "acc"], R.choice([1, 2]))
        for t in ts:
            if t == "acc":
                p, n = sans_accents(p), [sans_accents(x) for x in n]
            elif t == "cest":
                p = p.replace("C'est", "Cest").replace("c'est", "cest")
            elif t == "ca":
                p = p.replace("ça", "ca").replace("Ça", "Ca")
            elif t == "min":
                p = p[:1].lower() + p[1:]
            elif t == "fin":
                p = p.rstrip(" .!…")
        if p != phrase:
            return p, n
    return None, None


# ---------------------------------------------------------------- vérifications
PETITS = {"ne", "n", "pas", "de", "d", "se", "s", "en", "y", "aucun", "aucune", "rien", "personne", "jamais", "plus",
          "ni", "sans", "être", "avoir", "est", "a", "faut", "falloir", "devoir", "pouvoir", "savoir", "laisser",
          "faire", "aller", "vouloir", "assez", "toujours", "très", "encore", "suffisamment", "vraiment", "que", "qu"}


def mots(s):
    return re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", s.lower())


def verifier(chemin):
    with open(chemin, encoding="utf-8") as f:
        data = json.load(f)  # JSON invalide -> exception
    assert isinstance(data, list) and data, "tableau vide ou non-tableau"
    vus = set()
    for o in data:
        assert set(o) == {"phrase", "nies", "cat"}, o
        ph = o["phrase"]
        if ph in vus:
            raise SystemExit("ERREUR phrase en double : %r" % ph)
        vus.add(ph)
        toks = set(mots(ph))
        for w in o["nies"]:
            if w != w.lower() or w not in toks:
                raise SystemExit("ERREUR mot nié absent : %r dans %r" % (w, ph))
            if w in PETITS:
                raise SystemExit("ERREUR petit mot dans nies : %r dans %r" % (w, ph))
        if "{" in ph or "}" in ph or "  " in ph:
            raise SystemExit("ERREUR gabarit mal rempli : %r" % ph)
    return data


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : gen_pieges.py <sortie.json>")
    sortie = sys.argv[1]
    vus, res = set(), []
    for cat, (fn, cible) in GENS.items():
        n, essais = 0, 0
        while n < cible and essais < cible * 200:
            essais += 1
            ph, nies = fn()
            if ph in vus:
                continue
            vus.add(ph)
            res.append({"phrase": ph, "nies": nies, "cat": cat})
            n += 1
    base = list(res)
    n, essais = 0, 0
    while n < 400 and essais < 40000:
        essais += 1
        o = R.choice(base)
        ph, nies = fautes(o["phrase"], o["nies"])
        if ph is None or ph in vus:
            continue
        vus.add(ph)
        res.append({"phrase": ph, "nies": nies, "cat": "fautes"})
        n += 1
    R.shuffle(res)
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    data = verifier(sortie)
    vides = sum(1 for o in data if not o["nies"])
    print("%d phrases, %.1f %% sans negation" % (len(data), 100.0 * vides / len(data)))


if __name__ == "__main__":
    main()
