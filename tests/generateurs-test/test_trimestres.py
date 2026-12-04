#!/usr/bin/env python3
"""Jeu de test « trimestres » (évaluation finale uniquement, indépendant).

200 élèves fictifs (E1...E200, jamais nommés dans les phrases), collège et
lycée : appréciations matière par matière où le professeur réagit au
trimestre précédent. Chaque phrase porte :
  - nies     : mots pleins dont le sens est nié, refusé ou dit absent ;
  - attendus : mots pleins présentés comme insuffisants, dont on attend plus ;
  - cat      : attente, negation, negation+attente, piege, neutre.

Usage : python -I test_trimestres.py sortie.json
Python standard uniquement ; graine fixe, sortie déterministe.
"""
import json
import random
import re
import sys

GRAINE = 20261204
TOTAL = 2500
PLAN = [("attente", 700), ("negation", 700), ("negation+attente", 100),
        ("piege", 560), ("neutre", 440)]

TOK = re.compile(r"[a-zàâäéèêëîïôöùûüÿçœæ]+")


def toks(s):
    return TOK.findall(s.lower())


VOY = "aeiouyéèêëàâîïôûœ"


def voy(w):
    return w[0].lower() in VOY


def de(w):
    return ("d'" if voy(w) or w.startswith("h") else "de ") + w


def lowfirst(s):
    if re.match(r"[A-Z]{2,}", s):
        return s
    return s[0].lower() + s[1:]


def upfirst(s):
    return s[0].upper() + s[1:]


# --------------------------------------------------------------- vocabulaire
MATIERES = ["mathématiques", "français", "histoire-géographie", "anglais",
            "espagnol", "allemand", "SVT", "physique-chimie", "technologie",
            "EPS", "arts plastiques", "éducation musicale", "philosophie",
            "SES", "latin", "NSI", "EMC", "italien", "sciences physiques",
            "LV2", "spécialité HGGSP", "enseignement scientifique"]

ADJ = [("attentif", "attentive"), ("concentré", "concentrée"),
       ("rigoureux", "rigoureuse"), ("appliqué", "appliquée"),
       ("investi", "investie"), ("régulier", "régulière"),
       ("sérieux", "sérieuse"), ("autonome", "autonome"),
       ("organisé", "organisée"), ("précis", "précise"),
       ("soigneux", "soigneuse"), ("motivé", "motivée"),
       ("impliqué", "impliquée"), ("assidu", "assidue"),
       ("ponctuel", "ponctuelle"), ("actif", "active"),
       ("méthodique", "méthodique"), ("curieux", "curieuse"),
       ("persévérant", "persévérante"), ("studieux", "studieuse"),
       ("vigilant", "vigilante"), ("réactif", "réactive"),
       ("consciencieux", "consciencieuse"), ("travailleur", "travailleuse"),
       ("dynamique", "dynamique"), ("combatif", "combative"),
       ("calme", "calme"), ("posé", "posée"), ("efficace", "efficace"),
       ("constant", "constante"), ("participatif", "participative"),
       ("endurant", "endurante"), ("exigeant", "exigeante"),
       ("volontaire", "volontaire"), ("concentré", "concentrée")]

TRAITS = [("bavard", "bavarde"), ("agité", "agitée"), ("distrait", "distraite"),
          ("rêveur", "rêveuse"), ("dissipé", "dissipée"), ("discret", "discrète"),
          ("souriant", "souriante"), ("agréable", "agréable"), ("lent", "lente"),
          ("timide", "timide"), ("enthousiaste", "enthousiaste"),
          ("dispersé", "dispersée"), ("réservé", "réservée")]
TRAITS_NEG = [("bavard", "bavarde"), ("agité", "agitée"), ("distrait", "distraite"),
              ("rêveur", "rêveuse"), ("dissipé", "dissipée"), ("lent", "lente"),
              ("dispersé", "dispersée"), ("timide", "timide"), ("bruyant", "bruyante")]

# nom, genre
NOMS = [("sérieux", "m"), ("régularité", "f"), ("rigueur", "f"),
        ("implication", "f"), ("investissement", "m"), ("attention", "f"),
        ("concentration", "f"), ("méthode", "f"), ("soin", "m"),
        ("application", "f"), ("constance", "f"), ("participation", "f"),
        ("persévérance", "f"), ("autonomie", "f"), ("curiosité", "f"),
        ("assiduité", "f"), ("ponctualité", "f"), ("précision", "f"),
        ("motivation", "f"), ("organisation", "f"), ("écoute", "f"),
        ("engagement", "m"), ("réflexion", "f"), ("vigilance", "f"),
        ("maturité", "f"), ("entrain", "m"), ("discipline", "f"),
        ("travail", "m"), ("entraînement", "m"), ("endurance", "f"),
        ("énergie", "f"), ("ambition", "f"), ("dynamisme", "m"),
        ("minutie", "f"), ("ténacité", "f"), ("exigence", "f"),
        ("recul", "m"), ("assurance", "f"), ("conviction", "f"),
        ("rapidité", "f"), ("volonté", "f"), ("persévérance", "f")]

NOMS_GAIN = ["autonomie", "rigueur", "maturité", "assurance", "confiance",
             "précision", "rapidité", "méthode", "régularité", "efficacité",
             "aisance", "concentration", "sérieux", "endurance", "fluidité",
             "clarté", "finesse", "profondeur", "solidité", "constance",
             "lucidité", "sérénité"]

NOMS_SANS = ["méthode", "rigueur", "soin", "régularité", "conviction",
             "entrain", "motivation", "application", "organisation",
             "précision", "réflexion", "enthousiasme", "sérieux"]

# mot-tête, groupe nominal
AMEL = [("expression", "L'expression écrite"), ("expression", "L'expression orale"),
        ("orthographe", "L'orthographe"), ("présentation", "La présentation des copies"),
        ("rédaction", "La rédaction"), ("prononciation", "La prononciation"),
        ("méthodologie", "La méthodologie"), ("compréhension", "La compréhension orale"),
        ("argumentation", "L'argumentation"), ("syntaxe", "La syntaxe"),
        ("tenue", "La tenue du cahier"), ("maîtrise", "La maîtrise du vocabulaire"),
        ("gestion", "La gestion du temps"), ("lecture", "La lecture des consignes"),
        ("analyse", "L'analyse des documents"), ("justification", "La justification des réponses"),
        ("conjugaison", "La conjugaison"), ("technique", "La technique de course"),
        ("rédaction", "La rédaction des démonstrations"), ("connaissance", "La connaissance du cours"),
        ("qualité", "La qualité de l'écoute"), ("apprentissage", "L'apprentissage des leçons"),
        ("précision", "La précision du vocabulaire"), ("organisation", "L'organisation du classeur"),
        ("ponctuation", "La ponctuation"), ("calligraphie", "La calligraphie"),
        ("restitution", "La restitution des connaissances"), ("lisibilité", "La lisibilité des copies"),
        ("problématisation", "La problématisation"), ("graphie", "La graphie"),
        ("interprétation", "L'interprétation des résultats"), ("fluidité", "La fluidité de la lecture")]
