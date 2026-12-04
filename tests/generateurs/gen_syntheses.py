# -*- coding: utf-8 -*-
"""Jeu de test (évaluation finale) : synthèses de fin de trimestre et d'année,
avis d'orientation, bilans de stage et lettres aux familles.

Usage : python -I tests/generateurs-test/test_syntheses.py <sortie.json>

Écrit un tableau JSON de 2 500 phrases distinctes et déterministes :
{"phrase": ..., "nies": [...], "attendus": [...], "cat": ...}
Catégories : attente, negation, mixte (les deux), piege, neutre.
Le script s'arrête en erreur si une vérification échoue.
"""
import json
import random
import re
import sys

GRAINE = 77412
TOTAL = 2500
QUOTAS = {"attente": 875, "negation": 525, "mixte": 100, "piege": 640, "neutre": 360}

rng = random.Random(GRAINE)
VOY = "aeiouyàâäéèêëîïôöùûüœh"


def de(w):
    return ("d'" + w) if w[0] in VOY else ("de " + w)


def se(v):
    return ("s'" + v) if v[0] in VOY else ("se " + v)


def poss(n, g):
    return "son" if (g == "m" or n[0] in VOY) else "sa"


def un(g):
    return "un" if g == "m" else "une"


def ag(a, g):
    return a[0] if g == "m" else a[1]


def ch(x):
    return rng.choice(x)


# ---------------------------------------------------------------- vocabulaire
NOMS = [("rigueur", "f"), ("implication", "f"), ("régularité", "f"), ("concentration", "f"),
        ("autonomie", "f"), ("méthode", "f"), ("persévérance", "f"), ("investissement", "m"),
        ("engagement", "m"), ("soin", "m"), ("assiduité", "f"), ("ponctualité", "f"),
        ("curiosité", "f"), ("organisation", "f"), ("application", "f"), ("attention", "f"),
        ("participation", "f"), ("ambition", "f"), ("maturité", "f"), ("constance", "f"),
        ("motivation", "f"), ("dynamisme", "m"), ("précision", "f"), ("méthodologie", "f"),
        ("détermination", "f"), ("ténacité", "f"), ("vigilance", "f"), ("discipline", "f")]
NOMS_PL = ["efforts", "lectures", "exercices", "révisions", "initiatives", "entraînements"]
ADJ = [("attentif", "attentive"), ("régulier", "régulière"), ("rigoureux", "rigoureuse"),
       ("concentré", "concentrée"), ("investi", "investie"), ("impliqué", "impliquée"),
       ("autonome", "autonome"), ("organisé", "organisée"), ("appliqué", "appliquée"),
       ("persévérant", "persévérante"), ("assidu", "assidue"), ("ponctuel", "ponctuelle"),
       ("méthodique", "méthodique"), ("soigneux", "soigneuse"), ("curieux", "curieuse"),
       ("précis", "précise"), ("motivé", "motivée"), ("constant", "constante"),
       ("dynamique", "dynamique"), ("combatif", "combative"), ("réactif", "réactive"),
       ("volontaire", "volontaire"), ("studieux", "studieuse"), ("ambitieux", "ambitieuse"),
       ("mobilisé", "mobilisée"), ("vigilant", "vigilante")]
ADJ_STAGE = [("souriant", "souriante"), ("réactif", "réactive"), ("ponctuel", "ponctuelle"),
             ("autonome", "autonome"), ("courtois", "courtoise"), ("entreprenant", "entreprenante"),
             ("disponible", "disponible"), ("rigoureux", "rigoureuse")]
ADJ_POS = [("sérieux", "sérieuse"), ("agréable", "agréable"), ("travailleur", "travailleuse"),
           ("souriant", "souriante"), ("courtois", "courtoise"), ("enthousiaste", "enthousiaste"),
           ("volontaire", "volontaire"), ("bienveillant", "bienveillante"), ("discret", "discrète")]
MATIERES = ["orthographe", "rédaction", "calcul", "anglais", "espagnol", "allemand", "géométrie",
            "grammaire", "conjugaison", "algèbre", "histoire", "géographie", "technologie", "latin"]
