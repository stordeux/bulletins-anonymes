# -*- coding: utf-8 -*-
"""Jeu de test « exigeant » (évaluation finale seulement).

Appréciations de lycée général et technologique et de classes préparatoires,
au ton exigeant et nuancé : litotes, euphémismes, concessions, formules
d'attente (« il conviendrait de », « gagnerait à », « mérite d'être
consolidé »…), négations et éloges sincères.

Usage : python -I tests/generateurs-test/test_exigeant.py <sortie.json>

Écrit un tableau JSON d'objets {"phrase", "nies", "attendus", "cat"} :
2 500 phrases distinctes, déterministes (graine fixe), vérifiées.
Python standard uniquement.
"""
import json
import random
import re
import sys

GRAINE = 20261204
TOTAL = 2500
QUOTAS = [
    ("attente", 750),
    ("negation", 480),
    ("litote", 120),
    ("negation+attente", 150),
    ("piege", 650),
    ("eloge", 350),
]

VOY = "aeiouyàâäéèêëîïôöùûüœ"


def el(mot, w):
    """Élision : de/que/ne/le/la devant voyelle."""
    if w and w[0].lower() in VOY:
        return mot[:-1] + "'" + w
    return mot + " " + w


def cap(s):
    return s[0].upper() + s[1:]


def A(m, f=None, mp=None, fp=None):
    if f is None:
        f = m if m.endswith("e") else m + "e"
    if mp is None:
        mp = m if m[-1] in "sx" else m + "s"
    if fp is None:
        fp = f + "s"
    return (m, f, mp, fp)


def ag(a, g, pl=False):
    return a[(1 if g == "f" else 0) + (2 if pl else 0)]


# ---------------------------------------------------------------- lexique
DISC = ["mathématiques", "physique-chimie", "philosophie", "histoire-géographie",
        "sciences économiques et sociales", "lettres", "anglais", "espagnol",
        "allemand", "sciences de l'ingénieur", "informatique", "économie",
        "culture générale", "chimie", "mécanique", "biologie", "géopolitique",
        "littérature", "sciences physiques", "latin", "grec ancien", "droit",
        "spécialité mathématiques", "management"]

ADJ_P = [A("rigoureux", "rigoureuse"), A("attentif", "attentive"), A("investi"),
         A("impliqué"), A("concentré"), A("méthodique"), A("assidu"), A("autonome"),
         A("précis", "précise"), A("régulier", "régulière"), A("constant"),
         A("curieux", "curieuse"), A("persévérant"), A("appliqué"), A("organisé"),
         A("motivé"), A("réactif", "réactive"), A("ambitieux", "ambitieuse"),
         A("exigeant"), A("audacieux", "audacieuse"), A("soigneux", "soigneuse"),
         A("posé"), A("entreprenant"), A("combatif", "combative"),
         A("studieux", "studieuse"), A("vigilant"), A("opiniâtre"), A("endurant"),
         A("concis", "concise"), A("efficace"), A("volontaire"), A("rigoureux", "rigoureuse"),
         A("participatif", "participative"), A("ponctuel", "ponctuelle")]

ADJ_ELOGE = [A("rigoureux", "rigoureuse"), A("curieux", "curieuse"), A("brillant"),
             A("investi"), A("méthodique"), A("autonome"), A("enthousiaste"),
             A("persévérant"), A("lucide"), A("perspicace"), A("inventif", "inventive"),
             A("sérieux", "sérieuse"), A("solide"), A("constant"), A("engagé")]

ADJ_TROP = [A("superficiel", "superficielle"), A("scolaire"), A("timide"), A("dispersé"),
            A("bavard"), A("approximatif", "approximative"), A("hésitant"),
            A("discret", "discrète"), A("passif", "passive"), A("irrégulier", "irrégulière"),
            A("lent"), A("effacé"), A("confus", "confuse"), A("réservé"), A("prudent")]

ADJ_TROP_OBJ = [A("superficiel", "superficielle"), A("scolaire"), A("descriptif", "descriptive"),
                A("approximatif", "approximative"), A("confus", "confuse"), A("allusif", "allusive"),
                A("linéaire"), A("rapide"), A("mécanique"), A("fragile"), A("général", "générale", "généraux")]

# noms de qualités (genre)
QN = {"rigueur": "f", "méthode": "f", "régularité": "f", "constance": "f",
      "précision": "f", "clarté": "f", "concision": "f", "profondeur": "f",
      "autonomie": "f", "curiosité": "f", "ambition": "f", "persévérance": "f",
      "assiduité": "f", "implication": "f", "investissement": "m", "finesse": "f",
      "recul": "m", "maturité": "f", "aisance": "f", "efficacité": "f",
      "organisation": "f", "exigence": "f", "initiative": "f", "audace": "f",
      "attention": "f", "concentration": "f", "application": "f", "soin": "m",
      "ténacité": "f", "lucidité": "f", "assurance": "f", "réactivité": "f",
      "discernement": "m", "engagement": "m", "sérieux": "m"}
GAGNER_EN = ["clarté", "concision", "rigueur", "précision", "profondeur", "autonomie",
             "aisance", "efficacité", "maturité", "assurance", "finesse", "régularité",
             "méthode", "recul", "organisation", "lucidité", "réactivité", "discernement",
             "constance", "sérieux", "assiduité"]
PLUS_DE = ["rigueur", "méthode", "régularité", "constance", "précision", "implication",
           "investissement", "autonomie", "curiosité", "ambition", "assiduité",
           "concentration", "attention", "soin", "recul", "finesse", "concision",
           "clarté", "engagement", "sérieux", "initiative", "participation", "lectures",
           "entraînement", "audace", "exigence", "persévérance", "profondeur"]