AMEL_V = ["est à améliorer", "reste à améliorer", "est encore à améliorer",
          "est à consolider", "reste à consolider", "est à renforcer",
          "reste à renforcer", "doit progresser", "doit encore progresser",
          "devra progresser", "est à perfectionner", "reste à perfectionner"]

# présent 3e, présent vous, participe, pronominal
NEGV = [("participe", "participez", "participé", False),
        ("investit", "investissez", "investi", True),
        ("concentre", "concentrez", "concentré", True),
        ("implique", "impliquez", "impliqué", True),
        ("écoute", "écoutez", "écouté", False),
        ("travaille", "travaillez", "travaillé", False),
        ("applique", "appliquez", "appliqué", True),
        ("progresse", "progressez", "progressé", False),
        ("révise", "révisez", "révisé", False),
        ("exprime", "exprimez", "exprimé", True),
        ("intéresse", "intéressez", "intéressé", True),
        ("mobilise", "mobilisez", "mobilisé", True),
        ("entraîne", "entraînez", "entraîné", True)]

# infinitif, subj. 3e, subj. vous, impératif, pronominal
ATTV = [("investir", "investisse", "investissiez", "investissez", True),
        ("impliquer", "implique", "impliquiez", "impliquez", True),
        ("concentrer", "concentre", "concentriez", "concentrez", True),
        ("appliquer", "applique", "appliquiez", "appliquez", True),
        ("exercer", "exerce", "exerciez", "exercez", True),
        ("entraîner", "entraîne", "entraîniez", "entraînez", True),
        ("exprimer", "exprime", "exprimiez", "exprimez", True),
        ("mobiliser", "mobilise", "mobilisiez", "mobilisez", True),
        ("participer", "participe", "participiez", "participez", False),
        ("travailler", "travaille", "travailliez", "travaillez", False),
        ("réviser", "révise", "révisiez", "révisez", False),
        ("lire", "lise", "lisiez", "lisez", False),
        ("écouter", "écoute", "écoutiez", "écoutez", False),
        ("oser", "ose", "osiez", "osez", False),
        ("questionner", "questionne", "questionniez", "questionnez", False)]

# groupe nominal, nombre (s/p), adjectif attendu
CHOSES = [("Le travail personnel", "s", "régulier"), ("Les efforts", "p", "constants"),
          ("La participation", "s", "active"), ("Les révisions", "p", "sérieuses"),
          ("Les copies", "p", "soignées"), ("Le raisonnement", "s", "rigoureux"),
          ("L'écoute", "s", "attentive"), ("Les réponses", "p", "précises"),
          ("L'investissement", "s", "constant"), ("Les explications", "p", "claires"),
          ("Les rédactions", "p", "structurées"), ("Le travail à la maison", "s", "approfondi"),
          ("Les démonstrations", "p", "détaillées"), ("Les interventions orales", "p", "fréquentes"),
          ("Le cahier", "s", "complet"), ("Les justifications", "p", "développées"),
          ("La lecture des énoncés", "s", "attentive"), ("Les comptes rendus", "p", "complets"),
          ("Les arguments", "p", "étayés"), ("L'engagement physique", "s", "intense")]

# groupe nominal (avec article), adjectif nié pour « Dommage que ... ne soit pas plus ... »
DOMMAGE = [("l'investissement", "constant"), ("le travail", "régulier"),
           ("la participation", "régulière"), ("la participation", "active"),
           ("l'attention", "soutenue"), ("le travail personnel", "approfondi"),
           ("l'écoute", "attentive"), ("l'implication", "constante"),
           ("la présentation", "soignée"), ("l'effort", "soutenu"),
           ("l'engagement", "durable"), ("la concentration", "stable"),
           ("le travail écrit", "rigoureux"), ("la prise de parole", "fréquente")]

FAUTES = {"trimestre": "trimèstre", "résultats": "résultas", "toujours": "toujour",
          "beaucoup": "beaucoups", "progrès": "progrés", "ensemble": "enssemble",
          "classe": "class", "leçons": "lecons", "félicitations": "félicitation",
          "janvier": "janvié", "davantage": "d'avantage", "rentrée": "rentré",
          "année": "anné", "nettement": "nétement", "vraiment": "vraiement",
          "attends": "attend", "bien": "bein", "très": "trés", "cours": "cour",
          "travaux": "travails", "parce": "parcequ", "satisfaisant": "satisfesant",
          "encourageant": "encourageants", "efforts": "effort"}

STOP = {"falloir", "faut", "fallu", "faudra", "faudrait", "devoir", "doit", "pouvoir",
        "peut", "savoir", "laisser", "faire", "fait", "aller", "vouloir", "être",
        "est", "avoir", "a", "plus", "davantage", "mieux", "moins", "assez", "très",
        "toujours", "encore", "beaucoup", "aucun", "aucune", "rien", "personne",
        "pas", "ne", "ni", "sans", "de", "la", "le"}


# ------------------------------------------------------------------ contexte
class C:
    def __init__(self, r, g, p, mat, t):
        self.r, self.g, self.p, self.mat, self.t = r, g, p, mat, t

    @property
    def vs(self):
        return self.p == "vous"

    def ch(self, seq):
        return self.r.choice(seq)

    def S(self):
        if self.p == "vous":
            return "Vous"
        if self.p == "il":
            return "Elle" if self.g else "Il"
        return self.ch(["L'élève", "Cette élève" if self.g else "Cet élève"])

    def s_que(self):
        if self.p == "vous":
            return "que vous"
        if self.p == "il":
            return "qu'elle" if self.g else "qu'il"
        return self.ch(["que l'élève", "que cette élève" if self.g else "que cet élève"])

    def V(self, a, b):
        return b if self.vs else a

    def e(self):
        return "e" if self.g else ""

    def adj(self, lst=ADJ):
        return self.ch(lst)[1 if self.g else 0]

    def refl(self, w):
        if self.vs:
            return "vous " + w
        return ("s'" if voy(w) else "se ") + w

    def lui(self):
        return "vous" if self.vs else ("elle" if self.g else "lui")

    def tprev(self):
        if self.t == 3:
            return self.ch(["premier", "deuxième", "second"])
        return "premier"

    def tcur(self):
        return ["premier", self.ch(["deuxième", "second"]), "troisième"][self.t - 1]

    def un(self):
        return "Une" if self.g else "Un"

    def loc(self):
        return self.ch(["", "", " en classe", f" en {self.mat}", " ce trimestre",
                        " pendant les cours", " à l'oral", " depuis janvier",
                        " lors des travaux de groupe", " en travaux pratiques",
                        " au quotidien", " dans le travail écrit"])


