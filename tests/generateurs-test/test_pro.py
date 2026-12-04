# -*- coding: utf-8 -*-
"""Jeu de test indépendant (évaluation finale) : voie professionnelle.

Lycée professionnel, CAP, BTS, apprentissage : ateliers, PFMP, sécurité,
gestes professionnels, relation client, tenue, ponctualité, dossiers
techniques, chef-d'œuvre, enseignement général en voie pro.

Usage : python -I tests/generateurs-test/test_pro.py <sortie.json>

Écrit un tableau JSON de 2 500 objets
{"phrase": ..., "nies": [...], "attendus": [...], "cat": ...},
phrases distinctes, déterministes (graine fixe), et se vérifie.
"""
import json
import random
import re
import sys

GRAINE = 20261204
TOTAL = 2500

# Quotas par catégorie (attente ~35 %, négation ~25 %, ni l'un ni l'autre ~40 %)
QUOTAS = {
    "attente-adjectif": 160,
    "attente-nom": 170,
    "attente-verbe": 150,
    "attente-gagner-progresser": 150,
    "attente-ameliorer": 125,
    "negation-ne-pas": 200,
    "negation-manque-peu": 110,
    "negation-sans-aucun-ni": 130,
    "negation-imperatif": 75,
    "negation+attente": 80,
    "piege": 700,
    "neutre": 450,
}
assert sum(QUOTAS.values()) == TOTAL

VOY = "aàâeéèêëiîïoôuûhœ"

INTERDITS = {
    "plus", "davantage", "mieux", "assez", "très", "toujours", "encore",
    "beaucoup", "aucun", "aucune", "rien", "personne", "pas", "être", "avoir",
    "est", "sont", "a", "falloir", "faut", "faudra", "devoir", "doit", "devra",
    "pouvoir", "peut", "savoir", "laisser", "faire", "fait", "aller", "vouloir",
    "ne", "n", "de", "d", "le", "la", "les", "l", "un", "une", "peu", "trop",
    "jamais", "ni", "sans", "non", "manque",
}


def de(w):
    return ("d'" + w) if w[0] in VOY else ("de " + w)


def art(w, g):
    if g == "p":
        return "les " + w
    if w[0] in VOY:
        return "l'" + w
    return ("le " if g == "m" else "la ") + w


def poss(w, g):
    if g == "p":
        return "ses " + w
    if g == "m" or w[0] in VOY:
        return "son " + w
    return "sa " + w


def se(v):
    return ("s'" + v) if v[0] in VOY else ("se " + v)


def cap(s):
    return s[0].upper() + s[1:]


# ---------------------------------------------------------------- vocabulaire
ADJ = [
    ("ponctuel", "ponctuelle"), ("rigoureux", "rigoureuse"),
    ("vigilant", "vigilante"), ("attentif", "attentive"),
    ("autonome", "autonome"), ("soigneux", "soigneuse"),
    ("précis", "précise"), ("réactif", "réactive"),
    ("organisé", "organisée"), ("méthodique", "méthodique"),
    ("appliqué", "appliquée"), ("assidu", "assidue"),
    ("impliqué", "impliquée"), ("investi", "investie"),
    ("courtois", "courtoise"), ("concentré", "concentrée"),
    ("régulier", "régulière"), ("minutieux", "minutieuse"),
    ("motivé", "motivée"), ("prudent", "prudente"),
    ("efficace", "efficace"), ("dynamique", "dynamique"),
    ("persévérant", "persévérante"), ("poli", "polie"),
    ("rapide", "rapide"), ("communicatif", "communicative"),
    ("disponible", "disponible"), ("souriant", "souriante"),
    ("accueillant", "accueillante"), ("méticuleux", "méticuleuse"),
    ("consciencieux", "consciencieuse"), ("endurant", "endurante"),
    ("ordonné", "ordonnée"), ("discret", "discrète"),
    ("fiable", "fiable"), ("sérieux", "sérieuse"),
]

NOMS = [
    ("rigueur", "f"), ("précision", "f"), ("autonomie", "f"), ("méthode", "f"),
    ("soin", "m"), ("concentration", "f"), ("vigilance", "f"),
    ("ponctualité", "f"), ("assiduité", "f"), ("régularité", "f"),
    ("organisation", "f"), ("implication", "f"), ("motivation", "f"),
    ("curiosité", "f"), ("dextérité", "f"), ("réactivité", "f"),
    ("politesse", "f"), ("discrétion", "f"), ("écoute", "f"),
    ("propreté", "f"), ("rapidité", "f"), ("efficacité", "f"),
    ("application", "f"), ("sérieux", "m"), ("investissement", "m"),
    ("engagement", "m"), ("dynamisme", "m"), ("professionnalisme", "m"),
    ("rendement", "m"), ("recul", "m"), ("discernement", "m"), ("calme", "m"),
    ("minutie", "f"), ("persévérance", "f"), ("prudence", "f"),
    ("anticipation", "f"), ("maîtrise", "f"), ("endurance", "f"),
    ("fiabilité", "f"), ("constance", "f"), ("courtoisie", "f"),
    ("clarté", "f"), ("entrain", "m"),
]

NOMS_PL = [  # (verbe d'appui, nom pluriel)
    ("fournir", "efforts"), ("poser", "questions"), ("prendre", "initiatives"),
    ("effectuer", "vérifications"), ("faire", "contrôles"),
    ("prendre", "précautions"), ("proposer", "idées"),
    ("faire", "recherches"), ("avoir", "échanges avec l'équipe"),
    ("réaliser", "essais"), ("rédiger", "fiches de suivi"),
    ("demander", "conseils"), ("effectuer", "relevés"),
]

