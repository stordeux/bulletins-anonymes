# -*- coding: utf-8 -*-
"""Jeu de test « mélange » : appréciations de collège et de lycée général
proches de vraies appréciations Pronote (toutes matières), pour évaluer le
repérage des négations et des attentes. Évaluation finale uniquement.

Usage : python -I tests/generateurs-test/test_melange.py <sortie.json>

Chaque objet : {"phrase", "nies", "attendus", "cat"}.
Catégories : attente, negation, attente+negation, neutre, piege.
Python standard uniquement, graine fixe : la sortie est toujours la même.
"""
import json
import random
import re
import sys

GRAINE = 7130412
CIBLES = [("attente", 750), ("negation", 500), ("attente+negation", 125),
          ("neutre", 450), ("piege", 675)]
TOTAL = 2500

VOY = "aâàäeéèêëiîïoôöuûùüyhœæ"


def ne(v):
    return ("n'" + v) if v[0] in VOY else ("ne " + v)


def de(n):
    return ("d'" + n) if n[0] in VOY else ("de " + n)


def que(s):
    return ("qu'" + s) if s[0] in VOY else ("que " + s)


def pluriel(a):
    return a if a.endswith(("s", "x")) else a + "s"


def cap(s):
    return s[0].upper() + s[1:] if s else s


# ---------------------------------------------------------------- lexique
ADJ = {
    "attentif": ("attentif", "attentive"), "concentré": ("concentré", "concentrée"),
    "investi": ("investi", "investie"), "impliqué": ("impliqué", "impliquée"),
    "rigoureux": ("rigoureux", "rigoureuse"), "sérieux": ("sérieux", "sérieuse"),
    "régulier": ("régulier", "régulière"), "motivé": ("motivé", "motivée"),
    "appliqué": ("appliqué", "appliquée"), "autonome": ("autonome", "autonome"),
    "actif": ("actif", "active"), "organisé": ("organisé", "organisée"),
    "soigneux": ("soigneux", "soigneuse"), "assidu": ("assidu", "assidue"),
    "méthodique": ("méthodique", "méthodique"), "précis": ("précis", "précise"),
    "constant": ("constant", "constante"), "persévérant": ("persévérant", "persévérante"),
    "participatif": ("participatif", "participative"), "ponctuel": ("ponctuel", "ponctuelle"),
    "agréable": ("agréable", "agréable"), "travailleur": ("travailleur", "travailleuse"),
    "volontaire": ("volontaire", "volontaire"), "dynamique": ("dynamique", "dynamique"),
    "consciencieux": ("consciencieux", "consciencieuse"), "studieux": ("studieux", "studieuse"),
    "enthousiaste": ("enthousiaste", "enthousiaste"), "souriant": ("souriant", "souriante"),
    "curieux": ("curieux", "curieuse"), "discret": ("discret", "discrète"),
    "agité": ("agité", "agitée"), "bavard": ("bavard", "bavarde"),
    "solaire": ("solaire", "solaire"), "posé": ("posé", "posée"),
    "efficace": ("efficace", "efficace"), "mûr": ("mûr", "mûre"),
    "à l'aise": ("à l'aise", "à l'aise"),
}
# qualités dont on peut dire l'absence ou attendre davantage
QUAL = ["attentif", "concentré", "investi", "impliqué", "rigoureux", "sérieux",
        "régulier", "motivé", "appliqué", "autonome", "actif", "organisé",
        "soigneux", "assidu", "méthodique", "précis", "constant", "persévérant",
        "participatif", "ponctuel", "efficace"]
QUAL_PEU = ["attentif", "concentré", "investi", "impliqué", "rigoureux", "motivé",
            "appliqué", "autonome", "actif", "organisé", "soigneux", "assidu",
            "méthodique", "régulier", "participatif"]
QUAL_MOINS = ["investi", "impliqué", "concentré", "motivé", "appliqué", "attentif",
              "régulier", "rigoureux", "actif", "sérieux"]
POS = ["sérieux", "agréable", "travailleur", "volontaire", "dynamique", "consciencieux",
       "studieux", "enthousiaste", "souriant", "curieux", "appliqué", "posé", "investi",
       "motivé", "attentif", "rigoureux", "solaire", "mûr", "efficace", "autonome"]

# noms de qualités (genre)
NQ = [("rigueur", "f"), ("implication", "f"), ("concentration", "f"), ("travail", "m"),
      ("sérieux", "m"), ("régularité", "f"), ("attention", "f"), ("méthode", "f"),
      ("soin", "m"), ("participation", "f"), ("investissement", "m"), ("autonomie", "f"),
      ("assiduité", "f"), ("persévérance", "f"), ("précision", "f"), ("motivation", "f"),
      ("organisation", "f"), ("application", "f"), ("constance", "f"),
      ("travail personnel", "m"), ("travail à la maison", "m"), ("écoute", "f"),
      ("ténacité", "f"), ("efficacité", "f"), ("vigilance", "f"), ("efforts", "p")]
NQ_MANQUE = [n for n in NQ if n[0] not in ("efforts",)] + [("confiance en soi", "f"),
            ("confiance", "f"), ("maturité", "f"), ("curiosité", "f"), ("volonté", "f")]
AUCUN = [("intérêt", "m"), ("motivation", "f"), ("envie", "f"), ("curiosité", "f"),
         ("effort", "m"), ("implication", "f"), ("enthousiasme", "m"), ("volonté", "f"),
         ("investissement", "m"), ("attention", "f"), ("application", "f")]
NI_PAIRES = ["rigueur", "méthode", "motivation", "soin", "régularité", "sérieux",
             "application", "organisation", "constance", "curiosité"]
GAGNER = ["autonomie", "rigueur", "confiance", "maturité", "assurance", "précision",
          "efficacité", "aisance", "méthode", "régularité", "concision", "clarté"]
PROGRESSER = ["orthographe", "calcul", "rédaction", "grammaire", "conjugaison",
              "vocabulaire", "méthodologie", "argumentation", "compréhension orale",
              "compréhension écrite", "expression écrite", "expression orale",
              "prononciation", "géométrie", "analyse de documents", "syntaxe",
              "lecture", "algèbre", "traduction", "dissertation"]
AMELIORER = [("l'expression écrite", "expression", "f"), ("la présentation des copies", "présentation", "f"),
             ("l'orthographe", "orthographe", "f"), ("la rédaction des réponses", "rédaction", "f"),
             ("la tenue du cahier", "tenue", "f"), ("la méthode de travail", "méthode", "f"),
             ("la gestion du temps", "gestion", "f"), ("la prononciation", "prononciation", "f"),
             ("la maîtrise du vocabulaire", "maîtrise", "f"), ("le soin apporté aux copies", "soin", "m"),
             ("la qualité de l'expression", "qualité", "f"), ("la syntaxe", "syntaxe", "f"),
             ("l'apprentissage des leçons", "apprentissage", "m"), ("le raisonnement", "raisonnement", "m"),
             ("la justification des calculs", "justification", "f"),
             ("la lecture des consignes", "lecture", "f"), ("la ponctuation", "ponctuation", "f"),
             ("la structuration des réponses", "structuration", "f"),
             ("l'organisation du classeur", "organisation", "f"),
             ("le comportement en classe", "comportement", "m"),
             ("l'attitude en classe", "attitude", "f")]