SPECIALITES = ["mathématiques", "physique-chimie", "SES", "SVT", "HGGSP", "HLP", "LLCER anglais",
               "NSI", "sciences de l'ingénieur", "arts plastiques"]
BTS = ["en management commercial", "en comptabilité et gestion", "en services informatiques",
       "en électrotechnique", "en conception de produits industriels", "en tourisme",
       "en négociation et digitalisation", "en bâtiment"]
METIERS = ["infirmier", "ingénieur", "électricien", "architecte", "cuisinier", "pilote",
           "vétérinaire", "comptable", "menuisier", "enseignant"]

PRON_DAV = ["investir", "impliquer", "engager", "mobiliser", "appliquer", "exercer",
            "concentrer", "entraîner", "exprimer"]
PRON_MIEUX = ["organiser", "préparer", "concentrer", "documenter", "relire"]
TRANS_MIEUX = [("gérer", "son temps"), ("structurer", "ses réponses"), ("planifier", "ses révisions"),
               ("répartir", "son travail"), ("cibler", "ses lectures"), ("soigner", "ses copies"),
               ("justifier", "ses raisonnements"), ("rédiger", "ses analyses"),
               ("anticiper", "les échéances"), ("hiérarchiser", "ses priorités")]
INTRANS_DAV = ["travailler", "réviser", "lire", "participer", "écrire", "intervenir", "approfondir"]
IMP_DAV = ["Travaillez", "Révisez", "Participez", "Lisez", "Intervenez", "Écrivez"]
IMP_PRON = ["Investissez", "Impliquez", "Entraînez", "Exercez", "Mobilisez", "Engagez"]
MOD = ["doit", "devra", "devrait", "devra impérativement", "devra absolument"]

OPENERS = [
    "Au terme de cette année de troisième,", "À l'issue du conseil de classe du deuxième trimestre,",
    "Pour ce premier semestre,", "En cette fin d'année scolaire,", "Au regard des résultats obtenus,",
    "Dans la perspective du passage en seconde,", "En vue du choix des spécialités,",
    "Concernant le projet d'orientation vers la voie professionnelle,",
    "À l'issue de la période de formation en entreprise,", "Pour sa candidature en BTS,",
    "Par rapport à l'an passé,", "Si l'on compare avec le trimestre précédent,",
    "Bien que le trimestre ait été chargé,", "Madame, Monsieur,", "Chers parents,",
    "Comme l'a souligné l'équipe pédagogique,", "Selon le tuteur de stage,",
    "L'an prochain,", "En classe de première,", "Au lycée,", "Pour la rentrée prochaine,",
    "À la lecture des appréciations de ses professeurs,", "Après échange avec la famille,",
    "Au vu du bilan annuel,", "Pour réussir en terminale,", "Dans la voie technologique,",
    "Avant les épreuves du brevet,", "Durant le stage d'observation,",
    "Le chef d'établissement le rappelle :", "Comparé au premier trimestre,",
    "À la suite de l'entretien d'orientation,", "Pour confirmer son vœu d'orientation,",
]
CLOSERS = [
    ", afin de préparer sereinement le brevet", ", pour aborder la seconde dans de bonnes conditions",
    " en vue de l'examen de fin d'année", " dans la perspective du lycée",
    ", afin que son orientation soit choisie sereinement", ", pour que son projet aboutisse",
    " avant l'entrée en première", " en vue de sa candidature en BTS",
    ", si elle veut atteindre ses objectifs", ", s'il veut atteindre ses objectifs",
    " au cours du prochain trimestre", " dès la rentrée de septembre",
    ", afin de confirmer son choix de spécialités", " durant la seconde période de stage",
    ", pour que ses résultats reflètent ses capacités", " lors des prochaines évaluations",
    ", afin de réussir son entrée dans la voie professionnelle", " tout au long de l'année de terminale",
]
POLITESSE = [" Nous vous prions d'agréer, Madame, Monsieur, nos salutations distinguées.",
             " Veuillez recevoir, Madame, Monsieur, nos sincères salutations.",
             " Nous restons à votre disposition pour tout échange."]