AUCUN = {"intérêt": "m", "curiosité": "f", "motivation": "f", "implication": "f",
         "investissement": "m", "envie": "f", "volonté": "f", "initiative": "f",
         "enthousiasme": "m", "ambition": "f", "engagement": "m", "rigueur": "f"}
ELOGE_NF = ["rigueur", "finesse", "maturité", "curiosité", "constance", "lucidité",
            "aisance", "clarté", "précision", "exigence", "persévérance", "régularité"]
ELOGE_NM = ["investissement", "engagement", "sérieux", "recul", "discernement", "soin"]

# objets de travail : (nom, genre, pluriel)
OBJ = [("analyse", "f", 0), ("argumentation", "f", 0), ("raisonnement", "m", 0),
       ("rédaction", "f", 0), ("démonstration", "f", 0), ("commentaire", "m", 0),
       ("synthèse", "f", 0), ("problématique", "f", 0), ("méthodologie", "f", 0),
       ("réflexion", "f", 0), ("vocabulaire", "m", 0), ("argumentaire", "m", 0),
       ("plan", "m", 0), ("connaissances", "f", 1), ("bases", "f", 1), ("acquis", "m", 1),
       ("dissertation", "f", 0), ("interprétation", "f", 0), ("conclusion", "f", 0),
       ("introduction", "f", 0), ("démarche", "f", 0), ("propos", "m", 0),
       ("expression", "f", 0), ("syntaxe", "f", 0), ("calcul", "m", 0),
       ("méthodes", "f", 1), ("notions", "f", 1), ("compétences", "f", 1),
       ("exposé", "m", 0), ("explication", "f", 0), ("modélisation", "f", 0),
       ("traduction", "f", 0), ("problématisation", "f", 0), ("exemples", "m", 1),
       ("références", "f", 1), ("justifications", "f", 1)]


def defart(o):
    n, g, pl = o
    if pl:
        return "les " + n
    return el("le" if g == "m" else "la", n)


def indef(o):
    n, g, pl = o
    return ("des " if pl else ("un " if g == "m" else "une ")) + n


PART_PAS = [A("approfondi"), A("consolidé"), A("structuré"), A("étayé"), A("travaillé"),
            A("développé"), A("nuancé"), A("argumenté"), A("justifié"), A("fouillé"),
            A("rigoureux", "rigoureuse"), A("précis", "précise"), A("maîtrisé"), A("explicité")]
PART_LOIN = [A("maîtrisé"), A("consolidé"), A("abouti"), A("structuré"), A("assimilé"),
             A("satisfaisant"), A("convaincant"), A("rigoureux", "rigoureuse"), A("solide"),
             A("stabilisé")]
VERB_A = ["approfondir", "consolider", "retravailler", "étoffer", "enrichir", "structurer",
          "affiner", "préciser"]
PART_MERITE = [A("consolidé"), A("approfondi"), A("étoffé"), A("retravaillé"), A("enrichi"),
               A("affiné"), A("précisé"), A("nuancé")]
ADJ_OBJ = [A("fouillé"), A("nuancé"), A("structuré"), A("précis", "précise"),
           A("concis", "concise"), A("rigoureux", "rigoureuse"),
           A("personnel", "personnelle"), A("approfondi"), A("clair"), A("soigné"),
           A("développé"), A("étayé"), A("explicite"), A("synthétique")]
ADJ_TRAVAIL = ["régulier", "approfondi", "soigné", "rigoureux", "personnel", "constant",
               "autonome", "méthodique", "assidu", "fouillé", "ambitieux"]
VERBS_INF = [("approfondir", "approfondir"), ("s'investir", "investir"),
             ("s'impliquer", "impliquer"), ("participer", "participer"),
             ("s'exercer", "exercer"), ("s'entraîner", "entraîner"),
             ("travailler", "travailler"), ("réviser", "réviser"), ("lire", "lire"),
             ("argumenter", "argumenter"), ("nuancer", "nuancer"),
             ("développer", "développer"), ("expliciter", "expliciter"),
             ("justifier", "justifier"), ("s'engager", "engager"),
             ("intervenir", "intervenir"), ("questionner", "questionner"),
             ("problématiser", "problématiser")]
VERBS_CONJ = [("participe", "participe"), ("travaille", "travaille"), ("révise", "révise"),
              ("s'investit", "investit"), ("s'implique", "implique"),
              ("approfondit", "approfondit"), ("lit", "lit"), ("s'exerce", "exerce"),
              ("s'entraîne", "entraîne"), ("intervient", "intervient"),
              ("s'engage", "engage"), ("argumente", "argumente")]
LITOTE_OBJ = [A("inintéressant"), A("maladroit"), A("négligeable"), A("mauvais", "mauvaise"),
              A("inexact"), A("infondé"), A("inutile"), A("dénué")]
LITOTE_OBJ = LITOTE_OBJ[:-1]  # « dénué » appellerait un complément : écarté
GOALS = ["viser une classe préparatoire exigeante", "aborder sereinement les concours",
         "réussir les épreuves terminales", "consolider ces résultats",
         "progresser durablement", "prétendre à une poursuite d'études sélective",
         "tenir le rythme de la classe préparatoire", "préparer les oraux de fin d'année"]