AMEL_POSS = [("expression écrite", "expression", "f"), ("orthographe", "orthographe", "f"),
             ("présentation", "présentation", "f"), ("méthode de travail", "méthode", "f"),
             ("prononciation", "prononciation", "f"), ("comportement", "comportement", "m"),
             ("attitude", "attitude", "f"), ("raisonnement", "raisonnement", "m"),
             ("écriture", "écriture", "f"), ("graphie", "graphie", "f")]

# verbes : formes (3e pers., tu, vous)
V = {
    "être": ("est", "es", "êtes"), "avoir": ("a", "as", "avez"),
    "devoir": ("doit", "dois", "devez"), "devra": ("devra", "devras", "devrez"),
    "faire": ("fait", "fais", "faites"), "montrer": ("montre", "montres", "montrez"),
    "manquer": ("manque", "manques", "manquez"), "sembler": ("semble", "sembles", "semblez"),
    "pouvoir_fut": ("pourra", "pourras", "pourrez"), "gagnerait": ("gagnerait", "gagnerais", "gagneriez"),
    "poser": ("pose", "poses", "posez"), "prendre": ("prend", "prends", "prenez"),
    "fournir": ("fournit", "fournis", "fournissez"), "demander": ("demande", "demandes", "demandez"),
    "comprendre": ("comprend", "comprends", "comprenez"), "rester": ("reste", "restes", "restez"),
    "obtenir": ("obtient", "obtiens", "obtenez"), "savoir_pc": ("a su", "as su", "avez su"),
    "progresser_pc": ("a progressé", "as progressé", "avez progressé"),
    "gagner_pc": ("a gagné", "as gagné", "avez gagné"),
    "fournir_pc": ("a fourni", "as fourni", "avez fourni"),
    "participer": ("participe", "participes", "participez"),
    "réussir_pc": ("a réussi", "as réussi", "avez réussi"),
    "aimer_pc": ("a fait", "as fait", "avez fait"),
}
# verbes intransitifs niables : (conj 3/tu/vous, réfléchi)
INTRANS = [(("participe", "participes", "participez"), False),
           (("travaille", "travailles", "travaillez"), False),
           (("investit", "investis", "investissez"), True),
           (("implique", "impliques", "impliquez"), True),
           (("concentre", "concentres", "concentrez"), True),
           (("écoute", "écoutes", "écoutez"), False),
           (("progresse", "progresses", "progressez"), False),
           (("révise", "révises", "révisez"), False),
           (("applique", "appliques", "appliquez"), True),
           (("exprime", "exprimes", "exprimez"), True),
           (("entraîne", "entraînes", "entraînez"), True)]
# verbes « davantage » : infinitif, réfléchi, subjonctif (3/tu/vous), impératif (tu/vous)
DAV = [("participer", False, ("participe", "participes", "participiez"), ("participe", "participez")),
       ("travailler", False, ("travaille", "travailles", "travailliez"), ("travaille", "travaillez")),
       ("investir", True, ("investisse", "investisses", "investissiez"), ("investis", "investissez")),
       ("impliquer", True, ("implique", "impliques", "impliquiez"), ("implique", "impliquez")),
       ("réviser", False, ("révise", "révises", "révisiez"), ("révise", "révisez")),
       ("entraîner", True, ("entraîne", "entraînes", "entraîniez"), ("entraîne", "entraînez")),
       ("exprimer", True, ("exprime", "exprimes", "exprimiez"), ("exprime", "exprimez")),
       ("lire", False, ("lise", "lises", "lisiez"), ("lis", "lisez")),
       ("engager", True, ("engage", "engages", "engagiez"), ("engage", "engagez")),
       ("intervenir", False, ("intervienne", "interviennes", "interveniez"), ("interviens", "intervenez")),
       ("écrire", False, ("écrive", "écrives", "écriviez"), ("écris", "écrivez"))]
MIEUX = [("organiser", True, ""), ("gérer", False, " {p_m} temps"), ("structurer", False, " {p_pl} réponses"),
         ("lire", False, " les consignes"), ("soigner", False, " {p_f} présentation"),
         ("apprendre", False, " {p_pl} leçons"), ("écouter", False, " les consignes"),
         ("concentrer", True, ""), ("exploiter", False, " {p_pl} capacités"),
         ("justifier", False, " {p_pl} réponses"), ("préparer", False, " les évaluations"),
         ("argumenter", False, ""), ("canaliser", False, " {p_f} énergie"),
         ("rédiger", False, " {p_pl} réponses"), ("relire", False, " {p_pl} copies")]

MATIERES = {
    "mathématiques": ["les exercices de géométrie", "le calcul littéral", "la résolution de problèmes",
                      "les démonstrations", "l'étude des fonctions", "les statistiques"],
    "français": ["les rédactions", "les commentaires de texte", "les dictées", "l'étude de la langue",
                 "les lectures cursives", "les récitations"],
    "histoire-géographie": ["les croquis", "l'analyse de documents", "les récits historiques",
                            "les repères chronologiques", "l'EMC"],
    "anglais": ["la compréhension orale", "les productions écrites", "les dialogues",
                "les tâches finales", "les présentations orales"],
    "espagnol": ["la compréhension écrite", "les jeux de rôle", "les productions orales",
                 "les exposés", "la conjugaison"],
    "allemand": ["les déclinaisons", "les dialogues", "la compréhension orale", "les exposés"],
    "SVT": ["les comptes rendus d'expérience", "les schémas", "les manipulations",
            "les observations au microscope", "les exercices de génétique"],
    "physique-chimie": ["les TP", "les protocoles expérimentaux", "les exercices de mécanique",
                        "les conversions d'unités", "les comptes rendus de TP"],
    "technologie": ["les projets", "les maquettes", "la programmation", "les fiches de synthèse"],
    "EPS": ["le cycle de natation", "le handball", "le demi-fond", "l'acrosport", "le badminton",
            "l'escalade"],
    "arts plastiques": ["les productions", "les réalisations", "les recherches graphiques"],
    "éducation musicale": ["le chant", "les écoutes", "la pratique instrumentale"],
    "philosophie": ["les dissertations", "les explications de texte", "les exercices de conceptualisation"],
    "SES": ["les études de documents", "les épreuves composées", "les calculs de taux"],
    "latin": ["les versions", "la traduction", "la culture antique"],
    "HGGSP": ["les études critiques de documents", "les exposés", "les fiches de lecture"],
    "NSI": ["les projets de programmation", "les algorithmes", "les mini-projets"],
}
MAT_NOMS = list(MATIERES)


