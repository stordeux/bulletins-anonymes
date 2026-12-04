# -*- coding: utf-8 -*-
"""Jeu de test indépendant : appréciations courtes et concrètes de disciplines
techniques et de projets (maths, physique-chimie, SVT, technologie, NSI, SI,
EPS, arts, musique, langues, latin, EPI, devoirs, cahiers, dossiers).

Usage : python -I tests/generateurs-test/test_disciplines.py <sortie.json>

Écrit un tableau JSON de 2 500 objets {"phrase", "nies", "attendus", "cat"}.
Catégories : attente, negation, mixte (les deux), piege, neutre.
Python standard uniquement, graine fixe : le résultat est déterministe.
"""
import json
import re
import sys
import unicodedata
import random

GRAINE = 41_2026
R = random.Random(GRAINE)
QUOTAS = [("attente", 800), ("negation", 550), ("mixte", 75),
          ("piege", 625), ("neutre", 450)]
TOTAL = 2500

# ---------------------------------------------------------------- outils
VOY = "aeiouyéèêëàâîïôûœ"


def ch(l):
    return R.choice(l)


H_MUET = ("hypothèse", "humour", "hésitation", "habileté", "histoire")


def de(w):
    if w[0].lower() in VOY or w.lower().startswith(H_MUET):
        return "d'" + w
    return "de " + w


def ne(v):
    return "n'" + v if v[0].lower() in VOY else "ne " + v


def cap(s):
    return s[0].upper() + s[1:]


def lowfirst(s):
    if re.match(r"E\d", s):
        return s
    return s[0].lower() + s[1:]


def rg():
    return ch("mf")


def code():
    return "E%d" % R.randint(1, 400)


def subj():
    r = R.random()
    if r < 0.45:
        return "", rg()
    if r < 0.60:
        return "Il", "m"
    if r < 0.75:
        return "Elle", "f"
    if r < 0.88:
        return code(), rg()
    return "L'élève", rg()


def sv(s, reste):
    return cap((s + " " + reste).strip())


def art(w, g):
    if g in ("mp", "fp"):
        return "les " + w
    if w[0].lower() in VOY:
        return "l'" + w
    return ("le " if g == "m" else "la ") + w


def accorde(a4, g):
    return a4[{"m": 0, "f": 1, "mp": 2, "fp": 3}[g]]


# ---------------------------------------------------------------- contextes
CTX = {
    "maths": ["en calcul mental", "dans les démonstrations", "en géométrie",
              "dans la rédaction des solutions", "en DS", "sur les fractions",
              "en algèbre", "dans les constructions", "sur les équations",
              "en statistiques", "sur le théorème de Pythagore"],
    "pc": ["en TP", "dans les schémas", "dans les protocoles",
           "lors des manipulations", "dans les mesures", "en chimie",
           "sur les circuits électriques", "lors des titrages",
           "en optique", "dans les conversions d'unités"],
    "svt": ["au microscope", "dans les dessins d'observation",
            "lors de la sortie géologique", "en TP de SVT",
            "sur la digestion", "sur la photosynthèse", "en génétique"],
    "techno": ["en atelier", "lors du montage", "dans les croquis",
               "en technologie", "sur le projet de robot", "en impression 3D"],
    "nsi": ["en programmation", "en Python", "dans les algorithmes",
            "en NSI", "sur les boucles", "sur les bases de données",
            "lors des projets en binôme"],
    "si": ["en SI", "en modélisation", "sur la chaîne d'énergie",
           "sur le cahier des charges", "en simulation"],
    "eps": ["en demi-fond", "au badminton", "en natation", "en acrosport",
            "en escalade", "au handball", "en gymnastique", "au volley",
            "en course d'orientation", "en relais", "au basket", "en danse"],
    "arts": ["en arts plastiques", "dans les esquisses", "en dessin",
             "dans les productions", "en volume", "sur le projet de collage"],
    "musique": ["en chant", "à la flûte", "en pratique vocale",
                "en éducation musicale", "lors des répétitions",
                "en percussions"],
    "langues": ["à l'oral", "en anglais", "en espagnol", "en allemand",
                "dans les dialogues", "à l'écrit", "en italien",
                "lors des présentations orales", "en compréhension orale"],
    "latin": ["en latin", "en version", "en traduction", "en grec"],
    "projets": ["dans le travail de groupe", "dans l'EPI", "en EPI",
                "lors de l'exposé", "dans le projet de groupe",
                "en atelier scientifique", "pour le chef-d'oeuvre"],
}
ALLCTX = [c for l in CTX.values() for c in l]


DISC = sorted(CTX)
COURANTE = ["maths"]  # discipline de la phrase en cours (contextes cohérents)


def ctx(p=0.6):
    return " " + ch(CTX[COURANTE[0]]) if R.random() < p else ""


# ---------------------------------------------------------------- vocabulaire attentes
QN = ["rigueur", "soin", "méthode", "précision", "régularité", "concentration",
      "attention", "implication", "autonomie", "efforts", "travail",
      "participation", "application", "constance", "vigilance", "clarté",
      "organisation", "investissement", "curiosité", "persévérance",
      "entraînement", "rapidité", "assurance", "initiative", "écoute",
      "énergie", "engagement", "justifications", "exercices", "révisions",
      "questions", "minutie", "calme", "concision", "lecture", "rigueur",
      "soin", "méthode", "précision", "efforts", "explications",
      "propositions", "créativité", "audace"]

ADJ = [("précis", "précise"), ("rigoureux", "rigoureuse"),
       ("attentif", "attentive"), ("soigneux", "soigneuse"),
       ("concentré", "concentrée"), ("autonome", "autonome"),
       ("régulier", "régulière"), ("méthodique", "méthodique"),
       ("rapide", "rapide"), ("actif", "active"), ("impliqué", "impliquée"),
       ("organisé", "organisée"), ("appliqué", "appliquée"),
       ("vigilant", "vigilante"), ("concis", "concise"), ("clair", "claire"),
       ("efficace", "efficace"), ("endurant", "endurante"),
       ("investi", "investie"), ("persévérant", "persévérante"),
       ("minutieux", "minutieuse"), ("ponctuel", "ponctuelle"),
       ("audacieux", "audacieuse"), ("expressif", "expressive"),
       ("calme", "calme"), ("posé", "posée"), ("curieux", "curieuse"),
       ("participatif", "participative"), ("dynamique", "dynamique")]