GAIN = [
    "autonomie", "assurance", "rapidité", "précision", "aisance", "confiance",
    "efficacité", "maturité", "rigueur", "dextérité", "fluidité",
    "régularité", "réactivité", "méthode", "concision", "clarté",
    "professionnalisme", "vitesse", "endurance", "fiabilité", "polyvalence",
]

DOMAINES = [
    "communication", "calcul", "rédaction", "orthographe", "anglais",
    "mathématiques", "cotation", "métrologie", "soudure", "câblage",
    "usinage", "chiffrage", "vente", "accueil", "expression", "prévention",
    "hygiène", "français", "dessin", "électricité", "pâtisserie",
    "maçonnerie", "comptabilité", "mécanique", "plomberie", "menuiserie",
    "coiffure", "esthétique", "logistique", "secrétariat", "histoire",
    "géographie", "physique", "chimie", "informatique", "gestion",
    "tuyauterie", "carrosserie", "peinture", "boulangerie",
]

VERBES = [  # (infinitif, compléments possibles)
    ("respecter", ["les consignes de sécurité", "les horaires", "les délais",
                   "le protocole d'hygiène", "les règles de l'atelier"]),
    ("préparer", ["son poste de travail", "ses outils", "sa mise en place",
                  "son oral"]),
    ("ranger", ["son poste", "son matériel", "sa caisse à outils"]),
    ("vérifier", ["ses cotes", "ses branchements", "ses calculs",
                  "le serrage des pièces"]),
    ("organiser", ["son dossier technique", "son classeur", "ses tâches"]),
    ("soigner", ["ses finitions", "ses soudures", "sa présentation",
                 "ses tracés"]),
    ("anticiper", ["les étapes", "ses commandes", "les besoins du client"]),
    ("écouter", ["les conseils du tuteur", "les clients",
                 "les consignes orales"]),
    ("gérer", ["son temps", "son stress", "son stock"]),
    ("relire", ["ses comptes rendus", "ses bons de commande"]),
    ("entretenir", ["son outillage", "sa machine"]),
    ("suivre", ["les procédures", "les fiches de poste", "le mode opératoire"]),
    ("accueillir", ["la clientèle", "les patients"]),
    ("renseigner", ["les clients", "son carnet de suivi"]),
    ("nettoyer", ["son plan de travail", "son poste de soudage"]),
    ("planifier", ["ses interventions", "son chantier"]),
    ("justifier", ["ses choix techniques", "ses devis"]),
    ("argumenter", ["face au jury", "devant le client"]),
    ("exploiter", ["les documents techniques", "les plans"]),
    ("maîtriser", ["les gestes de base", "le vocabulaire technique"]),
    ("tenir", ["son poste", "les cadences"]),
]

VERBES_REFL = [
    "impliquer", "investir", "appliquer", "exprimer", "affirmer",
    "entraîner", "concentrer", "préparer", "documenter", "exercer",
    "organiser", "affirmer", "engager", "mobiliser", "relire",
]

VERBES_INTR = [
    "travailler", "participer", "communiquer", "réviser", "pratiquer",
    "échanger", "questionner", "persévérer", "anticiper", "lire",
]

A_AMELIORER = [  # (nom, genre, suite)
    ("tenue", "f", ""), ("présentation", "f", ""), ("ponctualité", "f", ""),
    ("assiduité", "f", ""), ("rangement", "m", " du poste"),
    ("comportement", "m", ""), ("expression", "f", " écrite"),
    ("soin", "m", ""), ("communication", "f", " avec l'équipe"),
    ("finitions", "p", ""), ("gestion", "f", " du stress"),
    ("organisation", "f", ""), ("posture", "f", ""), ("attitude", "f", ""),
    ("langage", "m", ""), ("suivi", "m", " des fiches de poste"),
    ("travail", "m", " personnel"), ("rédaction", "f", " du rapport de stage"),
    ("hygiène", "f", " du poste"), ("respect", "m", " des délais"),
    ("relation", "f", " client"), ("orthographe", "f", ""),
    ("vocabulaire", "m", " technique"), ("gestuelle", "f", ""),
    ("relevés", "p", " de mesure"), ("argumentation", "f", " commerciale"),
    ("tracés", "p", ""), ("soudures", "p", ""), ("devis", "p", ""),
    ("diction", "f", ""),
]

CTX = [
    "", "", "", "", " en atelier", " en entreprise", " lors de la PFMP",
    " pendant les PFMP", " sur le plateau technique", " en cuisine",
    " en salle", " au magasin pédagogique", " sur chantier", " au salon",
    " au laboratoire", " en travaux pratiques", " lors des épreuves de CCF",
    " en enseignement général", " face à la clientèle", " au garage",
    " en boutique", " à la plonge", " en zone de vente",
    " lors des livraisons", " au poste de soudage", " au bureau d'études",
    " en réserve", " sur la ligne de production", " au comptoir",
    " lors des chantiers école", " en stage",
]