# ---------------------------------------------------------------- contexte
class Ctx:
    def __init__(self, r):
        self.r = r
        self.p = r.choices([0, 1, 2], [55, 17, 28])[0]
        self.g = r.choice("mf")
        self.named = False
        self.nom = None
        if self.p == 0:
            k = r.random()
            code = "E%d" % r.randint(1, 400)
            if k < 0.35:
                self.nom = "il" if self.g == "m" else "elle"
                self.named = True
            elif k < 0.65:
                self.nom = code
            elif k < 0.78:
                self.nom = "votre enfant"
                self.g = "m"
            elif k < 0.90:
                self.nom = "votre fils" if self.g == "m" else "votre fille"
            else:
                self.nom = "l'élève"
        self.mat = r.choice(MAT_NOMS)

    def S(self):
        if self.p == 1:
            return "tu"
        if self.p == 2:
            return "vous"
        if not self.named:
            self.named = True
            return self.nom
        return "il" if self.g == "m" else "elle"

    def v(self, k):
        return V[k][self.p]

    def f(self, t):
        return t[self.p]

    def a(self, k):
        return ADJ[k][0 if self.g == "m" else 1]

    def pp(self, m):  # participe passé accordé
        return m + ("e" if self.g == "f" else "")

    def se(self, v):
        if self.p == 2:
            return "vous " + v
        pr = "se" if self.p == 0 else "te"
        return (pr[0] + "'" + v) if v[0] in VOY else (pr + " " + v)

    def poss(self, kind):
        return {"m": ("son", "ton", "votre"), "f": ("sa", "ta", "votre"),
                "pl": ("ses", "tes", "vos")}[kind][self.p]

    def part(self):
        return ("de sa part", "de ta part", "de votre part")[self.p]

    def obj(self, v):
        if self.p == 2:
            return "vous " + v
        pr = "le" if self.p == 0 else "te"
        if self.p == 0 and self.g == "f":
            pr = "la"
        return (pr[0] + "'" + v) if v[0] in VOY else (pr + " " + v)

    def un(self):
        return "un" if self.g == "m" else "une"

    def toi(self):
        return "-toi" if self.p == 1 else "-vous"

    def imp(self, t):  # t = (tu, vous)
        return t[0] if self.p == 1 else t[1]

    def act(self):
        return self.r.choice(MATIERES[self.mat])

    def fill(self, s):
        return s.format(p_m=self.poss("m"), p_f=self.poss("f"), p_pl=self.poss("pl"))


def F(t, n=(), a=()):
    return (t, list(n), list(a))


def mod_pas(r):
    return r.choice(["", "", "", "assez ", "toujours ", "suffisamment ", "vraiment "])


# ---------------------------------------------------------------- attentes
def att_adj(c):
    r = c.r
    k = r.choice(QUAL)
    a = c.a(k)
    S = c.S()
    cl = r.choice(["", "", " en classe", " à l'oral", " dans son travail" if c.p == 0 else " en cours",
                   " pendant les cours", " au troisième trimestre", " en " + c.mat])
    opts = [
        lambda: "%s %s être plus %s%s" % (S, c.v("devoir"), a, cl),
        lambda: "%s %s être plus %s%s" % (S, c.v("devra"), a, cl),
        lambda: "%s %s %s plus %s%s" % (S, c.v("devoir"), c.se("montrer"), a, cl),
        lambda: "%s %s à être plus %s%s" % (S, c.v("gagnerait"), a, cl),
        lambda: "%s %s progresser en étant plus %s%s" % (S, c.v("pouvoir_fut"), a, cl),
        lambda: "il faut %s %s plus %s%s" % (que(S), ("soit", "sois", "soyez")[c.p], a, cl),
        lambda: "j'attends %s %s plus %s%s" % (que(S), ("soit", "sois", "soyez")[c.p], a, cl),
        lambda: "il faudrait %s %s davantage %s%s" % (que(S), ("soit", "sois", "soyez")[c.p], a, cl),
    ]
    if c.p in (1, 2):
        opts += [lambda: "%s plus %s%s" % (("Sois", "Soyez")[c.p - 1], a, cl)] * 3
        opts += [lambda: "j'aimerais %s voir plus %s%s" % (("te", "vous")[c.p - 1], a, cl)]
    else:
        opts += [lambda: "j'aimerais %s plus %s%s" % (c.obj("voir"), a, cl)]
    return F(r.choice(opts)(), a=[a])


def att_moins(c):
    r = c.r
    k = r.choice(QUAL_MOINS)
    a = c.a(k)
    S = c.S()
    tps = r.choice(["ce trimestre", "depuis quelques semaines", "en cette fin de trimestre",
                    "depuis janvier", "ces dernières semaines"])
    sembl = ("semble s'être", "sembles t'être", "semblez vous être")[c.p]
    opts = [
        lambda: "%s %s moins %s %s" % (S, ("s'est montré", "t'es montré", "vous êtes montré")[c.p] + ("e" if c.g == "f" else ""), a, tps),
        lambda: "%s %s moins %s que le trimestre précédent" % (S, c.v("être"), a),
        lambda: "%s %s moins %s qu'en début d'année" % (S, c.v("sembler"), a),
    ]
    if k in ("investi", "impliqué", "concentré", "motivé", "appliqué"):
        opts += [lambda: "%s %s moins %s %s" % (S, sembl, a, tps)] * 2
    return F(r.choice(opts)(), a=[a])


def att_nom(c):
    r = c.r
    n, g = r.choice(NQ)
    pl = r.choice(["plus", "davantage", "un peu plus"])
    dn = de(n)
    S = c.S()
    opts = [
        lambda: "j'attends %s %s %s" % (pl, dn, c.part()),
        lambda: "il faudra %s %s" % (pl, dn),
        lambda: "il faut %s %s" % (pl, dn),
        lambda: "%s %s serait souhaitable" % (cap(pl), dn),
        lambda: "%s %s serait nécessaire pour progresser" % (cap(pl), dn),
        lambda: "%s %s faire preuve %s %s" % (S, c.v("devoir"), de(pl), dn),
        lambda: "%s %s montrer %s %s" % (S, c.v("devra"), pl, dn),
        lambda: "%s %s apporter %s %s à %s travail" % (S, c.v("devoir"), pl, dn, c.poss("m")),
        lambda: "il faudra faire preuve %s %s" % (de(pl), dn),
        lambda: "%s %s %s %s" % (cap(pl), dn, {"f": "est attendue", "m": "est attendu", "p": "sont attendus"}[g], c.part()),
    ]
    return F(r.choice(opts)(), a=[n.split()[0]])


def att_efforts(c):
    r = c.r
    S = c.S()
    pl = r.choice(["plus", "davantage"])
    opts = [
        lambda: "%s %s fournir %s d'efforts" % (S, c.v("devoir"), pl),
        lambda: "%s %s faire %s d'efforts" % (S, c.v("devra"), pl),
        lambda: "il faudra fournir %s d'efforts%s" % (pl, r.choice(["", " en " + c.mat, " à la maison", " dans l'apprentissage des leçons"])),
        lambda: "j'attends %s d'efforts %s" % (pl, c.part()),
    ]
    return F(r.choice(opts)(), a=["efforts"])