# objets « à soigner / à améliorer » : (texte, tête, genre)
OBJ = [("calculs", "calculs", "mp"), ("schémas", "schémas", "mp"),
       ("tracés", "tracés", "mp"), ("présentation", "présentation", "f"),
       ("rédaction", "rédaction", "f"), ("prononciation", "prononciation", "f"),
       ("copies", "copies", "fp"), ("écriture", "écriture", "f"),
       ("légendes des schémas", "légendes", "fp"),
       ("dessins d'observation", "dessins", "mp"), ("unités", "unités", "fp"),
       ("justifications", "justifications", "fp"),
       ("orthographe", "orthographe", "f"), ("tenue du cahier", "tenue", "f"),
       ("gestion du temps", "gestion", "f"),
       ("expression orale", "expression", "f"), ("diction", "diction", "f"),
       ("posture", "posture", "f"), ("échauffement", "échauffement", "m"),
       ("indentation du code", "indentation", "f"),
       ("croquis", "croquis", "mp"), ("maquette", "maquette", "f"),
       ("graphiques", "graphiques", "mp"), ("conversions", "conversions", "fp"),
       ("accentuation", "accentuation", "f"), ("vocabulaire", "vocabulaire", "m"),
       ("conjugaison", "conjugaison", "f"), ("déclinaisons", "déclinaisons", "fp"),
       ("placement sur le terrain", "placement", "m"),
       ("technique de nage", "technique", "f"), ("justesse du chant", "justesse", "f"),
       ("figures de géométrie", "figures", "fp"),
       ("conclusions des TP", "conclusions", "fp"), ("relevés de mesures", "relevés", "mp"),
       ("intonation", "intonation", "f"), ("trace écrite", "trace", "f"),
       ("bibliographie du dossier", "bibliographie", "f"),
       ("mise en forme du dossier", "mise", "f"),
       ("articulation", "articulation", "f"), ("tableaux de valeurs", "tableaux", "mp")]
OBJ_SOIN = [o for o in OBJ if o[1] not in ("gestion", "posture", "diction",
                                             "accentuation", "intonation",
                                             "articulation", "conjugaison",
                                             "vocabulaire", "justesse",
                                             "placement", "technique",
                                             "expression")]

# adjectifs pour des choses : (m, f, mp, fp)
TADJ = [("précis", "précise", "précis", "précises"),
        ("soigné", "soignée", "soignés", "soignées"),
        ("clair", "claire", "clairs", "claires"),
        ("complet", "complète", "complets", "complètes"),
        ("lisible", "lisible", "lisibles", "lisibles"),
        ("rigoureux", "rigoureuse", "rigoureux", "rigoureuses"),
        ("détaillé", "détaillée", "détaillés", "détaillées"),
        ("propre", "propre", "propres", "propres"),
        ("structuré", "structurée", "structurés", "structurées"),
        ("concis", "concise", "concis", "concises"),
        ("régulier", "régulière", "réguliers", "régulières"),
        ("fluide", "fluide", "fluides", "fluides")]

# gagner en / progresser en : (texte, tête)
GQ = [("aisance", "aisance"), ("vitesse", "vitesse"), ("précision", "précision"),
      ("rigueur", "rigueur"), ("autonomie", "autonomie"),
      ("endurance", "endurance"), ("efficacité", "efficacité"),
      ("régularité", "régularité"), ("assurance", "assurance"),
      ("fluidité", "fluidité"), ("justesse", "justesse"),
      ("maturité", "maturité"), ("confiance", "confiance"),
      ("concentration", "concentration"), ("clarté", "clarté"),
      ("souplesse", "souplesse"), ("puissance", "puissance"),
      ("lisibilité", "lisibilité"), ("concision", "concision"),
      ("méthode", "méthode"), ("aisance à l'oral", "aisance"),
      ("vitesse d'exécution", "vitesse")]
DOM = [("calcul mental", "calcul"), ("géométrie", "géométrie"),
       ("algèbre", "algèbre"), ("programmation", "programmation"),
       ("expression écrite", "expression"), ("compréhension orale", "compréhension"),
       ("prononciation", "prononciation"), ("vocabulaire", "vocabulaire"),
       ("lecture de notes", "lecture"), ("solfège", "solfège"),
       ("natation", "natation"), ("escalade", "escalade"),
       ("orthographe", "orthographe"), ("conjugaison", "conjugaison"),
       ("traduction", "traduction"), ("statistiques", "statistiques"),
       ("chimie", "chimie"), ("électricité", "électricité"),
       ("dessin technique", "dessin"), ("modélisation", "modélisation"),
       ("algorithmique", "algorithmique"), ("rédaction", "rédaction")]

# verbes : (infinitif complet, étiquette, transitif, mieux_ok)
VA = [("participer", "participer", 0, 0), ("réviser", "réviser", 0, 0),
      ("s'investir", "investir", 0, 0), ("s'entraîner", "entraîner", 0, 0),
      ("s'appliquer", "appliquer", 0, 0), ("s'impliquer", "impliquer", 0, 0),
      ("s'organiser", "organiser", 0, 1), ("travailler", "travailler", 0, 0),
      ("s'exercer", "exercer", 0, 0), ("lire", "lire", 0, 0),
      ("pratiquer l'oral", "pratiquer", 1, 0),
      ("justifier ses réponses", "justifier", 1, 1),
      ("relire ses calculs", "relire", 1, 1),
      ("vérifier ses résultats", "vérifier", 1, 1),
      ("argumenter", "argumenter", 0, 1),
      ("écouter les consignes", "écouter", 1, 1),
      ("soigner ses schémas", "soigner", 1, 1),
      ("gérer son temps", "gérer", 1, 1), ("se concentrer", "concentrer", 0, 1),
      ("s'engager", "engager", 0, 0), ("structurer son code", "structurer", 1, 1),
      ("commenter son code", "commenter", 1, 1),
      ("légender ses dessins", "légender", 1, 1),
      ("préparer les évaluations", "préparer", 1, 1),
      ("doser son effort", "doser", 1, 1), ("chanter", "chanter", 0, 0),
      ("s'exprimer en anglais", "exprimer", 0, 1),
      ("répéter ses gammes", "répéter", 1, 0),
      ("apprendre ses leçons", "apprendre", 1, 1),
      ("exploiter les documents", "exploiter", 1, 1),
      ("rédiger ses conclusions", "rédiger", 1, 1)]
MOD = ["doit", "devra", "devrait", "doit encore"]