OUVERTURES = [
    "Trimestre correct.", "Bilan de PFMP satisfaisant.",
    "Bon stage dans l'ensemble.", "Bilan mitigé.", "Trimestre en demi-teinte.",
    "Résultats corrects en enseignement professionnel.",
    "Ensemble encourageant.", "Bonne intégration dans l'entreprise.",
    "Résultats fragiles en enseignement général.", "Semestre correct.",
    "Première année de CAP correcte.", "Année de BTS satisfaisante.",
    "Période en entreprise positive.", "Bilan honnête.",
]

FERMETURES = [
    "Courage.", "Bonne continuation.", "Bon courage pour l'examen.",
    "Le diplôme est à portée de main.", "Encouragements.",
    "Rendez-vous au prochain trimestre.", "Bonne fin d'année.",
    "Félicitations pour le chemin parcouru.",
]


def sujet(r):
    """(texte, genre, pronom)."""
    k = r.random()
    if k < 0.30:
        g = r.choice("mf")
        return "E%d" % r.randint(1, 400), g, ("il" if g == "m" else "elle")
    choix = [("L'élève", None), ("Le stagiaire", "m"), ("La stagiaire", "f"),
             ("L'apprenti", "m"), ("L'apprentie", "f"), ("Il", "m"),
             ("Elle", "f"), ("Le candidat", "m"), ("La candidate", "f"),
             ("L'alternant", "m"), ("L'alternante", "f")]
    t, g = r.choice(choix)
    if g is None:
        g = r.choice("mf")
    return t, g, ("il" if g == "m" else "elle")


def adj(r, g):
    a = r.choice(ADJ)
    return a[0] if g == "m" else a[1]


def ctx(r):
    return r.choice(CTX)


def qu(pron):
    return "qu'" + pron


# ------------------------------------------------------------- attentes
def att_adjectif(r):
    s, g, p = sujet(r)
    a = adj(r, g)
    c = ctx(r)
    lp = "le" if g == "m" else "la"
    t = r.choice([
        f"{s} doit être plus {a}{c}.",
        f"{s} devra se montrer plus {a}{c}.",
        f"Soyez plus {a}{c}.",
        f"Il est attendu de l'élève {qu(p)} soit plus {a}{c}.",
        f"{s} doit impérativement être plus {a}{c}.",
        f"Le tuteur souhaite {lp} voir plus {a}{c}.",
        f"{s} gagnerait à être plus {a}{c}.",
        f"{s} doit être davantage {a}{c}.",
        f"{s} doit apprendre à être plus {a}{c}.",
        f"Il faudra être plus {a} lors de la prochaine PFMP.",
        f"Le jury attend {'un candidat' if g == 'm' else 'une candidate'} plus {a}.",
        f"{s} doit se montrer bien plus {a}{c}.",
        f"Exigence : être plus {a}{c}.",
    ])
    return t, [], [a]


def att_mieux_participe(r):
    s, g, p = sujet(r)
    m, f = r.choice([("organisé", "organisée"), ("préparé", "préparée"),
                     ("concentré", "concentrée"), ("équipé", "équipée")])
    a = m if g == "m" else f
    t = r.choice([f"{s} doit être mieux {a}{ctx(r)}.",
                  f"{s} devra être mieux {a} pour l'épreuve pratique."])
    return t, [], [a]


def att_nom(r):
    n, g = r.choice(NOMS)
    c = ctx(r)
    s, sg, p = sujet(r)
    grand = ("un plus grand " if g == "m" else "une plus grande ") + n
    meil = ("un meilleur " if g == "m" else "une meilleure ") + n
    att_e = "attendu" if g == "m" else "attendue"
    exi_e = "exigé" if g == "m" else "exigée"
    t = r.choice([
        f"J'attends plus {de(n)}{c}.",
        f"J'attends davantage {de(n)} de sa part.",
        f"Il faudra plus {de(n)}{c}.",
        f"Le jury souhaite davantage {de(n)} dans les réponses.",
        f"Exigence de plus {de(n)}{c}.",
        f"Nécessité {de(grand)}{c}.",
        f"{cap(grand)} est {att_e}{c}.",
        f"{cap(meil)} est {exi_e}{c}.",
        f"{s} doit faire preuve de plus {de(n)}{c}.",
        f"{s} doit montrer davantage {de(n)}{c}.",
        f"Le tuteur attend plus {de(n)}{c}.",
        f"Il est attendu de l'élève davantage {de(n)}{c}.",
        f"Nécessité {de(meil)}{c}.",
        f"{s} doit apporter plus {de(n)} à son travail.",
        f"Il faut plus {de(n)}{c}.",
    ])
    return t, [], [n]


def att_nom_pl(r):
    v, n = r.choice(NOMS_PL)
    s, g, p = sujet(r)
    c = ctx(r)
    t = r.choice([
        f"{s} doit {v} plus {de(n)}{c}.",
        f"{s} doit {v} davantage {de(n)}{c}.",
        f"Il faudra {v} plus {de(n)}{c}.",
        f"{s} devra {v} davantage {de(n)}{c}.",
    ])
    return t, [], [n.split()[0]]


def att_verbe(r):
    v, comps = r.choice(VERBES)
    cp = r.choice(comps)
    s, g, p = sujet(r)
    c = ctx(r)
    t = r.choice([
        f"{s} doit mieux {v} {cp}{c}.",
        f"{s} devra mieux {v} {cp}.",
        f"Veillez à mieux {v} {cp}.",
        f"{s} doit apprendre à mieux {v} {cp}.",
        f"{s} doit davantage {v} {cp}{c}.",
        f"Il est attendu de l'élève {qu(p)} sache mieux {v} {cp}.",
    ])
    return t, [], [v]


