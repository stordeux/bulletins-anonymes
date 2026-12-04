#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Jeu de test indépendant : négations et attentes dans des appréciations
centrées sur l'oral et l'écrit (toutes disciplines, du CM2 à la terminale).

Usage : python -I tests/generateurs-test/test_oral_ecrit.py <sortie.json>

Écrit exactement 2 500 phrases distinctes, déterministes (graine fixe), au format
[{"phrase": ..., "nies": [...], "attendus": [...], "cat": ...}, ...].
Catégories : attente, negation, mixte (négation + attente), piege (tournures
trompeuses sans négation ni attente), neutre.
Le script se vérifie lui-même et s'arrête en erreur en cas de défaut.
Python standard uniquement.
"""
import json
import random
import re
import sys

GRAINE = 4192026
TOTAL = 2500
QUOTAS = {"attente": 700, "negation": 650, "mixte": 150, "piege": 600, "neutre": 400}

R = random.Random(GRAINE)
ch = R.choice

VOY = "aeiouyhéèêëàâîïôûœæAEIOUYHÉÈÊÀÂÎÔÛ"


def voy(m):
    return m[:1] in VOY


def ne(m):
    return ("n'" + m) if voy(m) else ("ne " + m)


def de(m):
    return ("d'" + m) if voy(m) else ("de " + m)


def cap(s):
    return s[:1].upper() + s[1:]


def jn(*parts):
    return " ".join(p for p in parts if p)


# --------------------------------------------------------------- personnes
class P:
    def __init__(self, kind, g, subj):
        self.k, self.g, self.subj = kind, g, subj
        if kind == 3:
            self.pron = "il" if g == "m" else "elle"
            (self.etre, self.avoir, self.doit, self.poss, self.poss_m, self.refl,
             self.obj) = ("est", "a", "doit", "ses", "son", "se", "l'")
        elif kind == 2:
            self.pron = "tu"
            (self.etre, self.avoir, self.doit, self.poss, self.poss_m, self.refl,
             self.obj) = ("es", "as", "dois", "tes", "ton", "te", "t'")
        else:
            self.pron = "vous"
            (self.etre, self.avoir, self.doit, self.poss, self.poss_m, self.refl,
             self.obj) = ("êtes", "avez", "devez", "vos", "votre", "vous", "vous ")

    def a(self, adj):  # accord de l'adjectif
        return adj[0] if self.g == "m" else adj[1]

    def rf(self, verbe):  # pronom réfléchi + verbe
        if self.refl in ("se", "te") and voy(verbe):
            return self.refl[0] + "'" + verbe
        return self.refl + " " + verbe

    def v(self, vb):  # verbe conjugué
        return vb["p%d" % self.k]


def personne():
    k = R.random()
    g = ch("mf")
    if k < 0.40:
        return P(3, g, "E%d" % R.randint(1, 400))
    if k < 0.50:
        return P(3, g, "L'élève")
    if k < 0.62:
        return P(3, g, "Il" if g == "m" else "Elle")
    if k < 0.82:
        return P(2, g, "Tu")
    return P(5, g, "Vous")


def V(inf, p3, p2, p5, imp2, refl, compl):
    return {"inf": inf, "p3": p3, "p2": p2, "p5": p5, "imp2": imp2, "imp5": p5,
            "refl": refl, "compl": compl}


VERBES = [
    V("participer", "participe", "participes", "participez", "participe", False,
      ["à l'oral", "aux échanges en classe", "aux corrections collectives", "en cours de langue", "lors des débats"]),
    V("travailler", "travaille", "travailles", "travaillez", "travaille", False,
      ["{poss} leçons", "l'expression orale", "le vocabulaire d'anglais", "{poss} exposés", "la méthode du commentaire"]),
    V("relire", "relit", "relis", "relisez", "relis", False,
      ["{poss} copies", "{poss} rédactions", "{poss} devoirs maison avant de les rendre", "{poss} réponses en contrôle"]),
    V("réviser", "révise", "révises", "révisez", "révise", False,
      ["{poss} contrôles", "{poss} leçons de grammaire", "le vocabulaire", "{poss} formules de physique"]),
    V("exprimer", "exprime", "exprimes", "exprimez", "exprime", True,
      ["à l'oral", "en anglais", "en classe", "pendant les débats", "en espagnol"]),
    V("apprendre", "apprend", "apprends", "apprenez", "apprends", False,
      ["{poss} leçons", "le vocabulaire", "{poss} textes pour la récitation", "{poss} verbes irréguliers"]),
    V("entraîner", "entraîne", "entraînes", "entraînez", "entraîne", True,
      ["à l'oral", "à la lecture à voix haute", "à rédiger", "sur les sujets de type brevet", "au chant"]),
    V("lire", "lit", "lis", "lisez", "lis", False,
      ["à voix haute", "les consignes", "les œuvres au programme", "en dehors de la classe"]),
    V("rédiger", "rédige", "rédiges", "rédigez", "rédige", False,
      ["{poss} réponses", "{poss} comptes rendus de TP", "{poss} paragraphes argumentés", "{poss} conclusions"]),
    V("soigner", "soigne", "soignes", "soignez", "soigne", False,
      ["{poss} copies", "{poss} cahiers", "{poss} schémas", "{poss} tracés en géométrie", "{poss} croquis"]),
    V("impliquer", "implique", "impliques", "impliquez", "implique", True,
      ["à l'oral", "en EPS", "dans les travaux de groupe", "dans les projets d'arts plastiques", "en chorale"]),
    V("investir", "investit", "investis", "investissez", "investis", True,
      ["à l'oral", "en EPS", "dans les travaux de groupe", "en éducation musicale", "dans le projet théâtre"]),
    V("organiser", "organise", "organises", "organisez", "organise", True,
      ["dans {poss_m} travail", "pour les devoirs maison", "pour réviser les contrôles", "pour préparer les oraux"]),
    V("articuler", "articule", "articules", "articulez", "articule", False,
      ["à l'oral", "pendant les exposés", "en lisant à voix haute", "en récitant"]),
    V("écouter", "écoute", "écoutes", "écoutez", "écoute", False,
      ["les consignes", "en classe", "les conseils donnés", "les explications"]),
    V("structurer", "structure", "structures", "structurez", "structure", False,
      ["{poss} exposés", "{poss} rédactions", "{poss} réponses écrites", "{poss} dissertations"]),
    V("argumenter", "argumente", "argumentes", "argumentez", "argumente", False,
      ["à l'écrit", "dans {poss} dissertations", "lors des débats", "dans {poss} commentaires"]),
    V("préparer", "prépare", "prépares", "préparez", "prépare", False,
      ["{poss} exposés", "{poss} oraux", "{poss} contrôles", "{poss} passages au tableau"]),
]
V_PEU = ["participer", "travailler", "lire", "exprimer", "impliquer", "investir", "entraîner", "réviser"]
V_JAMAIS = ["relire", "réviser", "préparer", "lire", "participer", "entraîner", "apprendre"]


def vb(nom):
    for x in VERBES:
        if x["inf"] == nom:
            return x
    raise KeyError(nom)


def compl(p, verbe):
    return ch(verbe["compl"]).format(poss=p.poss, poss_m=p.poss_m)


def conj(p, verbe):
    f = p.v(verbe)
    return p.rf(f) if verbe["refl"] else f


def conj_neg(p, verbe, mot="pas"):
    f = p.v(verbe)
    if verbe["refl"]:
        return "ne " + p.rf(f) + " " + mot, f
    return ne(f) + " " + mot, f


def infr(p, verbe):
    return p.rf(verbe["inf"]) if verbe["refl"] else verbe["inf"]


def imp(p, verbe):
    f = verbe["imp2"] if p.k == 2 else verbe["imp5"]
    if verbe["refl"]:
        return cap(f) + ("-toi" if p.k == 2 else "-vous"), f
    return cap(f), f


ADJ = [("attentif", "attentive"), ("concentré", "concentrée"), ("investi", "investie"),
       ("rigoureux", "rigoureuse"), ("soigneux", "soigneuse"), ("appliqué", "appliquée"),
       ("précis", "précise"), ("régulier", "régulière"), ("organisé", "organisée"),
       ("autonome", "autonome"), ("audible", "audible"), ("clair", "claire"),
       ("méthodique", "méthodique"), ("impliqué", "impliquée"), ("actif", "active"),
       ("assidu", "assidue"), ("persévérant", "persévérante"), ("minutieux", "minutieuse"),
       ("posé", "posée"), ("ponctuel", "ponctuelle"), ("expressif", "expressive"),
       ("convaincant", "convaincante")]
ADJ_POS = ADJ + [("sérieux", "sérieuse"), ("dynamique", "dynamique"), ("motivé", "motivée"),
                 ("curieux", "curieuse"), ("volontaire", "volontaire"), ("enthousiaste", "enthousiaste")]

# noms : (mot, genre)
NOMS = [("rigueur", "f"), ("soin", "m"), ("régularité", "f"), ("concentration", "f"),
        ("méthode", "f"), ("attention", "f"), ("participation", "f"), ("implication", "f"),
        ("investissement", "m"), ("assurance", "f"), ("précision", "f"), ("autonomie", "f"),
        ("travail", "m"), ("entraînement", "m"), ("curiosité", "f"), ("motivation", "f"),
        ("application", "f"), ("organisation", "f"), ("persévérance", "f"), ("clarté", "f"),
        ("aisance", "f"), ("volume", "m"), ("énergie", "f"), ("ponctualité", "f")]
NOMS_AUCUN = [("soin", "m"), ("rigueur", "f"), ("intérêt", "m"), ("motivation", "f"),
              ("investissement", "m"), ("envie", "f"), ("méthode", "f"), ("curiosité", "f"),
              ("effort", "m"), ("travail", "m"), ("implication", "f"), ("régularité", "f")]

CTX = ["à l'oral", "à l'écrit", "lors des exposés", "pendant les lectures à voix haute",
       "en anglais", "en espagnol", "en allemand", "en italien", "lors des débats",
       "dans les rédactions", "dans les devoirs maison", "pendant les contrôles",
       "dans les comptes rendus de TP", "sur les copies", "en dissertation",
       "en EPS", "en arts plastiques", "en éducation musicale", "en physique-chimie",
       "en SVT", "en mathématiques", "en technologie", "en histoire-géographie",
       "en philosophie", "en français", "en séance de TP", "en latin", "en chorale"]


def ctx(p_vide=0.25):
    return "" if R.random() < p_vide else ch(CTX)


# domaines « progresser en … »
D_PROG = ["orthographe", "expression écrite", "expression orale", "prononciation", "rédaction",
          "argumentation", "syntaxe", "conjugaison", "diction", "grammaire",
          "compréhension écrite", "compréhension orale", "calcul mental", "vocabulaire"]
# « … est à améliorer » : (article, tête, suite)
D_AMEL = [("l'", "orthographe", ""), ("l'", "expression", "écrite"), ("l'", "expression", "orale"),
          ("la", "présentation", "des copies"), ("la", "présentation", "du cahier"),
          ("la", "tenue", "du cahier"), ("la", "prononciation", ""), ("l'", "articulation", ""),
          ("la", "ponctuation", ""), ("la", "graphie", ""), ("l'", "argumentation", ""),
          ("la", "méthodologie", "de la dissertation"), ("la", "gestion", "du temps en contrôle"),
          ("la", "posture", "à l'oral"), ("la", "maîtrise", "du vocabulaire"), ("la", "syntaxe", ""),
          ("la", "conjugaison", ""), ("la", "rédaction", "des réponses"), ("la", "diction", ""),
          ("l'", "écriture", "")]

TOPICS = ["les volcans", "la Révolution française", "le cycle de l'eau", "un peintre impressionniste",
          "la photosynthèse", "les énergies renouvelables", "un roman de science-fiction",
          "la Grèce antique", "le système solaire", "un compositeur baroque",
          "la Première Guerre mondiale", "l'Union européenne", "une œuvre de street art",
          "les fractals", "la chaîne alimentaire", "les droits de l'enfant", "un mythe nordique",
          "la Renaissance italienne", "les séismes", "le jazz", "la conquête spatiale",
          "un poème de Verlaine", "le théâtre antique", "les abeilles"]
LANGUES = ["anglais", "espagnol", "allemand", "italien", "chinois", "portugais"]
TITRES = ["Anglais", "Français", "EPS", "SVT", "Arts plastiques", "Éducation musicale",
          "Espagnol", "Allemand", "Histoire-géographie", "Physique-chimie", "Mathématiques",
          "Philosophie", "Technologie", "Italien", "Latin", "SES", "NSI", "Oral", "Écrit"]


def art_nom(n):
    m, g = n
    if voy(m):
        return "l'" + m
    return ("le " if g == "m" else "la ") + m


# ---------------------------------------------------------------- clauses
# Une clause : (texte sans point final, nies, attendus, nature, sujet_utilisé)
# nature : "pos" (neutre ou piège), "neg", "att", "imp" utilisé pour la jonction.

def c_attente(p, subj):
    t = R.randrange(19)
    if t == 0:
        a = p.a(ch(ADJ))
        return jn(subj, p.doit, ch(["être", p.rf("montrer"), "apprendre à être"]), "plus", a, ctx()), [], [a], True
    if t == 1:
        verbe = ch(VERBES)
        return jn(subj, p.doit, infr(p, verbe), "davantage", compl(p, verbe)), [], [verbe["inf"]], True
    if t == 2:
        verbe = ch([vb(x) for x in ("organiser", "relire", "structurer", "préparer", "articuler",
                                    "écouter", "soigner", "rédiger", "argumenter", "réviser")])
        return jn(subj, p.doit, "mieux", infr(p, verbe), compl(p, verbe)), [], [verbe["inf"]], True
    if t == 3:
        n = ch(NOMS)
        return jn(subj, p.doit, ch(["montrer", "apporter", "mettre"]), "plus", de(n[0]), ctx()), [], [n[0]], True
    if t == 4:
        n = ch(NOMS)
        g = ch(["autonomie", "assurance", "aisance", "rigueur", "précision", "clarté", "régularité",
                "maturité", "fluidité", "efficacité", "concision"])
        return jn(subj, p.doit, "gagner en", g, ctx()), [], [g], True
    if t == 5:
        d = ch(D_PROG)
        return jn(subj, p.doit, "progresser en", d), [], [d.split()[0]], True
    if t == 6:
        return jn(subj, p.doit, ch(["fournir", "faire"]), "plus d'efforts", ctx()), [], ["efforts"], True
    if t == 7:
        n = ch(NOMS)
        return jn(ch(["J'attends", "On attend", "J'attendrais"]), "plus", de(n[0]), ctx()), [], [n[0]], False
    if t == 8:
        n = ch(NOMS)
        return jn(ch(["Il faudra", "Il faut", "Il faudrait"]), "plus", de(n[0]), ctx()), [], [n[0]], False
    if t == 9:
        n = ch(NOMS)
        return jn("Plus", de(n[0]), ctx(), ch(["serait souhaitable", "est nécessaire", "est attendu" + ("e" if n[1] == "f" else "")])), [], [n[0]], False
    if t == 10:
        a, w, x = ch(D_AMEL)
        tete = a + w if a.endswith("'") else a + " " + w
        return jn(cap(tete), x, ch(["est à améliorer", "reste à améliorer", "doit progresser", "est à travailler"])), [], [w], False
    if t == 11:
        a, w, x = ch(D_AMEL)
        return jn(cap(w), x, ch(["à améliorer", "à travailler"]), ctx(0.7)), [], [w], False
    if t == 12:
        d = ch(D_PROG)
        return jn("Des progrès", ch(["sont attendus", "attendus", "restent attendus"]), "en", d), [], [d.split()[0]], False
    if t == 13 and p.k != 3:
        verbe = ch(VERBES)
        im, f = imp(p, verbe)
        return jn(im, "davantage", compl(p, verbe)), [], [f], False
    if t == 14 and p.k != 3:
        a = p.a(ch(ADJ))
        return jn("Sois" if p.k == 2 else "Soyez", "plus", a, ctx()), [], [a], False
    if t == 15:
        a = p.a(ch(ADJ))
        suite = ch(["Les résultats suivront", "Tout ira mieux", "Les notes remonteront",
                    "Le prochain trimestre sera meilleur", "La réussite viendra"])
        return jn(suite, "en", "étant plus", a, ctx()), [], [a], False
    if t == 16:
        verbe = ch(VERBES)
        return jn(ch(["Il faudra", "Il faudrait", "Il faut"]), infr(p, verbe), "davantage", compl(p, verbe)), [], [verbe["inf"]], False
    if t == 17:
        a = p.a(ch(ADJ))
        return jn(ch(["Il faudrait être", "Il faudra être", "Il faut être"]), "plus", a, ctx()), [], [a], False
    verbe = ch(VERBES)
    return jn(subj, p.doit, "absolument", infr(p, verbe), "davantage", compl(p, verbe)), [], [verbe["inf"]], True


def c_negation(p, subj):
    t = R.randrange(24)
    if t == 0:
        a = p.a(ch(ADJ))
        return jn(subj, ne(p.etre), "pas", ch(["assez", "", "toujours", "suffisamment"]), a, ctx()), [a], [], True
    if t == 1:
        verbe = ch(VERBES)
        n, f = conj_neg(p, verbe, ch(["pas", "pas assez", "plus", "guère"]))
        return jn(subj, n, compl(p, verbe)), [f], [], True
    if t == 2:
        verbe = vb(ch(V_JAMAIS))
        n, f = conj_neg(p, verbe, "jamais")
        return jn(subj, n, compl(p, verbe)), [f], [], True
    if t == 3:
        fait = {3: "fait", 2: "fais", 5: "faites"}[p.k]
        return jn(subj, ne(fait), "pas", ch(["d'efforts", "assez d'efforts", "les efforts nécessaires"]), ctx()), ["efforts"], [], True
    if t == 4:
        n = ch(NOMS_AUCUN)
        mt = {3: "montre", 2: "montres", 5: "montrez"}[p.k]
        return jn(subj, ne(mt), "aucun" if n[1] == "m" else "aucune", n[0], ctx()), [n[0]], [], True
    if t == 5:
        n1, n2 = R.sample(NOMS, 2)
        mt = {3: "montre", 2: "montres", 5: "montrez"}[p.k]
        return jn(subj, ne(mt), "ni", n1[0], "ni", n2[0], ctx()), [n1[0], n2[0]], [], True
    if t == 6:
        n = ch(NOMS)
        mq = {3: "manque", 2: "manques", 5: "manquez"}[p.k]
        return jn(subj, mq, de(n[0]), ctx()), [n[0]], [], True
    if t == 7:
        a = p.a(ch(ADJ))
        return jn(subj, p.etre, ch(["peu", "trop peu", "bien peu"]), a, ctx()), [a], [], True
    if t == 8:
        verbe = vb(ch(V_PEU))
        return jn(subj, conj(p, verbe), ch(["peu", "trop peu", "bien peu"]), compl(p, verbe)), [p.v(verbe)], [], True
    if t == 9:
        n = ch(NOMS_AUCUN)
        return jn("Aucun" if n[1] == "m" else "Aucune", n[0], ctx(0.1)), [n[0]], [], False
    if t == 10:
        n = ch(NOMS)
        return jn(ch(["Manque", "Un manque", "Net manque"]), de(n[0]), ctx(0.1)), [n[0]], [], False
    if t == 11:
        n = ch(NOMS)
        return jn(ch(["Peu", "Trop peu", "Pas", "Pas assez"]), de(n[0]), ctx(0.1)), [n[0]], [], False
    if t == 12:
        x = ch([("Copies rendues sans", "soin"), ("Exposé présenté sans", "conviction"),
                ("Lecture à voix haute sans", "expression"), ("Travail mené sans", "méthode"),
                ("Devoirs maison rendus sans", "application"), ("Oral préparé sans", "sérieux"),
                ("Chant interprété sans", "justesse"), ("Course réalisée sans", "régularité")])
        return jn(x[0], x[1]), [x[1]], [], False
    if t == 13:
        x = ch([("Devoirs maison non", "rendus"), ("Leçons non", "apprises"), ("Cahier non", "tenu"),
                ("Exercices non", "corrigés"), ("Comptes rendus de TP non", "remis"),
                ("Fiches de lecture non", "rendues")])
        return jn(x[0], x[1], ctx(0.7)), [x[1]], [], False
    if t == 14:
        x = ch([("Cahier peu", "soigné"), ("Exposé peu", "préparé"), ("Lecture peu", "fluide"),
                ("Copies peu", "lisibles"), ("Oral peu", "audible"), ("Rédactions peu", "structurées"),
                ("Prestation peu", "convaincante"), ("Croquis peu", "précis"), ("Gestes peu", "maîtrisés")])
        return x[0] + " " + x[1], [x[1]], [], False
    if t == 15:
        x = ch([(("rend", "rends", "rendez"), "{poss} copies sans les", "relire"),
                (("rend", "rends", "rendez"), "{poss} devoirs maison sans les", "relire"),
                (("prend", "prends", "prenez"), "la parole sans", "articuler"),
                (("prend", "prends", "prenez"), "la parole sans lever la main", None),
                (("passe", "passes", "passez"), "au tableau sans avoir", "préparé"),
                (("commence", "commences", "commencez"), "à rédiger sans", "structurer"),
                (("lit", "lis", "lisez"), "à voix haute sans", "articuler"),
                (("répond", "réponds", "répondez"), "aux questions sans", "justifier"),
                (("arrive", "arrives", "arrivez"), "en contrôle sans avoir", "révisé")])
        f = x[0][{3: 0, 2: 1, 5: 2}[p.k]]
        w = x[2] or "lever"
        return jn(subj, f, x[1].format(poss=p.poss), x[2] or ""), [w], [], True
    if t == 16 and p.k != 3:
        x = ch([("hésite", "hésitez", "à prendre la parole"), ("hésite", "hésitez", "à poser des questions"),
                ("oublie", "oubliez", "de relire {poss} copies"), ("oublie", "oubliez", "de rendre {poss} devoirs maison"),
                ("néglige", "négligez", "l'oral"), ("néglige", "négligez", "la présentation de {poss} copies"),
                ("oublie", "oubliez", "d'apprendre {poss} leçons")])
        f = x[0] if p.k == 2 else x[1]
        return jn("N'" + f, "pas", x[2].format(poss=p.poss)), [f], [], False
    if t == 17 and p.k != 3:
        f = "décourage" if p.k == 2 else "découragez"
        return jn("Ne", "te" if p.k == 2 else "vous", f, "pas"), [f], [], False
    if t == 18:
        x = ch([("avoir", "peur", "de prendre la parole"), ("avoir", "peur", "de l'oral"),
                ("hésiter", None, "à poser des questions"), ("négliger", None, "l'écrit"),
                ("décourager", None, ""), ("craindre", None, "le passage à l'oral")])
        w = x[1] or x[0]
        if x[0] == "décourager":
            mid = p.rf("décourager") if p.k != 3 else "se décourager"
            return jn("Il ne faut pas", mid), ["décourager"], [], False
        return jn("Il ne faut pas", x[0], x[1] or "", x[2]), [w], [], False
    if t == 19:
        x = ch(["perdu", "joué", "définitif"])
        return jn("Rien", ne("est"), "encore" if R.random() < 0.3 else "", x), [x], [], False
    if t == 20:
        m = ch(["distraire", "déconcentrer", "déborder", "décourager"])
        if p.k == 3:
            return jn(subj, p.doit, "travailler sans se laisser", m), [m], [], True
        return jn("Ne", "te" if p.k == 2 else "vous", "laisse" if p.k == 2 else "laissez", "pas", m, ctx(0.5)), [m], [], False
    if t == 21:
        lv = {3: "lève", 2: "lèves", 5: "levez"}[p.k]
        return jn(subj, ne(lv), ch(["jamais", "pas", "presque jamais"]), "la main", ctx(0.4)), [lv], [], True
    if t == 22:
        po = {3: "pose", 2: "poses", 5: "posez"}[p.k]
        q = ch([("pas assez de", "questions"), ("jamais de", "questions"), ("aucune", "question")])
        return jn(subj, ne(po), q[0], q[1], ctx(0.4)), [q[1]], [], True
    mq = {3: "manque", 2: "manques", 5: "manquez"}[p.k]
    return jn(subj, ne(mq), "pas", de(ch(["qualités", "idées", "ressources", "talent"])), ctx()), [mq], [], True


def c_neutre(p, subj):
    t = R.randrange(16)
    if t == 0:
        return jn(subj, p.etre, ch(["très", "", "toujours", "particulièrement", "vraiment"]), p.a(ch(ADJ_POS)), ctx()), [], [], True
    if t == 1:
        return jn(subj, p.avoir, "présenté un exposé", ch(["clair et vivant", "très documenté", "bien construit", "original"]),
                  "sur", ch(TOPICS)), [], [], True
    if t == 2:
        lit = {3: "lit", 2: "lis", 5: "lisez"}[p.k]
        return jn(subj, lit, "à voix haute", ch(["avec expression", "avec aisance", "de façon fluide", "avec justesse"])), [], [], True
    if t == 3:
        ob = {3: "obtient", 2: "obtiens", 5: "obtenez"}[p.k]
        return jn(subj, ob, ch(["de bons", "d'excellents", "de très bons"]), "résultats", ch(["aux contrôles", "aux devoirs maison", "aux évaluations orales", "en compréhension écrite"])), [], [], True
    if t == 4:
        pr = {3: "prend", 2: "prends", 5: "prenez"}[p.k]
        return jn(subj, pr, "la parole", ch(["avec assurance", "volontiers", "à bon escient", "avec pertinence"]), ctx()), [], [], True
    if t == 5:
        rd = {3: "rend", 2: "rends", 5: "rendez"}[p.k]
        return jn(subj, rd, "des copies", ch(["soignées", "bien construites", "claires et complètes", "propres et lisibles"])), [], [], True
    if t == 6:
        return jn(subj, p.avoir, ch(["les capacités", "les moyens", "toutes les qualités"]), "pour réussir", ctx(0.6)), [], [], True
    if t == 7:
        return jn(ch(["Bon", "Très bon", "Excellent", "Beau"]), "trimestre", ctx()), [], [], False
    if t == 8:
        return jn(ch(["Très bon exposé", "Bel exposé", "Exposé réussi", "Présentation orale réussie"]), "sur", ch(TOPICS)), [], [], False
    if t == 9:
        return ch(["Lecture à voix haute fluide et expressive", "Copies soignées et bien rédigées",
                   "Résultats solides aux contrôles", "Travaux pratiques menés avec méthode",
                   "Rédactions riches et bien construites", "Engagement exemplaire en EPS",
                   "Production plastique originale et aboutie", "Devoir maison très réussi",
                   "Cahier tenu avec beaucoup de soin", "Interprétation musicale juste et sensible",
                   "Dissertations bien argumentées", "Comptes rendus de TP rigoureux",
                   "Récitation parfaitement maîtrisée", "Ensemble très satisfaisant",
                   "Bilan encourageant", "Trimestre réussi", "Un trimestre sérieux et régulier"]), [], [], False
    if t == 10:
        return jn(ch(["Excellente prestation orale", "Bonne compréhension orale", "Bonne prononciation",
                      "Très bonne expression écrite", "Vocabulaire riche"]), "en", ch(LANGUES)), [], [], False
    if t == 11:
        return ch(["Très bonne entrée en sixième", "Bonne préparation au brevet", "Bonne préparation au bac de français",
                   "Bonne préparation au grand oral", "Bon passage vers le collège", "Bonne adaptation au lycée",
                   "Choix de spécialités cohérent", "Excellent bilan de CM2", "Bonne année de seconde"]), [], [], False
    if t == 12:
        fo = {3: "fournit", 2: "fournis", 5: "fournissez"}[p.k]
        return jn(subj, fo, "un travail", ch(["sérieux", "régulier", "de qualité", "consciencieux"]), ctx()), [], [], True
    if t == 13:
        x = ch([("Les écrits", "m"), ("Les copies", "f"), ("Les oraux", "m"), ("Les productions", "f")])
        q = ch(["de bonne qualité", ("soignés et pertinents", "soignées et pertinentes"),
                ("riches et personnels", "riches et personnelles")])
        if isinstance(q, tuple):
            q = q[0] if x[1] == "m" else q[1]
        return jn(x[0], "sont", q), [], [], False
    if t == 14:
        return jn(subj, p.avoir, ch(["obtenu", "décroché"]), ch(["une très bonne note", "la meilleure note de la classe", "un résultat remarquable"]),
                  ch(["au dernier contrôle", "à l'oral de langue", "au devoir commun", "à l'épreuve de lecture"])), [], [], True
    return jn(subj, p.etre, ch(["un moteur", "un élément moteur", "une aide précieuse"]), ch(["pour la classe", "dans les travaux de groupe", "lors des débats"])), [], [], True


def c_piege(p, subj):
    t = R.randrange(20)
    if t == 0:
        return jn(subj, p.etre, "de plus en plus", p.a(ch(ADJ_POS)), ctx()), [], [], True
    if t == 1:
        return jn(ch(["Des résultats", "Un oral", "Un écrit", "Un trimestre", "Un bilan", "Des copies"]),
                  "plus que", ch(["satisfaisant", "correct", "honorable", "encourageant"]), ctx()).replace(
            "Des résultats plus que satisfaisant", "Des résultats plus que satisfaisants").replace(
            "Des résultats plus que correct", "Des résultats plus que corrects").replace(
            "Des résultats plus que honorable", "Des résultats plus qu'honorables").replace(
            "Un oral plus que honorable", "Un oral plus qu'honorable").replace(
            "Un écrit plus que honorable", "Un écrit plus qu'honorable").replace(
            "Un trimestre plus que honorable", "Un trimestre plus qu'honorable").replace(
            "Un bilan plus que honorable", "Un bilan plus qu'honorable").replace(
            "Des résultats plus que encourageant", "Des résultats plus qu'encourageants").replace(
            "Un oral plus que encourageant", "Un oral plus qu'encourageant").replace(
            "Un écrit plus que encourageant", "Un écrit plus qu'encourageant").replace(
            "Un trimestre plus que encourageant", "Un trimestre plus qu'encourageant").replace(
            "Un bilan plus que encourageant", "Un bilan plus qu'encourageant").replace(
            "Des copies plus que satisfaisant", "Des copies plus que satisfaisantes").replace(
            "Des copies plus que correct", "Des copies plus que correctes").replace(
            "Des copies plus que honorable", "Des copies plus qu'honorables").replace(
            "Des copies plus que encourageant", "Des copies plus qu'encourageantes"), [], [], False
    if t == 2:
        le = "le" if p.g == "m" else "la"
        return jn(subj, p.etre, le, "plus", p.a(ch(ADJ_POS)), ch(["du groupe", "de la classe", "de l'atelier théâtre"])), [], [], True
    if t == 3 and p.k != 3:
        return ch(["Continue ainsi", "Continue comme ça", "Poursuis tes efforts", "Garde cette belle énergie",
                   "Continue à participer ainsi"] if p.k == 2 else
                  ["Continuez ainsi", "Continuez comme ça", "Poursuivez vos efforts", "Gardez cette belle énergie",
                   "Continuez à participer ainsi"]), [], [], False
    if t == 4:
        return ch(["Il faut garder cette motivation", "Il faut continuer ainsi", "Il faut poursuivre dans cette voie",
                   "Il faut conserver ce bel élan", "Il faut maintenir ce niveau"]), [], [], False
    if t == 5:
        return jn(subj, p.etre, ch(["plus", "bien plus", "nettement plus"]), p.a(ch(ADJ_POS)),
                  ch(["ce trimestre", "qu'au premier trimestre", "depuis la rentrée de janvier", "qu'en début d'année"])), [], [], True
    if t == 6:
        return jn(subj, p.etre, "bien plus à l'aise", ch(["à l'oral", "à l'écrit", "en anglais", "au tableau"]),
                  ch(["ce trimestre", "qu'au premier trimestre", "qu'en début d'année"])), [], [], True
    if t == 7:
        pa = {3: "participe", 2: "participes", 5: "participez"}[p.k]
        return jn(subj, pa, ch(["davantage", "plus"]), ch(["qu'au premier trimestre", "qu'en début d'année", "que l'an dernier"])), [], [], True
    if t == 8:
        return jn(ch(["Les copies sont mieux", "Les cahiers sont mieux", "Les exposés sont mieux"]),
                  ch(["construits", "tenus", "présentés"]), "ce trimestre").replace("Les copies sont mieux construits", "Les copies sont mieux construites").replace(
            "Les copies sont mieux tenus", "Les copies sont mieux tenues").replace("Les copies sont mieux présentés", "Les copies sont mieux présentées"), [], [], False
    if t == 9:
        return jn(subj, p.avoir, ch(["nettement", "beaucoup", "bien"]), "progressé en", ch(D_PROG)), [], [], True
    if t == 10:
        o = {3: ch(["l'", "l'"]), 2: "t'", 5: "vous "}[p.k]
        return ("Je ne peux que " + o + "encourager").replace("' ", "'") + ch(["", " à continuer", " dans cette voie"]), [], [], False
    if t == 11:
        fa = {3: "fait", 2: "fais", 5: "faites"}[p.k]
        return jn(subj, ne(fa), "que progresser", ctx()), [], [], True
    if t == 12:
        pg = {3: "progresse", 2: "progresses", 5: "progressez"}[p.k]
        return jn(subj, pg, ch(["peu à peu", "pas à pas", "petit à petit"]), ctx()), [], [], True
    if t == 13:
        ce = {3: "cherche", 2: "cherches", 5: "cherchez"}[p.k]
        return jn(subj, ce, "sans cesse à", ch(["progresser", "bien faire", "approfondir"]), ctx(0.5)), [], [], True
    if t == 14:
        return jn("Sans doute", ch(["l'un des meilleurs exposés de la classe", "la meilleure copie du groupe",
                                    "la plus belle lecture du trimestre", "le meilleur oral de l'année"])), [], [], False
    if t == 15:
        return jn("Un peu juste", ch(["à l'écrit", "en orthographe", "au dernier contrôle", "en compréhension orale", ""])), [], [], False
    if t == 16:
        x = ch(["l'expression écrite s'est nettement améliorée", "la prononciation s'est affinée",
                "les copies gagnent en clarté", "l'oral gagne en assurance", "l'écriture devient plus lisible"])
        return cap(ch(["peu à peu, ", "pas à pas, ", "petit à petit, ", ""]) + x), [], [], False
    if t == 17:
        return jn(subj, p.avoir, "gagné en", ch(["assurance", "aisance", "autonomie", "maturité"]), ctx()), [], [], True
    if t == 18:
        return jn(ch(["De plus,", "En plus,"]), ch(["les devoirs maison sont toujours rendus à temps", "le cahier est très bien tenu",
                                                     "les exposés sont soignés", "l'investissement en EPS est réel"])), [], [], False
    return jn(ch(["Toujours", "Encore"]), ch(["un excellent trimestre", "de très bons résultats", "de beaux exposés", "une belle implication"]), ctx()), [], [], False


GEN = {"att": c_attente, "neg": c_negation, "pos": c_neutre, "pie": c_piege}

CLOT = ["Bon courage", "Courage", "Bravo", "Félicitations", "Bonnes vacances", "Encore bravo",
        "Bonne continuation", "Bon travail"]


def phrase(cat):
    p = personne()
    if cat == "attente":
        kinds = ["att"] + (["att"] if R.random() < 0.15 else [])
    elif cat == "negation":
        kinds = ["neg"] + (["neg"] if R.random() < 0.10 else [])
    elif cat == "mixte":
        kinds = ["neg", "att"]
        R.shuffle(kinds)
    elif cat == "piege":
        kinds = ["pie"] + (["pie"] if R.random() < 0.25 else [])
    else:
        kinds = ["pos"] + (["pos"] if R.random() < 0.5 else [])
    if cat in ("attente", "negation", "mixte"):
        if R.random() < 0.35:
            kinds.insert(0, ch(["pos", "pie", "pos"]))
    if cat == "piege" and R.random() < 0.25:
        kinds.insert(R.randrange(len(kinds) + 1), "pos")
    used = False
    cl = []
    for k in kinds:
        s = p.subj if not used else p.pron
        txt, n, a, u = GEN[k](p, s)
        txt = re.sub(r"\s+", " ", txt).strip()
        used = used or u
        cl.append((txt, n, a, k, u))
    # jonction
    out = []
    i = 0
    while i < len(cl):
        txt, n, a, k, pron = cl[i]
        if (i + 1 < len(cl) and k in ("pos", "pie") and cl[i + 1][3] in ("att", "neg")
                and cl[i + 1][0].startswith(p.pron + " ") and R.random() < 0.5):
            out.append(cap(txt) + ", mais " + cl[i + 1][0] + ".")
            i += 2
            continue
        fin = "." if not (k == "neg" and txt.startswith("N") and R.random() < 0.3) else " !"
        out.append(cap(txt) + fin)
        i += 1
    s = " ".join(out)
    if R.random() < 0.25:
        s = ch(TITRES) + " : " + s
    if R.random() < 0.25:
        if cat in ("attente", "negation", "mixte") and R.random() < 0.5:
            s += " " + {3: "Je compte sur " + ("lui." if p.g == "m" else "elle."),
                        2: "Je compte sur toi.", 5: "Je compte sur vous."}[p.k]
        else:
            s += " " + ch(CLOT) + ch([".", " !"])
    nies, att = [], []
    for txt, n, a, k, _ in cl:
        nies += n
        att += a
    return s, nies, att


TOK = re.compile(r"[a-zàâäçéèêëîïôöùûüÿœæ]+")
INTERDITS = {"plus", "davantage", "mieux", "assez", "très", "toujours", "encore", "beaucoup",
             "aucun", "aucune", "rien", "personne", "pas", "jamais", "falloir", "faut", "faudra",
             "faudrait", "devoir", "doit", "dois", "devez", "pouvoir", "peux", "peut", "savoir",
             "laisser", "laisse", "laissez", "faire", "fait", "fais", "faites", "aller", "vouloir",
             "être", "est", "es", "êtes", "avoir", "a", "as", "avez", "peu", "ne", "ni", "sans", "non"}


def valide(s, nies, att):
    toks = TOK.findall(s.lower())
    for w in nies + att:
        if w != w.lower() or w in INTERDITS or toks.count(w) != 1:
            return False
    if set(nies) & set(att) or len(set(nies)) != len(nies) or len(set(att)) != len(att):
        return False
    return True


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : test_oral_ecrit.py <sortie.json>")
    vus = set()
    res = []
    for cat, q in QUOTAS.items():
        n, essais = 0, 0
        while n < q:
            essais += 1
            if essais > q * 200:
                sys.exit("trop d'essais pour la catégorie %s" % cat)
            s, nies, att = phrase(cat)
            if s in vus or not valide(s, nies, att):
                continue
            if cat == "attente" and (not att or nies):
                continue
            if cat == "negation" and (not nies or att):
                continue
            if cat == "mixte" and (not nies or not att):
                continue
            if cat in ("piege", "neutre") and (nies or att):
                continue
            vus.add(s)
            res.append({"phrase": s, "nies": nies, "attendus": att, "cat": cat})
            n += 1
    R.shuffle(res)
    texte = json.dumps(res, ensure_ascii=False, indent=1)
    # vérifications finales
    try:
        relu = json.loads(texte)
    except ValueError as e:
        sys.exit("JSON invalide : %s" % e)
    if len(relu) != TOTAL:
        sys.exit("nombre de phrases %d ≠ %d" % (len(relu), TOTAL))
    if len({o["phrase"] for o in relu}) != TOTAL:
        sys.exit("doublon")
    for o in relu:
        toks = TOK.findall(o["phrase"].lower())
        for w in o["nies"] + o["attendus"]:
            if w not in toks:
                sys.exit("mot absent : %r dans %r" % (w, o["phrase"]))
        if set(o["nies"]) & set(o["attendus"]):
            sys.exit("mot nié et attendu : %r" % o["phrase"])
        if not valide(o["phrase"], o["nies"], o["attendus"]):
            sys.exit("phrase invalide : %r" % o["phrase"])
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(texte + "\n")
    compte = {}
    for o in relu:
        compte[o["cat"]] = compte.get(o["cat"], 0) + 1
    print(" ".join("%s=%d" % kv for kv in sorted(compte.items())), "total=%d" % len(relu))


if __name__ == "__main__":
    main()