# impératifs : (vous, tu, étiquette vous, étiquette tu, reste vous, reste tu, davantage_ok, mieux_ok)
IMP = [("Participez", "Participe", "", "", 1, 0),
       ("Révisez", "Révise", "", "", 1, 0),
       ("Travaillez", "Travaille", "", "", 1, 0),
       ("Entraînez-vous", "Entraîne-toi", "", "", 1, 0),
       ("Lisez", "Lis", "", "", 1, 0),
       ("Exercez-vous", "Exerce-toi", "", "", 1, 0),
       ("Investissez-vous", "Investis-toi", "", "", 1, 0),
       ("Impliquez-vous", "Implique-toi", "", "", 1, 0),
       ("Parlez", "Parle", " à l'oral", " à l'oral", 1, 0),
       ("Justifiez", "Justifie", " vos réponses", " tes réponses", 1, 1),
       ("Relisez", "Relis", " vos calculs", " tes calculs", 1, 1),
       ("Vérifiez", "Vérifie", " vos unités", " tes unités", 1, 1),
       ("Organisez-vous", "Organise-toi", "", "", 0, 1),
       ("Concentrez-vous", "Concentre-toi", "", "", 0, 1),
       ("Gérez", "Gère", " votre temps", " ton temps", 0, 1),
       ("Soignez", "Soigne", " vos schémas", " tes schémas", 0, 1),
       ("Préparez", "Prépare", " les contrôles", " les contrôles", 0, 1),
       ("Écoutez", "Écoute", " les consignes", " les consignes", 1, 1),
       ("Exprimez-vous", "Exprime-toi", " en espagnol", " en espagnol", 1, 0)]


def lab(verbe):
    return verbe.split("-")[0].lower()


# ---------------------------------------------------------------- attentes
def att():
    t = R.randrange(17)
    s, g = subj()
    a = ch(ADJ)
    adj = a[0] if g == "m" else a[1]
    if t == 0:
        return sv(s, "%s être plus %s%s." % (ch(MOD), adj, ctx())), [adj]
    if t == 1:
        f = ch(["Soyez plus %s%s.", "Sois plus %s%s.", "Il faut être plus %s%s.",
                "Il faudra être plus %s%s.", "Être plus %s%s.",
                "Essayez d'être plus %s%s."])
        return f % (adj, ctx()), [adj]
    if t == 2:
        return sv(s, "gagnerait à être plus %s%s." % (adj, ctx())), [adj]
    n = ch(QN)
    if t == 3:
        f = ch(["Plus %s%s.", "Plus %s%s !", "Davantage %s%s.",
                "Plus %s%s, s'il vous plaît."])
        return f % (de(n), ctx(0.7)), [n]
    if t == 4:
        f = ch(["J'attends plus %s%s.", "J'attends davantage %s%s.",
                "Il faudra plus %s%s.", "Il faut plus %s%s.",
                "Il faudrait davantage %s%s.", "On attend plus %s%s.",
                "Il faudra davantage %s%s."])
        return f % (de(n), ctx(0.6)), [n]
    if t == 5:
        f = ch(["%s fournir plus d'efforts%s.", "%s fournir davantage d'efforts%s.",
                "%s faire plus d'efforts%s."])
        if R.random() < 0.5:
            return sv(s, f % (ch(MOD), ctx())), ["efforts"]
        return sv(s, "%s faire preuve de plus %s%s." % (ch(MOD), de(n), ctx())), [n]
    if t == 6:
        q = ch(GQ)
        f = ch(["%s gagner en %s%s.", "%s encore gagner en %s%s."])
        if R.random() < 0.6:
            return sv(s, f % (ch(["doit", "devra", "peut", "devrait"]), q[0], ctx(0.5))), [q[1]]
        f = ch(["Gagner en %s%s.", "Il faut gagner en %s%s.", "À faire : gagner en %s%s."])
        return f % (q[0], ctx(0.5)), [q[1]]
    if t == 7:
        d = ch(DOM)
        if R.random() < 0.7:
            return sv(s, "%s progresser en %s." % (ch(MOD), d[0])), [d[1]]
        return ch(["Progresser en %s.", "Il faut progresser en %s.",
                   "Il faudra progresser en %s."]) % d[0], [d[1]]
    if t in (8, 9):
        o = ch(OBJ_SOIN) if t == 8 else ch(OBJ)
        verbe = "à soigner" if t == 8 else "à améliorer"
        if R.random() < 0.55:
            return cap(o[0]) + " " + verbe + ctx(0.35) + ".", [o[1]]
        etre = "sont" if o[2] in ("mp", "fp") else "est"
        return cap(art(o[0], o[2])) + " " + etre + " " + verbe + ctx(0.3) + ".", [o[1]]
    if t in (10, 11):
        v = ch(VA)
        m = ch(MOD)
        if t == 11 and v[3]:
            return sv(s, "%s mieux %s%s." % (m, v[0], ctx(0.4))), [v[1]]
        if v[2] or R.random() < 0.5:
            return sv(s, "%s davantage %s%s." % (m, v[0], ctx(0.4))), [v[1]]
        return sv(s, "%s %s davantage%s." % (m, v[0], ctx(0.4))), [v[1]]
    if t == 12:
        v = ch(VA)
        if v[3] and R.random() < 0.5:
            return ch(["Mieux %s%s.", "Il faut mieux %s%s.", "Il faudra mieux %s%s."]) % (v[0], ctx(0.4)), [v[1]]
        return ch(["Il faut davantage %s%s.", "Il faudra davantage %s%s."]) % (v[0], ctx(0.4)), [v[1]]
    if t in (13, 14):
        i = ch(IMP)
        tu = R.random() < 0.4
        verbe = i[1] if tu else i[0]
        reste = i[3] if tu else i[2]
        advs = [x for x, ok in (("davantage", i[4]), ("mieux", i[5])) if ok]
        return "%s %s%s%s." % (verbe, ch(advs), reste, ctx(0.3) if not reste else ""), [lab(verbe)]
    if t == 15:
        o = ch(OBJ_SOIN)
        ta = ch(TADJ)
        a2 = accorde(ta, o[2])
        doit = "doivent" if o[2] in ("mp", "fp") else "doit"
        return cap(art(o[0], o[2])) + " " + doit + " être plus " + a2 + ctx(0.3) + ".", [a2]
    # t == 16 : travail / présentation / copies + plus ADJ, ou « mieux » sur un objet
    o = ch([("le travail", "m"), ("le travail personnel", "m"),
            ("les comptes rendus", "mp"), ("les réponses", "fp"),
            ("la présentation", "f"), ("les copies", "fp"),
            ("le dossier", "m"), ("les exposés", "mp"), ("le cahier", "m")])
    ta = ch(TADJ)
    a2 = accorde(ta, o[1])
    doit = "doivent" if o[1] in ("mp", "fp") else "doit"
    return cap(o[0]) + " " + ch([doit, doit + " encore", "devra" if doit == "doit" else "devront"]) + " être plus " + a2 + ctx(0.4) + ".", [a2]