def att_verbe_refl(r):
    v = r.choice(VERBES_REFL)
    s, g, p = sujet(r)
    c = ctx(r)
    t = r.choice([
        f"{s} doit {se(v)} davantage{c}.",
        f"{s} doit davantage {se(v)}{c}.",
        f"Il faut {se(v)} davantage{c}.",
        f"{s} gagnerait à {se(v)} davantage{c}.",
        f"{s} devra {se(v)} davantage lors de la prochaine PFMP.",
        f"{s} doit {se(v)} beaucoup plus{c}.",
    ])
    return t, [], [v]


def att_verbe_intr(r):
    v = r.choice(VERBES_INTR)
    s, g, p = sujet(r)
    c = ctx(r)
    t = r.choice([
        f"{s} doit {v} davantage{c}.",
        f"{s} devra {v} davantage{c}.",
        f"Il faut {v} davantage{c}.",
        f"{s} doit {v} plus{c}.",
    ])
    return t, [], [v]


def att_gagner(r):
    w = r.choice(GAIN)
    s, g, p = sujet(r)
    c = ctx(r)
    t = r.choice([
        f"{s} doit gagner en {w}{c}.",
        f"Il faut gagner en {w}{c}.",
        f"{s} devra gagner en {w} pour l'examen.",
        f"{s} doit encore gagner en {w}{c}.",
        f"{s} doit impérativement gagner en {w}{c}.",
        f"Le tuteur souhaite {'le' if g == 'm' else 'la'} voir gagner en {w}.",
    ])
    return t, [], [w]


def att_progresser(r):
    d = r.choice(DOMAINES)
    s, g, p = sujet(r)
    t = r.choice([
        f"{s} doit progresser en {d}.",
        f"Des efforts sont encore nécessaires en {d}.",
        f"Des progrès sont attendus en {d}.",
        f"{s} doit encore progresser en {d}.",
        f"Des efforts sont nécessaires en {d}.",
        f"Des progrès sont encore attendus en {d}.",
        f"Il faut progresser en {d}.",
        f"Des efforts sont indispensables en {d}.",
        f"{s} devra progresser en {d} avant l'examen.",
    ])
    return t, [], [d]


def att_ameliorer(r):
    n, g, suite = r.choice(A_AMELIORER)
    s, sg, p = sujet(r)
    c = ctx(r)
    gn = art(n, g) + suite
    if g == "p":
        amel, verbe = "améliorés" if n in ("relevés", "tracés", "devis") else "améliorées", "sont"
        doit = "doivent"
    else:
        amel, verbe, doit = ("amélioré" if g == "m" else "améliorée"), "est", "doit"
    t = r.choice([
        f"{cap(gn)} {verbe} à améliorer{c}.",
        f"{cap(gn)} {doit} être {amel}{c}.",
        f"{cap(gn)} {verbe} encore à améliorer.",
        f"{s} doit améliorer {poss(n, g)}{suite}{c}.",
        f"{cap(gn)} reste à améliorer{c}." if g != "p" else f"{cap(gn)} restent à améliorer{c}.",
        f"{s} devra améliorer {poss(n, g)}{suite} avant l'examen.",
    ])
    return t, [], [n]


# ------------------------------------------------------------- négations
def neg_etre(r):
    s, g, p = sujet(r)
    a = adj(r, g)
    c = ctx(r)
    t = r.choice([
        f"{s} n'est pas {a}{c}.",
        f"{s} n'est pas assez {a}{c}.",
        f"{s} n'est pas suffisamment {a}{c}.",
        f"{s} ne se montre pas {a}{c}.",
        f"{s} n'est plus {a}{c}.",
        f"{s} n'est guère {a}{c}.",
        f"{s} n'est jamais {a}{c}.",
    ])
    return t, [a], []


ACTIONS = [  # 3e personne, complément
    ("porte", ["ses EPI", "sa tenue de travail", "ses gants",
               "ses lunettes de protection", "ses chaussures de sécurité"]),
    ("respecte", ["les consignes de sécurité", "les horaires",
                  "le règlement de l'atelier"]),
    ("range", ["son poste", "ses outils"]),
    ("vérifie", ["ses mesures", "ses cotes", "ses montages"]),
    ("écoute", ["les conseils du tuteur", "les remarques"]),
    ("prépare", ["son matériel", "sa mise en place"]),
    ("nettoie", ["son plan de travail", "sa machine"]),
    ("complète", ["son carnet de suivi", "son livret d'apprentissage"]),
    ("justifie", ["ses absences", "ses retards"]),
    ("salue", ["les clients", "l'équipe"]),
    ("relit", ["ses fiches", "son rapport"]),
    ("rend", ["ses dossiers à temps", "ses travaux"]),
]

PARTICIPES = [
    ("rendu", "son dossier technique"), ("effectué", "sa PFMP"),
    ("respecté", "les consignes"), ("porté", "ses EPI"),
    ("terminé", "son chef-d'œuvre"), ("transmis", "ses attestations de stage"),
    ("rattrapé", "les évaluations manquées"), ("signé", "sa convention de stage"),
    ("présenté", "son projet au jury"), ("validé", "ses compétences"),
]