def sujet(g):
    r = rng.random()
    if r < 0.55:
        s = "E%d" % rng.randint(1, 400)
        return s, "de " + s
    if r < 0.7:
        s = "votre fils" if g == "m" else "votre fille"
        return s, "de " + s
    if r < 0.85:
        return ("le stagiaire", "du stagiaire") if g == "m" else ("la stagiaire", "de la stagiaire")
    return "l'élève", "de l'élève"


def ctx():
    g = ch("mf")
    S, dS = sujet(g)
    return {"g": g, "S": S, "dS": dS, "p": "il" if g == "m" else "elle"}


# --------------------------------------------------------------- attentes
def attente(c, S=None):
    g, p = c["g"], c["p"]
    S = S or c["S"]
    m = ch(MOD)
    k = rng.randrange(26)
    N, ng = ch(NOMS)
    A = ag(ch(ADJ), g)
    if k == 0:
        return f"{S} {m} faire preuve de plus {de(N)}", [], [N]
    if k == 1:
        return f"{S} {m} se montrer plus {A}{ch(['', ' que cette année', ' en classe', ' à l’oral'.replace('’', chr(39))])}", [], [A]
    if k == 2:
        return f"il serait bon qu'{p} soit plus {A}", [], [A]
    if k == 3:
        return f"il conviendrait qu'{p} se montre plus {A}", [], [A]
    if k == 4:
        return f"nous souhaiterions qu'{p} soit plus {A}", [], [A]
    if k == 5:
        return f"nous attendons davantage {de(N)} de sa part", [], [N]
    if k == 6:
        return f"j'attends plus {de(N)} de sa part", [], [N]
    if k == 7:
        return f"{S} {m} gagner en {N}", [], [N]
    if k == 8:
        return f"il lui faudra gagner en {N}", [], [N]
    if k == 9:
        return f"{poss(N, ng)} {N} est à améliorer", [], [N]
    if k == 10:
        mat = ch(MATIERES)
        return f"{S} {m} progresser en {mat}", [], [mat]
    if k == 11:
        v = ch(PRON_DAV)
        return f"{S} {m} {se(v)} davantage", [], [v]
    if k == 12:
        v = ch(PRON_MIEUX)
        return f"{S} {m} mieux {se(v)}", [], [v]
    if k == 13:
        v, o = ch(TRANS_MIEUX)
        return f"{S} {m} mieux {v} {o}", [], [v]
    if k == 14:
        v = ch(INTRANS_DAV)
        return f"{S} {m} {v} davantage", [], [v]
    if k == 15:
        return f"{S} {m} fournir {ch(['plus', 'davantage'])} d'efforts", [], ["efforts"]
    if k == 16:
        return f"plus {de(N)} serait souhaitable", [], [N]
    if k == 17:
        e = "" if ng == "m" else "e"
        return f"{un(ng)} {N} plus important{e} est attendu{e}", [], [N]
    if k == 18:
        e = "" if ng == "m" else "e"
        return f"{un(ng)} plus grand{e} {N} est attendu{e}", [], [N]
    if k == 19:
        return f"{S} gagnerait à être plus {A}", [], [A]
    if k == 20:
        v = ch(INTRANS_DAV)
        return f"{S} gagnerait à {v} davantage", [], [v]
    if k == 21:
        return f"en étant plus {A}, {S} pourra viser {ch(['une seconde générale', 'la spécialité de son choix', 'un BTS sélectif'])}", [], [A]
    if k == 22:
        return f"si {p} se montre plus {A}, {p} pourra prétendre à {ch(['une seconde générale', 'une filière sélective', 'un bac professionnel exigeant'])}", [], [A]
    if k == 23:
        return f"{S} {m} travailler avec plus {de(N)}", [], [N]
    if k == 24:
        As = ag(ch(ADJ_STAGE), g)
        return f"{S} {m} se montrer plus {As} {ch(['auprès de la clientèle', 'avec les usagers', 'au sein de l’équipe'.replace('’', chr(39))])}", [], [As]
    # k == 25 : impératif adressé à l'élève
    j = rng.randrange(5)
    if j == 0:
        return f"Soyez plus {A}", [], [A]
    if j == 1:
        v = ch(IMP_DAV)
        return f"{v} davantage", [], [v.lower()]
    if j == 2:
        v = ch(IMP_PRON)
        return f"{v}-vous davantage", [], [v.lower()]
    if j == 3:
        return f"Gagnez en {N}", [], [N]
    return f"Montrez-vous plus {A}", [], [A]