def ctx(r):
    return r.choice(["", "", "", " en classe", " à l'oral", " en " + r.choice(DISC),
                     " en " + r.choice(DISC), " lors des évaluations", " en travaux dirigés",
                     " au quotidien", " dans ses rédactions", " pendant les séances"])


class Sujet:
    def __init__(self, r):
        self.r = r
        self.code = "E%d" % r.randint(1, 400)
        self.g = r.choice("mf")
        self.intro = False

    def _code(self):
        if not self.intro or self.r.random() < 0.25:
            self.intro = True
            return True
        return False

    def st(self):
        return self.code if self._code() else ("Il" if self.g == "m" else "Elle")

    def qu(self):
        return "que " + self.code if self._code() else ("qu'il" if self.g == "m" else "qu'elle")


# ---------------------------------------------------------------- attentes
def a_attends(r, S):
    n = r.choice(PLUS_DE)
    p = r.choice(["davantage", "plus"])
    t = r.choice([f"J'attends {p} {el('de', n)} de sa part{ctx(r)}.",
                  f"J'attends désormais {p} {el('de', n)}{ctx(r)}.",
                  f"Les professeurs attendent {p} {el('de', n)}{ctx(r)}.",
                  f"L'équipe pédagogique attend {p} {el('de', n)}{ctx(r)}.",
                  f"Nous attendons {p} {el('de', n)} pour la suite de l'année."])
    return t, [], [n]