def F(t, n=(), a=(), cl=False):
    return (t, list(n), list(a), cl)


# ------------------------------------------------------------- négations
def neg_adj(c):
    a = c.adj()
    e = c.e()
    f = c.ch([("n'est pas", "n'êtes pas"), ("n'est toujours pas", "n'êtes toujours pas"),
              ("n'a pas été", "n'avez pas été"), ("n'a jamais été", "n'avez jamais été"),
              ("ne semble pas", "ne semblez pas"), ("ne se montre pas", "ne vous montrez pas"),
              ("n'est pas encore", "n'êtes pas encore"),
              ("ne s'est pas montré" + e, "ne vous êtes pas montré" + e),
              ("n'était pas", "n'étiez pas"), ("ne paraît pas", "ne paraissez pas"),
              ("n'est plus", "n'êtes plus"), ("n'est vraiment pas", "n'êtes vraiment pas"),
              ("n'a pas su rester", "n'avez pas su rester"),
              ("n'a guère été", "n'avez guère été")])
    k = c.r.random()
    if k < 0.8:
        return F(f"{c.S()} {c.V(*f)} {a}{c.loc()}.", [a], cl=True)
    if k < 0.9:
        return F(f"Pas {a} du tout{c.loc()}.", [a])
    return F(f"Pas vraiment {a} ce trimestre !", [a])


def neg_peu(c):
    a = c.adj()
    e = c.e()
    k = c.r.randrange(7)
    if k == 0:
        return F(f"{c.S()} {c.V('est', 'êtes')} peu {a}{c.loc()}.", [a], cl=True)
    if k == 1:
        return F(f"Élève peu {a}.", [a])
    if k == 2:
        return F(f"Trop peu {a}{c.loc()}.", [a])
    if k == 3:
        return F(f"{c.S()} {c.V('s’est montré', 'vous êtes montré').replace('’', chr(39))}{e} peu {a}{c.loc()}.", [a], cl=True)
    if k == 4:
        return F(f"Peu {a} au {c.tcur()} trimestre.", [a])
    if k == 5:
        return F(f"{c.un()} élève bien peu {a} en {c.mat}.", [a])
    return F(f"{c.S()} {c.V('reste', 'restez')} peu {a}, comme au {c.tprev()} trimestre.", [a], cl=True)


def neg_manque(c):
    n = c.ch(NOMS)[0]
    k = c.r.randrange(10)
    t = [f"Manque {de(n)}.", f"Manque {de(n)} en {c.mat}.",
         f"{c.S()} {c.V('manque', 'manquez')} {de(n)}{c.loc()}.",
         f"{c.S()} {c.V('a manqué', 'avez manqué')} {de(n)} ce trimestre.",
         f"Un manque {de(n)} préjudiciable.", f"On note un manque {de(n)}{c.loc()}.",
         f"Le manque {de(n)} pénalise les résultats.", f"Un manque évident {de(n)}.",
         f"Manque cruel {de(n)} !",
         f"Comme au {c.tprev()} trimestre, le manque {de(n)} se fait sentir."][k]
    return F(t, [n], cl=k in (2, 3))


def neg_aucun(c):
    n, g = c.ch(NOMS)
    au = "aucune" if g == "f" else "aucun"
    k = c.r.randrange(6)
    t = [f"{c.S()} {c.V('ne montre', 'ne montrez')} {au} {n}{c.loc()}.",
         f"{c.S()} {c.V('ne fait preuve', 'ne faites preuve')} d'{au} {n}.",
         f"{upfirst(au)} {n} en {c.mat}.",
         f"{c.S()} {c.V('n’a montré', 'n’avez montré').replace('’', chr(39))} {au} {n} ce trimestre.",
         f"Je ne constate {au} {n}{c.loc()}.",
         f"{upfirst(au)} {n} depuis le {c.tprev()} trimestre, c'est inquiétant."][k]
    return F(t, [n], cl=k in (0, 1, 3))


def neg_effort(c):
    k = c.r.randrange(6)
    if k == 0:
        return F(f"{c.S()} {c.V('ne fait', 'ne faites')} pas d'efforts{c.loc()}.", ["efforts"], cl=True)
    if k == 1:
        return F(f"{c.S()} {c.V('ne fournit', 'ne fournissez')} aucun effort.", ["effort"], cl=True)
    if k == 2:
        return F(f"Aucun effort en {c.mat} ce trimestre.", ["effort"])
    if k == 3:
        return F(f"{c.S()} {c.V('n’a fait', 'n’avez fait').replace('’', chr(39))} aucun effort depuis le {c.tprev()} trimestre.", ["effort"], cl=True)
    if k == 4:
        return F(f"Pas d'efforts{c.loc()}.", ["efforts"])
    return F(f"Toujours pas le moindre effort !", ["effort"])


def neg_nini(c):
    n1, n2 = c.r.sample([x[0] for x in NOMS], 2)
    k = c.r.randrange(4)
    if k == 0:
        return F(f"{c.S()} {c.V('ne montre', 'ne montrez')} ni {n1} ni {n2}{c.loc()}.", [n1, n2], cl=True)
    if k == 1:
        return F(f"Ni {n1} ni {n2} ce trimestre.", [n1, n2])
    if k == 2:
        return F(f"{c.S()} {c.V('n’a fait preuve', 'n’avez fait preuve').replace('’', chr(39))} ni {de(n1)} ni {de(n2)}.", [n1, n2], cl=True)
    return F(f"Un travail sans {n1} ni {n2}.", [n1, n2])


def neg_sans(c):
    n = c.ch(NOMS_SANS)
    k = c.r.randrange(9)
    if k == 0:
        return F(f"{c.S()} {c.V('travaille', 'travaillez')} sans {n}{c.loc()}.", [n], cl=True)
    if k == 1:
        return F(f"{c.ch(['Un travail rendu', 'Des copies rendues', 'Des exercices bâclés,', 'Des devoirs rédigés'])} sans {n}.", [n])
    if k == 2:
        return F(f"Travaillez sans vous laisser distraire.", ["distraire"])
    if k == 3:
        return F(f"{c.S()} {c.V('doit', 'devez')} apprendre à travailler sans {c.refl('laisser')} distraire.", ["distraire"], cl=True)
    if k == 4:
        return F(f"{c.S()} {c.V('a travaillé', 'avez travaillé')} sans relâche{c.loc()}.", ["relâche"], cl=True)
    if k == 5:
        v = c.ch([("sans " + c.refl("décourager"), "décourager"), ("sans faiblir", "faiblir"),
                  ("sans " + c.refl("plaindre"), "plaindre"), ("sans jamais renoncer", "renoncer"),
                  ("sans " + c.refl("disperser"), "disperser")])
        return F(f"{c.S()} {c.V('a progressé', 'avez progressé')} {v[0]}.", [v[1]], cl=True)
    if k == 6:
        return F(f"Sans {n}, les résultats resteront fragiles.", [n])
    if k == 7:
        return F(f"Des leçons apprises sans {n} au {c.tcur()} trimestre.", [n])
    return F(f"{c.S()} {c.V('s’est contenté', 'vous êtes contenté').replace('’', chr(39))}{c.e()} de recopier sans réfléchir.", ["réfléchir"], cl=True)