def neg_action(r):
    s, g, p = sujet(r)
    v, comps = r.choice(ACTIONS)
    cp = r.choice(comps)
    c = ctx(r)
    if r.random() < 0.6:
        t = r.choice([
            f"{s} ne {v} pas {cp}{c}.",
            f"{s} ne {v} jamais {cp}{c}.",
            f"{s} ne {v} plus {cp}{c}.",
        ]).replace("ne é", "n'é")
        return t, [v], []
    pp, cp2 = r.choice(PARTICIPES)
    t = r.choice([f"{s} n'a pas {pp} {cp2}.",
                  f"{s} n'a toujours pas {pp} {cp2}.",
                  f"{s} n'a jamais {pp} {cp2}."])
    return t, [pp], []


def neg_pas_assez_de(r):
    s, g, p = sujet(r)
    v, n = r.choice([("pose", "questions"), ("prend", "initiatives"),
                     ("fait", "vérifications"), ("fournit", "efforts"),
                     ("prend", "précautions"), ("fait", "relevés"),
                     ("demande", "conseils")])
    c = ctx(r)
    t = r.choice([f"{s} ne {v} pas assez {de(n)}{c}.",
                  f"{s} ne {v} pas suffisamment {de(n)}{c}.",
                  f"{s} ne {v} jamais {de(n)}{c}.",
                  f"{s} ne {v} plus {de(n)}{c}."])
    return t, [n], []


def neg_presente(r):
    s, g, p = sujet(r)
    pp = "présenté" if g == "m" else "présentée"
    t = r.choice([f"{s} ne s'est pas {pp} à l'épreuve pratique.",
                  f"{s} ne s'est pas {pp} sur son lieu de stage.",
                  f"{s} ne s'est jamais {pp} à l'atelier le lundi."])
    return t, [pp], []


def neg_intr(r):
    s, g, p = sujet(r)
    v = r.choice(["participe", "travaille", "communique", "s'implique",
                  "s'investit", "progresse", "s'applique", "se concentre"])
    mot = v.split("'")[-1].split()[-1]
    c = ctx(r)
    t = r.choice([f"{s} ne {v} pas{c}.", f"{s} ne {v} pas assez{c}.",
                  f"{s} ne {v} guère{c}.", f"{s} ne {v} pas suffisamment{c}.",
                  f"{s} ne {v} plus{c}."]).replace("ne s'", "ne s'")
    return t, [mot], []


def neg_jamais_retard(r):
    s, g, p = sujet(r)
    ab = "absent" if g == "m" else "absente"
    w, t = r.choice([
        ("retard", f"{s} n'est jamais en retard{ctx(r)}."),
        ("retard", f"{s} n'a plus aucun retard ce trimestre."),
        ("retard", "Aucun retard ce trimestre."),
        ("retard", "Pas de retard ce trimestre."),
        ("absence", "Aucune absence pendant la PFMP."),
        ("absence", "Pas d'absence ce trimestre."),
        ("incident", f"Aucun incident{ctx(r)}."),
        ("souci", f"Aucun souci à signaler{ctx(r)}."),
        ("accident", "Aucun accident sur le plateau technique."),
        (ab, f"{s} n'est jamais {ab}."),
        ("problème", f"Il n'y a aucun problème de comportement{ctx(r)}."),
        ("erreurs", f"{s} ne fait plus d'erreurs de lecture de plan."),
        ("perdu", "Rien n'est perdu pour l'examen."),
        ("acquis", "Rien n'est acquis pour le CAP."),
        ("joué", "Rien n'est joué avant les épreuves."),
        ("peur", "Il ne faut pas avoir peur de demander de l'aide."),
        ("peur", "Il ne faut pas avoir peur de se tromper en atelier."),
    ])
    return t, [w], []


NOMS_AUCUN = [("intérêt", "m"), ("motivation", "f"), ("rigueur", "f"),
              ("initiative", "f"), ("curiosité", "f"), ("soin", "m"),
              ("effort", "m"), ("envie", "f"), ("sérieux", "m"),
              ("investissement", "m"), ("vigilance", "f"), ("méthode", "f")]


def neg_manque_peu(r):
    s, g, p = sujet(r)
    n, _ = r.choice(NOMS)
    c = ctx(r)
    k = r.random()
    if k < 0.55:
        t = r.choice([f"{s} manque {de(n)}{c}.",
                      f"Manque {de(n)}{c}.",
                      f"Manque {de(n)} sur les mesures.",
                      f"Absence {de(n)}{c}.",
                      f"Manque flagrant {de(n)}{c}.",
                      f"{s} manque cruellement {de(n)}{c}."])
        return t, [n], []
    if k < 0.85:
        a = adj(r, g)
        t = r.choice([f"{s} est peu {a}{c}.", f"{s} se montre peu {a}{c}.",
                      f"{s}, peu {a}, doit se reprendre.",
                      f"Élève peu {a}{c}." if g == "m" else f"Élève peu {a}{c}."])
        return t, [a], []
    n2, _ = r.choice(NOMS_AUCUN)
    t = r.choice([f"{s} montre peu {de(n2)}{c}.",
                  f"{s} manifeste peu {de(n2)}{c}."])
    return t, [n2], []