# -------------------------------------------------------------- négations
def negation(c):
    g, S, p, dS = c["g"], c["S"], c["p"], c["dS"]
    k = rng.randrange(24)
    N, ng = ch(NOMS)
    A = ag(ch(ADJ), g)
    e = "" if g == "m" else "e"
    if k == 0:
        return f"{S} n'est pas assez {A}", [A], []
    if k == 1:
        return f"{S} n'a pas été suffisamment {A}", [A], []
    if k == 2:
        return f"{S} s'est montré{e} peu {A}", [A], []
    if k == 3:
        return f"{S} ne montre {'aucun' if ng == 'm' else 'aucune'} {N}", [N], []
    if k == 4:
        return f"{S} manque {de(N)}", [N], []
    if k == 5:
        N2, _ = ch(NOMS)
        if N2 == N:
            return None
        return f"{S} ne montre ni {N} ni {N2}", [N, N2], []
    if k == 6:
        v, lab = ch([("travaille", "travaille"), ("révise", "révise"), ("s'investit", "investit"),
                     ("s'applique", "applique")])
        return f"{S} ne {v} ni en classe ni à la maison", [lab], []
    if k == 7:
        v, lab, o = ch([("apprend", "apprend", "ses leçons"), ("rend", "rend", "ses devoirs à temps"),
                        ("participe", "participe", "à l'oral"),
                        ("s'implique", "implique", "dans la vie de la classe"),
                        ("s'investit", "investit", "dans son projet d'orientation"),
                        ("prépare", "prépare", "ses contrôles"), ("écoute", "écoute", "les conseils donnés"),
                        ("respecte", "respecte", "les consignes de sécurité"),
                        ("consulte", "consulte", "l'espace numérique de travail")])
        n = "n'" if v[0] in VOY else "ne "
        return f"{S} {n}{v} pas {o}", [lab], []
    if k == 8:
        v = ch(["décourager", "laisser distraire", "disperser", "jamais renoncer", "ménager sa peine"])
        lab = v.split()[-1] if v != "ménager sa peine" else "ménager"
        vv = ("se " + v) if v in ("décourager", "disperser", "laisser distraire") else v
        return f"{S} a {ch(['travaillé', 'progressé', 'mené son stage'])} sans {vv}", [lab], []
    if k == 9:
        return f"N'hésitez pas à {ch(['solliciter vos professeurs', 'venir aux heures d’aide'.replace('’', chr(39)), 'poser vos questions', 'consulter la conseillère d’orientation'.replace('’', chr(39)), 'prendre la parole en classe', 'demander conseil'])}", ["hésitez"], []
    if k == 10:
        return f"{S} ne doit pas hésiter à {ch(['solliciter ses professeurs', 'demander de l’aide'.replace('’', chr(39)), 'prendre la parole', 'se renseigner sur les formations'])}", ["hésiter"], []
    if k == 11:
        return f"N'oubliez pas de {ch(['relire vos copies', 'consulter le calendrier des inscriptions', 'compléter la fiche de vœux', 'réviser régulièrement'])}", ["oubliez"], []
    if k == 12:
        return f"il ne faut pas avoir peur de {ch(['se tromper', 'prendre la parole', 'viser haut', 'demander conseil'])}", ["peur"], []
    if k == 13:
        q = ch(["qualités", "ressources", "atouts", "idées", "capacités"])
        return f"{S} ne manque pas de {q}", ["manque"], []
    if k == 14:
        w = ch(["perdu", "joué", "décidé", "acquis"])
        return f"rien n'est {ch(['', 'encore ', 'définitivement '])}{w}".replace("  ", " "), [w], []
    if k == 15:
        return f"{S} ne doit pas se décourager", ["décourager"], []
    if k == 16:
        return f"{S} ne doit pas relâcher ses efforts", ["relâcher"], []
    if k == 17:
        return f"nous ne doutons pas qu'{p} saura {ch(['relever ce défi', 'réussir en seconde', 'trouver sa place au lycée', 's’adapter aux exigences du lycée'.replace('’', chr(39))])}", ["doutons"], []
    if k == 18:
        w = ch(["méthode", "rigueur", "conviction", "régularité"])
        return f"{S} travaille sans {w}", [w], []
    if k == 19:
        v, lab = ch([("s'adapter", "adapter"), ("s'organiser", "organiser"), ("tenir ses engagements", "tenir"),
                     ("saisir sa chance", "saisir"), ("trouver son rythme", "trouver")])
        return f"{S} n'a pas su {v}", [lab], []
    if k == 20:
        return f"{S} n'a fourni aucun effort", ["effort"], []
    if k == 21:
        w = ch(["efforts", "exercices"])
        return f"{S} ne fait pas {ch(['', 'assez '])}d'{w}", [w], []
    if k == 22:
        return f"{S} ne pose pas assez de questions", ["questions"], []
    v, lab = ch([("effectuer son stage", "effectuer"), ("passer les épreuves", "passer"),
                 ("rattraper son retard", "rattraper"), ("assister aux cours", "assister")])
    return f"{S} n'a pas pu {v}", [lab], []