def neg_imper(c):
    k = c.r.randrange(9)
    if k == 0:
        x = c.ch(["participer", "poser des questions", "demander de l'aide", "prendre la parole",
                  "venir me voir", "solliciter vos camarades", "lever la main", "reprendre les exercices"])
        return F(f"N'hésitez pas à {x}.", ["hésitez"])
    if k == 1:
        return F(f"Ne vous découragez pas{c.ch(['', ' !', ', les progrès viendront'])}.".replace("!.", "!"), ["découragez"])
    if k == 2:
        return F("Ne vous dispersez pas.", ["dispersez"])
    if k == 3:
        x = c.ch(["l'oral", "les leçons", "les exercices d'entraînement", "la relecture", "le vocabulaire"])
        return F(f"Ne négligez pas {x}.", ["négligez"])
    if k == 4:
        return F("Ne vous contentez pas du minimum.", ["contentez"])
    if k == 5:
        x = c.ch(["prendre la parole", "vous tromper", "poser des questions", "lever la main", "vous lancer"])
        return F(f"Il ne faut pas avoir peur de {x}.", ["peur"])
    if k == 6:
        return F(f"Il ne faut surtout pas {c.ch(['se décourager', 'vous décourager'])}.", ["décourager"])
    if k == 7:
        return F("Ne vous relâchez pas au dernier moment.", ["relâchez"])
    return F(f"Il ne faut pas {c.ch(['se relâcher', 'vous relâcher'])} maintenant.", ["relâcher"])


def neg_rien(c):
    k = c.r.randrange(9)
    if k == 0:
        return F(f"Rien n'est perdu{c.ch(['', ' pour la fin d’année'.replace('’', chr(39)), ', courage'])}.", ["perdu"])
    if k == 1:
        return F(f"Rien à signaler{c.ch(['', ' en ' + c.mat, ' ce trimestre'])}.", ["signaler"])
    if k == 2:
        return F(f"Rien à redire{c.ch(['', ' : bravo', ' sur le comportement'])}.", ["redire"])
    if k == 3:
        return F("Rien n'est encore acquis.", ["acquis"])
    if k == 4:
        return F(f"Rien n'a changé depuis le {c.tprev()} trimestre.", ["changé"])
    if k == 5:
        return F(f"{c.S()} {c.V('n’a rien lâché', 'n’avez rien lâché').replace('’', chr(39))}{c.loc()}.", ["lâché"], cl=True)
    if k == 6:
        return F(f"{c.S()} {c.V('n’a rien appris', 'n’avez rien appris').replace('’', chr(39))} pour cette évaluation.", ["appris"], cl=True)
    if k == 7:
        return F(f"Rien à ajouter, sinon des encouragements.", ["ajouter"])
    return F(f"Rien n'a été rendu en {c.mat} ce trimestre.", ["rendu"])


def neg_trim(c):
    T = c.tprev()
    k = c.r.randrange(10)
    t = [(f"Le relâchement du {T} trimestre ne s'est pas confirmé.", "confirmé"),
         (f"Les progrès du {T} trimestre ne se sont pas confirmés.", "confirmés"),
         ("Les bonnes résolutions de janvier n'ont pas tenu.", "tenu"),
         (f"Les difficultés du {T} trimestre ne se sont pas reproduites.", "reproduites"),
         (f"La baisse observée au {T} trimestre ne s'est pas prolongée.", "prolongée"),
         ("Les efforts promis ne se sont pas concrétisés.", "concrétisés"),
         ("Les bavardages n'ont pas cessé.", "cessé"),
         (f"L'élan du {T} trimestre n'a pas duré.", "duré"),
         (f"Les promesses du {T} trimestre n'ont pas été tenues.", "tenues"),
         (f"Le sursaut attendu après le {T} trimestre ne s'est pas produit.", "produit")][k]
    return F(t[0], [t[1]])


def neg_suff(c):
    k = c.r.randrange(10)
    t = [("Ce n'est pas encore suffisant.", "suffisant"), ("Ce n'est pas suffisant.", "suffisant"),
         (f"Ce n'est pas encore suffisant pour réussir en {c.mat}.", "suffisant"),
         ("Les résultats ne sont pas satisfaisants.", "satisfaisants"),
         ("Le niveau requis n'est pas atteint.", "atteint"),
         ("Les leçons ne sont pas apprises.", "apprises"),
         ("Le cahier n'est pas tenu.", "tenu"),
         ("Les objectifs fixés au début de l'année ne sont pas atteints.", "atteints"),
         ("Le bilan n'est pas satisfaisant.", "satisfaisant"),
         (f"La moyenne n'est pas représentative du potentiel{', hélas' if c.r.random() < .5 else ''}.", "représentative")][k]
    return F(t[0], [t[1]])


def neg_verbe(c):
    p3, pv, pp, pron = c.ch(NEGV)
    adv = c.ch(["pas", "pas", "pas", "jamais", "plus", "guère", "toujours pas"])
    if c.r.random() < 0.5:
        form = c.V(p3, pv)
        if pron:
            t = f"{c.S()} ne {c.refl(form)} {adv}"
        else:
            t = f"{c.S()} {'n' + chr(39) if voy(form) else 'ne '}{form} {adv}"
        w = form
    else:
        if pron:
            w = pp + c.e()
            t = f"{c.S()} ne {c.V('s' + chr(39) + 'est', 'vous êtes')} {adv} {w}"
        else:
            w = pp
            t = f"{c.S()} {c.V('n' + chr(39) + 'a', 'n' + chr(39) + 'avez')} {adv} {w}"
    return F(t + c.loc() + ".", [w], cl=True)


def neg_dommage(c):
    k = c.r.randrange(4)
    if k <= 1:
        np, a = c.ch(DOMMAGE)
        intro = c.ch(["Dommage que", "Il est dommage que", "Il est regrettable que", "Quel dommage que"])
        v = c.ch(["ne soit pas plus", "ne soit pas davantage", "n'ait pas été plus"])
        return F(f"{intro} {np} {v} {a}.", [a])
    a = c.adj()
    intro = c.ch(["Dommage", "Il est dommage", "Il est regrettable", "On regrette"])
    v = c.V("ne soit pas plus", "ne soyez pas plus")
    return F(f"{intro} {c.s_que()} {v} {a}{c.loc()}.", [a])