def att_gagner(c):
    r = c.r
    n = r.choice(GAGNER)
    S = c.S()
    opts = [
        lambda: "%s %s gagner en %s" % (S, c.v("devoir"), n),
        lambda: "%s %s gagner en %s%s" % (S, c.v("devra"), n, r.choice(["", " pour progresser", " à l'écrit", " en " + c.mat])),
        lambda: "il faut maintenant gagner en %s" % n,
        lambda: "il lui faudra gagner en %s" % n if c.p == 0 else "il te faudra gagner en %s" % n if c.p == 1 else "il vous faudra gagner en %s" % n,
    ]
    if c.p:
        opts.append(lambda: "Essaie%s de gagner en %s" % ("" if c.p == 1 else "z", n))
    return F(r.choice(opts)(), a=[n])


def att_progresser(c):
    r = c.r
    n = r.choice(PROGRESSER)
    S = c.S()
    opts = [
        lambda: "%s %s progresser en %s" % (S, c.v("devoir"), n),
        lambda: "%s %s encore progresser en %s" % (S, c.v("devra"), n),
        lambda: "des progrès sont attendus en %s" % n,
        lambda: "il faudra progresser en %s" % n,
    ]
    return F(r.choice(opts)(), a=[n.split()[0]])


def att_ameliorer(c):
    r = c.r
    if r.random() < 0.7:
        gn, n, g = r.choice(AMELIORER)
        opts = [
            lambda: "%s est à améliorer" % gn,
            lambda: "%s reste à améliorer" % gn,
            lambda: "%s devra être amélioré%s" % (gn, "e" if g == "f" else ""),
            lambda: "il faudra améliorer %s" % gn,
            lambda: "%s doit encore être amélioré%s" % (gn, "e" if g == "f" else ""),
        ]
        t = r.choice(opts)()
    else:
        gn, n, g = r.choice(AMEL_POSS)
        p = c.poss(g)
        if p == "sa" and gn[0] in VOY:
            p = "son"
        if p == "ta" and gn[0] in VOY:
            p = "ton"
        t = "%s %s améliorer %s %s" % (c.S(), c.v(r.choice(["devoir", "devra"])), p, gn)
    return F(t, a=[n])


def att_verbe(c):
    r = c.r
    inf, refl, subj, imp = r.choice(DAV)
    adv = r.choice(["davantage", "davantage", "plus"])
    if inf in ("investir", "impliquer", "engager", "intervenir", "réviser"):
        adv = "davantage"
    S = c.S()
    infx = c.se(inf) if refl else inf
    opts = [
        lambda: ("%s %s %s %s" % (S, c.v("devoir"), infx, adv), inf),
        lambda: ("%s %s %s %s" % (S, c.v("devra"), infx, adv), inf),
        lambda: ("il faut %s %s %s" % (que(S), (c.se(c.f(subj)) if refl else c.f(subj)), adv), c.f(subj)),
        lambda: ("il faudrait %s %s %s" % (que(S), (c.se(c.f(subj)) if refl else c.f(subj)), adv), c.f(subj)),
    ]
    if c.p == 0:
        opts.append(lambda: ("il faudra %s %s" % (("s'" + inf) if (refl and inf[0] in VOY) else ("se " + inf) if refl else inf, adv), inf))
    if c.p:
        f = c.imp(imp)
        opts += [lambda: ((cap(f) + c.toi() if refl else cap(f)) + " " + adv, f)] * 3
    t, w = r.choice(opts)()
    if r.random() < 0.3:
        t += r.choice([" en classe", " à la maison", " en " + c.mat, " à l'oral", " au prochain trimestre"])
    return F(t, a=[w])


def att_mieux(c):
    r = c.r
    inf, refl, compl = r.choice(MIEUX)
    S = c.S()
    compl = c.fill(compl)
    opts = [
        lambda: ("%s %s mieux %s%s" % (S, c.v("devoir"), c.se(inf) if refl else inf, compl), inf),
        lambda: ("%s %s apprendre à mieux %s%s" % (S, c.v("devra"), c.se(inf) if refl else inf, compl), inf),
    ]
    if c.p == 0:
        opts.append(lambda: ("il faudra mieux %s%s" % (("s'" + inf) if refl and inf[0] in VOY else ("se " + inf) if refl else inf, compl), inf))
    if c.p and inf in ("organiser", "concentrer"):
        f = c.imp({"organiser": ("organise", "organisez"), "concentrer": ("concentre", "concentrez")}[inf])
        opts += [lambda: (cap(f) + c.toi() + " mieux", f)] * 2
    t, w = r.choice(opts)()
    return F(t, a=[w])


ATT = [(att_adj, 5), (att_moins, 2), (att_nom, 5), (att_efforts, 2), (att_gagner, 2),
       (att_progresser, 2), (att_ameliorer, 3), (att_verbe, 4), (att_mieux, 3)]


# ---------------------------------------------------------------- négations
def neg_adj(c):
    r = c.r
    k = r.choice(QUAL)
    a = c.a(k)
    S = c.S()
    m = mod_pas(r)
    cl = r.choice(["", "", " en classe", " pendant les cours", " en " + c.mat, " à l'oral"])
    return F("%s %s pas %s%s%s" % (S, ne(c.v("être")), m, a, cl), n=[a])


def neg_peu(c):
    r = c.r
    a = c.a(r.choice(QUAL_PEU))
    S = c.S()
    opts = [lambda: "%s %s peu %s" % (S, c.v("être"), a),
            lambda: "%s %s peu %s%s" % (S, c.v("sembler"), a, r.choice(["", " en classe", " ce trimestre"])),
            lambda: "élève peu %s" % a,
            lambda: "%s %s trop peu %s" % (S, c.v("être"), a)]
    return F(r.choice(opts)(), n=[a])


def neg_efforts(c):
    r = c.r
    S = c.S()
    v = c.v(r.choice(["faire", "fournir"]))
    m = r.choice(["", "", "assez ", "suffisamment "])
    return F("%s %s pas %sd'efforts%s" % (S, ne(v), m, r.choice(["", " en " + c.mat, " pour apprendre ses leçons" if c.p == 0 else " à la maison"])), n=["efforts"])


def neg_aucun(c):
    r = c.r
    n, g = r.choice(AUCUN)
    S = c.S()
    au = "aucun" if g == "m" else "aucune"
    v = c.v(r.choice(["montrer", "montrer", "manifester"])) if False else c.v("montrer")
    suite = r.choice(["", "", " pour la matière", " pour les activités proposées", " en classe"])
    return F("%s %s %s %s%s" % (S, ne(v), au, n, suite), n=[n])