def a_souhaitable(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    intro = r.choice(["Il serait souhaitable", "Il serait bon", "Il faudrait",
                      "Il conviendrait", "Il est souhaitable", "Il importe désormais",
                      "Il serait judicieux"])
    v = r.choice(["soit plus", "se montre plus", "soit désormais plus", "devienne plus"])
    return f"{intro} {S.qu()} {v} {a}{ctx(r)}.", [], [a]


def a_conviendrait(r, S):
    v, lab = r.choice(VERBS_INF)
    if r.random() < 0.6:
        intro = r.choice(["Il conviendrait", "Il serait souhaitable", "Il serait utile",
                          "Il serait judicieux", "Il lui appartient"])
        t = f"{intro} {el('de', v)} davantage{ctx(r)}."
    else:
        intro = r.choice(["Il faudrait", "Il lui faudrait", "Il faudra", S.st() + " doit",
                          S.st() + " devra", S.st() + " doit désormais"])
        t = f"{intro} {v} davantage{ctx(r)}."
    return t, [], [lab]


def a_gagnerait(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    v = r.choice(["gagnerait à être plus", "gagnerait à se montrer plus",
                  "aurait tout intérêt à être plus", "gagnerait à devenir plus"])
    return f"{S.st()} {v} {a}{ctx(r)}.", [], [a]


def a_gagner_en(r, S):
    n = r.choice(GAGNER_EN)
    k = r.random()
    if k < 0.55:
        v = r.choice(["doit gagner", "doit encore gagner", "devra gagner",
                      "doit désormais gagner", "doit impérativement gagner"])
        t = f"{S.st()} {v} en {n}{ctx(r)}."
    elif k < 0.8:
        t = f"Il {r.choice(['lui faut', 'lui faudra', 'lui faudrait'])} gagner en {n}{ctx(r)}."
    else:
        o = r.choice([x for x in OBJ if not x[2]])
        t = f"{cap(defart(o))} doit gagner en {n}."
    return t, [], [n]


def a_obj_a(r, S):
    o = r.choice(OBJ)
    est = "sont" if o[2] else "est"
    enc = r.choice(["", "encore ", "nettement "])
    v = r.choice(VERB_A)
    if r.random() < 0.4:
        t = f"En {r.choice(DISC)}, {defart(o)} {est} {enc}à {v}."
    else:
        t = f"{cap(defart(o))} {est} {enc}à {v}{r.choice(['', ' pour la suite', ' en vue des concours', ' avant les épreuves'])}."
    return t, [], [o[0]]


def a_obj_merite(r, S):
    o = r.choice(OBJ)
    m = r.choice(["mérite", "mériterait"])
    if o[2]:
        m = "méritent" if m == "mérite" else "mériteraient"
    p = ag(r.choice(PART_MERITE), o[1], o[2])
    pre = r.choice(["", "En " + r.choice(DISC) + ", "])
    t = (pre + defart(o) if pre else cap(defart(o))) + f" {m} d'être {p}."
    return t, [], [o[0]]


def a_obj_indef(r, S):
    o = r.choice(OBJ)
    v = r.choice(VERB_A)
    return f"{cap(indef(o))} encore à {v} en {r.choice(DISC)}.", [], [o[0]]


def a_fournir(r, S):
    e = r.choice(["efforts", "travail", "investissement", "entraînement", "rigueur", "exercices"])
    p = r.choice(["davantage", "plus"])
    v = r.choice(["doit fournir", "devra fournir", "doit consentir", "devra consentir"])
    if e not in ("efforts", "investissement") and "consentir" in v:
        v = "doit fournir"
    return f"{S.st()} {v} {p} {el('de', e)}{ctx(r)}.", [], [e]


def a_faudrait_dans(r, S):
    n = r.choice(PLUS_DE[:20])
    o = r.choice(OBJ)
    p = r.choice(["davantage", "plus"])
    return f"Il {r.choice(['faudrait', 'faudra'])} {p} {el('de', n)} dans {defart(o)}.", [], [n]


def a_bienvenu(r, S):
    n = r.choice([x for x in PLUS_DE if x in QN])
    p = r.choice(["Davantage", "Plus"])
    adj = r.choice([A("bienvenu"), A("appréciable"), A("souhaitable"), A("nécessaire"),
                    A("indispensable")])
    return f"{p} {el('de', n)} serait {ag(adj, QN[n])}{ctx(r)}.", [], [n]


def a_obj_plus(r, S):
    o = r.choice(OBJ)
    v = r.choice(["gagnerait", "devrait"]) + ("nt" if o[2] else "")
    v = v.replace("gagneraitnt", "gagneraient").replace("devraitnt", "devraient")
    a = ag(r.choice(ADJ_OBJ), o[1], o[2])
    return f"{cap(defart(o))} {v} {'à être' if v.startswith('gagner') else 'être'} plus {a}.", [], [a]


def a_travail_plus(r, S):
    a = r.choice(ADJ_TRAVAIL)
    t = r.choice([f"J'attends un travail plus {a}{ctx(r)}.",
                  f"Un travail plus {a} est désormais attendu{ctx(r)}.",
                  f"On attend un travail plus {a} pour la suite de l'année."])
    return t, [], [a]


def a_apprendre(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    v = r.choice(["doit apprendre à être", "doit s'efforcer d'être", "doit veiller à être",
                  "doit chercher à être", "devra s'attacher à être"])
    return f"{S.st()} {v} plus {a}{ctx(r)}.", [], [a]


def a_faudra_pour(r, S):
    n = r.choice(PLUS_DE)
    p = r.choice(["davantage", "plus"])
    return f"Il faudra {p} {el('de', n)} pour {r.choice(GOALS)}.", [], [n]


def a_preuve_plus(r, S):
    n = r.choice([x for x in PLUS_DE if x in QN])
    intro = r.choice(["Il serait souhaitable", "Il faudrait", "Il conviendrait"])
    return f"{intro} {S.qu()} fasse preuve de plus {el('de', n)}{ctx(r)}.", [], [n]


A_FR = [a_attends, a_souhaitable, a_conviendrait, a_gagnerait, a_gagner_en, a_obj_a,
        a_obj_merite, a_obj_indef, a_fournir, a_faudrait_dans, a_bienvenu, a_obj_plus,
        a_travail_plus, a_apprendre, a_faudra_pour, a_preuve_plus]


# ---------------------------------------------------------------- négations
def ne(v):
    return el("ne", v)


def n_pas_adj(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    v = r.choice(["n'est pas", "ne se montre pas", "ne paraît pas", "n'est toujours pas"])
    m = r.choice(["assez ", "suffisamment ", ""])
    return f"{S.st()} {v} {m}{a}{ctx(r)}.", [a], []


def n_manque(r, S):
    n = r.choice(list(QN))
    if r.random() < 0.7:
        m = r.choice(["", "encore ", "cruellement ", "singulièrement ", "nettement ", "toujours "])
        t = f"{S.st()} manque {m}{el('de', n)}{ctx(r)}."
    else:
        o = r.choice(OBJ)
        t = f"{cap(defart(o))} {'manquent' if o[2] else 'manque'} {el('de', n)}."
    return t, [n], []


def n_preuve_manque(r, S):
    n = r.choice(list(QN))
    k = r.random()
    if k < 0.6:
        q = r.choice([" préjudiciable", " regrettable", " dommageable", " persistant",
                      " qui pénalise ses résultats", " qui freine ses progrès"])
        t = f"{S.st()} fait preuve d'un manque {el('de', n)}{q}{ctx(r)}."
    else:
        t = f"{r.choice(['On regrettera', 'On déplore', 'Je regrette'])} un manque {el('de', n)}{ctx(r)}."
    return t, [n], []


def n_aucun(r, S):
    n = r.choice(list(AUCUN))
    det = "aucun" if AUCUN[n] == "m" else "aucune"
    v = r.choice(["ne montre", "ne manifeste", "ne témoigne d'", "ne laisse paraître"])
    if v.endswith("'"):
        t = f"{S.st()} {v}{det} {n}{ctx(r)}."
    else:
        t = f"{S.st()} {v} {det} {n}{ctx(r)}."
    return t, [n], []


def n_efforts(r, S):
    k = r.choice([("ne fait pas d'efforts", "efforts"), ("ne fournit aucun effort", "effort"),
                  ("ne fait aucun effort", "effort"), ("ne consent aucun effort", "effort")])
    return f"{S.st()} {k[0]}{ctx(r)}.", [k[1]], []


def n_ni(r, S):
    n1, n2 = r.sample(list(QN), 2)
    if r.random() < 0.5:
        t = f"{S.st()} ne montre ni {n1} ni {n2}{ctx(r)}."
    else:
        t = f"{S.st()} ne fait preuve ni {el('de', n1)} ni {el('de', n2)}{ctx(r)}."
    return t, [n1, n2], []


def n_obj_pas(r, S):
    o = r.choice(OBJ)
    v = "ne sont pas" if o[2] else "n'est pas"
    p = ag(r.choice(PART_PAS), o[1], o[2])
    m = r.choice(["suffisamment ", "assez ", ""])
    pre = r.choice(["", "", "En " + r.choice(DISC) + ", "])
    t = (pre + defart(o) if pre else cap(defart(o))) + f" {v} {m}{p}."
    return t, [p], []


def n_loin(r, S):
    o = r.choice(OBJ)
    v = r.choice(["sont", "restent", "demeurent"]) if o[2] else r.choice(["est", "reste", "demeure"])
    p = ag(r.choice(PART_LOIN), o[1], o[2])
    return f"{cap(defart(o))} {v} loin d'être {p}.", [p], []


def n_peu(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    v = r.choice(["est", "se montre", "reste", "paraît", "demeure"])
    return f"{S.st()} {v} peu {a}{ctx(r)}.", [a], []


def n_saurait(r, S):
    if r.random() < 0.7:
        intro = r.choice(["Ce niveau", "Un tel investissement", "Une simple reprise du cours",
                          "Ce travail de surface", "La seule bonne volonté",
                          "Une préparation aussi sommaire", "Un apprentissage aussi mécanique",
                          "Cette régularité de façade"])
        g = r.choice(["", " pour " + r.choice(GOALS)])
        return f"{intro} ne saurait suffire{g}.", ["suffire"], []
    o = r.choice(["ces résultats", "ce niveau", "ces bases", "une moyenne honorable"])
    return f"{S.st()} ne saurait se contenter de {o}.", ["contenter"], []


def n_hesitez(r, S):
    k = r.random()
    if k < 0.4:
        inv = r.choice(["solliciter vos professeurs", "poser des questions", "prendre la parole",
                        "reprendre les exercices corrigés", "venir aux séances de soutien",
                        "consulter les ressources proposées", "proposer vos pistes de réflexion"])
        return f"N'hésitez pas à {inv}{ctx(r)}.", ["hésitez"], []
    inv = r.choice(["solliciter ses professeurs", "poser des questions", "prendre la parole",
                    "reprendre les exercices corrigés", "venir aux séances de soutien",
                    "proposer ses pistes de réflexion"])
    if k < 0.7:
        return f"{cap(S.qu())} n'hésite pas à {inv}{ctx(r)}.", ["hésite"], []
    return f"Il ne faut pas hésiter à {inv}{ctx(r)}.", ["hésiter"], []


def n_sans(r, S):
    d, lab = r.choice([("se laisser distraire", "distraire"), ("se décourager", "décourager"),
                       ("se disperser", "disperser"), ("se relâcher", "relâcher"),
                       ("jamais se décourager", "décourager"), ("faiblir", "faiblir"),
                       ("jamais faiblir", "faiblir")])
    v = r.choice(["travaille avec sérieux", "avance avec méthode", "progresse avec régularité",
                  "mène son travail avec constance", "s'investit pleinement",
                  "poursuit ses efforts", "travaille avec application"])
    return f"{S.st()} {v}{ctx(r)}, sans {d}.", [lab], []


def n_peur(r, S):
    inf = r.choice(["prendre la parole", "se tromper", "proposer des pistes",
                    "s'exprimer en classe", "oser des hypothèses", "affronter les exercices difficiles"])
    if r.random() < 0.5:
        return f"Il ne faut pas avoir peur de {inf}.", ["peur"], []
    return f"{S.st()} ne doit pas avoir peur de {inf}.", ["peur"], []


def n_verb(r, S):
    v, lab = r.choice(VERBS_CONJ)
    m = r.choice(["pas assez", "pas suffisamment", "guère", "pas", "plus", "jamais"])
    c = ctx(r)
    if m in ("pas", "plus") and not c:
        c = " en classe"
    return f"{S.st()} {ne(v)} {m}{c}.", [lab], []


def n_difficulte(r, S):
    if r.random() < 0.5:
        return f"{S.st()} ne rencontre aucune difficulté{ctx(r)}.", ["difficulté"], []
    return f"Aucune difficulté à signaler en {r.choice(DISC)}.", ["difficulté"], []


def n_rien(r, S):
    s = r.choice([" : la vigilance reste de mise", " pour la suite de l'année",
                  ", la vigilance s'impose", " à ce stade de l'année"])
    return f"Rien n'est encore acquis{s}.", ["acquis"], []


def n_pas_part(r, S):
    p, o = r.choice([("appris", "ses leçons"), ("rendu", "le dernier dossier"),
                     ("préparé", "l'exposé prévu"), ("relu", "sa copie"),
                     ("révisé", "le dernier chapitre"), ("remis", "le travail demandé"),
                     ("approfondi", "les notions du chapitre")])
    a = r.choice(["n'a pas", "n'a manifestement pas", "n'a visiblement pas"])
    return f"{S.st()} {a} {p} {o}.", [p], []


def n_absence(r, S):
    n = r.choice(list(QN))
    if r.random() < 0.5:
        return f"L'absence {el('de', n)} pénalise ses résultats{ctx(r)}.", [n], []
    return f"{S.st()} souffre d'une absence {el('de', n)}{ctx(r)}.", [n], []


def n_ne_se(r, S):
    v, lab = r.choice([("ne se disperse pas", "disperse"), ("ne se décourage pas", "décourage"),
                       ("ne relâche pas ses efforts", "relâche"),
                       ("ne néglige pas l'écrit", "néglige"),
                       ("ne se repose pas sur ses acquis", "repose")])
    intro = r.choice(["Il serait souhaitable", "Il importe", "Il faudrait veiller à ce"])
    return f"{intro} {S.qu()} {v}{ctx(r)}.", [lab], []


N_FR = [n_pas_adj, n_manque, n_preuve_manque, n_aucun, n_efforts, n_ni, n_obj_pas, n_loin,
        n_peu, n_saurait, n_hesitez, n_sans, n_peur, n_verb, n_difficulte, n_rien,
        n_pas_part, n_absence, n_ne_se]


# ---------------------------------------------------------------- litotes
CONT = [", mais l'ensemble demeure inégal", ", même si la forme reste perfectible",
        " et témoigne d'un réel engagement", " et laisse entrevoir de belles qualités",
        ", loin s'en faut", "", ""]
CONT = [c for c in CONT if "loin" not in c]


def l_obj(r, S):
    o = r.choice(OBJ)
    v = "ne sont pas" if o[2] else "n'est pas"
    a = ag(r.choice(LITOTE_OBJ), o[1], o[2])
    pre = r.choice(["", "", "En " + r.choice(DISC) + ", "])
    t = (pre + defart(o) if pre else cap(defart(o))) + f" {v} {a}{r.choice(CONT)}."
    return t, [a], []


def l_pers(r, S):
    a = ag(r.choice([A("maladroit"), A("malhabile"), A("désagréable")]), S.g)
    c = r.choice([" à l'oral", " dans l'exercice de la dissertation", " face aux problèmes ouverts",
                  " en " + r.choice(DISC), " dans la conduite d'un raisonnement"])
    return f"{S.st()} n'est pas {a}{c}{r.choice(CONT)}.", [a], []


def l_trimestre(r, S):
    t, lab = r.choice([("Ce n'est pas un mauvais trimestre", "mauvais"),
                       ("Ce trimestre n'est pas décevant", "décevant"),
                       ("Le bilan n'est pas négligeable", "négligeable"),
                       ("Les résultats ne sont pas mauvais", "mauvais"),
                       ("Ce n'est pas un trimestre médiocre", "médiocre"),
                       ("Le parcours de ce trimestre n'est pas indigne", "indigne"),
                       ("Ces résultats ne sont pas déshonorants", "déshonorants")])
    return f"{t}{r.choice(CONT)}.", [lab], []


def l_demerite(r, S):
    v, lab = r.choice([("n'a pas démérité", "démérité"), ("n'a jamais démérité", "démérité"),
                       ("ne démérite pas", "démérite"), ("ne ménage pas sa peine", "ménage"),
                       ("n'a pas ménagé sa peine", "ménagé"), ("ne compte pas ses heures", "compte"),
                       ("ne recule pas devant la difficulté", "recule")])
    return f"{S.st()} {v}{ctx(r)}{r.choice(CONT)}.", [lab], []


L_FR = [l_obj, l_pers, l_trimestre, l_demerite]


# ---------------------------------------------------------------- pièges (rien à étiqueter)
def p_de_plus_en_plus(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    return f"{S.st()} se montre de plus en plus {a}{ctx(r)}.", [], []


def p_plus_que(r, S):
    a = r.choice([A("satisfaisant"), A("honorable"), A("encourageant"), A("convaincant")])
    if r.random() < 0.5:
        return f"Un trimestre plus {el('que', ag(a, 'm'))}{ctx(r)}.", [], []
    o = r.choice(OBJ)
    return f"{cap(defart(o))} {'sont' if o[2] else 'est'} plus {el('que', ag(a, o[1], o[2]))}.", [], []


def p_superlatif(r, S):
    o = r.choice([x for x in OBJ if not x[2]])
    art = el("le" if o[1] == "m" else "la", o[0])
    a = ag(r.choice([A("abouti"), A("convaincant"), A("rigoureux", "rigoureuse"), A("solide"),
                     A("personnel", "personnelle")]), o[1])
    lp = "le plus" if o[1] == "m" else "la plus"
    return f"C'est {art} {lp} {a} {r.choice(['du groupe', 'de la classe', 'de la promotion'])}.", [], []


def p_eleve_plus(r, S):
    a = ag(r.choice(ADJ_ELOGE), S.g)
    lp = "l'élève le plus" if S.g == "m" else "l'élève la plus"
    return f"{S.st()} est sans doute {lp} {a} du groupe.", [], []


def p_poursuivez(r, S):
    return r.choice(["Poursuivez ainsi.", "Poursuivez dans cette voie.", "Continuez ainsi.",
                     "Poursuivez sur cette lancée.", "Bon courage pour la suite."]), [], []


def p_progres(r, S):
    a = ag(r.choice(ADJ_P), S.g)
    q = r.choice(["ce trimestre", "que par le passé", "qu'au trimestre précédent",
                  "depuis la rentrée"])
    return f"{S.st()} est plus {a} {q}.", [], []


def p_a_gagne(r, S):
    n = r.choice(GAGNER_EN)
    if r.random() < 0.6:
        v = r.choice(["a gagné", "a nettement gagné", "a su gagner", "a sensiblement gagné"])
        return f"{S.st()} {v} en {n}{ctx(r)}.", [], []
    o = r.choice([x for x in OBJ if not x[2]])
    return f"{cap(defart(o))} a gagné en {n}.", [], []


def p_encore_trop(r, S):
    if r.random() < 0.6:
        a = ag(r.choice(ADJ_TROP), S.g)
        return f"{S.st()} {r.choice(['reste', 'demeure', 'est'])} encore trop {a}{ctx(r)}.", [], []
    o = r.choice(OBJ)
    a = ag(r.choice(ADJ_TROP_OBJ), o[1], o[2])
    v = ("restent" if o[2] else "reste")
    return f"{cap(defart(o))} {v} encore trop {a}.", [], []


def p_encourager(r, S):
    return r.choice(["Je ne peux que l'encourager à poursuivre dans cette voie.",
                     "Je ne peux que vous encourager à persévérer.",
                     "Je ne peux que l'encourager à maintenir cet investissement.",
                     "Nous ne pouvons que saluer ce parcours remarquable.",
                     "On ne peut que se réjouir de cette belle évolution."]), [], []


def p_un_peu_juste(r, S):
    return r.choice([f"Un trimestre un peu juste{ctx(r)}.",
                     f"Des résultats un peu justes en {r.choice(DISC)}.",
                     "Le bilan est un peu juste au regard des capacités.",
                     f"Une moyenne un peu juste en {r.choice(DISC)}, malgré une réelle bonne volonté."]), [], []


def p_ne_que(r, S):
    return f"{S.st()} ne travaille que {r.choice(['par à-coups', 'la veille des évaluations', 'dans les matières qui lui plaisent'])}.", [], []


def p_en_deca(r, S):
    q = r.choice(["du potentiel", "des attentes", "de ses capacités réelles",
                  "de ce que laissait espérer le début d'année"])
    return f"Les résultats {r.choice(['restent', 'demeurent'])} en deçà {q}{ctx(r)}.", [], []


def p_regrettera(r, S):
    x = r.choice(["quelques maladresses d'expression", "quelques imprécisions",
                  "certaines approximations", "des bavardages ponctuels",
                  "une copie rendue dans la précipitation", "quelques absences de vigilance"])
    x = x if "absences" not in x else "quelques inattentions"
    return f"{r.choice(['On regrettera', 'On regrette', 'Je regrette'])} {x}{ctx(r)}.", [], []


def p_maintenir(r, S):
    return r.choice(["Il conviendrait de maintenir cet investissement.",
                     "Il serait souhaitable que cette dynamique se poursuive.",
                     f"Il conviendrait de conserver cette régularité en {r.choice(DISC)}.",
                     "Il importe de préserver cet élan jusqu'aux épreuves.",
                     f"Il faudra confirmer ces bons résultats en {r.choice(DISC)}."]), [], []


def p_constat_progres(r, S):
    n = r.choice(GAGNER_EN)
    if r.random() < 0.5:
        return f"Des progrès sensibles en {r.choice(DISC)}, qui témoignent d'un travail plus soutenu.", [], []
    return f"{S.st()} montre davantage {el('de', n)} qu'au trimestre précédent.", [], []


def p_concession(r, S):
    d = r.choice(DISC)
    return r.choice([f"Malgré quelques fragilités en {d}, l'ensemble demeure solide.",
                     "Si l'oral reste discret, l'écrit témoigne d'une réelle finesse.",
                     "Bien que l'investissement soit réel, les résultats demeurent fragiles.",
                     f"Certes inégal en {d}, le trimestre reste globalement encourageant.",
                     "Quelques hésitations subsistent, mais la progression est nette.",
                     "Le travail est sérieux, quoique parfois un peu scolaire.",
                     f"En dépit d'un début difficile en {d}, la fin du trimestre est prometteuse."]), [], []


def p_tendance(r, S):
    v = r.choice(["se disperser", "bavarder", "se précipiter", "survoler les sujets",
                  "réciter le cours", "délaisser l'oral"])
    return f"{S.st()} a encore trop tendance à {v}{ctx(r)}.", [], []


P_FR = [p_de_plus_en_plus, p_plus_que, p_superlatif, p_eleve_plus, p_poursuivez, p_progres,
        p_a_gagne, p_encore_trop, p_encourager, p_un_peu_juste, p_ne_que, p_en_deca,
        p_regrettera, p_maintenir, p_constat_progres, p_concession, p_tendance]


# ---------------------------------------------------------------- éloges
def e_excellent(r, S):
    a = r.choice(["Excellent trimestre", "Très bon trimestre", "Remarquable trimestre",
                  "Trimestre brillant", "Superbe trimestre"])
    c = r.choice(["", ", mené avec constance", ", à tous égards", ", fruit d'un travail exigeant",
                  ", dans toutes les disciplines"])
    return f"{a}{c}.", [], []


def e_preuve(r, S):
    if r.random() < 0.65:
        n = r.choice(ELOGE_NF)
        a = r.choice(["remarquable", "exemplaire", "réjouissante", "constante", "admirable"])
        return f"{S.st()} fait preuve d'une {n} {a}{ctx(r)}.", [], []
    n = r.choice(ELOGE_NM)
    a = r.choice(["remarquable", "exemplaire", "constant", "admirable"])
    return f"{S.st()} fait preuve d'un {n} {a}{ctx(r)}.", [], []


def e_travail(r, S):
    n = r.choice(ELOGE_NF)
    n2, n3 = r.sample(["méthode", "constance", "rigueur", "soin", "finesse", "conviction", "sérieux"], 2)
    return f"Un travail d'une grande {n}, mené avec {n2} et {n3}.", [], []


def e_felicitations(r, S):
    return f"Félicitations pour ce trimestre {r.choice(['remarquable', 'brillant', 'exemplaire', 'très réussi'])}.", [], []


def e_adjs(r, S):
    a1, a2 = r.sample(ADJ_ELOGE, 2)
    c = r.choice(["c'est un plaisir de travailler avec un tel élément",
                  "le travail est d'une grande qualité", "les résultats sont à la hauteur",
                  "la progression est continue et méritée"])
    return f"{S.st()} est {ag(a1, S.g)} et {ag(a2, S.g)} : {c}.", [], []


def e_copie(r, S):
    return r.choice(["Une copie brillante, servie par une expression élégante.",
                     "Des résultats solides, fruit d'un travail régulier et réfléchi.",
                     "Belle réussite, pleinement méritée.",
                     "Un parcours exemplaire, qui force le respect.",
                     "Une réflexion mûre et personnelle, servie par une langue précise.",
                     "Des analyses fines et une culture solide : un excellent ensemble.",
                     "Une maîtrise impressionnante des méthodes de la discipline."]), [], []


def e_moteur(r, S):
    return f"{S.st()} est un élément moteur du groupe en {r.choice(DISC)}.", [], []


def e_investit(r, S):
    v = r.choice(["s'investit avec enthousiasme", "travaille avec rigueur",
                  "participe avec pertinence", "s'engage pleinement"])
    return f"{S.st()} {v} et obtient d'excellents résultats{ctx(r)}.", [], []


def e_qualites(r, S):
    q = r.choice(["d'analyse", "de synthèse", "d'expression", "de raisonnement", "d'argumentation"])
    return f"Un trimestre très réussi, qui confirme de réelles qualités {q}.", [], []


E_FR = [e_excellent, e_preuve, e_travail, e_felicitations, e_adjs, e_copie, e_moteur,
        e_investit, e_qualites]

KIND = {}
for f in A_FR:
    KIND[f] = "A"
for f in N_FR:
    KIND[f] = "N"
for f in L_FR:
    KIND[f] = "L"
for f in P_FR:
    KIND[f] = "P"
for f in E_FR:
    KIND[f] = "E"

INTERDITS = {"falloir", "faut", "faudrait", "faudra", "devoir", "doit", "devra", "devrait",
             "pouvoir", "peut", "savoir", "saurait", "laisser", "laisse", "faire", "fait",
             "aller", "vouloir", "être", "est", "avoir", "a", "plus", "davantage", "mieux",
             "moins", "assez", "très", "toujours", "encore", "beaucoup", "suffisamment",
             "trop", "aucun", "aucune", "rien", "personne", "pas", "ne", "ni", "sans", "peu"}


def jetons(phrase):
    return re.findall(r"[a-zàâäçéèêëîïôöùûüÿœæ0-9]+", phrase.lower())


def categorie(nies, att, kinds):
    if nies and att:
        return "negation+attente"
    if att:
        return "attente"
    if nies:
        return "negation" if "N" in kinds else "litote"
    return "piege" if "P" in kinds else "eloge"


def compose(r, cat):
    fill = P_FR + E_FR
    if cat == "attente":
        main = [r.choice(A_FR)]
    elif cat == "negation":
        main = [r.choice(N_FR)]
    elif cat == "litote":
        main = [r.choice(L_FR)]
    elif cat == "negation+attente":
        main = [r.choice(N_FR + N_FR + L_FR), r.choice(A_FR)]
        r.shuffle(main)
    elif cat == "piege":
        main = [r.choice(P_FR)]
    else:
        main = [r.choice(E_FR)]
        fill = E_FR
    nfill = r.choice([0, 1, 1, 2]) if len(main) == 1 else r.choice([0, 0, 1])
    seq = list(main)
    for _ in range(nfill):
        f = r.choice([x for x in fill if x not in seq])
        seq.insert(r.randint(0, len(seq)), f)
    S = Sujet(r)
    textes, nies, att, kinds = [], [], [], set()
    for f in seq:
        t, n, a = f(r, S)
        textes.append(t)
        nies += n
        att += a
        kinds.add(KIND[f])
    return " ".join(textes), nies, att, kinds


def valide(phrase, nies, att):
    nmots = len(phrase.split())
    if not 6 <= nmots <= 60:
        return False
    tok = jetons(phrase)
    for w in nies + att:
        if w != w.lower() or w in INTERDITS or tok.count(w) != 1:
            return False
    if set(nies) & set(att) or len(set(nies)) != len(nies) or len(set(att)) != len(att):
        return False
    return True


def genere():
    r = random.Random(GRAINE)
    vus, sortie = set(), []
    for cat, quota in QUOTAS:
        n, essais = 0, 0
        while n < quota:
            essais += 1
            if essais > quota * 200:
                raise SystemExit(f"Trop d'essais pour la catégorie {cat}")
            phrase, nies, att, kinds = compose(r, cat)
            if phrase in vus or categorie(nies, att, kinds) != cat:
                continue
            if not valide(phrase, nies, att):
                continue
            vus.add(phrase)
            sortie.append({"phrase": phrase, "nies": nies, "attendus": att, "cat": cat})
            n += 1
    r.shuffle(sortie)
    return sortie


def verifie(chemin):
    with open(chemin, encoding="utf-8") as fh:
        data = json.load(fh)  # lève une erreur si JSON invalide
    erreurs = []
    if len(data) != TOTAL:
        erreurs.append(f"{len(data)} phrases au lieu de {TOTAL}")
    phrases = [d["phrase"] for d in data]
    if len(set(phrases)) != len(phrases):
        erreurs.append("doublons")
    for d in data:
        tok = jetons(d["phrase"])
        for w in d["nies"] + d["attendus"]:
            if w not in tok:
                erreurs.append(f"mot absent : {w!r} dans {d['phrase']!r}")
        if set(d["nies"]) & set(d["attendus"]):
            erreurs.append(f"mot dans les deux listes : {d['phrase']!r}")
    if erreurs:
        for e in erreurs[:20]:
            print("ERREUR :", e, file=sys.stderr)
        raise SystemExit(1)
    return data


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I test_exigeant.py <sortie.json>")
    data = genere()
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    data = verifie(sys.argv[1])
    compte = {}
    for d in data:
        compte[d["cat"]] = compte.get(d["cat"], 0) + 1
    for c, _ in QUOTAS:
        print(f"{c} : {compte.get(c, 0)}")
    print(f"total : {len(data)}")


if __name__ == "__main__":
    main()