def neg_pos(c):
    k = c.r.randrange(10)
    e = c.e()
    if k == 0:
        return F(f"{c.S()} {c.V('n’a jamais démérité', 'n’avez jamais démérité').replace('’', chr(39))}.", ["démérité"], cl=True)
    if k == 1:
        return F(f"{c.S()} ne {c.V('s’est jamais découragé', 'vous êtes jamais découragé').replace('’', chr(39))}{e}.", ["découragé" + e], cl=True)
    if k == 2:
        return F(f"{c.S()} ne {c.V('s’est pas relâché', 'vous êtes pas relâché').replace('’', chr(39))}{e} après le {c.tprev()} trimestre.", ["relâché" + e], cl=True)
    if k == 3:
        return F(f"Aucun bavardage{c.ch(['', ' ce trimestre', ' en ' + c.mat])}.", ["bavardage"])
    if k == 4:
        return F(f"Aucune difficulté en {c.mat}.", ["difficulté"])
    if k == 5:
        return F("Plus aucun bavardage, c'est appréciable.", ["bavardage"])
    if k == 6:
        return F(f"Il n'y a plus de {c.ch(['bavardages', 'retards', 'oublis'])} depuis janvier.", None) if False else \
            (lambda w: F(f"Il n'y a plus de {w} depuis janvier.", [w]))(c.ch(['bavardages', 'retards', 'oublis']))
    if k == 7:
        return F(f"{c.S()} {c.V('n’a plus de difficultés', 'n’avez plus de difficultés').replace('’', chr(39))} en {c.mat}.", ["difficultés"], cl=True)
    if k == 8:
        return F(f"Aucune absence{c.ch(['', ' ce trimestre', ' à déplorer'])}.", ["absence"])
    return F(f"Aucun oubli de matériel{c.ch(['', ' cette année'])}.", ["oubli"])


NEGS = [(neg_adj, 14), (neg_peu, 9), (neg_manque, 10), (neg_aucun, 8), (neg_effort, 4),
        (neg_nini, 5), (neg_sans, 8), (neg_imper, 8), (neg_rien, 7), (neg_trim, 8),
        (neg_suff, 7), (neg_verbe, 12), (neg_dommage, 7), (neg_pos, 8)]


# --------------------------------------------------------------- attentes
QN = ["plus", "davantage", "un peu plus", "beaucoup plus", "bien plus", "bien davantage"]


def att_nom(c):
    n = c.ch(NOMS)[0]
    st = c.ch(["J'attends", "On attend", "On attendait", "J'attendais", "J'aurais attendu",
               "Nous attendons", "On aurait souhaité", "J'aurais souhaité", "J'espérais",
               "J'espère", "J'attendais vraiment", "On était en droit d'attendre"])
    suf = c.ch(["", "", " de votre part" if c.vs else (" de sa part"), " en classe",
                f" en {c.mat}", " au prochain trimestre", " ce trimestre", " l'an prochain",
                f" après le {c.tprev()} trimestre"])
    fin = c.ch([".", ".", ".", " !"])
    return F(f"{st} {c.ch(QN)} {de(n)}{suf}{fin}", a=[n])


def att_faut(c):
    n = c.ch(NOMS)[0]
    st = c.ch(["Il faut", "Il faudrait", "Il faudra", "Il aurait fallu", "Il fallait",
               "Il lui faut" if not c.vs else "Il vous faut",
               "Il lui faudrait" if not c.vs else "Il vous faudrait",
               "Il aurait sans doute fallu"])
    suf = c.ch(["", "", " en classe", f" en {c.mat}", " au troisième trimestre",
                " pour progresser", " pour réussir l'examen", " dans les révisions"])
    return F(f"{st} {c.ch(QN)} {de(n)}{suf}.", a=[n])


def att_adj(c):
    a = c.adj()
    e = c.e()
    m = c.ch([("doit être", "devez être"), ("devra être", "devrez être"),
              ("devrait être", "devriez être"), ("aurait dû être", "auriez dû être"),
              ("pourrait être", "pourriez être"), ("aurait pu être", "auriez pu être"),
              ("gagnerait à être", "gagneriez à être"), ("doit se montrer", "devez vous montrer"),
              ("devra se montrer", "devrez vous montrer"), ("aurait dû se montrer", "auriez dû vous montrer"),
              ("doit absolument être", "devez absolument être"),
              ("devra impérativement être", "devrez impérativement être"),
              ("doit apprendre à être", "devez apprendre à être")])
    q = c.ch(["plus", "plus", "bien plus", "beaucoup plus", "un peu plus"])
    return F(f"{c.S()} {c.V(*m)} {q} {a}{c.loc()}.", a=[a], cl=True)


def att_verbe(c):
    inf, s3, sv, imp, pron = c.ch(ATTV)
    m = c.ch([("doit", "devez"), ("devra", "devrez"), ("devrait", "devriez"),
              ("aurait dû", "auriez dû"), ("gagnerait à", "gagneriez à"),
              ("pourrait", "pourriez"), ("aurait pu", "auriez pu"),
              ("doit absolument", "devez absolument"), ("devra désormais", "devrez désormais")])
    v = c.refl(inf) if pron else inf
    q = c.ch(["davantage", "plus", "bien davantage", "beaucoup plus", "un peu plus"])
    return F(f"{c.S()} {c.V(*m)} {v} {q}{c.loc()}.", a=[inf], cl=True)


def att_gain(c):
    n = c.ch(NOMS_GAIN)
    k = c.r.randrange(5)
    if k <= 1:
        m = c.ch([("doit", "devez"), ("devra", "devrez"), ("doit encore", "devez encore"),
                  ("aurait dû", "auriez dû"), ("devrait", "devriez")])
        return F(f"{c.S()} {c.V(*m)} gagner en {n}{c.loc()}.", a=[n], cl=True)
    if k == 2:
        return F(f"Il {c.ch(['lui', 'vous'] if c.vs else ['lui'])} faut gagner en {n}.", a=[n])
    if k == 3:
        return F(f"Il faudra gagner en {n} au {c.ch(['troisième', 'prochain'])} trimestre.", a=[n])
    o = c.ch(["Objectif du prochain trimestre", "Objectif pour la suite", "Objectif"])
    return F(f"{o} : gagner en {n}.", a=[n])


def att_amel(c):
    h, np = c.ch(AMEL)
    v = c.ch(AMEL_V)
    suf = c.ch(["", "", f" en {c.mat}", ", comme au trimestre précédent", " pour la suite"])
    return F(f"{np} {v}{suf}.", a=[h])