def mixte(c):
    k = rng.random()
    if k < 0.3:
        j = rng.randrange(3)
        v = ch(["participer", "intervenir", "travailler", "lire"])
        if j == 0:
            return f"N'hésitez pas à {v} davantage", ["hésitez"], [v]
        w = ch(PRON_DAV)
        if j == 1:
            return f"il ne faut pas hésiter à {se(w)} davantage", ["hésiter"], [w]
        return f"{c['S']} ne doit pas hésiter à {se(w)} davantage", ["hésiter"], [w]
    r = negation(c)
    if r is None:
        return None
    t1, n1, _ = r
    if t1[0].isupper():
        return None
    t2, _, a2 = attente(c, S=c["p"])
    if t2[0].isupper():
        return None
    sep = ch([" ; ", " : ", ", aussi ", ". L'an prochain, ", ", c'est pourquoi ", ", et "])
    return t1 + sep + t2, n1, a2


# ----------------------------------------------------------------- pièges
def piege(c):
    g, S, p, dS = c["g"], c["S"], c["p"], c["dS"]
    A = ag(ch(ADJ), g)
    N, ng = ch(NOMS)
    e = "" if g == "m" else "e"
    k = rng.randrange(27)
    if k == 0:
        return f"{S} est de plus en plus {A}"
    if k == 1:
        return f"{S} s'est montré{e} de plus en plus {A} au fil de l'année"
    if k == 2:
        return f"les résultats {dS} sont plus que satisfaisants"
    if k == 3:
        return f"{S} est {'le' if g == 'm' else 'la'} plus {A} du groupe"
    if k == 4:
        return f"{S} est plus {A} ce trimestre"
    if k == 5:
        return f"{S} est plus {A} que l'an dernier"
    if k == 6:
        return f"{S} a {ch(['', 'nettement ', 'beaucoup '])}gagné en {N}".replace("  ", " ")
    if k == 7:
        v = ch(["travaille", "s'organise", "s'exprime", "rédige", "argumente"])
        return f"{S} {v} mieux qu'{ch(['avant', 'au premier trimestre', 'en début d’année'.replace('’', chr(39))])}"
    if k == 8:
        return f"{S} a progressé en {ch(MATIERES)}"
    if k == 9:
        return ch(["Continuez ainsi", "Poursuivez vos efforts", "Poursuivez dans cette voie",
                   "Continuez ainsi, vous êtes sur la bonne voie"])
    if k == 10:
        return f"il faut garder cette {N}" if ng == "f" else f"il faut garder cet {N}"
    if k == 11:
        dem = "cette" if ng == "f" else "cet" if N[0] in VOY else "ce"
        return f"il conviendra de conserver {dem} {N}"
    if k == 12:
        return f"je ne peux que vous encourager à poursuivre dans cette voie"
    if k == 13:
        return f"nous ne pouvons que féliciter {S} pour {poss(N, ng)} {N}"
    if k == 14:
        return f"{S} réussira sans doute en {ch(['seconde générale', 'voie technologique', 'BTS', 'bac professionnel'])}"
    if k == 15:
        return f"le niveau reste un peu juste en {ch(MATIERES)}"
    if k == 16:
        return f"le dossier de candidature est à rendre au plus tard le {rng.randint(2, 28)} {ch(['mars', 'avril', 'mai', 'juin'])}"
    if k == 17:
        return f"plus tard, {p} souhaite devenir {ch(METIERS)}"
    if k == 18:
        return f"de plus, {S} s'est {ch(['investi', 'impliqué', 'engagé'])}{e} dans {ch(['le conseil de vie collégienne', 'le club théâtre', 'l’association sportive'.replace('’', chr(39))])}"
    if k == 19:
        return f"nous souhaiterions vous rencontrer afin de faire le point sur {ch(['son orientation', 'son projet', 'ses vœux'])}"
    if k == 20:
        return f"il serait bon qu'{p} poursuive dans cette voie"
    if k == 21:
        return f"si {p} maintient ce rythme, {p} pourra prétendre à {ch(['une seconde générale', 'la spécialité de son choix', 'un BTS sélectif'])}"
    if k == 22:
        return f"{S} progresse pas à pas en {ch(MATIERES)}"
    if k == 23:
        return f"{S} cherche sans cesse à approfondir ses connaissances"
    if k == 24:
        return f"{S} a su améliorer {poss(N, ng)} {N}"
    if k == 25:
        return f"{S} {ch(['participe', 's’investit'.replace('’', chr(39)), 'lit', 'travaille'])} davantage qu'au trimestre précédent"
    return f"il ne lui reste qu'à confirmer ces bons résultats {ch(['au brevet', 'en seconde', 'au lycée'])}"