# ---------------------------------------------------------------- vocabulaire négations
NITEM = [("cahier", "cahier", "m"), ("blouse", "blouse", "f"),
         ("calculatrice", "calculatrice", "f"), ("trousse", "trousse", "f"),
         ("compas", "compas", "m"), ("rapporteur", "rapporteur", "m"),
         ("équerre", "équerre", "f"), ("flûte", "flûte", "f"),
         ("manuel", "manuel", "m"), ("classeur", "classeur", "m"),
         ("dictionnaire", "dictionnaire", "m"), ("maillot de bain", "maillot", "m"),
         ("tenue de sport", "tenue", "f"), ("clé USB", "clé", "f"),
         ("carnet de croquis", "carnet", "m"), ("gourde", "gourde", "f"),
         ("raquette", "raquette", "f"), ("tablette", "tablette", "f"),
         ("règle", "règle", "f"), ("bonnet de bain", "bonnet", "m"),
         ("carnet de correspondance", "carnet", "m"), ("pochette de dessin", "pochette", "f"),
         ("lunettes de protection", "lunettes", "fp"), ("baskets", "baskets", "fp")]
NABS = ["schéma", "légende", "conclusion", "justification", "unités", "brouillon",
        "révisions", "commentaires", "bibliographie", "titre", "hypothèse",
        "échauffement", "introduction", "sources", "trace écrite", "figure",
        "tableau de mesures", "plan", "croquis", "relevés", "graphique",
        "résultat", "phrase de réponse"]
NQ = ["rigueur", "soin", "méthode", "attention", "concentration", "implication",
      "régularité", "travail", "participation", "efforts", "curiosité",
      "autonomie", "organisation", "motivation", "vocabulaire", "entraînement",
      "révisions", "investissement", "confiance", "écoute", "assiduité",
      "énergie", "application", "persévérance", "vigilance", "précision",
      "questions", "initiatives", "exercices"]
NV3 = [("participe", "participe"), ("travaille", "travaille"), ("révise", "révise"),
       ("s'investit", "investit"), ("s'entraîne", "entraîne"),
       ("s'applique", "applique"), ("s'implique", "implique"),
       ("écoute", "écoute"), ("justifie", "justifie"), ("vérifie", "vérifie"),
       ("s'exprime", "exprime"), ("chante", "chante"), ("s'échauffe", "échauffe"),
       ("se concentre", "concentre"), ("lit", "lit"), ("relit", "relit"),
       ("s'exerce", "exerce"), ("progresse", "progresse"),
       ("argumente", "argumente"), ("s'organise", "organise"),
       ("se relit", "relit"), ("répète", "répète")]
NAUC = [("intérêt", "m"), ("effort", "m"), ("progrès", "m"), ("motivation", "f"),
        ("curiosité", "f"), ("implication", "f"), ("envie", "f"),
        ("investissement", "m"), ("rigueur", "f"), ("méthode", "f"),
        ("goût", "m"), ("enthousiasme", "m"), ("initiative", "f")]
NAUC_POS = [("difficulté", "f"), ("erreur", "f"), ("faute", "f"), ("retard", "m"),
            ("oubli", "m"), ("souci", "m"), ("hésitation", "f")]
SANS_N = ["soin", "légende", "erreur", "commentaires", "notes", "hésitation",
          "méthode", "unités", "titre", "brouillon", "justification", "faute",
          "aide", "difficulté", "conviction", "rigueur", "plan"]
SANS_V = [("Calcule", "vérifier", "vérifier"), ("Nage 400 m", "s'arrêter", "arrêter"),
          ("Récite", "hésiter", "hésiter"),
          ("Travaille", "se laisser distraire", "distraire"),
          ("Rend son dossier", "le relire", "relire"), ("Court", "marcher", "marcher"),
          ("Code", "tester", "tester"), ("Répond", "réfléchir", "réfléchir"),
          ("Recopie", "comprendre", "comprendre"),
          ("Manipule", "respecter le protocole", "respecter"),
          ("Joue", "regarder la partition", "regarder"),
          ("Chante", "forcer sa voix", "forcer"),
          ("Monte la voie", "chuter", "chuter"),
          ("Lit le texte latin", "buter sur les mots", "buter"),
          ("Résout les équations", "se tromper", "tromper"),
          ("Pose les calculs", "se précipiter", "précipiter"),
          ("Présente son exposé", "lire ses notes", "lire"),
          ("Termine le cross", "ralentir", "ralentir"),
          ("Trace la figure", "utiliser le compas", "utiliser")]
HES_INF = ["poser des questions", "participer", "demander de l'aide",
           "venir au tableau", "prendre la parole", "refaire les exercices",
           "proposer des idées", "tenter des figures", "chanter",
           "utiliser le dictionnaire", "solliciter le professeur",
           "tester le programme", "lever la main"]
OUB_INF = ["réviser", "relire le cours", "noter les devoirs",
           "rendre le dossier", "signer le carnet", "apprendre le vocabulaire",
           "vérifier les unités", "légender les schémas", "commenter le code",
           "apporter le matériel", "s'échauffer", "revoir les tables",
           "compléter la fiche de TP", "sauvegarder le projet"]
PEUR_INF = ["se tromper", "prendre la parole", "chanter devant la classe",
            "poser des questions", "proposer des idées", "plonger",
            "passer au tableau", "grimper", "parler anglais", "danser",
            "montrer ses esquisses", "présenter son projet"]
NEGL_OBJ = ["les révisions", "le calcul mental", "l'échauffement", "les schémas",
            "le vocabulaire", "les unités", "l'oral", "les devoirs maison",
            "la relecture", "les tables de multiplication", "le carnet de croquis",
            "les conversions", "les déclinaisons"]
MANQ_X = ["qualités", "idées", "talent", "ressources", "énergie", "curiosité",
          "imagination", "humour", "volonté", "atouts", "capacités"]
NON_PP = [("Devoirs", "rendus"), ("Cahier de textes", "tenu"), ("Leçon", "apprise"),
          ("Dossier", "terminé"), ("Exercices", "corrigés"), ("Fiche de TP", "complétée"),
          ("Carnet", "signé"), ("Évaluation", "rattrapée"), ("Maquette", "terminée"),
          ("Exposé", "préparé"), ("Programme", "testé"), ("Schémas", "légendés"),
          ("Copie", "rendue"), ("Vocabulaire", "appris"), ("Récitation", "apprise"),
          ("Partition", "travaillée"), ("Compte rendu", "rédigé")]
RIEN_V = [("écrit", "écrit"), ("note", "note"), ("retient", "retient"),
          ("rend", "rend"), ("prépare", "prépare"), ("produit", "produit"),
          ("propose", "propose"), ("demande", "demande")]