def att_nominal(c):
    n, g = c.ch(NOMS)
    q = c.ch(["Plus", "Davantage", "Un peu plus", "Beaucoup plus", "Bien plus"])
    f = "e" if g == "f" else ""
    fin = c.ch([" serait souhaitable.", f" serait bienvenu{f}.", " est nécessaire.",
                " s'impose.", " est indispensable.", " aurait permis de meilleurs résultats.",
                " !", ", s'il vous plaît.", f" est attendu{f} au prochain trimestre.",
                f" aurait été apprécié{f}.", " serait profitable."])
    return F(f"{q} {de(n)}{fin}", a=[n])


def att_subj(c):
    st = c.ch(["Il faut", "Il faudrait", "Il faudra", "Il serait bon", "Il est indispensable",
               "J'aimerais", "Il aurait fallu", "Il serait souhaitable", "Je souhaite"])
    if c.r.random() < 0.5:
        a = c.adj()
        return F(f"{st} {c.s_que()} {c.V('soit', 'soyez')} plus {a}{c.loc()}.", a=[a])
    inf, s3, sv, imp, pron = c.ch(ATTV)
    w = c.V(s3, sv)
    v = c.refl(w) if pron else w
    return F(f"{st} {c.s_que()} {v} {c.ch(['davantage', 'plus', 'bien davantage'])}{c.loc()}.", a=[w])


def att_imper(c):
    if not c.vs:
        return att_chose(c)
    k = c.r.randrange(4)
    if k == 0:
        a = c.adj()
        return F(f"Soyez {c.ch(['plus', 'bien plus', 'un peu plus'])} {a}{c.loc()}.", a=[a])
    if k == 1:
        n = c.ch(NOMS)[0]
        return F(f"{c.ch(['Montrez', 'Faites preuve de', 'Mettez'])} {c.ch(['plus', 'davantage'])} {de(n)}{c.loc()}.", a=[n])
    inf, s3, sv, imp, pron = c.ch(ATTV)
    if pron:
        return F(f"{upfirst(imp)}-vous {c.ch(['davantage', 'plus'])}{c.loc()}.", a=[imp])
    return F(f"{upfirst(imp)} {c.ch(['davantage', 'plus', 'bien davantage'])}{c.loc()}.", a=[imp])


def att_chose(c):
    np, nb, a = c.ch(CHOSES)
    m = c.ch([("doit être", "doivent être"), ("devra être", "devront être"),
              ("aurait dû être", "auraient dû être"), ("devrait être", "devraient être"),
              ("gagnerait à être", "gagneraient à être"), ("aurait pu être", "auraient pu être")])
    return F(f"{np} {m[0] if nb == 's' else m[1]} {c.ch(['plus', 'bien plus', 'beaucoup plus'])} {a}{c.ch(['', '', f' en {c.mat}', ' au troisième trimestre'])}.", a=[a])


ATTS = [(att_nom, 14), (att_faut, 11), (att_adj, 14), (att_verbe, 13), (att_gain, 9),
        (att_amel, 10), (att_nominal, 9), (att_subj, 8), (att_imper, 7), (att_chose, 8)]


# ------------------------------------------------------------------- pièges
def piege(c):
    k = c.r.randrange(15)
    S, e = c.S(), c.e()
    if k == 0:
        return F(c.ch(["En net progrès.", f"En net progrès en {c.mat}.", "Des progrès nets ce trimestre.",
                       "Net progrès !", "Des progrès très nets depuis janvier.", f"{S} {c.V('est', 'êtes')} en net progrès.",
                       "Progrès notables.", "Belle progression.",
                       f"Une belle remontée par rapport au {c.tprev()} trimestre."]), cl=True)
    if k == 1:
        a = c.adj()
        return F(c.ch([f"{S} {c.V('est', 'êtes')} plus {a} ce trimestre.", f"Plus {a} ce trimestre.",
                       f"{S} {c.V('est', 'êtes')} bien plus {a} qu'au {c.tprev()} trimestre.",
                       f"{S} {c.V('s' + chr(39) + 'est montré', 'vous êtes montré')}{e} plus {a} depuis janvier.",
                       f"Bien plus {a} qu'en début d'année !", f"{S} {c.V('est', 'êtes')} désormais plus {a}."]), cl=True)
    if k == 2:
        n = c.ch(NOMS_GAIN)
        return F(c.ch([f"{S} {c.V('a', 'avez')} gagné en {n}.", f"A gagné en {n} ce trimestre.",
                       f"{S} {c.V('a', 'avez')} nettement gagné en {n} depuis le {c.tprev()} trimestre."]), cl=True)
    if k == 3:
        a = c.adj()
        return F(c.ch([f"De plus en plus {a} !", f"{S} {c.V('est', 'êtes')} de plus en plus {a}.",
                       f"{c.un()} élève de plus en plus {a}."]), cl=True)
    if k == 4:
        return F(c.ch(["Un trimestre plus que satisfaisant.", f"Des résultats plus que satisfaisants en {c.mat}.",
                       "Une participation plus que correcte.", f"{S} {c.V('a', 'avez')} fait plus que le nécessaire.",
                       "Plus que satisfaisant !", "Bilan plus que positif."]), cl=True)
    if k == 5:
        return F(c.ch(["Continuez ainsi.", "Continuez comme ça !", "Poursuivez dans cette voie.",
                       "Il faut continuer ainsi.", f"{S} {c.V('doit', 'devez')} poursuivre sur cette lancée.",
                       "Il faudra confirmer ces bons résultats.", "Gardez ce rythme.",
                       "Continuez ainsi, c'est très bien.", "Il faut garder ce cap jusqu'à la fin de l'année."]), cl=True)
    if k == 6:
        return F(c.ch(["Peut mieux faire.", f"{S} {c.V('peut', 'pouvez')} mieux faire.",
                       "Je sais que vous pouvez mieux faire !", f"{S} {c.V('pourrait', 'pourriez')} mieux faire.",
                       f"Peut mieux faire en {c.mat}."]), cl=True)
    if k == 7:
        tr = c.adj(TRAITS)
        tn = c.adj(TRAITS_NEG)
        a = c.adj()
        return F(c.ch([f"Toujours aussi {tr}.", f"{S} {c.V('est', 'êtes')} toujours aussi {tr}.",
                       f"Toujours aussi {a} : bravo.", f"Encore trop {tn}.",
                       f"{S} {c.V('reste', 'restez')} trop {tn}{c.loc()}.",
                       f"Toujours aussi {tr} qu'au {c.tprev()} trimestre !"]), cl=True)
    if k == 8:
        return F(c.ch(["Je ne peux que vous encourager à poursuivre.", "On ne peut que saluer ces progrès.",
                       "Je ne peux que me réjouir de cette évolution.",
                       f"On ne peut que {'vous' if c.vs else 'l' + chr(39)}encourager.".replace("vousencourager", "vous encourager"),
                       "Il ne reste qu'à confirmer.", "Je ne peux que vous féliciter."]))
    if k == 9:
        return F(c.ch(["Un peu juste.", f"Un peu juste en {c.mat}.", "Résultats un peu justes.",
                       "C'est un peu juste ce trimestre.", "Moyenne un peu juste."]))
    if k == 10:
        return F(c.ch(["C'est sans doute le meilleur trimestre de l'année.",
                       f"Sans doute le meilleur trimestre en {c.mat}.",
                       f"{S} {c.V('est', 'êtes')} sans doute capable de viser haut.",
                       "Sans doute un des meilleurs résultats de la classe."]), cl=True)
    if k == 11:
        pp = c.ch(["impliqué", "investi", "appliqué", "concentré", "exprimé", "mobilisé"]) + e
        n = c.ch(NOMS)[0]
        return F(c.ch([f"{S} {c.V('s' + chr(39) + 'est', 'vous êtes')} davantage {pp} ce trimestre.",
                       f"Bien plus {de(n)} ce trimestre, bravo.",
                       f"Moins de bavardages qu'au {c.tprev()} trimestre.",
                       f"Davantage {de(n)} depuis janvier : c'est encourageant."]), cl=True)
    if k == 12:
        return F(c.ch([f"Le relâchement du {c.tprev()} trimestre est oublié.",
                       f"Les difficultés du {c.tprev()} trimestre sont derrière {c.lui()}.",
                       f"Le passage à vide du {c.tprev()} trimestre est loin.",
                       "Le trimestre précédent avait inquiété ; celui-ci rassure."]))
    if k == 13:
        return F(c.ch(["Quel parcours depuis septembre !", "Une année riche en découvertes.",
                       "Courage, la fin de l'année approche.", "Encore bravo !",
                       "Toujours un plaisir de vous avoir en classe."]))
    return F(c.ch([f"Mieux qu'au {c.tprev()} trimestre !", "Bien mieux qu'en début d'année.",
                   f"Des résultats meilleurs qu'au {c.tprev()} trimestre.",
                   "Bien plus à l'aise à l'oral désormais.",
                   f"Les notes de {c.mat} sont en hausse : plus de régularité dans le travail, c'est visible."]))