def neg_manque(c):
    r = c.r
    n, g = r.choice(NQ_MANQUE)
    S = c.S()
    dn = de(n)
    opts = [lambda: "%s %s %s" % (S, c.v("manquer"), dn),
            lambda: "%s %s encore %s" % (S, c.v("manquer"), dn),
            lambda: "%s %s cruellement %s" % (S, c.v("manquer"), dn),
            lambda: "un manque %s regrettable" % dn,
            lambda: "le manque %s pénalise les résultats" % dn,
            lambda: "le manque %s se ressent dans les résultats" % dn]
    return F(r.choice(opts)(), n=[n.split()[0]])


def neg_questions(c):
    r = c.r
    S = c.S()
    n, v = r.choice([("questions", "poser"), ("notes", "prendre"), ("initiatives", "prendre"),
                     ("aide", "demander"), ("questions", "poser")])
    m = r.choice(["", "assez ", "suffisamment "]) if n != "aide" else ""
    return F("%s %s pas %s%s" % (S, ne(c.v(v)), m, de(n)), n=[n])


def neg_ni(c):
    r = c.r
    n1, n2 = r.sample(NI_PAIRES, 2)
    return F("%s %s ni %s ni %s" % (c.S(), ne(c.v("montrer")), n1, n2), n=[n1, n2])


def neg_ni_trav(c):
    r = c.r
    f, refl = r.choice([x for x in INTRANS if x[0][0] in ("travaille", "révise", "participe", "investit")])
    vf = c.f(f)
    core = c.se(vf) if refl else vf
    lieux = r.choice([("en classe", "à la maison"), ("à l'écrit", "à l'oral"), ("en cours", "à la maison")])
    return F("%s ne %s ni %s ni %s" % (c.S(), core, lieux[0], lieux[1]) if not core[0] in VOY else
             "%s n'%s ni %s ni %s" % (c.S(), core, lieux[0], lieux[1]), n=[vf])


def neg_intrans(c):
    r = c.r
    f, refl = r.choice(INTRANS)
    vf = c.f(f)
    core = c.se(vf) if refl else vf
    m = r.choice(["", "", "assez", "suffisamment", "pas toujours"])
    if m == "pas toujours":
        t = "%s %s pas toujours" % (c.S(), ne(core))
    else:
        t = ("%s %s pas %s" % (c.S(), ne(core), m)).rstrip()
    if r.random() < 0.4:
        t += r.choice([" en classe", " en " + c.mat, " à la maison", " pendant les séances"])
    return F(t, n=[vf])


def neg_imper(c):
    r = c.r
    if c.p == 0:
        opts = [lambda: F("il ne faut pas avoir peur de %s" % r.choice(["participer", "se tromper", "prendre la parole", "poser des questions"]), n=["peur"]),
                lambda: F("il ne faut pas se décourager", n=["décourager"]),
                lambda: F("%s ne doit pas se décourager" % c.S(), n=["décourager"]),
                lambda: F("%s ne doit pas hésiter à %s" % (c.S(), r.choice(["demander de l'aide", "participer", "poser des questions", "venir au tutorat"])), n=["hésiter"]),
                lambda: F("il ne faut rien lâcher", n=["lâcher"])]
        return r.choice(opts)()
    vo = c.p == 2
    opts = [
        lambda: F("N'hésite%s pas à %s" % ("z" if vo else "", r.choice(["participer", "poser des questions", "demander de l'aide", "prendre la parole", "venir me voir"])), n=["hésitez" if vo else "hésite"]),
        lambda: F("N'oublie%s pas de %s" % ("z" if vo else "", r.choice(["réviser", "relire tes copies" if not vo else "relire vos copies", "noter les devoirs", "apporter le matériel"])), n=["oubliez" if vo else "oublie"]),
        lambda: F("Ne %s pas" % ("vous découragez" if vo else "te décourage"), n=["découragez" if vo else "décourage"]),
        lambda: F("Ne lâche%s rien" % ("z" if vo else ""), n=["lâchez" if vo else "lâche"]),
        lambda: F("Il ne faut pas avoir peur de %s" % r.choice(["participer", "te tromper" if not vo else "vous tromper", "prendre la parole"]), n=["peur"]),
        lambda: F("Ne relâche%s pas %s efforts" % ("z" if vo else "", "vos" if vo else "tes"), n=["relâchez" if vo else "relâche"]),
    ]
    return r.choice(opts)()


def neg_sans(c):
    r = c.r
    S = c.S()
    w = r.choice(["distraire", "décourager", "disperser"])
    opts = [
        lambda: "%s %s travailler sans %s laisser %s" % (S, c.v("devoir"), ("se", "te", "vous")[c.p], w),
        lambda: "il faut rester concentré%s sans %s laisser %s" % ("e" if c.g == "f" else "", ("se", "te", "vous")[c.p], w),
        lambda: "%s %s progressé sans %s %s" % (S, c.v("avoir"), ("se", "te", "vous")[c.p], "décourager" if w != "décourager" else w),
    ]
    t = r.choice(opts)()
    lw = re.findall(r"[a-zàâäçéèêëîïôöûùüœæ]+", t)[-1]
    return F(t, n=[lw])


def neg_divers(c):
    r = c.r
    S = c.S()
    opts = [
        lambda: F("%s %s pas de qualités" % (S, ne(c.v("manquer"))), n=[c.v("manquer")]),
        lambda: F("%s %s pas %s" % (S, ne(c.v("manquer")), r.choice(["d'idées", "de potentiel", "de ressources", "de capacités"])), n=[c.v("manquer")]),
        lambda: F("rien n'est perdu", n=["perdu"]),
        lambda: F("rien n'est encore joué", n=["joué"]),
        lambda: F("les leçons ne sont pas %sapprises" % r.choice(["", "toujours ", "assez "]), n=["apprises"]),
        lambda: F("le travail n'est pas assez approfondi", n=["approfondi"]),
        lambda: F("les devoirs ne sont pas toujours rendus", n=["rendus"]),
        lambda: F("le cahier n'est pas tenu à jour", n=["tenu"]),
        lambda: F("les exercices ne sont pas %sterminés" % r.choice(["", "toujours "]), n=["terminés"]),
        lambda: F("%s ne %s jamais" % (S, c.se(("décourage", "décourages", "découragez")[c.p])), n=[("décourage", "décourages", "découragez")[c.p]]),
        lambda: F("%s %s jamais" % (S, ne(("abandonne", "abandonnes", "abandonnez")[c.p])), n=[("abandonne", "abandonnes", "abandonnez")[c.p]]),
        lambda: F("%s ne %s de progresser" % (S, ("cesse", "cesses", "cessez")[c.p]), n=[("cesse", "cesses", "cessez")[c.p]]),
        lambda: F("les consignes ne sont pas %slues" % r.choice(["", "toujours ", "assez "]), n=["lues"]),
        lambda: F("le matériel n'est pas toujours apporté", n=["apporté"]),
    ]
    return r.choice(opts)()