QUAND = ["janvier", "les vacances", "la rentrée", "le dernier conseil",
         "plusieurs semaines", "février", "la Toussaint"]


def neg():
    t = R.randrange(20)
    s, g = subj()
    a = ch(ADJ)
    adj = a[0] if g == "m" else a[1]
    if t == 0:
        it = ch(NITEM)
        return ch(["Pas de %s%s.", "Pas de %s%s !", "Toujours pas de %s%s."]) % (it[0], ctx(0.3)) if not it[0][0] in VOY \
            else ch(["Pas d'%s%s.", "Toujours pas d'%s%s."]) % (it[0], ctx(0.3)), [it[1]]
    if t == 1:
        n = ch(NABS)
        head = n.split()[0]
        f = ch(["Pas %s%s.", "Pas %s dans le compte rendu.", "Pas %s dans la copie.",
                "Il n'y a pas %s%s."])
        if "%s%s" in f:
            p = f % (de(n), ctx(0.3))
        else:
            p = f % de(n)
        if head == "note":
            return None
        return cap(p), [head]
    if t == 2:
        n = ch(NQ)
        if R.random() < 0.5:
            return ch(["Pas assez %s%s.", "Manque %s%s.", "Peu %s%s."]) % (de(n), ctx(0.5)), [n]
        return sv(s, ch(["manque %s%s.", "ne fournit pas assez %s%s.",
                         "montre peu %s%s.", "n'a pas assez %s%s."]) % (de(n), ctx(0.5))), [n]
    if t == 3:
        f = ch(["n'est pas %s%s.", "n'est pas assez %s%s.", "n'est jamais %s%s.",
                "n'est guère %s%s."])
        return sv(s, f % (adj, ctx(0.5))), [adj]
    if t == 4:
        if R.random() < 0.5:
            return cap("peu %s%s." % (adj, ctx(0.6))) if not s else sv(s, "est peu %s%s." % (adj, ctx(0.5))), [adj]
        v = ch(NV3)
        return sv(s, "%s peu%s." % (v[0], ctx(0.6))), [v[1]]
    if t == 5:
        v = ch(NV3)
        f = ch(["%s pas%s.", "%s jamais%s.", "%s pas assez%s.", "%s guère%s."])
        return sv(s, f % (ne(v[0]), ctx(0.6))), [v[1]]
    if t == 6:
        v = ch(NV3)
        return sv(s, "%s plus depuis %s." % (ne(v[0]), ch(QUAND))), [v[1]]
    if t == 7:
        n, gn = ch(NAUC)
        au = "aucun" if gn == "m" else "aucune"
        f = ch(["ne montre %s %s%s.", "ne manifeste %s %s%s.", "n'a fait %s %s%s."])
        if "fait" in f and n not in ("effort", "progrès"):
            f = "ne montre %s %s%s."
        if R.random() < 0.35 and not s:
            return cap("%s %s%s." % (au, n, ctx(0.7))), [n]
        return sv(s, f % (au, n, ctx(0.5))), [n]
    if t == 8:
        n, gn = ch(NAUC_POS)
        au = "aucun" if gn == "m" else "aucune"
        if R.random() < 0.5:
            return cap("%s %s%s." % (au, n, ctx(0.7))), [n]
        return ch(["Sans %s%s.", "Réussit sans %s%s.", "Travail rendu sans %s%s."]) % (n, ctx(0.5)), [n]
    if t == 9:
        it1, it2 = R.sample(NITEM, 2)
        if it1[1] == it2[1]:
            return None
        if R.random() < 0.5:
            return "Ni %s ni %s%s." % (it1[0], it2[0], ctx(0.3)), [it1[1], it2[1]]
        n1, n2 = R.sample([x for x in NQ if x not in ("questions", "initiatives", "exercices", "efforts", "révisions")], 2)
        return sv(s, "ne montre ni %s ni %s%s." % (n1, n2, ctx(0.4))), [n1, n2]
    if t == 10:
        n = ch(SANS_N)
        main = ch(["Travail rendu", "Copie rendue", "Calculs posés", "Schémas faits",
                   "Code écrit", "Exposé présenté", "Dossier remis", "Maquette montée",
                   "Version traduite", "Exercices traités", "Devoir rendu"])
        return "%s sans %s%s." % (main, n, ctx(0.3)), [n]
    if t == 11:
        m, inf, l = ch(SANS_V)
        return sv(s if not s.startswith("L'") else "", "%s sans %s%s." % (lowfirst(m) if s else m, inf, ctx(0.3))), [l]
    if t == 12:
        inf = ch(HES_INF)
        if R.random() < 0.5:
            return "N'hésitez pas à %s%s." % (inf, ctx(0.3)), ["hésitez"]
        return "N'hésite pas à %s%s." % (inf, ctx(0.3)), ["hésite"]
    if t == 13:
        inf = ch(OUB_INF)
        tu = R.random() < 0.4
        if inf.startswith("s'"):
            if tu:
                return "N'oublie pas de t'%s." % inf[2:], ["oublie"]
            return "N'oubliez pas de vous %s." % inf[2:], ["oubliez"]
        return ("N'oublie pas %s%s." if tu else "N'oubliez pas %s%s.") % (de(inf), ctx(0.2)), \
            ["oublie" if tu else "oubliez"]
    if t == 14:
        it = ch(NITEM)
        tu = R.random() < 0.5
        if it[2] in ("mp", "fp"):
            poss = "tes" if tu else "vos"
        elif it[2] == "m" or it[0][0] in VOY:
            poss = "ton" if tu else "votre"
        else:
            poss = "ta" if tu else "votre"
        return ("N'oublie pas %s %s." if tu else "N'oubliez pas %s %s.") % (poss, it[0]), \
            ["oublie" if tu else "oubliez"]
    if t == 15:
        inf = ch(PEUR_INF)
        f = ch(["Il ne faut pas avoir peur %s.", "Ne pas avoir peur %s.",
                "N'aie pas peur %s.", "N'ayez pas peur %s."])
        return f % de(inf), ["peur"]
    if t == 16:
        r = R.randrange(3)
        if r == 0:
            p, l = ch([("Ne pas se décourager.", "décourager"),
                       ("Il ne faut pas se décourager.", "décourager"),
                       ("Ne te décourage pas.", "décourage"),
                       ("Ne vous découragez pas.", "découragez"),
                       ("Ne baisse pas les bras.", "baisse"),
                       ("Ne baissez pas les bras.", "baissez")])
            pref = ch(["", "Trimestre difficile%s. " % ctx(1), "Résultats fragiles. ",
                       "Début laborieux. "])
            return (pref + p).strip(), [l]
        o = ch(NEGL_OBJ)
        f = ch(["Il ne faut pas négliger %s.", "Ne pas négliger %s.",
                "Ne néglige pas %s.", "Ne négligez pas %s."])
        if f.startswith("Ne négligez"):
            l = "négligez"
        elif f.startswith("Ne néglige "):
            l = "néglige"
        else:
            l = "négliger"
        return f % o, [l]
    if t == 17:
        x = ch(MANQ_X)
        return sv(s, "ne manque pas %s%s." % (de(x), ctx(0.6))), ["manque"]
    if t == 18:
        sj, pp = ch(NON_PP)
        return "%s %s %s%s." % (sj, ch(["non", "pas", "toujours pas"]), pp, ctx(0.2)), [pp]
    v = ch(RIEN_V)
    return sv(s, "%s rien%s." % (ne(v[0]), ctx(0.6))), [v[1]]