# ------------------------------------------------------------------ neutres
QUAL = ["corrects", "solides", "fragiles", "encourageants", "décevants", "en baisse",
        "en hausse", "stables", "honorables", "inégaux", "satisfaisants", "moyens",
        "très bons", "excellents", "irréguliers", "prometteurs"]
POS = [("sérieux", "sérieuse"), ("appliqué", "appliquée"), ("agréable", "agréable"),
       ("volontaire", "volontaire"), ("discret", "discrète"), ("souriant", "souriante"),
       ("investi", "investie"), ("curieux", "curieuse"), ("attentif", "attentive"),
       ("dynamique", "dynamique"), ("réservé", "réservée"), ("motivé", "motivée")]


def neutre(c):
    k = c.r.randrange(16)
    S = c.S()
    if k == 0:
        return F(f"{c.ch(['Bon', 'Très bon', 'Excellent', 'Assez bon', 'Beau', 'Bon ' + c.tcur()])} trimestre{c.ch(['', ' en ' + c.mat, ', félicitations', ' dans l' + chr(39) + 'ensemble', ' dans cette matière'])}.")
    if k == 1:
        return F(f"Résultats {c.ch(QUAL)} en {c.mat}.")
    if k == 2:
        q1, q2 = c.r.sample(POS, 2)
        i = 1 if c.g else 0
        return F(f"{S} {c.V('est', 'êtes')} {q1[i]} et {q2[i]}.", cl=True)
    if k == 3:
        return F(f"Ensemble {c.ch(['correct', 'satisfaisant', 'solide', 'fragile', 'décevant', 'honorable', 'encourageant', 'mitigé', 'contrasté'])}{c.ch(['', ' ce trimestre', ' en ' + c.mat])}.")
    if k == 4:
        a, b = c.r.randrange(6, 17), c.r.randrange(6, 19)
        if a == b:
            b += 1
        return F(f"La moyenne passe de {a} à {b}{c.ch(['', ' ce trimestre', ' en ' + c.mat])}.")
    if k == 5:
        return F(f"{S} {c.V('a', 'avez')} obtenu de {c.ch(['bons', 'très bons', 'beaux'])} résultats aux évaluations {de(c.mat)}.", cl=True)
    if k == 6:
        return F(c.ch(["Bon courage pour la suite.", "Bonnes vacances !", "Félicitations.", "Bravo !",
                       "Bonne continuation.", "Bonne orientation en seconde.", "Bon courage pour le baccalauréat.",
                       "Bonne route pour l'an prochain.", "Merci pour cette belle année."]))
    if k == 7:
        return F(f"Après un {c.tprev()} trimestre difficile, marqué par des absences répétées, la situation s'est nettement améliorée et les résultats en {c.mat} sont aujourd'hui encourageants.")
    if k == 8:
        qui = "vous" if c.vs else ("lui" if not c.g else "lui")
        return F(f"Le travail fourni tout au long de l'année {qui} a permis de consolider les acquis en {c.mat}, ce qui augure d'une bonne poursuite d'études.")
    if k == 9:
        return F(c.ch(["Le trimestre confirme les bons résultats du précédent.",
                       f"Résultats stables par rapport au {c.tprev()} trimestre.",
                       "Une baisse sensible par rapport au trimestre dernier.",
                       "Le bilan de l'année est positif.", "Une fin d'année réussie.",
                       "Un trimestre dans la continuité du précédent.",
                       f"Même profil qu'au {c.tprev()} trimestre."]))
    if k == 10:
        i = 1 if c.g else 0
        return F(f"Élève {c.ch(POS)[i]} et {c.ch(TRAITS)[i]}.")
    if k == 11:
        return F(f"Trimestre contrasté en {c.mat} : de bons résultats à l'écrit, des prestations orales timides.")
    if k == 12:
        return F(f"{S} {c.V('participe', 'participez')} volontiers{c.ch(['', ' et avec pertinence', ' à l' + chr(39) + 'oral'])}.", cl=True)
    if k == 13:
        return F(f"{c.ch(['Très bonne', 'Bonne', 'Excellente', 'Belle'])} {c.ch(['participation orale', 'implication en classe', 'tenue du classeur', 'attitude en cours', 'présentation des copies'])}{c.ch(['', ', bravo', ' ce trimestre'])}.")
    if k == 14:
        return F(f"Le projet {de(c.mat)} mené au {c.tcur()} trimestre a été {c.ch(['réussi', 'bien conduit', 'intéressant', 'apprécié de la classe'])}.")
    return F(f"{c.ch(['Des difficultés persistent', 'Les bases sont là', 'Le niveau est correct', 'Les compétences sont acquises', 'Les notions sont maîtrisées'])} en {c.mat}.")