NEG = [(neg_adj, 5), (neg_peu, 3), (neg_efforts, 2), (neg_aucun, 2), (neg_manque, 4),
       (neg_questions, 2), (neg_ni, 1), (neg_ni_trav, 1), (neg_intrans, 4), (neg_imper, 3),
       (neg_sans, 2), (neg_divers, 3)]


# ---------------------------------------------------------------- neutres
OUVERTURES = ["Bon trimestre", "Ensemble satisfaisant", "Trimestre correct", "Ensemble encourageant",
              "Trimestre mitigé", "Résultats fragiles", "Bilan positif", "Très bon trimestre",
              "Excellent ensemble", "Trimestre inégal", "Ensemble un peu juste", "Trimestre en demi-teinte",
              "Bon ensemble", "Trimestre satisfaisant", "Excellent trimestre", "Trimestre très réussi",
              "Résultats corrects", "Ensemble fragile", "Bon travail", "Très bon ensemble",
              "Résultats encourageants", "Trimestre convenable", "Quelques fragilités",
              "Ensemble très satisfaisant", "Des résultats honorables", "Trimestre solide",
              "Résultats un peu justes", "Bilan mitigé", "Ensemble correct", "Trimestre prometteur"]
FERMETURES = ["Bon courage pour la suite", "Bonne continuation", "Félicitations", "Encouragements",
              "Il faut garder cette dynamique", "Il faut persévérer dans cette voie", "Bon courage",
              "Courage", "Bravo", "Encore bravo", "Il faut maintenir ce cap", "Bonne fin d'année",
              "Félicitations pour ce trimestre", "Bonne continuation au lycée"]


def neu_ouverture(c):
    return F(c.r.choice(OUVERTURES))


def neu_fermeture(c):
    r = c.r
    opts = [lambda: r.choice(FERMETURES)]
    if c.p:
        opts += [lambda: ("Continue ainsi", "Continuez ainsi")[c.p - 1],
                 lambda: ("Garde confiance en toi", "Gardez confiance en vous")[c.p - 1],
                 lambda: ("Reste %s jusqu'à la fin de l'année" % c.a("concentré"), "Restez %s jusqu'à la fin de l'année" % c.a("concentré"))[c.p - 1],
                 lambda: ("Bon courage à toi", "Bon courage à vous")[c.p - 1]]
    else:
        opts += [lambda: "qu'%s continue ainsi" % ("il" if c.g == "m" else "elle"),
                 lambda: "c'est encourageant"]
    return F(r.choice(opts)())


def neu_eleve(c):
    r = c.r
    a1, a2 = r.sample(POS, 2)
    S = c.S()
    opts = [lambda: "élève %s et %s" % (c.a(a1), c.a(a2)),
            lambda: ("c'est %s élève %s et %s" % (c.un(), c.a(a1), c.a(a2))) if c.p == 0 else "%s %s %s élève %s et %s" % (S, c.v("être"), c.un(), c.a(a1), c.a(a2)),
            lambda: "%s élève %s, %s" % (c.un(), c.a("discret"), c.a(a1)),
            lambda: "%s %s très %s en classe" % (S, c.v("être"), c.a(a1)),
            lambda: "%s %s toujours %s" % (S, c.v("rester"), c.a(a1)),
            lambda: "attitude %s en classe" % r.choice(["positive", "exemplaire", "constructive", "irréprochable", "agréable"]),
            lambda: "%s élève %s qui %s %s" % (c.un(), c.a(a1), ("participe", "participes", "participez")[c.p] if c.p == 0 else "participe", r.choice(["volontiers", "spontanément", "avec plaisir"]))]
    return F(r.choice(opts)())


def neu_matiere(c):
    r = c.r
    x = c.act()
    S = c.S()
    opts = [lambda: "de bons résultats dans %s" % x,
            lambda: "très bonne implication lors de %s" % x if not x.startswith(("les ", "le ")) else "très bonne implication dans %s" % x,
            lambda: "des progrès nets dans %s" % x,
            lambda: "%s %s su tirer profit des remarques sur %s" % (S, c.v("avoir"), x),
            lambda: "%s sont réussis" % x if x.startswith("les ") else "%s est réussi%s" % (x, "e" if x.startswith(("la ", "l'")) and not x.startswith("l'EMC") else ""),
            lambda: "bon trimestre en %s" % c.mat,
            lambda: "la moyenne en %s est solide" % c.mat,
            lambda: "%s %s de belles qualités dans %s" % (S, c.v("montrer"), x),
            lambda: "résultats réguliers dans %s" % x,
            lambda: "%s %s %s avec sérieux à %s" % (S, c.v("participer") if False else ("s'investit", "t'investis", "vous investissez")[c.p], "", x) if False else "%s %s avec sérieux" % (S, ("prend part", "prends part", "prenez part")[c.p]),
            lambda: "travail sérieux en %s" % c.mat,
            lambda: "un très bon niveau à l'oral",
            lambda: "les évaluations écrites sont bien réussies",
            lambda: "l'écrit reste fragile mais l'oral est prometteur",
            lambda: "%s %s de bons résultats en %s" % (S, c.v("obtenir"), c.mat),
            lambda: "%s %s %s" % (S, ("a très bien commencé", "as très bien commencé", "avez très bien commencé")[c.p], r.choice(["l'année", "le trimestre", "le cycle"]))]
    return F(r.choice(opts)())


def neu_compar(c):
    r = c.r
    S = c.S()
    opts = ["résultats en hausse par rapport au premier trimestre",
            "des résultats stables depuis le début de l'année",
            "un trimestre dans la continuité du précédent",
            "une moyenne en légère baisse, mais un travail sérieux",
            "le deuxième trimestre confirme les bons résultats du premier",
            "la moyenne remonte nettement",
            "les résultats se maintiennent à un bon niveau",
            "en progrès depuis le trimestre dernier",
            "%s %s de réels progrès depuis septembre" % (S, c.v("aimer_pc")),
            "%s %s %s ses résultats ce trimestre" % (S, c.v("savoir_pc"), "consolider") if c.p == 0 else "%s %s consolider %s résultats ce trimestre" % (S, c.v("savoir_pc"), c.poss("pl")),
            "les résultats sont équivalents à ceux du trimestre précédent",
            "une belle progression sur l'ensemble du trimestre"]
    return F(r.choice(opts))


def neu_concession(c):
    r = c.r
    S = c.S()
    aie = ("ait", "aies", "ayez")[c.p]
    opts = [
        lambda: "bien %s %s rencontré quelques difficultés en %s, les résultats restent corrects" % (que(S), aie, c.mat),
        lambda: "malgré un début de trimestre difficile, %s %s se ressaisir" % (c.S(), c.v("savoir_pc")) if c.p == 0 else "malgré un début de trimestre difficile, %s %s %s ressaisir" % (c.S(), c.v("savoir_pc"), ("te", "vous")[c.p - 1]),
        lambda: "même si l'écrit reste fragile, l'oral est très riche",
        lambda: "malgré quelques erreurs d'inattention, les résultats sont bons",
        lambda: "bien que les notes soient irrégulières, l'ensemble reste satisfaisant",
        lambda: "même si tout n'est pas encore acquis, le bilan est positif" if False else "même si certaines notions restent fragiles, le bilan est positif",
        lambda: "malgré des absences, %s %s rattraper les cours" % (c.S(), c.v("savoir_pc")),
        lambda: "même si la moyenne baisse légèrement, le travail reste sérieux",
        lambda: "bien que discr%s à l'oral, %s %s %s" % ("et" if c.g == "m" else "ète", c.S(), c.v("être"), r.choice(["très attentionné" if c.g == "m" else "très attentionnée", "très " + c.a("appliqué"), "toujours " + c.a("sérieux")])),
    ]
    return F(r.choice(opts)())