def neg_sans_aucun_ni(r):
    s, g, p = sujet(r)
    c = ctx(r)
    k = r.random()
    if k < 0.35:
        n, ng = r.choice(NOMS_AUCUN)
        auc = "aucun" if ng == "m" else "aucune"
        t = r.choice([f"{s} ne montre {auc} {n}{c}.",
                      f"{s} ne manifeste {auc} {n}{c}.",
                      f"{s} n'apporte {auc} {n} à son travail.",
                      f"{s} ne témoigne {auc} {n}{c}." if False else f"{s} n'affiche {auc} {n}{c}."])
        return t, [n], []
    if k < 0.65:
        v, cp = r.choice([("vérifier", "ses mesures"), ("porter", "ses EPI"),
                          ("relire", "son dossier"), ("ranger", "son poste"),
                          ("prévenir", "son tuteur"), ("consulter", "le plan"),
                          ("demander", "l'autorisation"), ("respecter", "le protocole")])
        t = r.choice([f"{s} intervient sans {v} {cp}{c}.",
                      f"{s} travaille sans {v} {cp}{c}.",
                      f"{s} quitte l'atelier sans {v} {cp}."])
        if r.random() < 0.3:
            v, t = r.choice([
                ("distraire", f"{s} travaille sans se laisser distraire{c}."),
                ("rechigner", f"{s} exécute les consignes sans rechigner{c}."),
                ("décourager", f"{s} persévère sans se décourager{c}."),
                ("difficulté", f"{s} réalise ses soudures sans difficulté."),
                ("erreur", f"{s} câble son tableau sans erreur."),
                ("aide", f"{s} monte la pièce sans aide."),
            ])
        return t, [v], []
    if k < 0.85:
        pairs = [("rigueur", "méthode"), ("soin", "précision"),
                 ("motivation", "assiduité"), ("politesse", "discrétion"),
                 ("intérêt", "curiosité"), ("organisation", "anticipation"),
                 ("ponctualité", "régularité")]
        a, b = r.choice(pairs)
        t = r.choice([f"{s} ne montre ni {a} ni {b}{c}.",
                      f"{s} ne fait preuve ni {de(a)} ni {de(b)}{c}."])
        return t, [a, b], []
    w, t = r.choice([("conforme", "Dossier non conforme au référentiel."),
                     ("rendu", "Travail non rendu à la date prévue."),
                     ("justifiées", "Trop d'absences non justifiées."),
                     ("terminé", "Chef-d'œuvre non terminé."),
                     ("signée", "Convention de stage non signée."),
                     ("respectées", "Règles de sécurité non respectées en atelier.")])
    return t, [w], []


def neg_imperatif(r):
    c = ctx(r)
    w, t = r.choice([
        ("hésitez", f"N'hésitez pas à demander conseil au tuteur."),
        ("hésitez", f"N'hésitez pas à poser vos questions{c}."),
        ("hésitez", f"N'hésitez pas à solliciter l'équipe pédagogique."),
        ("oubliez", f"N'oubliez pas votre tenue professionnelle."),
        ("oubliez", f"N'oubliez pas vos EPI{c}."),
        ("oubliez", f"N'oubliez pas votre carnet de suivi."),
        ("négligez", f"Ne négligez pas la sécurité{c}."),
        ("négligez", f"Ne négligez pas l'enseignement général."),
        ("relâchez", f"Ne relâchez pas vos efforts{c}."),
        ("découragez", "Ne vous découragez pas."),
        ("découragez", "Ne vous découragez surtout pas."),
        ("baissez", "Ne baissez pas les bras."),
        ("négliger", f"Il ne faut pas négliger les finitions."),
        ("négliger", f"Attention à ne pas négliger le nettoyage du poste."),
        ("confondre", "Attention à ne pas confondre vitesse et précipitation."),
        ("arriver", "Veillez à ne pas arriver en retard au stage."),
    ])
    return t, [w], []


# ------------------------------------------------------- négation + attente
def neg_et_att(r):
    k = r.random()
    if k < 0.35:
        n = r.choice(["questions", "initiatives", "conseils"])
        v = {"questions": "poser", "initiatives": "prendre", "conseils": "demander"}[n]
        t = r.choice([
            f"N'hésitez pas à {v} davantage {de(n)}.",
            f"Il ne faut pas avoir peur de {v} plus {de(n)}.",
            f"Ne craignez pas de {v} plus {de(n)}{ctx(r)}.",
        ])
        neg = "hésitez" if "hésitez" in t else ("peur" if "peur" in t else "craignez")
        return t, [neg], [n]
    if k < 0.5:
        s, g, p = sujet(r)
        a = adj(r, g)
        t = r.choice([f"N'hésitez pas à être plus {a}.",
                      f"Il ne faut pas avoir peur d'être plus {a}{ctx(r)}."])
        neg = "hésitez" if "hésitez" in t else "peur"
        return t, [neg], [a]
    # deux propositions
    n1, ng1, a1 = neg_simple(r)
    a2, at2 = att_simple(r)
    return n1 + " " + a2, ng1, at2


def neg_simple(r):
    f = r.choice([neg_etre, neg_action, neg_pas_assez_de, neg_manque_peu, neg_intr])
    t, n, a = f(r)
    return t, n, a


def att_simple(r):
    f = r.choice([att_adjectif, att_nom, att_verbe, att_verbe_refl, att_gagner,
                  att_progresser, att_ameliorer])
    t, n, a = f(r)
    return t, a