# ---------------------------------------------------------------- neutres
NHEAD = ["Bon travail", "Très bon travail", "Travail sérieux", "Bonne implication",
         "Bonne participation", "Résultats solides", "Résultats encourageants",
         "Bons résultats", "Bon investissement", "Investissement remarquable",
         "Attitude exemplaire", "Ensemble satisfaisant", "Excellent trimestre",
         "Bon trimestre", "Belle progression", "Progrès nets", "Bon niveau",
         "Travail soigné", "Travail régulier", "Bonne maîtrise", "Belle énergie",
         "Élève sérieux", "Élève sérieuse", "Élève motivé", "Élève motivée",
         "Bonne dynamique", "Bon trav.", "Particip. active", "Trav. régulier",
         "Résultats corrects", "Bel engagement", "Très bonne attitude",
         "Bonne autonomie", "Belle curiosité", "Bonne écoute", "Trav. sérieux",
         "Bonne particip.", "Résultats satisfaisants", "Très bons résultats",
         "Ensemble correct", "Trimestre réussi", "Bilan positif", "Bon état d'esprit",
         "Excellent investissement", "Belle implication", "Travail efficace",
         "Bonne volonté", "Élève discret mais efficace", "Élève discrète mais efficace"]
NFULL = ["Cahier de textes à jour.", "Schémas propres et légendés.",
         "Protocole bien suivi.", "Code clair et commenté.", "Dossier d'EPI complet.",
         "Bonne prononciation.", "Vocabulaire riche.", "Calculs justes.",
         "Démonstrations rigoureuses.", "Belle voix en chant.",
         "Bon service au badminton.", "Bonnes versions latines.",
         "Exposé clair sur les volcans.", "Maquette soignée.",
         "Devoirs faits avec sérieux.", "Bonne gestion de l'effort en demi-fond.",
         "Croquis expressifs.", "Programme Python fonctionnel.",
         "Bonne lecture de notes.", "Tracés précis au compas.",
         "Mesures fiables en TP.", "Dessins d'observation réussis.",
         "Robot fonctionnel en fin de projet.", "Cahier bien tenu.",
         "Dossier rendu à temps.", "Bonne coopération dans le groupe.",
         "Rôle de chef de projet bien assumé.", "Enchaînement d'acrosport réussi.",
         "Voie de niveau 5 réussie en escalade.", "Accent très correct en anglais.",
         "Déclinaisons maîtrisées.", "Bonne compréhension orale.",
         "Algorithmes bien construits.", "Cahier des charges respecté.",
         "Production plastique originale.", "Rythme tenu en percussions.",
         "Diaporama de qualité pour l'EPI.", "Copies propres.",
         "Comptes rendus complets.", "Unités correctes.", "Formules connues.",
         "Tableaux de valeurs justes.", "Leçons apprises.", "Devoirs faits.",
         "Matériel toujours présent.", "Tenue de sport adaptée.",
         "Bonnes réponses à l'oral.", "Recherche documentaire efficace.",
         "Graphiques soignés.", "Base de données bien conçue.",
         "Simulation correcte de la chaîne d'énergie.", "Conversions maîtrisées.",
         "Lecture fluide en allemand.", "Interprétation sensible à la flûte.",
         "Esquisses nombreuses et variées.", "Bon temps au relais.",
         "Placement juste au volley.", "Montage électrique réussi."]
NEND = ["Bravo.", "Très bien.", "Félicitations.", "Encourageant.", "Satisfaisant.",
        "Bien.", "Bon trimestre.", "Ensemble satisfaisant.", "Très bon trimestre.",
        "Excellent.", "C'est bien."]


def neutfrag():
    r = R.random()
    if r < 0.6:
        return ch(NHEAD) + ctx(0.7) + "."
    return ch(NFULL)


def neutre():
    r = R.random()
    if r < 0.35:
        return neutfrag(), []
    if r < 0.65:
        return neutfrag() + " " + ch(NEND), []
    if r < 0.85:
        a, b = neutfrag(), ch(NFULL)
        return a + " " + b, []
    return "%s : %s" % (code(), lowfirst(neutfrag())), []


# ---------------------------------------------------------------- pièges
CONT = ["Continuez ainsi.", "Continue ainsi.", "Continuez comme ça.",
        "Poursuivez vos efforts.", "Poursuis tes efforts.",
        "Poursuivez dans cette voie.", "Continue sur cette lancée.",
        "Doit poursuivre ses efforts.", "Doit continuer ainsi.",
        "Il faut continuer ainsi.", "Poursuivez ainsi.", "Garde ce rythme.",
        "Il faut poursuivre ces efforts."]
CONS = ["Revoir les bases.", "Relire le cours avant chaque DS.", "Apprendre les formules.",
        "Refaire les exercices corrigés.", "Revoir les fractions.",
        "Apporter sa blouse en TP.", "Ranger le matériel après le TP.",
        "Réviser les déclinaisons.", "Apprendre le vocabulaire chaque semaine.",
        "Tenir le cahier de textes à jour.", "Bien lire les consignes.",
        "Penser à la calculatrice.", "Revoir les tables de multiplication.",
        "Relire son code avant de le rendre.", "Vérifier les unités.",
        "Légender chaque schéma.", "Respecter le protocole.",
        "S'échauffer avant l'effort.", "Travailler la prononciation chaque soir.",
        "Réviser régulièrement.", "Terminer la maquette.", "Commenter le code.",
        "Apprendre le texte de la chanson.", "Faire les exercices du manuel.",
        "Utiliser un brouillon.", "Justifier chaque étape.", "Recopier la leçon.",
        "Compléter le cahier.", "Écouter les enregistrements en anglais.",
        "Revoir le chapitre sur les vecteurs.", "Refaire le TP sur les solutions.",
        "Reprendre les exercices de proportionnalité.", "Apprendre les paradigmes.",
        "Revoir la méthode du titrage.", "Rendre le dossier vendredi.",
        "Faire signer le carnet.", "Revoir les conjugaisons.",
        "Relire les consignes de sécurité.", "Revoir les règles du handball.",
        "Tester chaque fonction.", "Réviser le solfège.", "Revoir les bases du calcul littéral.",
        "Tracer les figures à la règle.", "Apprendre la carte des organes."]