def neutre(c):
    g, S, p, dS = c["g"], c["S"], c["p"], c["dS"]
    N, ng = ch(NOMS)
    A = ag(ch(ADJ_POS), g)
    k = rng.randrange(14)
    if k == 0:
        return f"{S} a fait preuve d'{un(ng)} grand{'' if ng == 'm' else 'e'} {N} tout au long de l'année"
    if k == 1:
        return f"{S} est {un(g)} élève {A} et {ag(ch(ADJ), g)}"
    if k == 2:
        return f"le conseil de classe émet un avis favorable au passage en {ch(['seconde générale', 'seconde professionnelle', 'première technologique', 'terminale'])}"
    if k == 3:
        return f"avis favorable pour la spécialité {ch(SPECIALITES)}"
    if k == 4:
        return f"{S} a obtenu les {ch(['félicitations', 'compliments', 'encouragements'])} du conseil de classe"
    if k == 5:
        return f"l'équipe pédagogique salue {poss(N, ng)} {N}"
    if k == 6:
        return f"le bilan de stage est très positif : {S} a su s'intégrer à l'équipe"
    if k == 7:
        return f"nous vous remercions de votre confiance et restons à votre disposition"
    if k == 8:
        return f"{S} envisage une orientation vers un BTS {ch(BTS)}"
    if k == 9:
        return f"{S} a choisi la voie professionnelle en accord avec sa famille"
    if k == 10:
        return f"le projet d'orientation {dS} est cohérent et réfléchi"
    if k == 11:
        return f"le tuteur souligne {poss(N, ng)} {N} et son sens du contact"
    if k == 12:
        return f"{S} a obtenu d'excellents résultats en {ch(MATIERES)}"
    return f"{S} est {A} et a toute sa place en {ch(['seconde générale', 'voie technologique', 'BTS'])}"


# --------------------------------------------------------------- assemblage
def tokens(s):
    return re.findall(r"[a-zàâäçéèêëîïôöùûüÿœæ]+", s.lower())


NEGTOK = {"ne", "n", "pas", "aucun", "aucune", "rien", "ni", "sans", "jamais", "peu", "manque",
          "personne", "nul", "nulle", "guère"}
ATTTOK = {"plus", "davantage", "mieux", "améliorer", "gagner", "gagnerait", "gagnez", "progresser",
          "attends", "attendons", "attendu", "attendue", "souhaitable"}


FUTURS_OP = {"L'an prochain,", "En classe de première,", "Au lycée,", "Pour la rentrée prochaine,",
             "Pour réussir en terminale,", "Dans la perspective du passage en seconde,",
             "Pour confirmer son vœu d'orientation,", "En vue du choix des spécialités,"}