def neu_long(c):
    r = c.r
    S = c.S()
    x = c.act()
    opts = [
        lambda: "l'ensemble est sérieux et régulier, avec une participation orale de qualité et des évaluations bien préparées, ce qui permet d'obtenir des résultats solides dans toutes les activités proposées en %s" % c.mat,
        lambda: "%s %s montré de réelles qualités d'analyse lors de %s, notamment dans la rédaction des réponses, et les remarques faites en classe sont souvent pertinentes et bien formulées" % (S, c.v("avoir"), x if not x.startswith(("les ", "le ")) else "l'étude de " + x.split(" ", 1)[1]),
        lambda: "les résultats obtenus en %s sont globalement corrects, avec de bonnes notes aux évaluations orales et une progression visible sur les derniers devoirs du trimestre, ce qui est très encourageant pour la suite de l'année" % c.mat,
        lambda: "le trimestre a été marqué par un projet en groupe autour %s, dans lequel %s %s su trouver %s place et apporter des idées intéressantes à %s camarades" % ("des " + x[4:] if x.startswith("les ") else "du " + x[3:] if x.startswith("le ") else "de " + x, S, c.v("avoir"), c.poss("f"), c.poss("pl")),
    ]
    return F(r.choice(opts)())


NEU = [(neu_long, 1), (neu_ouverture, 3), (neu_fermeture, 2), (neu_eleve, 3), (neu_matiere, 4),
       (neu_compar, 2), (neu_concession, 2)]


# ---------------------------------------------------------------- pièges
def piege(c):
    r = c.r
    S = c.S()
    a = c.a(r.choice(["investi", "impliqué", "attentif", "concentré", "à l'aise", "autonome", "rigoureux", "appliqué", "motivé", "actif"]))
    n = r.choice(GAGNER)
    opts = [
        lambda: "%s %s de plus en plus %s" % (S, c.v("être"), a),
        lambda: "%s %s de plus en plus %s%s" % (S, c.v("sembler"), a, r.choice(["", " en classe", " à l'oral"])),
        lambda: "des résultats plus que satisfaisants",
        lambda: "un trimestre plus que satisfaisant",
        lambda: "%s %s l'un%s des élèves les plus %s de la classe" % (S, c.v("être"), "e" if c.g == "f" else "", pluriel(c.a(r.choice(["sérieux", "investi", "agréable", "travailleur", "rigoureux", "dynamique"])))) if c.p != 2 else "vous êtes l'un%s des élèves les plus %s du groupe" % ("e" if c.g == "f" else "", pluriel(c.a("sérieux"))),
        lambda: ("Poursuis tes efforts" if c.p == 1 else "Poursuivez vos efforts" if c.p == 2 else "il faut poursuivre les efforts engagés"),
        lambda: ("Continue ainsi" if c.p == 1 else "Continuez ainsi" if c.p == 2 else "il faut continuer ainsi"),
        lambda: "%s %s plus %s ce trimestre" % (S, c.v("être"), a),
        lambda: "%s %s nettement plus %s qu'au premier trimestre" % (S, c.v("être"), a),
        lambda: "%s %s en %s" % (S, c.v("gagner_pc"), n),
        lambda: "%s %s beaucoup gagné en %s ce trimestre" % (S, c.v("avoir"), n),
        lambda: "les devoirs sont plus approfondis",
        lambda: "les copies sont mieux présentées",
        lambda: "le travail personnel est plus régulier",
        lambda: "un trimestre plus abouti que le précédent",
        lambda: "%s %s en %s" % (S, c.v("progresser_pc"), r.choice(PROGRESSER)),
        lambda: "%s %s davantage depuis la rentrée" % (S, ("participe", "participes", "participez")[c.p]),
        lambda: "%s %s mieux les consignes ce trimestre" % (S, c.v("comprendre")),
        lambda: "%s %s plus d'efforts ce trimestre" % (S, c.v("fournir_pc")),
        lambda: "%s %s davantage %s ce trimestre" % (S, ("s'est", "t'es", "vous êtes")[c.p], c.pp("investi")),
        lambda: "%s %s mieux qu'au premier trimestre" % (S, c.se(("organise", "organises", "organisez")[c.p])),
        lambda: "je ne peux que %s à continuer" % c.obj("encourager"),
        lambda: "je ne peux que %s de ces résultats" % (("me", "me", "me")[c.p] + " réjouir"),
        lambda: "il ne reste qu'à confirmer ces progrès",
        lambda: "sans doute %s meilleur trimestre" % c.poss("m"),
        lambda: "c'est sans doute le trimestre le plus réussi",
        lambda: "de plus, la participation orale est riche",
        lambda: "en plus de bons résultats, l'attitude est exemplaire",
        lambda: "%s %s au moins 14 à chaque évaluation" % (S, ("a obtenu", "as obtenu", "avez obtenu")[c.p]),
        lambda: "bien mieux que le trimestre dernier",
        lambda: "toujours aussi %s et %s" % (c.a("sérieux"), c.a("agréable")),
        lambda: "le meilleur reste à venir",
        lambda: "%s %s la moyenne la plus haute du groupe" % (S, c.v("avoir")),
        lambda: "une moyenne de plus de 15",
        lambda: "le travail est de plus en plus soigné",
        lambda: "%s %s plus à l'aise à l'oral" % (S, ("se sent", "te sens", "vous sentez")[c.p]),
        lambda: "ensemble un peu juste",
        lambda: "des résultats un peu justes en %s" % c.mat,
        lambda: "plus de doute : les progrès sont là" if False else "les progrès sont plus nets en %s" % c.mat,
        lambda: "%s %s plus souvent la parole" % (S, c.v("prendre")),
        lambda: "les résultats sont meilleurs que l'an dernier",
        lambda: "moins de bavardages ce trimestre, c'est mieux",
        lambda: "le comportement est bien plus calme",
    ]
    return F(r.choice(opts)())


# ---------------------------------------------------------------- assemblage
def pick(r, lst):
    fs, ws = zip(*lst)
    return r.choices(fs, ws)[0]