SATIS = [("satisfaisant", "satisfaisante", "satisfaisants", "satisfaisantes"),
         ("correct", "correcte", "corrects", "correctes"),
         ("honorable", "honorable", "honorables", "honorables"),
         ("encourageant", "encourageante", "encourageants", "encourageantes"),
         ("convaincant", "convaincante", "convaincants", "convaincantes")]
RES = [("Résultats", "mp"), ("Travail", "m"), ("Trimestre", "m"),
       ("Investissement", "m"), ("Participation", "f"), ("Copie", "f"),
       ("Exposé", "m"), ("Dossier", "m"), ("Bilan", "m"), ("Notes", "fp"),
       ("Moyenne", "f"), ("Prestation", "f")]
POSADJ = [("curieux", "curieuse"), ("motivé", "motivée"), ("volontaire", "volontaire"),
          ("rigoureux", "rigoureuse"), ("attentif", "attentive"),
          ("créatif", "créative"), ("enthousiaste", "enthousiaste"),
          ("efficace", "efficace"), ("investi", "investie"), ("soigneux", "soigneuse")]
PROG_CLAUSE = ["les progrès arrivent", "la méthode s'installe", "le code prend forme",
               "la maquette avance", "les résultats suivent", "l'aisance vient",
               "le vocabulaire s'enrichit", "les schémas deviennent lisibles",
               "le geste technique s'affine", "l'endurance se construit"]


def piege():
    t = R.randrange(18)
    s, g = subj()
    a = ch(ADJ)
    adj = a[0] if g == "m" else a[1]
    if t == 0:
        if s and R.random() < 0.6:
            return sv(s, "est de plus en plus %s%s." % (adj, ctx(0.5))), []
        return "De plus en plus %s%s." % (adj, ctx(0.5)), []
    if t == 1:
        r, gr = ch(RES)
        sa = accorde(ch(SATIS), gr)
        que = "qu'" if sa[0] in VOY + "h" else "que "
        return "%s plus %s%s%s." % (r, que, sa, ctx(0.5)), []
    if t == 2:
        return ch(["%s du groupe%s.", "%s de la classe%s."]) % (
            ("Le plus " if g == "m" else "La plus ") + adj, ctx(0.6)), []
    if t == 3:
        p = ch(CONT)
        if R.random() < 0.6:
            p = neutfrag() + " " + p
        return p, []
    if t == 4:
        q = ch(GQ)
        s3 = s or ch(["Il", "Elle", code()])
        return sv(s3, "a gagné en %s%s." % (q[0], ctx(0.5))), []
    if t == 5:
        d = ch(DOM)
        s3 = s or ch(["Il", "Elle", code(), "A"])
        if s3 == "A":
            return "A progressé en %s." % d[0], []
        return sv(s3, ch(["a progressé en %s.", "a nettement progressé en %s.",
                          "progresse en %s."]) % d[0]), []
    if t == 6:
        f = ch(["Plus %s ce trimestre%s.", "Bien plus %s qu'au premier trimestre%s.",
                "Nettement plus %s depuis janvier%s.", "Plus %s qu'en début d'année%s."])
        return f % (adj, ctx(0.4)), []
    if t == 7:
        if not s:
            s3, g = ch([("Il", "m"), ("Elle", "f")])
            adj = a[0] if g == "m" else a[1]
        else:
            s3 = s
        f = ch(["%s participe davantage depuis %s.", "%s s'organise mieux depuis %s.",
                "%s est plus %s depuis %s.", "%s travaille davantage depuis %s.",
                "%s se concentre mieux depuis %s."])
        if f.count("%s") == 3:
            return f % (s3, adj, ch(QUAND)), []
        return f % (s3, ch(QUAND)), []
    if t == 8:
        o = ch(OBJ)
        if R.random() < 0.5:
            return "%s en progrès%s." % (cap(o[0]), ctx(0.3)), []
        am = accorde(("amélioré", "améliorée", "améliorés", "améliorées"), o[2])
        se = "se sont" if o[2] in ("mp", "fp") else "s'est"
        return "%s %s nettement %s." % (cap(art(o[0], o[2])), se, am), []
    if t in (9, 10):
        p = ch(CONS)
        if R.random() < 0.4:
            p = neutfrag() + " " + p
        return p, []
    if t == 11:
        r = R.randrange(4)
        if r == 0:
            return "Sans doute %s%s." % (ch(["un très bon trimestre", "l'un des meilleurs dossiers",
                                             "le meilleur niveau du groupe", "capable d'aller loin",
                                             "le projet le plus abouti", "la meilleure maquette",
                                             "un excellent exposé"]), ctx(0.4)), []
        if r == 1:
            pa = ch(POSADJ)
            return "Sans cesse %s%s." % (pa[0] if g == "m" else pa[1], ctx(0.6)), []
        if r == 2:
            return ch(["Pas à pas, %s.", "Peu à peu, %s."]) % ch(PROG_CLAUSE), []
        return sv(s, ch(["progresse peu à peu%s.", "avance pas à pas%s."]) % ctx(0.6)), []
    if t == 12:
        r, gr = ch(RES)
        f = ch(["Un peu juste%s.", "C'est un peu juste%s.", "%s un peu %s%s."])
        if f.count("%s") == 3:
            return f % (r, "justes" if gr in ("mp", "fp") else "juste", ctx(0.6)), []
        return f % ctx(0.7), []
    if t == 13:
        p = ch(["Je ne peux que vous encourager.", "Je ne peux que t'encourager à continuer.",
                "On ne peut que se réjouir de ces progrès.", "Il ne fait que progresser%s.",
                "Elle ne fait que progresser%s.", "Je ne peux que vous féliciter.",
                "Je ne peux que saluer ce travail%s.", "On ne peut qu'encourager cet élan%s."])
        if "%s" in p:
            p = p % ctx(0.6)
        if R.random() < 0.4:
            p = neutfrag() + " " + p
        return p, []
    if t == 14:
        p1, p2 = R.sample(POSADJ, 2)
        i = 0 if g == "m" else 1
        return "Non seulement %s, mais aussi %s%s." % (p1[i], p2[i], ctx(0.5)), []
    if t == 15:
        h = ch(NHEAD)
        return "%s%s. De plus, %s" % (h, ctx(0.5), lowfirst(ch(NFULL))), []
    if t == 16:
        k = R.randint(12, 19)
        p = ch(["Moyenne de plus de %d %s." % (k, ch(["en maths", "en physique", "en SVT", "en NSI", "en latin"])),
                "A couru plus de %d tours de piste." % k,
                "A nagé plus de %d longueurs." % (k + 6),
                "A lu plus de %d livres en anglais." % (k - 10),
                "A réalisé plus de %d croquis." % (k + 10),
                "A écrit plus de %d lignes de code." % (k * 10),
                "Plus de %d de moyenne au deuxième trimestre, bravo." % k])
        return p, []
    # t == 17 : superlatifs et constats « soigne »
    p = ch(["TP réalisés avec le plus grand soin%s.", "Dossier mené avec le plus grand sérieux%s.",
            "Schémas tracés avec la plus grande précision.", "Soigne ses calculs%s.",
            "Soigne ses schémas%s.", "Soigne sa présentation%s.", "Soigne ses croquis.",
            "Travail fait au mieux%s.", "Fait toujours de son mieux%s.",
            "Le meilleur exposé du groupe%s."])
    if "%s" in p:
        p = p % ctx(0.4)
    return p, []