FUTURS_CL = {" en vue de l'examen de fin d'année", " avant l'entrée en première", " au cours du prochain trimestre",
             " dès la rentrée de septembre", " durant la seconde période de stage", " lors des prochaines évaluations",
             " tout au long de l'année de terminale", ", afin de préparer sereinement le brevet",
             ", pour aborder la seconde dans de bonnes conditions", " dans la perspective du lycée",
             " en vue de sa candidature en BTS", ", afin de confirmer son choix de spécialités",
             ", afin de réussir son entrée dans la voie professionnelle"}
FAMILLE_OP = {"Madame, Monsieur,", "Chers parents,"}


def assemble(main, nies, att, cat, c):
    if cat in ("attente", "mixte"):
        ops, cls = OPENERS, CLOSERS
    else:
        ops = [o for o in OPENERS if o not in FUTURS_OP]
        cls = []
    if main[0].isupper() and main[1].islower():
        ops = [o for o in ops if o not in FAMILLE_OP]
    op = ch(ops) if rng.random() < 0.6 else ""
    if main.startswith(("si ", "en étant")):
        op = ""
    cl = ch(cls) if cls and rng.random() < 0.4 else ""
    if cl.startswith(", si elle") and c["g"] == "m" or cl.startswith(", s'il") and c["g"] == "f":
        cl = ""
    if main[0].isupper() and main[1].islower() and op:
        main = main[0].lower() + main[1:]
    s = (op + " " if op else "") + main + cl + "."
    if ("votre" in s or s.startswith("Madame") or s.startswith("Chers")) and rng.random() < 0.4:
        s += ch(POLITESSE)
    s = s[0].upper() + s[1:]
    s = s.replace(". l'An", ". L'an")
    tk = tokens(s)
    for w in nies + att:
        if w != w.lower() or tk.count(w) != 1:
            return None
    if set(nies) & set(att):
        return None
    ts = set(tk)
    if cat == "neutre" and (ts & NEGTOK or ts & ATTTOK):
        return None
    if cat == "attente" and ts & NEGTOK:
        return None
    if cat == "negation" and ts & ATTTOK:
        return None
    if cat in ("piege", "neutre") and (nies or att):
        return None
    return {"phrase": s, "nies": nies, "attendus": att, "cat": cat}


def genere():
    out, vues = [], set()
    for cat, q in QUOTAS.items():
        n, essais = 0, 0
        while n < q:
            essais += 1
            if essais > 500000:
                sys.exit(f"ERREUR : impossible de remplir la catégorie {cat}")
            c = ctx()
            if cat == "attente":
                r = attente(c)
            elif cat == "negation":
                r = negation(c)
            elif cat == "mixte":
                r = mixte(c)
            elif cat == "piege":
                r = (piege(c), [], [])
            else:
                r = (neutre(c), [], [])
            if r is None:
                continue
            o = assemble(r[0], list(r[1]), list(r[2]), cat, c)
            if o is None or o["phrase"] in vues:
                continue
            vues.add(o["phrase"])
            out.append(o)
            n += 1
    rng.shuffle(out)
    return out


def verifie(chemin):
    with open(chemin, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or len(data) != TOTAL:
        sys.exit(f"ERREUR : {len(data)} phrases au lieu de {TOTAL}")
    vues = set()
    for o in data:
        s = o["phrase"]
        if s in vues:
            sys.exit(f"ERREUR : doublon : {s}")
        vues.add(s)
        tk = tokens(s)
        for w in o["nies"] + o["attendus"]:
            if w not in tk:
                sys.exit(f"ERREUR : « {w} » absent de : {s}")
        if set(o["nies"]) & set(o["attendus"]):
            sys.exit(f"ERREUR : mot nié et attendu : {s}")
    return data


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : python -I test_syntheses.py <sortie.json>")
    data = genere()
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    data = verifie(sys.argv[1])
    cpt = {}
    for o in data:
        cpt[o["cat"]] = cpt.get(o["cat"], 0) + 1
    print(json.dumps(cpt, ensure_ascii=False))


if __name__ == "__main__":
    main()