TOK = re.compile(r"[a-zàâäçéèêëîïôöûùüÿœæ]+")
TYPOS = {"trimestre": ["trimestr", "trimetre", "trimestree"], "résultats": ["résulats", "resultats"],
         "ensemble": ["ensemle", "ensembl"], "satisfaisant": ["satisfaisnt", "satisfesant"],
         "classe": ["clase"], "élève": ["eleve", "élve"], "agréable": ["agreable", "agéable"],
         "très": ["tres", "trés"], "bonne": ["bone"], "encourageant": ["encourgeant", "encourageat"],
         "progrès": ["progres", "prgrès"], "à": ["a"], "être": ["etre"], "évaluations": ["evaluations"],
         "moyenne": ["moyene"], "félicitations": ["félicitation", "felicitations"],
         "participation": ["participaton"], "année": ["annee"], "leçons": ["lecons"],
         "sérieux": ["serieux"], "courage": ["courrage"], "l'oral": ["l'orale"], "bon": ["bonn"]}


def assemble(c, frags):
    r = c.r
    seps = []
    for i in range(len(frags) - 1):
        seps.append(r.choices([". ", ", ", " ; ", " ! ", ". ", ". "], [6, 2, 1, 0.4, 3, 3])[0])
    parts = []
    for i, (t, _, _) in enumerate(frags):
        if i == 0 or seps[i - 1] in (". ", " ! "):
            t = cap(t) if r.random() > 0.07 else t
        parts.append(t)
    s = parts[0]
    for sep, t in zip(seps, parts[1:]):
        if sep == ", " and r.random() < 0.15:
            sep = " , "
        s += sep + t
    fin = r.choices([".", "", " !", ".", "..", " ."], [70, 8, 6, 0, 2, 2])[0]
    s += fin
    if r.random() < 0.025:
        s = s.replace(". ", ".  ", 1)
    return s


def mot_count(s):
    return len(s.split())


def valide(phrase, nies, att):
    toks = TOK.findall(phrase.lower())
    lab = nies + att
    if len(set(lab)) != len(lab):
        return False
    if set(nies) & set(att):
        return False
    for w in lab:
        if w != w.lower() or toks.count(w) != 1:
            return False
        for t in toks:
            if t != w and len(t) >= 5 and len(w) >= 5 and t[:5] == w[:5]:
                return False
    return True


def typo(r, s, labels):
    toks = [m for m in re.finditer(r"[A-Za-zÀ-ÿœæ']+", s)]
    cands = [m for m in toks if m.group(0).lower() in TYPOS and m.group(0).lower() not in labels]
    if not cands:
        return s
    m = r.choice(cands)
    w = m.group(0)
    rep = r.choice(TYPOS[w.lower()])
    if w[0].isupper():
        rep = cap(rep)
    return s[:m.start()] + rep + s[m.end():]


def fabrique(r, cat):
    c = Ctx(r)
    core = []
    if cat == "attente":
        core = [pick(r, ATT)(c)]
        if r.random() < 0.12:
            core.append(pick(r, ATT)(c))
    elif cat == "negation":
        core = [pick(r, NEG)(c)]
        if r.random() < 0.08:
            core.append(pick(r, NEG)(c))
    elif cat == "attente+negation":
        core = [pick(r, NEG)(c), pick(r, ATT)(c)]
        r.shuffle(core)
    elif cat == "piege":
        core = [piege(c)]
        if r.random() < 0.25:
            p2 = piege(c)
            if p2[0] != core[0][0]:
                core.append(p2)
    # concession en tête d'une attente ou d'une négation
    if cat in ("attente", "negation") and r.random() < 0.15:
        t, n, a = core[0]
        pre = r.choice(["malgré de bonnes capacités, ", "même si les résultats sont corrects, ",
                        "bien que les résultats soient satisfaisants, ", "malgré des facilités, ",
                        "même si l'oral est intéressant, ", "malgré un potentiel réel, "])
        if re.match(r"(il|elle|tu|vous|votre|l'élève|E\d)", t):
            core[0] = (pre + t, n, a)
    nneu = r.choices([0, 1, 2, 3], [25, 40, 25, 10])[0]
    if cat == "neutre":
        nneu = r.choices([1, 2, 3, 4], [25, 40, 25, 10])[0]
    frags = list(core)
    for _ in range(nneu):
        fr = pick(r, NEU)(c)
        pos = r.choice(["deb", "fin", "fin"]) if frags else "fin"
        if fr[0] in [x[0] for x in frags]:
            continue
        if pos == "deb":
            frags.insert(0, fr)
        else:
            frags.append(fr)
    if len(frags) > 4:
        frags = frags[:4]
    # une ouverture toute faite va devant
    ouv = [f for f in frags if f[0] in OUVERTURES]
    if ouv:
        frags = ouv[:1] + [f for f in frags if f[0] not in OUVERTURES]
    nies = [w for f in frags for w in f[1]]
    att = [w for f in frags for w in f[2]]
    s = assemble(c, frags)
    if r.random() < 0.07:
        s = typo(r, s, set(nies + att))
    return s, nies, att


def genere():
    r = random.Random(GRAINE)
    vus = set()
    out = []
    for cat, n in CIBLES:
        k = 0
        essais = 0
        while k < n:
            essais += 1
            if essais > 200000:
                raise SystemExit("trop d'essais pour " + cat)
            s, nies, att = fabrique(r, cat)
            if not (4 <= mot_count(s) <= 60):
                continue
            if s in vus or not valide(s, nies, att):
                continue
            if cat == "attente" and (nies or not att):
                continue
            if cat == "negation" and (att or not nies):
                continue
            if cat == "attente+negation" and not (att and nies):
                continue
            if cat in ("neutre", "piege") and (att or nies):
                continue
            vus.add(s)
            out.append({"phrase": s, "nies": nies, "attendus": att, "cat": cat})
            k += 1
    r.shuffle(out)
    return out


def verifie(texte):
    data = json.loads(texte)
    if len(data) != TOTAL:
        raise SystemExit("nombre de phrases %d != %d" % (len(data), TOTAL))
    phr = [d["phrase"] for d in data]
    if len(set(phr)) != len(phr):
        raise SystemExit("doublon")
    for d in data:
        toks = TOK.findall(d["phrase"].lower())
        for w in d["nies"] + d["attendus"]:
            if w not in toks:
                raise SystemExit("mot absent : %r dans %r" % (w, d["phrase"]))
        if set(d["nies"]) & set(d["attendus"]):
            raise SystemExit("mot dans les deux listes : %r" % d["phrase"])
    return data


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I test_melange.py <sortie.json>")
    data = genere()
    texte = json.dumps(data, ensure_ascii=False, indent=1)
    verifie(texte)
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        fh.write(texte + "\n")
    with open(sys.argv[1], encoding="utf-8") as fh:
        data = verifie(fh.read())
    comptes = {}
    for d in data:
        comptes[d["cat"]] = comptes.get(d["cat"], 0) + 1
    for cat, _ in CIBLES:
        print("%s : %d" % (cat, comptes.get(cat, 0)))
    print("total : %d" % len(data))


if __name__ == "__main__":
    main()
