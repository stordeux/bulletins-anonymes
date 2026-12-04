#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Jeu de test indépendant (évaluation finale seulement) : appréciations de
l'école primaire (CP-CM2) et de 6e-5e, adressées à l'enfant (« tu ») ou aux
parents (« votre enfant », « il/elle »).

Usage : python -I tests/generateurs-test/test_jeunes.py <sortie.json>

Écrit exactement 2 500 phrases distinctes, déterministes (graine fixe), au
format [{"phrase", "nies", "attendus", "cat"}], et s'arrête en erreur si le
jeu est incohérent (JSON, doublon, mot étiqueté absent ou répété, mot dans
les deux listes, total faux).
"""
import json
import random
import re
import sys

GRAINE = 20261204
TOTAL = 2500
CIBLES = {  # catégorie -> nombre de phrases
    "attente": 775,
    "negation": 525,
    "attente+negation": 100,
    "piege": 650,
    "neutre": 450,
}

VOY = "aeiouyhéèêëàâîïôûœ"


def voy(m):
    return m[0].lower() in VOY


def de(m):
    return ("d'" + m) if voy(m) else ("de " + m)


def ne(m):
    return ("n'" + m) if voy(m) else ("ne " + m)


def cap(t):
    return t[0].upper() + t[1:]


# ---------------------------------------------------------------- vocabulaire
# (masculin, féminin, utilisable après « peu »)
ADJ = [
    ("attentif", "attentive", 1), ("soigneux", "soigneuse", 1),
    ("calme", "calme", 0), ("autonome", "autonome", 1),
    ("concentré", "concentrée", 1), ("appliqué", "appliquée", 1),
    ("rigoureux", "rigoureuse", 1), ("organisé", "organisée", 1),
    ("patient", "patiente", 1), ("posé", "posée", 0),
    ("précis", "précise", 1), ("régulier", "régulière", 1),
    ("méthodique", "méthodique", 1), ("persévérant", "persévérante", 0),
    ("minutieux", "minutieuse", 0), ("respectueux", "respectueuse", 1),
    ("curieux", "curieuse", 1), ("motivé", "motivée", 1),
    ("confiant", "confiante", 0), ("discret", "discrète", 0),
    ("ponctuel", "ponctuelle", 0), ("réfléchi", "réfléchie", 0),
    ("volontaire", "volontaire", 0), ("investi", "investie", 1),
    ("rapide", "rapide", 0), ("sérieux", "sérieuse", 1),
    ("ordonné", "ordonnée", 1), ("vigilant", "vigilante", 1),
    ("assidu", "assidue", 0),
]
# adjectifs positifs pour les constats neutres
ADJ_BONS = [
    ("agréable", "agréable"), ("souriant", "souriante"), ("curieux", "curieuse"),
    ("serviable", "serviable"), ("enthousiaste", "enthousiaste"),
    ("sérieux", "sérieuse"), ("attentif", "attentive"), ("joyeux", "joyeuse"),
    ("appliqué", "appliquée"), ("dynamique", "dynamique"), ("calme", "calme"),
    ("volontaire", "volontaire"), ("autonome", "autonome"),
    ("soigneux", "soigneuse"), ("motivé", "motivée"), ("investi", "investie"),
]
NOMS = ["soin", "attention", "concentration", "rigueur", "méthode", "patience",
        "régularité", "calme", "autonomie", "application", "confiance",
        "persévérance", "précision", "assurance", "motivation", "implication",
        "participation", "écoute", "organisation", "vigilance", "sérieux",
        "ordre", "efforts", "travail", "investissement", "entrain"]
MANQUE = ["soin", "attention", "concentration", "rigueur", "méthode",
          "patience", "confiance", "organisation", "assurance", "motivation",
          "régularité", "vigilance", "autonomie", "précision", "application",
          "persévérance", "maturité", "écoute"]
GAGNER = ["confiance", "autonomie", "assurance", "rigueur", "précision",
          "aisance", "rapidité", "fluidité", "maturité", "régularité",
          "efficacité", "concentration", "sérénité", "méthode"]
# (domaine, article défini)
DOM = [("calcul", "le"), ("lecture", "la"), ("écriture", "l'"),
       ("orthographe", "l'"), ("géométrie", "la"), ("grammaire", "la"),
       ("conjugaison", "la"), ("anglais", "l'"), ("vocabulaire", "le"),
       ("numération", "la"), ("mathématiques", "les"), ("français", "le"),
       ("sciences", "les"), ("géographie", "la"), ("histoire", "l'"),
       ("musique", "la"), ("poésie", "la"), ("dessin", "le")]


def art_a(art, d):
    return {"le": "au " + d, "les": "aux " + d}.get(art, "à " + (art + d if art == "l'" else art + " " + d))


def art_pour(art, d):
    return art + d if art == "l'" else art + " " + d


CIRC_ATT = ["", "", "", " en classe", " pendant les activités",
            " au prochain trimestre", " d'ici la fin de l'année",
            " lors des travaux de groupe", " pendant les leçons",
            " au moment des exercices"]
CIRC_NEG = ["", "", "", " en classe", " pendant les activités",
            " lors des travaux de groupe", " pendant les leçons",
            " au moment des exercices", " à l'oral"]


# ---------------------------------------------------------------- contexte
class Ctx:
    def __init__(self, r, code):
        self.code = code
        x = r.random()
        self.fem = r.random() < 0.5
        if x < 0.45:
            self.p, self.nom = 2, "tu"
        elif x < 0.65:
            self.p, self.nom = 3, ("elle" if self.fem else "il")
        elif x < 0.80:
            self.p, self.nom, self.fem = 3, "votre enfant", False
        else:
            self.p, self.nom = 3, code
        self.dit = False

    def pron(self):
        if self.p == 2:
            return "tu"
        return "elle" if self.fem else "il"

    def s(self):  # sujet en minuscules
        if not self.dit:
            self.dit = True
            return self.nom
        return self.pron()

    def S(self):
        return cap(self.s())

    def v(self, f2, f3):
        return f2 if self.p == 2 else f3

    def que(self):
        su = self.s()
        return ("qu'" + su) if su in ("il", "elle") else ("que " + su)

    def obj(self):  # « compte sur toi / lui / elle »
        if self.p == 2:
            return "toi"
        if not self.dit and self.nom in ("votre enfant", self.code):
            self.dit = True
            return self.nom
        return "elle" if self.fem else "lui"

    def a(self, adj):
        return adj[1] if self.fem else adj[0]

    def refl(self, verbe):
        p = self.v("t", "s") if voy(verbe) else self.v("te", "se")
        return (p + "'" + verbe) if voy(verbe) else (p + " " + verbe)

    def poss(self, nom, genre):
        if genre == "p":
            return self.v("tes", "ses") + " " + nom
        if genre == "f" and not voy(nom):
            return self.v("ta", "sa") + " " + nom
        return self.v("ton", "son") + " " + nom

    def possx(self, t):
        return (t.replace("{pm}", self.v("ton", "son"))
                .replace("{pf}", self.v("ta", "sa"))
                .replace("{pp}", self.v("tes", "ses")))


# ---------------------------------------------------------------- attentes
def att_plus_de(c, r):
    n = r.choice(NOMS)
    part = " de " + c.v("ta", "sa") + " part"
    t = r.choice([
        "J'attends plus {d}.", "J'attends davantage {d}{c}.",
        "J'attends un peu plus {d}{p}.", "Il faudra plus {d}{c}.",
        "Il faudra davantage {d}{c}.", "Il faut un peu plus {d}{c}.",
        "Il faudrait plus {d}{c}.", "Encore un petit effort : il faut plus {d}.",
        "J'aimerais voir davantage {d}{c}.", "Il est nécessaire d'avoir plus {d}.",
    ])
    return t.format(d=de(n), p=part, c=r.choice(CIRC_ATT)), [], [n]


def att_adj(c, r):
    adj = r.choice(ADJ)
    a = c.a(adj)
    ci = r.choice(CIRC_ATT)
    if c.p == 2:
        t = r.choice([
            "Sois plus {a}{c}.", "Essaie d'être plus {a}{c}.",
            "Je compte sur toi pour être plus {a}{c}.",
            "Tu dois apprendre à être plus {a}.",
            "Encore un petit effort pour être plus {a} !",
            "Il faudrait que tu sois plus {a}{c}.", "Pense à être plus {a}{c}.",
            "Tu dois être plus {a}{c}.", "Tu devras être plus {a}{c}.",
            "Tu dois te montrer plus {a}{c}.", "Essaie d'être un peu plus {a}.",
            "J'aimerais que tu sois plus {a}{c}.", "Tu gagnerais à être plus {a}.",
            "Tu dois essayer d'être plus {a}{c}.",
        ])
        return t.format(a=a, c=ci), [], [a]
    k = r.randrange(9)
    if k == 0:
        t = "%s doit être plus %s%s." % (c.S(), a, ci)
    elif k == 1:
        t = "%s devra être plus %s%s." % (c.S(), a, ci)
    elif k == 2:
        t = "%s doit se montrer plus %s%s." % (c.S(), a, ci)
    elif k == 3:
        t = "%s doit apprendre à être plus %s." % (c.S(), a)
    elif k == 4:
        t = "Il faudrait %s soit plus %s%s." % (c.que(), a, ci)
    elif k == 5:
        t = "Je compte sur %s pour être plus %s%s." % (c.obj(), a, ci)
    elif k == 6:
        t = "%s gagnerait à être plus %s." % (c.S(), a)
    elif k == 7:
        t = "Encore un petit effort pour être plus %s !" % a
    else:
        t = "%s doit essayer d'être plus %s%s." % (c.S(), a, ci)
    return t, [], [a]


# (infinitif, pronominal, complément, « mieux » possible, « davantage » possible)
VINF = [("lire", 0, "", 1, 1), ("écouter", 0, "", 1, 1),
        ("participer", 0, " à l'oral", 1, 1), ("relire", 0, "", 0, 1),
        ("réviser", 0, " avant les évaluations", 1, 1),
        ("appliquer", 1, "", 1, 1), ("concentrer", 1, "", 1, 1),
        ("investir", 1, "", 1, 1), ("organiser", 1, "", 1, 0),
        ("exprimer", 1, " à l'oral", 1, 0), ("travailler", 0, "", 1, 1),
        ("articuler", 0, " en lisant", 1, 0), ("lever", 0, " la main", 0, 1),
        ("écrire", 0, "", 1, 0), ("soigner", 0, " la présentation", 0, 1),
        ("respecter", 0, " les consignes", 1, 0), ("lire", 0, " les consignes", 1, 0),
        ("vérifier", 0, " les calculs", 1, 1), ("ranger", 0, " le matériel", 1, 0)]


def att_verbe(c, r):
    inf, pr, co, okm, okd = r.choice(VINF)
    forme = c.refl(inf) if pr else inf
    mode = "m" if (okm and (not okd or r.random() < 0.5)) else "d"
    if mode == "d":
        vp = forme + " davantage" + co
    else:
        vp = "mieux " + forme + co
    if c.p == 2:
        t = r.choice(["Essaie {de} .", "Tu dois {vp}.", "Pense à {vp}.",
                      "Je compte sur toi pour {vp}.", "Tu devras {vp}.",
                      "Il faudra {vp}."])
        if mode == "m":
            t = r.choice([t, "Tu dois apprendre à {vp}."])
        t = t.replace("{de} ", de(vp)).replace("{vp}", vp)
    else:
        k = r.randrange(5)
        if k == 0:
            t = "%s doit %s." % (c.S(), vp)
        elif k == 1:
            t = "%s devra %s." % (c.S(), vp)
        elif k == 2:
            t = "%s gagnerait à %s." % (c.S(), vp)
        elif k == 3:
            t = "%s doit essayer %s." % (c.S(), de(vp))
        else:
            t = "Je compte sur %s pour %s." % (c.obj(), vp)
    return t, [], [inf]


# (2e pers. subj., 3e pers. subj., pronominal, complément, adverbes)
VSUBJ = [("écrives", "écrive", 0, "", ["plus lisiblement", "mieux"]),
         ("lises", "lise", 0, "", ["davantage", "plus souvent"]),
         ("participes", "participe", 0, "", ["davantage", "plus souvent"]),
         ("écoutes", "écoute", 0, "", ["plus attentivement", "mieux"]),
         ("relises", "relise", 0, "", ["plus attentivement"]),
         ("travailles", "travaille", 0, "", ["plus régulièrement", "davantage"]),
         ("révises", "révise", 0, "", ["plus régulièrement", "davantage"]),
         ("appliques", "applique", 1, "", ["davantage"]),
         ("concentres", "concentre", 1, "", ["davantage", "mieux"]),
         ("organises", "organise", 1, "", ["mieux"]),
         ("exprimes", "exprime", 1, "", ["plus clairement"]),
         ("articules", "articule", 0, "", ["mieux", "davantage"]),
         ("lèves", "lève", 0, " la main", ["plus souvent"]),
         ("vérifies", "vérifie", 0, " les résultats", ["plus attentivement"]),
         ("prépares", "prépare", 0, " le cartable", ["plus soigneusement"])]


def att_subj(c, r):
    v2, v3, pr, co, advs = r.choice(VSUBJ)
    v = c.v(v2, v3)
    forme = c.refl(v) if pr else v
    t = r.choice(["Il faudrait {q} {f} {a}{co}.", "Il faut {q} {f} {a}{co}.",
                  "J'aimerais {q} {f} {a}{co}.", "Il serait bien {q} {f} {a}{co}."])
    return t.format(q=c.que(), f=forme, a=r.choice(advs), co=co), [], [v]


def att_progresser(c, r):
    d, _ = r.choice(DOM)
    if c.p == 2:
        t = r.choice(["Tu peux encore progresser en {d}.", "Tu dois progresser en {d}.",
                      "Tu dois encore progresser en {d}.",
                      "Tu peux encore faire des progrès en {d}.",
                      "Des progrès sont attendus en {d}.",
                      "Tu peux encore progresser en {d}, courage !",
                      "Il te faut progresser en {d}."]).format(d=d)
    else:
        k = r.randrange(5)
        if k == 0:
            t = "%s peut encore progresser en %s." % (c.S(), d)
        elif k == 1:
            t = "%s doit progresser en %s." % (c.S(), d)
        elif k == 2:
            t = "%s doit encore progresser en %s." % (c.S(), d)
        elif k == 3:
            t = "Des progrès sont attendus en %s." % d
        else:
            t = "%s peut encore faire des progrès en %s." % (c.S(), d)
    return t, [], [d]


def att_gagner(c, r):
    g = r.choice(GAGNER)
    if c.p == 2:
        t = r.choice(["Tu dois gagner en {g}.", "Tu dois encore gagner en {g}.",
                      "Essaie de gagner en {g}.", "Tu peux encore gagner en {g}.",
                      "Il te faut gagner en {g}.", "Il faudra gagner en {g}.",
                      "Je compte sur toi pour gagner en {g}."]).format(g=g)
    else:
        k = r.randrange(4)
        if k == 0:
            t = "%s doit gagner en %s." % (c.S(), g)
        elif k == 1:
            t = "%s doit encore gagner en %s." % (c.S(), g)
        elif k == 2:
            t = "Il %s faut gagner en %s." % ("lui", g)
        else:
            t = "%s devra gagner en %s." % (c.S(), g)
    return t, [], [g]


AMEL = [("écriture", "f"), ("présentation", "f"), ("lecture", "f"),
        ("orthographe", "f"), ("attitude", "f"), ("comportement", "m"),
        ("écoute", "f"), ("participation", "f"), ("graphie", "f"),
        ("conjugaison", "f"), ("ponctualité", "f"), ("posture", "f")]


def att_ameliorer(c, r):
    x, g = r.choice(AMEL)
    k = r.randrange(4)
    if k == 0:
        t = "%s est à améliorer." % cap(c.poss(x, g))
    elif k == 1:
        t = "%s reste à améliorer." % cap(c.poss(x, g))
    elif k == 2:
        t = "%s à améliorer." % cap(x)
    else:
        t = "La tenue du cahier est à améliorer."
        return t, [], ["tenue"]
    return t, [], [x]


OBJ_PLUS = [("écriture", "f", ["soignée", "lisible", "régulière", "appliquée", "fluide"]),
            ("cahier", "m", ["soigné", "ordonné", "propre"]),
            ("présentation", "f", ["soignée", "claire", "aérée"]),
            ("travail", "m", ["régulier", "soigné", "approfondi", "rigoureux"]),
            ("lecture", "f", ["fluide", "expressive", "rapide"]),
            ("classeur", "m", ["ordonné", "complet"])]


def att_objet(c, r):
    x, g, adjs = r.choice(OBJ_PLUS)
    a = r.choice(adjs)
    k = r.randrange(4)
    if x == "cahier" and r.random() < 0.3:
        return "%s doit être mieux tenu." % cap(c.poss(x, g)), [], ["tenu"]
    if k == 0:
        t = "%s doit être plus %s." % (cap(c.poss(x, g)), a)
    elif k == 1:
        t = "%s devra être plus %s." % (cap(c.poss(x, g)), a)
    elif k == 2:
        t = "J'attends %s %s plus %s." % ("une" if g == "f" else "un", x, a)
    else:
        t = "Il faudrait %s %s plus %s." % ("une" if g == "f" else "un", x, a)
    return t, [], [a]


ATTENTES = [att_plus_de, att_adj, att_adj, att_verbe, att_subj, att_progresser,
            att_gagner, att_ameliorer, att_objet]


# ---------------------------------------------------------------- négations
def neg_adj(c, r):
    adj = r.choice(ADJ)
    a = c.a(adj)
    ci = r.choice(CIRC_NEG)
    su = c.S()
    e = c.v("es", "est")
    t = r.choice(["%s %s pas assez %s%s.", "%s %s pas %s%s.",
                  "%s %s jamais assez %s%s."]) % (su, ne(e), a, ci)
    return t, [a], []


def neg_peu(c, r):
    k = r.randrange(4)
    if k <= 1:
        adj = r.choice([x for x in ADJ if x[2]])
        a = c.a(adj)
        t = "%s %s %speu %s%s." % (c.S(), c.v("es", "est"),
                                   r.choice(["", "encore ", "souvent "]), a,
                                   r.choice(CIRC_NEG))
        return t, [a], []
    if k == 2:
        x, g, a = r.choice([("cahier", "m", "soigné"), ("écriture", "f", "lisible"),
                            ("cahier", "m", "ordonné"), ("travail", "m", "soigné"),
                            ("présentation", "f", "soignée"), ("écriture", "f", "régulière"),
                            ("classeur", "m", "organisé"), ("lecture", "f", "fluide")])
        return "%s est peu %s." % (cap(c.poss(x, g)), a), [a], []
    x, a = r.choice([("Un travail", "soigné"), ("Une écriture", "lisible"),
                     ("Un trimestre", "studieux"), ("Une lecture", "fluide"),
                     ("Un comportement", "adapté"), ("Une attitude", "constructive")])
    return "%s peu %s." % (x, a), [a], []


def neg_manque(c, r):
    n = r.choice(MANQUE)
    k = r.randrange(5)
    if k <= 2:
        t = "%s %s%s %s%s." % (c.S(), c.v("manques", "manque"),
                               r.choice(["", " encore", " souvent", " parfois"]),
                               de(n), r.choice(CIRC_NEG))
    elif k == 3:
        t = "Le manque %s est regrettable." % de(n)
    else:
        t = "Attention au manque %s." % de(n)
    return t, [n], []


# (2e, 3e, pronominal, complément, négations possibles)
VNEG = [("participes", "participe", 0, "", ["pas assez", "pas", "jamais"]),
        ("lis", "lit", 0, "", ["pas assez"]),
        ("écoutes", "écoute", 0, " les consignes", ["pas", "pas toujours"][:1]),
        ("termines", "termine", 0, " {pm} travail", ["pas"]),
        ("apprends", "apprend", 0, " {pp} leçons", ["pas", "pas assez"]),
        ("relis", "relit", 0, " {pp} réponses", ["pas", "jamais"]),
        ("lèves", "lève", 0, " la main", ["pas assez", "jamais"]),
        ("respectes", "respecte", 0, " les règles de vie", ["pas"]),
        ("ranges", "range", 0, " {pm} matériel", ["pas", "jamais"]),
        ("soignes", "soigne", 0, " {pf} présentation", ["pas"]),
        ("travailles", "travaille", 0, "", ["pas assez"]),
        ("révises", "révise", 0, "", ["pas assez"]),
        ("concentres", "concentre", 1, "", ["pas assez", "pas"]),
        ("appliques", "applique", 1, "", ["pas assez", "pas"]),
        ("investis", "investit", 1, "", ["pas assez"]),
        ("écoutes", "écoute", 0, "", ["pas assez"]),
        ("persévères", "persévère", 0, "", ["pas assez"]),
        ("vérifies", "vérifie", 0, " {pp} calculs", ["pas", "jamais"]),
        ("bavardes", "bavarde", 0, " pendant les leçons", ["plus"]),
        ("emportes", "emporte", 0, " {pp} affaires", ["pas"]),
        ("rends", "rend", 0, " {pp} exercices à temps", ["pas"]),
        ("prépares", "prépare", 0, " {pm} cartable", ["pas"])]


def neg_verbe(c, r):
    k = r.randrange(8)
    if k == 0:  # faire est exclu : on étiquette l'objet
        su = c.S()
        f = c.v("fais", "fait")
        t, n = r.choice([
            ("%s ne %s pas %s devoirs." % (su, f, c.v("tes", "ses")), "devoirs"),
            ("%s ne %s aucun effort%s." % (su, f, r.choice(CIRC_NEG)), "effort"),
            ("%s ne %s pas assez d'efforts%s." % (su, f, r.choice(CIRC_NEG)), "efforts"),
            ("%s ne %s pas attention aux consignes." % (su, f), "attention"),
            ("%s ne %s pas %s exercices." % (su, f, c.v("tes", "ses")), "exercices"),
        ])
        return t, [n], []
    v2, v3, pr, co, negs = r.choice(VNEG)
    v = c.v(v2, v3)
    forme = c.refl(v) if pr else v
    t = "%s %s %s%s." % (c.S(), ne(forme), r.choice(negs), c.possx(co))
    return t, [v], []


def neg_imper(c, r):
    if c.p == 2:
        t, w = r.choice([
            ("N'hésite pas à demander de l'aide.", "hésite"),
            ("N'hésite pas à poser des questions.", "hésite"),
            ("N'hésite pas à participer.", "hésite"),
            ("N'oublie pas ton cahier de liaison.", "oublie"),
            ("N'oublie pas ta trousse.", "oublie"),
            ("N'oublie pas tes affaires de sport.", "oublie"),
            ("Ne te décourage pas.", "décourage"),
            ("Ne te décourage surtout pas !", "décourage"),
            ("Ne te précipite pas.", "précipite"),
            ("Ne bavarde pas pendant les consignes.", "bavarde"),
            ("N'aie pas peur.", "peur"), ("N'aie pas peur à l'oral.", "peur"),
            ("Ne te laisse pas distraire.", "distraire"),
            ("Ne lâche rien !", "lâche"), ("Ne baisse pas les bras.", "baisse"),
            ("Tu ne dois pas te décourager.", "décourager"),
            ("Il ne faut pas te décourager.", "décourager"),
            ("Il ne faut pas avoir peur.", "peur"),
            ("Ne t'inquiète pas.", "inquiète"),
        ])
        return t, [w], []
    k = r.randrange(7)
    su = c.S()
    if k == 0:
        return "%s ne doit pas hésiter à demander de l'aide." % su, ["hésiter"], []
    if k == 1:
        return "%s ne doit pas se décourager." % su, ["décourager"], []
    if k == 2:
        return "Il ne faut pas %s se décourage." % c.que(), ["décourage"], []
    if k == 3:
        return "%s ne doit pas se précipiter." % su, ["précipiter"], []
    if k == 4:
        return "Il ne faut pas avoir peur.", ["peur"], []
    if k == 5:
        return "%s ne doit pas oublier ses affaires." % su, ["oublier"], []
    return "%s ne doit pas se laisser distraire." % su, ["distraire"], []


def neg_sans(c, r):
    if c.p == 2 and r.random() < 0.5:
        t, w = r.choice([
            ("Travaille sans te laisser distraire.", "distraire"),
            ("Lis sans te précipiter.", "précipiter"),
            ("Continue sans te décourager.", "décourager"),
            ("Écoute les consignes sans bavarder.", "bavarder"),
            ("Prends ton temps sans te presser.", "presser"),
        ])
        return t, [w], []
    su = c.S()
    t, w = r.choice([
        ("%s %s sans %s." % (su, c.v("travailles", "travaille"), c.refl("laisser") + " distraire"), "distraire"),
        ("%s %s sans aide." % (su, c.v("lis", "lit")), "aide"),
        ("%s %s sans erreur." % (su, c.v("calcules", "calcule")), "erreur"),
        ("%s %s sans bavarder." % (su, c.v("travailles", "travaille")), "bavarder"),
        ("%s %s sans hésiter." % (su, c.v("lis", "lit")), "hésiter"),
        ("%s %s sans %s." % (su, c.v("persévères", "persévère"), c.refl("décourager")), "décourager"),
        ("%s %s sans rature." % (su, c.v("écris", "écrit")), "rature"),
    ])
    return t, [w], []


def neg_aucun(c, r):
    d, art = r.choice(DOM)
    su_needed = r.randrange(9)
    if su_needed == 0:
        return "Aucune difficulté en %s." % d, ["difficulté"], []
    if su_needed == 1:
        return "Pas de difficulté en %s." % d, ["difficulté"], []
    if su_needed == 2:
        return ("%s %s aucune difficulté en %s." % (c.S(), ne(c.v("as", "a")), d),
                ["difficulté"], [])
    if su_needed == 3:
        n, ga = r.choice([("intérêt", "aucun"), ("curiosité", "aucune"),
                          ("enthousiasme", "aucun"), ("goût", "aucun")])
        return ("%s ne %s %s %s pour %s." % (c.S(), c.v("montres", "montre"), ga, n,
                                              art_pour(art, d)), [n], [])
    if su_needed == 4:
        return r.choice(["Rien n'est perdu.", "Rien n'est perdu, courage !",
                         "Rien n'est encore perdu."]), ["perdu"], []
    if su_needed == 5:
        n1, n2 = r.sample(["rigueur", "méthode", "soin", "patience", "application",
                           "concentration", "organisation", "motivation"], 2)
        return ("%s ne %s ni %s ni %s." % (c.S(), c.v("montres", "montre"), n1, n2),
                [n1, n2], [])
    if su_needed == 6:
        return ("%s %s jamais %s." % (c.S(), ne(c.v("oublies", "oublie")),
                                      c.poss("matériel", "m")), [c.v("oublies", "oublie")], [])
    if su_needed == 7:
        return ("%s %s plus peur %s." % (c.S(), ne(c.v("as", "a")),
                                         r.choice(["à l'oral", "de lire à voix haute",
                                                   "au tableau"])), ["peur"], [])
    return ("%s %s aucun souci en %s." % (c.S(), ne(c.v("as", "a")), d), ["souci"], [])


NEGATIONS = [neg_adj, neg_adj, neg_peu, neg_manque, neg_verbe, neg_verbe,
             neg_imper, neg_sans, neg_aucun]


# ---------------------------------------------------------------- pièges
def piege(c, r):
    k = r.randrange(16)
    d, art = r.choice(DOM)
    if k == 0:
        return "%s %s de plus en plus %s." % (c.S(), c.v("es", "est"), c.a(r.choice(ADJ)))
    if k == 1:
        return r.choice(["Un trimestre plus que satisfaisant.",
                         "Des résultats plus que satisfaisants.",
                         "Un travail plus que correct.",
                         "Des progrès plus que réjouissants en %s." % d])
    if k == 2:
        return "%s %s %s plus %s du groupe." % (c.S(), c.v("es", "est"),
                                                "la" if c.fem else "le",
                                                c.a(r.choice(ADJ)))
    if k == 3:
        return r.choice(["Continue ainsi !", "Bravo !", "Bravo pour ce beau trimestre !",
                         "Félicitations !", "Continue comme ça !", "Encore bravo !",
                         "Poursuis tes efforts !", "Garde cette belle énergie !"])
    if k == 4:
        return "%s %s plus %s %s." % (c.S(), c.v("es", "est"), c.a(r.choice(ADJ)),
                                      r.choice(["ce trimestre", "qu'au premier trimestre",
                                                "qu'en début d'année", "depuis la rentrée"]))
    if k == 5:
        return "%s %s gagné en %s%s." % (c.S(), c.v("as", "a"), r.choice(GAGNER),
                                         r.choice(["", " ce trimestre", " depuis janvier"]))
    if k == 6:
        return "%s %s mieux %s." % (c.S(), r.choice([c.v("lis", "lit"), c.v("écris", "écrit"),
                                                     c.v("calcules", "calcule")]),
                                    r.choice(["qu'avant", "qu'en septembre",
                                              "qu'au trimestre dernier"]))
    if k == 7:
        return r.choice(["%s %s beaucoup progressé en %s.", "%s %s fait de beaux progrès en %s.",
                         "%s %s fait de grands progrès en %s."]) % (c.S(), c.v("as", "a"), d)
    if k == 8:
        return r.choice(["Pense à apprendre tes leçons.", "Pense à relire ton travail.",
                         "Attention %s." % art_a(art, d), "Attention aux accords.",
                         "Pense à apporter ton matériel.", "Attention à la tenue du cahier.",
                         "Pense à signer le cahier de liaison.",
                         "Attention aux majuscules."])
    if k == 9:
        if c.p == 2:
            return r.choice(["Je ne peux que t'encourager.", "Je ne peux que te féliciter.",
                             "Tu n'as qu'à continuer ainsi."])
        return r.choice(["Je ne peux que l'encourager.", "Je ne peux que %s féliciter." % ("la" if c.fem else "le"),
                         "Il ne reste qu'à poursuivre."])
    if k == 10:
        return r.choice(["C'est sans doute %s meilleur trimestre." % c.v("ton", "son"),
                         "%s %s sans doute pris confiance." % (c.S(), c.v("as", "a"))])
    if k == 11:
        return r.choice(["Un peu juste en %s." % d,
                         "Les résultats en %s sont un peu justes." % d])
    if k == 12:
        return "%s %s %s." % (c.S(), c.v("progresses", "progresse"),
                              r.choice(["sans cesse", "pas à pas", "de jour en jour"]))
    if k == 13:
        if c.p == 2:
            return "Tu peux être %s %s." % ("fière" if c.fem else "fier",
                                            r.choice(["de toi", "de ton travail", "de tes progrès"]))
        return "%s peut être %s de son travail." % (c.S(), "fière" if c.fem else "fier")
    if k == 14:
        return "%s %s davantage %s." % (c.S(), r.choice([c.v("participes", "participe"),
                                                        c.refl(c.v("appliques", "applique")),
                                                        c.v("lis", "lit")]),
                                        r.choice(["depuis la rentrée", "qu'au trimestre dernier",
                                                  "ce trimestre"]))
    return "%s %s plus soignée %s." % (cap(c.poss("écriture", "f")),
                                       r.choice(["est", "semble"]),
                                       r.choice(["qu'avant", "ce trimestre", "depuis janvier"]))


def neutre(c, r):
    k = r.randrange(12)
    d, art = r.choice(DOM)
    if k == 0:
        return "%s %s avec %s." % (c.S(), c.v("lis", "lit"),
                                   r.choice(["aisance", "plaisir", "fluidité", "expression"]))
    if k == 1:
        return "%s %s %s %s." % (c.S(), c.v("es", "est"), "une" if c.fem else "un",
                                 "élève " + c.a(r.choice(ADJ_BONS)))
    if k == 2:
        return "%s %s volontiers%s." % (c.S(), c.v("participes", "participe"),
                                        r.choice(["", " en classe", " à l'oral"]))
    if k == 3:
        return "Les résultats en %s sont %s." % (d, r.choice(["très bons", "solides",
                                                             "encourageants", "excellents"]))
    if k == 4:
        return r.choice(["Bon trimestre.", "Très bon trimestre.", "Bon travail.",
                         "Très bon travail en %s." % d, "Beau trimestre en %s." % d,
                         "Bonne année scolaire.", "Excellent trimestre."])
    if k == 5:
        return "%s %s avec sérieux." % (c.S(), c.refl(c.v("investis", "investit")))
    if k == 6:
        a1, a2 = r.sample(ADJ_BONS, 2)
        return "%s %s %s et %s." % (c.S(), c.v("es", "est"), c.a(a1), c.a(a2))
    if k == 7:
        return "%s %s les règles de vie de la classe." % (c.S(), c.v("respectes", "respecte"))
    if k == 8:
        return "%s %s le monde avec curiosité." % (c.S(), c.v("questionnes", "questionne"))
    if k == 9:
        return r.choice(["Le cahier est bien tenu.", "Le cahier est très bien tenu.",
                         "%s est bien tenu." % cap(c.poss("cahier", "m"))])
    if k == 10:
        return "%s %s avec assurance." % (c.S(), r.choice([c.v("calcules", "calcule"),
                                                          c.v("écris", "écrit"),
                                                          c.refl(c.v("exprimes", "exprime"))]))
    return "%s %s bien avec %s camarades." % (c.S(), c.v("travailles", "travaille"),
                                              c.v("tes", "ses"))


# ---------------------------------------------------------------- assemblage
TOK = re.compile(r"[a-zàâäçéèêëîïôöùûüÿœæ]+")
INTERDITS = {"plus", "davantage", "mieux", "assez", "très", "toujours", "encore",
             "beaucoup", "aucun", "aucune", "rien", "personne", "pas", "être",
             "avoir", "faire", "falloir", "devoir", "pouvoir", "savoir", "laisser",
             "aller", "vouloir", "ne", "ni", "sans", "peu"}


def compter(phrase):
    out = {}
    for t in TOK.findall(phrase.lower()):
        out[t] = out.get(t, 0) + 1
    return out


def fabrique(cat, r, code):
    c = Ctx(r, code)
    morceaux = []
    if cat == "neutre":
        morceaux.append((neutre(c, r), [], []))
        if r.random() < 0.4:
            morceaux.append((neutre(c, r), [], []))
    elif cat == "piege":
        if r.random() < 0.3:
            morceaux.append((neutre(c, r), [], []))
        morceaux.append((piege(c, r), [], []))
        if r.random() < 0.15:
            morceaux.append((piege(c, r), [], []))
    else:
        if r.random() < 0.45:
            f = neutre if r.random() < 0.6 else piege
            morceaux.append((f(c, r), [], []))
        if cat == "attente":
            morceaux.append(r.choice(ATTENTES)(c, r))
        elif cat == "negation":
            morceaux.append(r.choice(NEGATIONS)(c, r))
        else:
            a = r.choice(ATTENTES)
            n = r.choice(NEGATIONS)
            if r.random() < 0.6:
                morceaux.append(n(c, r))
                morceaux.append(a(c, r))
            else:
                morceaux.append(a(c, r))
                morceaux.append(n(c, r))
    if len(set(m[0] for m in morceaux)) < len(morceaux):
        return None
    phrase = " ".join(m[0] for m in morceaux)
    nies = [w for m in morceaux for w in m[1]]
    att = [w for m in morceaux for w in m[2]]
    if code not in phrase and r.random() < 0.75:
        phrase = code + " : " + phrase
    # rejet des cas discutables : mot étiqueté répété ou absent
    cpt = compter(phrase)
    for w in nies + att:
        if cpt.get(w, 0) != 1:
            return None
    if set(nies) & set(att):
        return None
    if "un peu de" in phrase.lower() or "faute de" in phrase.lower():
        return None
    return {"phrase": phrase, "nies": nies, "attendus": att, "cat": cat}


def generer():
    r = random.Random(GRAINE)
    vus = set()
    res = []
    for cat, n in CIBLES.items():
        k = 0
        essais = 0
        while k < n:
            essais += 1
            if essais > 200000:
                raise SystemExit("ERREUR : impossible de remplir la catégorie " + cat)
            code = "E%d" % r.randint(1, 400)
            obj = fabrique(cat, r, code)
            if obj is None or obj["phrase"] in vus:
                continue
            vus.add(obj["phrase"])
            res.append(obj)
            k += 1
    r.shuffle(res)
    return res


def verifier(texte):
    try:
        data = json.loads(texte)
    except ValueError as e:
        raise SystemExit("ERREUR : JSON invalide (%s)" % e)
    if len(data) != TOTAL:
        raise SystemExit("ERREUR : %d phrases au lieu de %d" % (len(data), TOTAL))
    vus = set()
    for o in data:
        p = o["phrase"]
        if p in vus:
            raise SystemExit("ERREUR : doublon : " + p)
        vus.add(p)
        cpt = compter(p)
        for w in o["nies"] + o["attendus"]:
            if w != w.lower() or cpt.get(w, 0) < 1:
                raise SystemExit("ERREUR : mot étiqueté absent : %r dans %r" % (w, p))
            if w in INTERDITS:
                raise SystemExit("ERREUR : mot interdit étiqueté : %r dans %r" % (w, p))
        if set(o["nies"]) & set(o["attendus"]):
            raise SystemExit("ERREUR : mot à la fois nié et attendu : " + p)
        attendu_cat = {(False, False): ("neutre", "piege"), (False, True): ("attente",),
                       (True, False): ("negation",), (True, True): ("attente+negation",)}
        if o["cat"] not in attendu_cat[(bool(o["nies"]), bool(o["attendus"]))]:
            raise SystemExit("ERREUR : catégorie incohérente : " + p)
    return data


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I test_jeunes.py <sortie.json>")
    res = generer()
    texte = json.dumps(res, ensure_ascii=False, indent=1)
    data = verifier(texte)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(texte + "\n")
    cats = {}
    for o in data:
        cats[o["cat"]] = cats.get(o["cat"], 0) + 1
    print("%d phrases écrites dans %s" % (len(data), sys.argv[1]))
    for k in CIBLES:
        print("  %-17s %d" % (k, cats.get(k, 0)))


if __name__ == "__main__":
    main()