OUV = ["Ce trimestre, ", "Depuis janvier, ", "Depuis la rentrée, ", "Comme au trimestre précédent, ",
       "Par rapport au premier trimestre, ", "En classe, ", "À l'oral, ", "Dans l'ensemble, ",
       "Pour ce dernier trimestre, ", "Cette fois encore, ", "Sur l'ensemble de l'année, ",
       "En fin d'année, ", "Malgré quelques efforts, ", "Hélas, ", "Une fois de plus, "]


def ouverture(c):
    k = c.r.random()
    if k < 0.3:
        return f"En {c.mat}, "
    if k < 0.4:
        return f"Au {c.tcur()} trimestre, "
    return c.ch(OUV)


def poids(c, lst):
    fs, ws = zip(*lst)
    return c.r.choices(fs, ws)[0](c)


# ---------------------------------------------------------------- assemblage
def assemble(c, cat):
    if cat == "attente":
        core = [poids(c, ATTS)]
    elif cat == "negation":
        core = [poids(c, NEGS)]
    elif cat == "negation+attente":
        core = [poids(c, NEGS), poids(c, ATTS)]
        if c.r.random() < 0.35:
            core.reverse()
    elif cat == "piege":
        core = [piege(c)]
        if c.r.random() < 0.3:
            core.append(piege(c))
    else:
        core = [neutre(c) for _ in range(c.r.choice([1, 1, 2, 2, 3]))]
    parts = []
    for (t, n, a, cl) in core:
        if cl and "trimestre" not in t and c.r.random() < 0.3:
            t = ouverture(c) + lowfirst(t)
        parts.append((t, n, a))
    fill = piege if cat in ("attente", "negation") and c.r.random() < 0.4 else neutre
    if cat != "neutre" and c.r.random() < 0.3:
        parts.insert(0, fill(c)[:3])
    if cat != "neutre" and c.r.random() < 0.3:
        parts.append(neutre(c)[:3])
    # liaison éventuelle par point-virgule ou « mais »
    txt = parts[0][0]
    for t, _, _ in parts[1:]:
        j = c.r.random()
        if txt.endswith(".") and j < 0.12:
            txt = txt[:-1] + " ; " + lowfirst(t)
        elif txt.endswith(".") and j < 0.18:
            txt = txt[:-1] + ", mais " + lowfirst(t)
        else:
            txt = txt + " " + t
    nies = [w for p in parts for w in p[1]]
    att = [w for p in parts for w in p[2]]
    return txt, nies, att


def bruit(c, txt, labels):
    r = c.r
    if r.random() < 0.06:
        cand = [w for w in FAUTES if w not in labels and re.search(r"(?<![\w'])" + w + r"(?![\w'])", txt)]
        if cand:
            w = r.choice(cand)
            txt = re.sub(r"(?<![\w'])" + w + r"(?![\w'])", FAUTES[w], txt, count=1)
    if r.random() < 0.10:
        pos = [i for i, ch in enumerate(txt) if ch == " "]
        if pos:
            i = r.choice(pos)
            txt = txt[:i] + r.choice(["  ", "   "]) + txt[i + 1:]
    if r.random() < 0.06:
        txt = txt.replace(" !", "!").replace(" :", ":").replace(" ;", ";")
    if r.random() < 0.04:
        txt = txt.replace(",", " ,", 1)
    if r.random() < 0.04 and txt.endswith("."):
        txt = txt[:-1]
    if r.random() < 0.03:
        txt = r.choice([" ", ""]) + txt + r.choice([" ", "  "])
    if r.random() < 0.03:
        txt = lowfirst(txt.lstrip())
    return txt


def nb_mots(s):
    return len([w for w in s.split() if TOK.search(w.lower())])


def valide(p, nies, att):
    tk = toks(p)
    for w in nies + att:
        if w != w.lower() or tk.count(w) != 1 or w in STOP:
            return False
    if set(nies) & set(att) or len(set(nies)) != len(nies) or len(set(att)) != len(att):
        return False
    return 3 <= nb_mots(p) <= 50


def genere():
    r = random.Random(GRAINE)
    eleves = [(f"E{i}", r.random() < 0.5) for i in range(1, 201)]
    cats = [cat for cat, n in PLAN for _ in range(n)]
    r.shuffle(cats)
    out, vus = [], set()
    for idx, cat in enumerate(cats):
        _, g = eleves[idx % 200]
        t = idx // 200 % 3 + 1
        for _ in range(2000):
            p = r.choices(["il", "vous", "nom"], [5, 3, 2])[0]
            c = C(r, g, p, r.choice(MATIERES), t)
            txt, nies, att = assemble(c, cat)
            txt = bruit(c, txt, set(nies + att))
            cle = re.sub(r"\s+", " ", txt.strip().lower())
            if cle in vus or not valide(txt, nies, att):
                continue
            vus.add(cle)
            out.append({"phrase": txt, "nies": nies, "attendus": att, "cat": cat})
            break
        else:
            sys.exit(f"ERREUR : impossible de produire une phrase ({cat})")
    return out


def verifie(chemin):
    with open(chemin, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            sys.exit(f"ERREUR : JSON invalide ({e})")
    if not isinstance(data, list) or len(data) != TOTAL:
        sys.exit(f"ERREUR : {len(data)} phrases au lieu de {TOTAL}")
    phrases = [d["phrase"] for d in data]
    if len(set(phrases)) != len(phrases):
        sys.exit("ERREUR : doublon")
    for d in data:
        tk = toks(d["phrase"])
        for w in d["nies"] + d["attendus"]:
            if w not in tk:
                sys.exit(f"ERREUR : « {w} » absent de : {d['phrase']}")
        if set(d["nies"]) & set(d["attendus"]):
            sys.exit(f"ERREUR : mot nié et attendu : {d['phrase']}")
        ok = {"attente": (False, True), "negation": (True, False),
              "negation+attente": (True, True), "piege": (False, False),
              "neutre": (False, False)}[d["cat"]]
        if (bool(d["nies"]), bool(d["attendus"])) != ok:
            sys.exit(f"ERREUR : catégorie incohérente : {d}")
    return data


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : python -I test_trimestres.py sortie.json")
    data = genere()
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    data = verifie(sys.argv[1])
    cpt = {}
    for d in data:
        cpt[d["cat"]] = cpt.get(d["cat"], 0) + 1
    for k, v in cpt.items():
        print(f"{k}: {v}")
    print(f"total: {len(data)}")


if __name__ == "__main__":
    main()