# ------------------------------------------------------------- pièges
def piege(r):
    s, g, p = sujet(r)
    a = adj(r, g)
    a2 = adj(r, g)
    c = ctx(r)
    w = r.choice(GAIN)
    d = r.choice(DOMAINES)
    n, ng = r.choice(NOMS)
    v, comps = r.choice(VERBES)
    cp = r.choice(comps)
    lp = "le" if g == "m" else "la"
    choix = [
        f"{s} est de plus en plus {a}{c}.",
        f"{s} se montre de plus en plus {a}{c}.",
        f"Travail plus que satisfaisant{c}.",
        f"Stage plus que satisfaisant : {s.lower() if s in ('Il', 'Elle') else s} est {a}.",
        f"{s} est {'le' if g == 'm' else 'la'} plus {a} du groupe.",
        f"{s} est l'élément le plus fiable de l'équipe{c}.",
        f"{s} est plus {a} ce trimestre.",
        f"{s} est plus {a} qu'au premier semestre.",
        f"{s} s'est {'montré' if g == 'm' else 'montrée'} plus {a} lors de la seconde PFMP.",
        f"{s} a gagné en {w}{c}.",
        f"{s} gagne en {w} de semaine en semaine.",
        f"{s} a nettement gagné en {w}.",
        f"{s} a progressé en {d}.",
        f"Nets progrès en {d}.",
        f"Des efforts ont été faits en {d}.",
        f"Des progrès remarqués en {d}.",
        f"Les progrès en {d} sont réels.",
        f"{s} s'implique davantage depuis la rentrée.",
        f"{s} participe davantage{c} depuis la dernière PFMP.",
        f"{s} doit respecter les règles de sécurité{c}.",
        f"{s} doit porter ses EPI en permanence.",
        f"{s} doit {v} {cp}{c}.",
        f"Il faut {v} {cp} à chaque séance.",
        "Continuez ainsi.", f"Continuez ainsi{c}.",
        f"Poursuivez vos efforts{c}.", f"{s} doit maintenir ce niveau.",
        f"{s} doit poursuivre ses efforts{c}.",
        f"Résultats un peu justes en {d}.",
        f"Moyenne un peu juste en {d}.",
        f"{s} est un peu {r.choice(['timide', 'réservé', 'lent', 'hésitant', 'bavard']) if g == 'm' else r.choice(['timide', 'réservée', 'lente', 'hésitante', 'bavarde'])} au début, puis s'affirme.",
        f"{s} a sans doute les capacités pour réussir.",
        f"{s} obtiendra sans doute son diplôme.",
        "Je ne peux que vous encourager à poursuivre.",
        "Je ne peux que vous féliciter.",
        f"{s} ne commet que de rares erreurs{c}.",
        "Le tuteur n'a que des éloges.",
        f"{s} ne s'absente que pour raisons médicales justifiées.",
        f"{s} progresse pas à pas{c}.",
        f"{s} progresse sans cesse{c}.",
        f"Plusieurs initiatives intéressantes{c}.",
        f"De plus, {s if s.startswith('E') else s.lower()} est {a}{c}.",
        f"Non seulement {a}, mais aussi {a2}{c}." if a != a2 else f"Non seulement {a}, mais aussi souriant.",
        f"{s} a amélioré {poss(n, ng)}{c}.",
        "La tenue s'est nettement améliorée.",
        "La présentation du dossier s'est améliorée.",
        "Le jury a apprécié la qualité de la présentation.",
        "Exigence et rigueur sont au programme.",
        f"{s} est mieux {'organisé' if g == 'm' else 'organisée'} qu'en début d'année.",
        "Les attentes du référentiel sont atteintes.",
        f"Le tuteur souhaite {lp} reprendre en apprentissage.",
        f"Le tuteur souhaite {lp} garder l'an prochain.",
        "Le jury souligne la qualité du chef-d'œuvre.",
        "Nécessité de maintenir cette dynamique.",
        f"Il est attendu de chaque élève {qu('il')} porte ses EPI : c'est le cas.",
        f"{s} a fourni plus d'efforts ce trimestre.",
        f"{s} pose davantage de questions qu'avant.",
        f"{s} fait preuve de plus en plus {de(n)}.",
        f"Davantage {a} qu'au trimestre précédent, {p} progresse.",
        f"{s} travaille mieux{c}.",
        f"{s} respecte mieux les consignes depuis la PFMP.",
        f"Le plus dur est fait.",
        f"{s} est plus à l'aise{c}.",
        f"Une plus grande {w} a été constatée{c}." if False else f"{s} a acquis plus {de(n)}.",
        f"Un tuteur très satisfait de {'son' if True else ''} {'stagiaire'}.",
        f"Personne n'a été déçu par son chef-d'œuvre." if False else "Le chef-d'œuvre est plus abouti que prévu.",
        f"{s} a été le plus rapide à installer son poste." if g == "m" else f"{s} a été la plus rapide à installer son poste.",
        f"Bien plus {a} qu'en septembre.",
        f"{s} est davantage {a} en entreprise qu'au lycée.",
        f"Le stage a permis de gagner en {w}.",
        f"Exigence de sécurité bien intégrée{c}.",
        f"Une amélioration nette en {d}.",
        f"{s} n'a eu de cesse de progresser.",
    ]
    t = r.choice(choix)
    if "n'a eu de cesse" in t:
        return None  # tournure discutable : écartée
    return t, [], []