# ---------------------------------------------------------------- vérifications
TOK = re.compile(r"[a-zàâäçéèêëîïôöûüùœæ]+")
INTERDITS = {"falloir", "faut", "faudra", "faudrait", "devoir", "doit", "doivent",
             "devra", "devrait", "pouvoir", "peut", "savoir", "laisser", "faire",
             "fait", "faits", "aller", "vouloir", "être", "est", "sont", "avoir",
             "a", "ont", "plus", "davantage", "mieux", "assez", "très", "toujours",
             "encore", "beaucoup", "aucun", "aucune", "rien", "personne", "pas",
             "ne", "n", "de", "d", "le", "la", "les", "l", "un", "une", "en",
             "à", "au", "et", "ni", "sans", "peu", "non"}
MARQ_NEG = {"pas", "ne", "n", "sans", "peu", "aucun", "aucune", "ni", "jamais",
            "rien", "manque", "non", "guère"}
MARQ_ATT = {"davantage", "mieux", "soigner", "améliorer", "gagner", "progresser",
            "gagnerait", "plus"}


def toks(s):
    return TOK.findall(s.lower())


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def valide(phrase, nies, attendus, cat):
    tk = toks(phrase)
    for w in nies + attendus:
        if w != w.lower() or not TOK.fullmatch(w):
            return "étiquette mal formée : %r" % w
        if w in INTERDITS:
            return "étiquette interdite : %r" % w
        if tk.count(w) != 1:
            return "étiquette %r absente ou répétée" % w
    if set(nies) & set(attendus):
        return "mot dans les deux listes"
    if len(set(nies)) != len(nies) or len(set(attendus)) != len(attendus):
        return "doublon dans une liste"
    st = set(tk)
    if cat == "neutre" and (st & (MARQ_NEG | MARQ_ATT)):
        return "neutre avec marqueur"
    if cat == "attente" and (not attendus or nies or st & MARQ_NEG):
        return "attente impure"
    if cat == "negation":
        if not nies or attendus or st & (MARQ_ATT - {"plus"}):
            return "négation impure"
        if "plus" in st and not re.search(r"\bn(e |')\S+ plus\b", phrase.lower()):
            return "plus hors ne…plus"
    if cat == "mixte" and not (nies and attendus):
        return "mixte incomplet"
    if cat == "piege" and (nies or attendus):
        return "piège étiqueté"
    return None


def produit(cat):
    COURANTE[0] = ch(DISC)
    if cat == "attente":
        p, a = att()
        if R.random() < 0.3:
            pre = neutfrag()
            if R.random() < 0.5:
                p = pre + " " + p
            else:
                p = pre[:-1] + ", mais " + lowfirst(p)
        return p, [], a
    if cat == "negation":
        r = neg()
        if r is None or r[1] is None:
            return None
        p, n = r
        if R.random() < 0.2:
            p = neutfrag() + " " + p
        return p, n, []
    if cat == "mixte":
        r = neg()
        if r is None or r[1] is None:
            return None
        p1, n = r
        p2, a = att()
        if R.random() < 0.3 and p1.endswith("."):
            p = p1[:-1] + " ; " + lowfirst(p2)
        else:
            p = p1 + " " + p2
        return p, n, a
    if cat == "piege":
        p, _ = piege()
        return p, [], []
    p, _ = neutre()
    return p, [], []


def genere():
    sortie, vus = [], set()
    for cat, quota in QUOTAS:
        k, essais = 0, 0
        while k < quota:
            essais += 1
            if essais > quota * 400:
                sys.exit("trop d'essais pour la catégorie %s (%d/%d)" % (cat, k, quota))
            r = produit(cat)
            if r is None:
                continue
            p, n, a = r
            p = re.sub(r"\s+", " ", p).strip()
            if R.random() < 0.03:
                p = sans_accents(p)
                n = [sans_accents(w) for w in n]
                a = [sans_accents(w) for w in a]
            cle = p.lower()
            if cle in vus:
                continue
            if valide(p, n, a, cat) is not None:
                continue
            vus.add(cle)
            sortie.append({"phrase": p, "nies": n, "attendus": a, "cat": cat})
            k += 1
    R.shuffle(sortie)
    return sortie


def verifie(fichier):
    with open(fichier, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or len(data) != TOTAL:
        sys.exit("nombre de phrases incorrect : %d" % len(data))
    vus = set()
    for o in data:
        if set(o) != {"phrase", "nies", "attendus", "cat"}:
            sys.exit("objet mal formé : %r" % o)
        if o["phrase"] in vus:
            sys.exit("doublon : %r" % o["phrase"])
        vus.add(o["phrase"])
        err = valide(o["phrase"], o["nies"], o["attendus"], o["cat"])
        if err:
            sys.exit("%s : %r" % (err, o))
    return data


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : python -I test_disciplines.py <sortie.json>")
    data = genere()
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    data = verifie(sys.argv[1])
    compte = {}
    for o in data:
        compte[o["cat"]] = compte.get(o["cat"], 0) + 1
    for cat, _ in QUOTAS:
        print("%-9s %5d" % (cat, compte.get(cat, 0)))
    print("total     %5d" % len(data))


if __name__ == "__main__":
    main()