# ------------------------------------------------------------- neutres
def neutre(r):
    s, g, p = sujet(r)
    a = adj(r, g)
    a2 = adj(r, g)
    if a == a2:
        return None
    c = ctx(r)
    d = r.choice(DOMAINES)
    t = r.choice([
        f"{s} est {a} et {a2}{c}.",
        f"Très bon stage : {s if s.startswith('E') else s.lower()} est {a}.",
        f"{s} se montre {a} et {a2}{c}.",
        f"Bon trimestre, élève {a}{c}." if g == "m" else f"Bon trimestre, élève {a}{c}.",
        "Gestes professionnels maîtrisés" + c + ".",
        "Respect rigoureux des règles de sécurité" + c + ".",
        "Tenue professionnelle irréprochable" + c + ".",
        "Dossier technique complet et soigné.",
        "Bonne relation avec la clientèle" + c + ".",
        "Assiduité exemplaire" + c + ".",
        f"Excellent chef-d'œuvre, présenté avec aisance.",
        f"Le tuteur souligne le sérieux de {'cet apprenti' if g == 'm' else 'cette apprentie'}.",
        f"Très bons résultats en {d}.",
        f"Résultats solides en {d}.",
        f"Ensemble satisfaisant en {d}.",
        f"{s} maîtrise les gestes de base{c}.",
        f"{s} s'intègre bien dans l'équipe{c}.",
        f"{s} accueille la clientèle avec le sourire.",
        f"Très bonne PFMP, le tuteur est satisfait.",
        f"{s} est {a}, {a2} et agréable{c}.",
        f"Élève {a}, bon trimestre{c}.",
        f"Félicitations pour ce trimestre{c}.",
        f"{s} obtient de bons résultats en {d}.",
        f"{s} a réalisé un stage de qualité{c}.",
        f"Travail {('sérieux', 'soigné', 'régulier', 'efficace', 'appliqué', 'précis')[r.randrange(6)]}{c}.",
    ])
    return t, [], []


GENERATEURS = {
    "attente-adjectif": [att_adjectif, att_adjectif, att_adjectif, att_mieux_participe],
    "attente-nom": [att_nom, att_nom, att_nom_pl],
    "attente-verbe": [att_verbe, att_verbe_refl, att_verbe_intr],
    "attente-gagner-progresser": [att_gagner, att_progresser],
    "attente-ameliorer": [att_ameliorer],
    "negation-ne-pas": [neg_etre, neg_action, neg_pas_assez_de, neg_presente,
                        neg_intr, neg_jamais_retard],
    "negation-manque-peu": [neg_manque_peu],
    "negation-sans-aucun-ni": [neg_sans_aucun_ni],
    "negation-imperatif": [neg_imperatif],
    "negation+attente": [neg_et_att],
    "piege": [piege],
    "neutre": [neutre],
}


# ------------------------------------------------------------- vérification
MOT = re.compile(r"[a-zàâäçéèêëîïôöùûüÿœæ]+")


def tokens(phrase):
    return MOT.findall(phrase.lower())


def valide(phrase, nies, att):
    toks = tokens(phrase)
    for w in nies + att:
        if w != w.lower() or w in INTERDITS:
            return False
        sous = tokens(w)
        if len(sous) != 1:
            return False
        if toks.count(sous[0]) != 1:
            return False
        if not re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", phrase):
            return False
    if set(nies) & set(att):
        return False
    if len(set(nies)) != len(nies) or len(set(att)) != len(att):
        return False
    return True


def habiller(r, t):
    k = r.random()
    if k < 0.15:
        t = r.choice(OUVERTURES) + " " + t
    elif k < 0.27:
        t = t + " " + r.choice(FERMETURES)
    return t


def generer():
    r = random.Random(GRAINE)
    vues = set()
    sortie = []
    for cat, q in QUOTAS.items():
        n, essais = 0, 0
        while n < q:
            essais += 1
            if essais > 400000:
                raise SystemExit("catégorie %s : %d / %d seulement" % (cat, n, q))
            res = r.choice(GENERATEURS[cat])(r)
            if res is None:
                continue
            t, nies, att = res
            t = habiller(r, t)
            t = re.sub(r"\s+", " ", t).strip()
            if t in vues or not valide(t, nies, att):
                continue
            vues.add(t)
            sortie.append({"phrase": t, "nies": list(nies), "attendus": list(att),
                           "cat": cat})
            n += 1
    r.shuffle(sortie)
    return sortie


def verifier(chemin):
    with open(chemin, encoding="utf-8") as f:
        donnees = json.load(f)  # JSON invalide -> exception
    if len(donnees) != TOTAL:
        raise SystemExit("nombre de phrases : %d != %d" % (len(donnees), TOTAL))
    phrases = [d["phrase"] for d in donnees]
    if len(set(phrases)) != len(phrases):
        raise SystemExit("doublon")
    for d in donnees:
        ph = d["phrase"]
        for w in d["nies"] + d["attendus"]:
            if not re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", ph):
                raise SystemExit("mot absent : %r dans %r" % (w, ph))
        if set(d["nies"]) & set(d["attendus"]):
            raise SystemExit("mot dans les deux listes : %r" % ph)
        if not valide(ph, d["nies"], d["attendus"]):
            raise SystemExit("étiquette invalide : %r" % ph)
    return donnees


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I test_pro.py <sortie.json>")
    donnees = generer()
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
        f.write("\n")
    donnees = verifier(sys.argv[1])
    compte = {}
    for d in donnees:
        compte[d["cat"]] = compte.get(d["cat"], 0) + 1
    for c in QUOTAS:
        print("%-28s %5d" % (c, compte.get(c, 0)))
    print("%-28s %5d" % ("total", len(donnees)))


if __name__ == "__main__":
    main()
