# -*- coding: utf-8 -*-
"""Jeu de test indépendant pour le détecteur de négations : bulletins complets.

Pour chaque élève fictif (E1 ... E400) et chaque trimestre, on écrit un bulletin
vu de plusieurs points de vue : professeur principal, synthèse du conseil de
classe, vie scolaire, disciplines (latin, grec, SES, NSI, philosophie,
spécialités, options, sections européennes, ULIS, SEGPA...). Chaque phrase de
ces textes devient une entrée {"phrase", "nies", "cat"}.

Convention de « nies » : les mots pleins dont le sens est nié, refusé ou dit
absent, tels qu'ils figurent dans la phrase, en minuscules ; jamais les petits
mots, modaux, auxiliaires, adverbes d'intensité ni les mots négatifs.

Usage : python -I tests/generateurs-test/test_conseils_classe.py <sortie.json>
Python standard uniquement, sortie déterministe (graine fixe).
"""
import json
import os
import random
import re
import sys

GRAINE = 20261204
NB_TOTAL = 2500
NB_NEG = 1400          # phrases avec négation
NB_SANS = NB_TOTAL - NB_NEG   # 1100 phrases sans négation (44 %)
NB_ELEVES = 400

VOY = "aeiouyàâäéèêëîïôöùûüœh"


def el(petit, mot):
    """Élision : el('de', 'attention') -> "d'attention"."""
    if mot and mot[0].lower() in VOY:
        return petit[:-1] + "'" + mot
    return petit + " " + mot


def cap(s):
    s = s.strip()
    return s[0].upper() + s[1:]


# --------------------------------------------------------------------------
# Lexique
# --------------------------------------------------------------------------
QADJ = [("attentif", "attentive"), ("sérieux", "sérieuse"), ("investi", "investie"),
        ("appliqué", "appliquée"), ("concentré", "concentrée"), ("rigoureux", "rigoureuse"),
        ("autonome", "autonome"), ("organisé", "organisée"), ("régulier", "régulière"),
        ("motivé", "motivée"), ("impliqué", "impliquée"), ("assidu", "assidue"),
        ("soigneux", "soigneuse"), ("curieux", "curieuse"), ("persévérant", "persévérante"),
        ("consciencieux", "consciencieuse"), ("studieux", "studieuse"),
        ("méthodique", "méthodique"), ("volontaire", "volontaire"),
        ("participatif", "participative"), ("précis", "précise"), ("réactif", "réactive"),
        ("engagé", "engagée"), ("productif", "productive"), ("efficace", "efficace"),
        ("mobilisé", "mobilisée"), ("travailleur", "travailleuse"), ("posé", "posée"),
        ("ponctuel", "ponctuelle"), ("enthousiaste", "enthousiaste")]

DEFADJ = [("bavard", "bavarde"), ("dissipé", "dissipée"), ("distrait", "distraite"),
          ("agité", "agitée"), ("passif", "passive"), ("nonchalant", "nonchalante"),
          ("timide", "timide"), ("dispersé", "dispersée"), ("désinvolte", "désinvolte"),
          ("étourdi", "étourdie"), ("brouillon", "brouillonne"), ("lent", "lente"),
          ("réservé", "réservée"), ("discret", "discrète"), ("hésitant", "hésitante")]

QNOUN = [("rigueur", "f"), ("méthode", "f"), ("régularité", "f"), ("concentration", "f"),
         ("attention", "f"), ("motivation", "f"), ("implication", "f"),
         ("investissement", "m"), ("application", "f"), ("soin", "m"),
         ("persévérance", "f"), ("curiosité", "f"), ("autonomie", "f"), ("maturité", "f"),
         ("organisation", "f"), ("constance", "f"), ("énergie", "f"), ("volonté", "f"),
         ("ambition", "f"), ("enthousiasme", "m"), ("intérêt", "m"), ("entrain", "m"),
         ("dynamisme", "m"), ("ténacité", "f"), ("vigilance", "f"), ("sérieux", "m"),
         ("assiduité", "f"), ("ponctualité", "f"), ("précision", "f"), ("écoute", "f")]

# verbes intransitifs (forme, préfixe pronominal)
VINTR = [("participe", ""), ("travaille", ""), ("révise", ""), ("investit", "s'"),
         ("implique", "s'"), ("écoute", ""), ("exprime", "s'"), ("intervient", ""),
         ("progresse", ""), ("entraîne", "s'"), ("applique", "s'"), ("concentre", "se "),
         ("persévère", ""), ("exerce", "s'"), ("engage", "s'"), ("lit", ""),
         ("mobilise", "se "), ("questionne", "")]

# verbes légers + nom (le nom porte la négation)
LIGHT = [("fait", "fait", "efforts"), ("fait", "fait", "progrès"),
         ("pose", "posé", "questions"), ("prend", "pris", "notes"),
         ("prend", "pris", "initiatives"), ("propose", "proposé", "idées"),
         ("fait", "fait", "exercices supplémentaires")]

# participes passés (auxiliaire avoir) + complément
AVPP = [("fourni", "le travail attendu"), ("rendu", "ses devoirs"), ("révisé", "ses leçons"),
        ("appris", "ses leçons"), ("rattrapé", "les cours de son absence"),
        ("respecté", "les délais"), ("tenu", "ses engagements"), ("saisi", "sa chance"),
        ("remis", "son dossier"), ("préparé", "les évaluations"),
        ("consolidé", "ses bases"), ("comblé", "ses lacunes"), ("corrigé", "ses erreurs"),
        ("relu", "ses copies"), ("terminé", "son projet"), ("exploité", "ses capacités"),
        ("approfondi", "ses connaissances"), ("retenu", "les conseils du premier conseil"),
        ("tiré", "profit des remarques"), ("trouvé", "le bon rythme"),
        ("mesuré", "l'importance de l'enjeu"), ("compris", "les attentes de la classe")]
INTRPP = ["progressé", "travaillé", "participé", "persévéré", "évolué", "réagi"]

# participes pronominaux (accord)
REFLPP = [("investi", "investie"), ("impliqué", "impliquée"), ("appliqué", "appliquée"),
          ("mobilisé", "mobilisée"), ("engagé", "engagée"), ("concentré", "concentrée"),
          ("exprimé", "exprimée"), ("entraîné", "entraînée"), ("organisé", "organisée"),
          ("exercé", "exercée")]

RES_PL = ["satisfaisants", "suffisants", "rassurants", "honorables", "convaincants",
          "brillants", "encourageants", "solides", "réguliers"]
RES_SG = ["satisfaisant", "suffisant", "rassurant", "honorable", "convaincant",
          "brillant", "encourageant", "solide", "réussi"]

NEGINF = [("se disperser", "disperser"), ("bavarder", "bavarder"),
          ("se décourager", "décourager"), ("relâcher ses efforts", "relâcher"),
          ("se reposer sur ses acquis", "reposer"), ("baisser les bras", "baisser"),
          ("négliger l'oral", "négliger"), ("se contenter du minimum", "contenter"),
          ("perdre de vue ses objectifs", "perdre"), ("s'éparpiller", "éparpiller"),
          ("remettre son travail au lendemain", "remettre"),
          ("céder à la facilité", "céder"), ("se laisser distraire", "distraire"),
          ("s'arrêter en si bon chemin", "arrêter"), ("se démobiliser", "démobiliser"),
          ("gâcher ses qualités", "gâcher"), ("s'endormir sur ses lauriers", "endormir"),
          ("bâcler ses devoirs", "bâcler"), ("confondre vitesse et précipitation", "confondre"),
          ("se replier sur soi", "replier"), ("laisser filer les révisions", "filer"),
          ("accumuler du retard", "accumuler")]

INFPOS = ["participer davantage", "poser des questions", "solliciter ses professeurs",
          "prendre la parole", "demander de l'aide", "s'exprimer à l'oral",
          "venir au tutorat", "approfondir ses lectures", "reformuler les consignes",
          "s'inscrire à l'aide aux devoirs", "défendre ses idées", "proposer ses réponses",
          "se tromper", "affirmer ses choix d'orientation"]
INFPOSV = ["participer davantage", "poser des questions", "solliciter vos professeurs",
           "prendre la parole", "demander de l'aide", "vous exprimer à l'oral",
           "venir au tutorat", "approfondir vos lectures", "reformuler les consignes",
           "défendre vos idées", "proposer vos réponses", "affirmer vos choix"]
OUBLIV = ["réviser régulièrement", "relire vos copies", "apporter votre matériel",
          "faire signer le carnet", "noter les devoirs dans l'agenda",
          "rendre vos travaux à temps", "apprendre vos leçons", "consulter l'ENT",
          "préparer vos fiches", "vous reposer avant les épreuves"]

# impératifs négatifs (texte, mot nié) ; forme vous et forme tu
IMPV = [("ne vous découragez pas", "découragez"), ("ne relâchez pas vos efforts", "relâchez"),
        ("ne baissez pas les bras", "baissez"), ("ne lâchez rien", "lâchez"),
        ("ne vous dispersez pas", "dispersez"),
        ("ne vous contentez pas du minimum", "contentez"),
        ("ne négligez pas l'oral", "négligez"),
        ("ne vous reposez pas sur vos acquis", "reposez"),
        ("ne perdez pas de vue vos objectifs", "perdez"),
        ("ne vous laissez pas distraire", "distraire"),
        ("ne vous y trompez pas", "trompez"), ("ne gâchez pas vos qualités", "gâchez"),
        ("ne remettez pas vos révisions à plus tard", "remettez"),
        ("ne vous y résignez pas", "résignez"), ("ne sous-estimez jamais l'écrit", None),
        ("ne bâclez plus vos devoirs", "bâclez"), ("ne vous endormez pas sur vos lauriers", "endormez")]
IMPT = [("ne te décourage pas", "décourage"), ("ne lâche rien", "lâche"),
        ("ne relâche pas tes efforts", "relâche"), ("ne te disperse pas", "disperse"),
        ("ne baisse pas les bras", "baisse"), ("ne te laisse pas distraire", "distraire"),
        ("ne néglige pas les leçons", "néglige"), ("ne te contente pas du minimum", "contente")]

POSIMPV = ["poursuivez vos efforts", "gardez cette dynamique", "persévérez",
           "continuez ainsi", "restez concentré", "travaillez votre oral",
           "consolidez vos bases", "approfondissez vos connaissances",
           "organisez mieux votre travail", "visez plus haut"]

QUALIF_TRIM = ["Excellent trimestre", "Très bon trimestre", "Bon trimestre",
               "Trimestre solide", "Trimestre encourageant", "Trimestre correct",
               "Trimestre fragile", "Trimestre en demi-teinte", "Trimestre décevant",
               "Trimestre très satisfaisant", "Trimestre inégal", "Trimestre prometteur"]

NIVEAUX = ["sixième", "cinquième", "quatrième", "troisième", "seconde", "première", "terminale"]
SUIV = {"sixième": "cinquième", "cinquième": "quatrième", "quatrième": "troisième",
        "troisième": "seconde générale", "seconde": "première générale",
        "première": "terminale"}
COL = {"sixième", "cinquième", "quatrième", "troisième"}
LYC = {"seconde", "première", "terminale"}
TOUS = COL | LYC

# discipline : (étiquette, "en X", travaux au pluriel, compétences, niveaux)
DISC = [
    ("latin", "en latin", ["versions", "traductions", "fiches de vocabulaire"],
     ["les déclinaisons", "le vocabulaire latin", "la syntaxe latine"],
     TOUS - {"sixième"}),
    ("grec", "en grec ancien", ["versions", "thèmes", "relevés de vocabulaire"],
     ["l'alphabet grec", "les déclinaisons grecques", "l'accentuation"],
     {"troisième"} | LYC),
    ("SES", "en SES", ["études de documents", "dissertations", "lectures de graphiques"],
     ["les outils statistiques", "les notions de base", "le calcul des taux de variation"], LYC),
    ("NSI", "en NSI", ["programmes", "projets", "algorithmes"],
     ["la syntaxe de Python", "les structures de données", "la récursivité"],
     {"première", "terminale"}),
    ("SNT", "en SNT", ["mini-projets", "activités en ligne", "exposés"],
     ["les notions de réseau", "les bases de la programmation"], {"seconde"}),
    ("philosophie", "en philosophie", ["dissertations", "explications de texte", "fiches de lecture"],
     ["la méthode de la dissertation", "les concepts du programme", "l'art de problématiser"],
     {"terminale"}),
    ("spécialité mathématiques", "en spécialité mathématiques",
     ["démonstrations", "devoirs maison", "exercices de recherche"],
     ["le calcul algébrique", "les suites", "le raisonnement par récurrence"],
     {"première", "terminale"}),
    ("mathématiques expertes", "en mathématiques expertes",
     ["devoirs maison", "problèmes ouverts", "démonstrations"],
     ["l'arithmétique", "les nombres complexes", "le calcul matriciel"], {"terminale"}),
    ("spécialité physique-chimie", "en spécialité physique-chimie",
     ["comptes rendus de TP", "protocoles", "exercices"],
     ["les bilans de matière", "les conversions d'unités", "la mécanique newtonienne"],
     {"première", "terminale"}),
    ("spécialité SVT", "en spécialité SVT", ["comptes rendus", "schémas", "exposés"],
     ["la démarche expérimentale", "le vocabulaire scientifique", "la génétique"],
     {"première", "terminale"}),
    ("HGGSP", "en HGGSP", ["croquis", "compositions", "exposés"],
     ["les repères chronologiques", "l'analyse de documents", "les notions de géopolitique"],
     {"première", "terminale"}),
    ("HLP", "en HLP", ["essais", "commentaires", "lectures cursives"],
     ["l'argumentation", "les références littéraires", "le vocabulaire philosophique"],
     {"première", "terminale"}),
    ("LLCER anglais", "en LLCER anglais", ["essays", "présentations orales", "lectures suivies"],
     ["la grammaire anglaise", "le vocabulaire littéraire", "l'analyse de texte"],
     {"première", "terminale"}),
    ("DGEMC", "en DGEMC", ["plaidoiries", "fiches d'arrêt", "exposés"],
     ["le vocabulaire juridique", "la méthode du cas pratique"], {"terminale"}),
    ("sciences de l'ingénieur", "en sciences de l'ingénieur", ["projets", "schémas", "maquettes"],
     ["la modélisation", "les chaînes d'énergie", "la simulation numérique"],
     {"première", "terminale"}),
    ("arts plastiques", "en option arts plastiques", ["productions", "carnets de recherche", "esquisses"],
     ["les techniques de dessin", "l'analyse d'œuvres", "la composition"], TOUS),
    ("musique", "en option musique", ["créations", "carnets de bord", "commentaires d'écoute"],
     ["la lecture de partitions", "le travail rythmique"], LYC),
    ("théâtre", "en option théâtre", ["fiches de lecture", "carnets de bord", "notes d'intention"],
     ["la mise en voix", "la mémorisation du texte", "le placement sur scène"], LYC),
    ("cinéma", "en cinéma-audiovisuel", ["courts métrages", "analyses de séquences", "scénarios"],
     ["le langage cinématographique", "le montage"], LYC),
    ("section européenne anglais", "en section européenne anglais", ["exposés", "débats", "présentations"],
     ["l'expression orale", "le vocabulaire spécifique"], {"quatrième", "troisième"} | LYC),
    ("section européenne espagnol", "en section européenne espagnol", ["exposés", "débats", "jeux de rôle"],
     ["la prononciation", "les temps du passé"], {"quatrième", "troisième"} | LYC),
    ("DNL", "en DNL histoire en anglais", ["exposés", "résumés", "comptes rendus"],
     ["le vocabulaire historique en anglais", "la prise de parole en continu"], LYC),
    ("ULIS", "au sein du dispositif ULIS", ["activités", "exercices", "projets"],
     ["la lecture", "le calcul mental", "les consignes écrites"], COL),
    ("SEGPA habitat", "en atelier habitat", ["réalisations", "fiches de suivi", "fiches techniques"],
     ["les règles de sécurité", "l'utilisation des outils", "la prise de mesures"],
     {"quatrième", "troisième"}),
    ("SEGPA HAS", "en atelier HAS", ["préparations", "fiches recettes", "réalisations"],
     ["les règles d'hygiène", "les techniques de base", "le service en salle"],
     {"quatrième", "troisième"}),
    ("italien", "en italien LV3", ["dialogues", "exercices", "exposés"],
     ["la conjugaison italienne", "le vocabulaire courant"], LYC),
    ("chinois", "en chinois", ["dictées", "dialogues", "exercices d'écriture"],
     ["les caractères", "les tons"], TOUS),
    ("EPS", "en EPS", ["fiches d'auto-évaluation", "carnets d'entraînement", "bilans de séance"],
     ["les règles de sécurité", "les techniques de course", "le placement collectif"], TOUS),
    ("chorale", "en chorale", ["fiches d'écoute", "carnets de chant", "fiches de paroles"],
     ["la justesse", "le placement de la voix"], COL),
    ("LCA", "en LCA latin", ["exposés", "traductions", "recherches"],
     ["la mythologie", "les racines latines"], {"cinquième", "quatrième", "troisième"}),
]

PREV = {2: "premier", 3: "deuxième"}
NEXT = {1: "deuxième", 2: "troisième"}


# --------------------------------------------------------------------------
# Contexte d'un bulletin
# --------------------------------------------------------------------------
class Ctx:
    def __init__(self, rng, num, g, t, niveau):
        self.rng = rng
        self.code = "E%d" % num
        self.g = g
        self.t = t
        self.niveau = niveau
        self.disc = None
        self.deja_nomme = False

    def ch(self, L):
        return self.rng.choice(L)

    def a(self, pair):
        return pair[0] if self.g == "m" else pair[1]

    def il(self):
        return "il" if self.g == "m" else "elle"

    def lui(self):
        return "lui" if self.g == "m" else "elle"

    def e(self, mot):
        """Accord féminin d'un participe."""
        return mot if self.g == "m" else mot + "e"

    def S(self):
        """Sujet : le code la première fois, puis surtout il/elle."""
        if not self.deja_nomme:
            self.deja_nomme = True
            return self.code
        r = self.rng.random()
        if r < 0.72:
            return self.il()
        if r < 0.88:
            return self.code
        return "cet élève" if self.g == "m" else "cette élève"

    def intro(self):
        t = self.t
        if t == 1:
            L = ["Pour ce premier trimestre, ", "Dès la rentrée, ", "En ce début d'année, ",
                 "Ce trimestre, ", "Depuis septembre, ", "Pour l'instant, "]
        elif t == 2:
            L = ["Contrairement au premier trimestre, ", "Par rapport au premier trimestre, ",
                 "Ce deuxième trimestre, ", "Comme au premier trimestre, ",
                 "Depuis janvier, ", "À mi-parcours, "]
        else:
            L = ["Contrairement au deuxième trimestre, ", "En cette fin d'année, ",
                 "Comme au trimestre précédent, ", "Sur l'ensemble de l'année, ",
                 "Ce dernier trimestre, ", "Depuis les vacances de printemps, "]
        return self.ch(L)

    def cadre(self):
        """(introduction, suffixe) : au plus un des deux."""
        r = self.rng.random()
        if r < 0.4:
            return self.intro(), ""
        if r < 0.75:
            suf = [" ce trimestre", " en classe", " depuis la rentrée", " pendant les cours",
                   " à la maison", " en ce moment", " cette année"]
            if self.disc:
                suf += [" " + self.disc[1]] * 4
            return "", self.ch(suf)
        return "", ""

    def en(self):
        return self.disc[1]

    def suiv(self):
        return SUIV.get(self.niveau)


# --------------------------------------------------------------------------
# Gabarits : chaque gabarit renvoie (texte, nies)
# --------------------------------------------------------------------------
GAB = {}


def G(section, genre, poids=1):
    def deco(f):
        GAB.setdefault(section, []).append((genre, f, poids))
        return f
    return deco


# ===================== professeur principal + disciplines (communs) ==========
for SEC in ("professeur_principal", "discipline"):

    @G(SEC, "negation", 3)
    def _n_pas_assez(c):
        a = c.a(c.ch(QADJ)); i, s = c.cadre()
        adv = c.ch(["pas assez", "pas suffisamment", "pas toujours", "pas encore assez",
                    "pas vraiment", "pas du tout"])
        return f"{i}{c.S()} n'est {adv} {a}{s}", [a]

    @G(SEC, "negation", 2)
    def _n_plus_aussi(c):
        a = c.a(c.ch(QADJ))
        ref = f"qu'au {PREV[c.t]} trimestre" if c.t > 1 else "qu'à la rentrée"
        tete = c.ch(["", "Malheureusement, ", "Hélas, ", "Depuis quelques semaines, "])
        return f"{tete}{c.S()} n'est plus aussi {a} {ref}", [a]

    @G(SEC, "negation", 3)
    def _n_refl(c):
        rp = c.a(c.ch(REFLPP)); i, s = c.cadre()
        adv = c.ch(["pas assez", "pas suffisamment", "jamais vraiment", "guère", "point",
                    "pas encore vraiment", "pas réellement", "plus"])
        return f"{i}{c.S()} ne s'est {adv} {rp}{s}", [rp]

    @G(SEC, "negation", 3)
    def _n_avoir(c):
        i, s = c.cadre()
        if c.rng.random() < 0.7:
            pp, obj = c.ch(AVPP)
            adv = c.ch(["pas", "pas encore", "toujours pas", "jamais", "pas vraiment"])
            return f"{i}{c.S()} n'a {adv} {pp} {obj}{s}", [pp]
        pp = c.ch(INTRPP)
        adv = c.ch(["pas", "guère", "pas assez", "pas suffisamment", "pas vraiment"])
        return f"{i}{c.S()} n'a {adv} {pp}{s}", [pp]

    @G(SEC, "negation", 3)
    def _n_light(c):
        v, pp, n = c.ch(LIGHT); i, s = c.cadre()
        tete = n.split()[0]
        if c.rng.random() < 0.65:
            adv = c.ch(["pas", "pas assez", "jamais", "plus", "guère", "pas suffisamment"])
            return f"{i}{c.S()} {el('ne', v)} {adv} {el('de', n)}{s}", [tete]
        adv = c.ch(["pas", "pas assez", "jamais", "guère"])
        return f"{i}{c.S()} n'a {adv} {pp} {el('de', n)}{s}", [tete]

    @G(SEC, "negation", 2)
    def _n_ni_noms(c):
        (n1, _), (n2, _) = c.rng.sample(QNOUN, 2); i, s = c.cadre()
        if c.rng.random() < 0.5:
            v = c.ch(["montre", "manifeste"])
            return f"{i}{c.S()} ne {v} ni {n1} ni {n2}{s}", [n1, n2]
        v = c.ch(["fait preuve", "témoigne"])
        return f"{i}{c.S()} ne {v} ni {el('de', n1)} ni {el('de', n2)}{s}", [n1, n2]

    @G(SEC, "negation", 2)
    def _n_ni_lieux(c):
        v, r = c.ch(VINTR)
        lieux = c.ch(["ni en classe ni à la maison", "ni à l'écrit ni à l'oral",
                      "ni en cours ni en dehors", "ni pendant les séances ni pendant les évaluations"])
        return f"{c.S()} {el('ne', r + v) if r else el('ne', v)} {lieux}", [v]

    @G(SEC, "negation", 2)
    def _n_ni_adj(c):
        p1, p2 = c.rng.sample(QADJ, 2); a1, a2 = c.a(p1), c.a(p2)
        if c.rng.random() < 0.5:
            return f"{c.S()} n'est ni {a1} ni {a2}", [a1, a2]
        return f"{c.S()} ne se montre ni {a1} ni {a2}", [a1, a2]

    @G(SEC, "negation", 3)
    def _n_manque(c):
        n, g = c.ch(QNOUN); i, s = c.cadre()
        r = c.rng.random()
        if r < 0.5:
            adv = c.ch(["", "encore ", "cruellement ", "beaucoup ", "trop souvent "])
            return f"{i}{c.S()} manque {adv}{el('de', n)}{s}", [n]
        if r < 0.75:
            suite = c.ch(["reste préoccupant", "est regrettable", "inquiète l'équipe pédagogique",
                          "pèse sur les résultats", "se ressent dans les évaluations"])
            poss = "son" if (g == "m" or n[0] in VOY) else "sa"
            return f"{poss.capitalize()} manque {el('de', n)} {suite}", [n]
        return f"{i}On note un manque {el('de', n)}{s}", [n]

    @G(SEC, "negation", 3)
    def _n_peu(c):
        i, s = c.cadre(); r = c.rng.random()
        if r < 0.35:
            a = c.a(c.ch(QADJ))
            v = c.ch(["est", "se montre", "paraît", "semble"])
            return f"{i}{c.S()} {v} {c.ch(['peu', 'bien peu', 'trop peu'])} {a}{s}", [a]
        if r < 0.65:
            v, rr = c.ch(VINTR)
            return f"{i}{c.S()} {rr}{v} {c.ch(['peu', 'bien peu', 'trop peu', 'très peu'])}{s}", [v]
        if r < 0.82:
            pp = c.ch(INTRPP)
            return f"{i}{c.S()} a {c.ch(['peu', 'trop peu', 'bien peu'])} {pp}{s}", [pp]
        n, _ = c.ch(QNOUN)
        v = c.ch(["montre", "manifeste", "témoigne"])
        return f"{i}{c.S()} {v} peu {el('de', n)}{s}", [n]

    @G(SEC, "negation", 2)
    def _n_aucun(c):
        n, g = c.ch(QNOUN); i, s = c.cadre()
        auc = "aucun" if g == "m" else "aucune"
        if c.rng.random() < 0.7:
            v = c.ch(["ne montre", "ne manifeste", "n'a montré", "n'a manifesté"])
            return f"{i}{c.S()} {v} {auc} {n}{s}", [n]
        w = c.ch(["progrès", "effort"])
        return f"{i}{c.S()} {c.ch(['ne fait', 'n’a fait'.replace('’', chr(39))])} aucun {w}{s}", [w]

    @G(SEC, "negation", 2)
    def _n_inf(c):
        txt, mot = c.ch(NEGINF)
        cadre = c.ch(["Il faut veiller à ne pas {x}", "{S} doit veiller à ne pas {x}",
                      "Attention à ne pas {x}", "Il est important de ne pas {x}",
                      "Il faudra apprendre à ne plus {x}", "Il convient de ne pas {x}",
                      "{S} doit apprendre à ne plus {x}", "Il s'agit désormais de ne plus {x}",
                      "Le principal défi sera de ne pas {x}", "Il faut surtout ne pas {x}"])
        return cadre.replace("{S}", c.S()).replace("{x}", txt), [mot]

    @G(SEC, "negation", 2)
    def _n_peur(c):
        inf = c.ch(INFPOS); r = c.rng.random()
        if r < 0.3:
            return f"Il ne faut pas avoir peur {el('de', inf)}", ["peur"]
        if r < 0.55:
            return f"{c.S()} ne doit pas avoir peur {el('de', inf)}", ["peur"]
        if r < 0.75:
            return f"{c.S()} ne doit pas hésiter à {inf}", ["hésiter"]
        if r < 0.9:
            return f"Il ne faut pas hésiter à {inf}", ["hésiter"]
        return f"{c.S()} ne doit pas craindre {el('de', inf)}", ["craindre"]

    @G(SEC, "negation", 1)
    def _n_loin(c, SEC=SEC):
        r = c.rng.random()
        if r < 0.4:
            suj = "Ses résultats" if SEC == "professeur_principal" else "Ses résultats " + c.en()
            return f"{suj} sont loin d'être {c.ch(RES_PL)}", None
        if r < 0.7:
            suj = c.ch(["Le bilan", "Ce trimestre", "Le travail fourni", "L'investissement"])
            if SEC == "discipline":
                suj += " " + c.en()
            return f"{suj} est loin d'être {c.ch(RES_SG)}", None
        a = c.a(c.ch(QADJ))
        return f"{c.S()} est encore loin d'être {a}", [a]

    @G(SEC, "negation", 2)
    def _n_plus_v(c):
        v, r = c.ch(VINTR); i, s = c.cadre()
        return f"{i}{c.S()} {el('ne', r + v)} {c.ch(['plus', 'plus guère', 'presque plus', 'jamais'])}{s}", [v]

    @G(SEC, "negation", 1)
    def _n_sans(c):
        r = c.rng.random(); i, s = c.cadre()
        if r < 0.4:
            n = c.ch(["méthode", "rigueur", "régularité", "conviction", "ambition",
                      "soin", "application", "organisation", "plaisir", "constance"])
            return f"{i}{c.S()} travaille sans {n}{s}", [n]
        if r < 0.6:
            n, g = c.ch(QNOUN)
            adj = "réel" if g == "m" else "réelle"
            return f"{c.S()} a abordé ce trimestre sans {adj} {n}", [n]
        phr = c.ch([("répond sans réfléchir", "réfléchir"), ("intervient sans lever la main", "lever"),
                    ("rend ses devoirs sans les relire", "relire"),
                    ("s'est présenté aux évaluations sans avoir révisé", "révisé"),
                    ("recopie les corrections sans les comprendre", "comprendre"),
                    ("avance sans vérifier ses résultats", "vérifier")])
        txt, mot = phr
        if c.g == "f":
            txt = txt.replace("présenté", "présentée")
        return f"{i}{c.S()} {txt}{s}", [mot]

    @G(SEC, "negation", 1)
    def _n_non(c, SEC=SEC):
        r = c.rng.random()
        if r < 0.6:
            n, p = c.ch([("devoirs", "rendus"), ("leçons", "apprises"), ("exercices", "corrigés"),
                         ("travaux", "remis"), ("évaluations", "rattrapées"),
                         ("fiches", "complétées")])
            lieu = " " + c.en() if SEC == "discipline" else c.ch([" ce trimestre", "", " cette période"])
            return f"{c.ch(['Trop de', 'Plusieurs', 'Encore des', 'Beaucoup de'])} {n} non {p}{lieu}", [p]
        n, a = c.ch([("Des progrès", "négligeables"), ("Un investissement", "négligeable"),
                     ("Une amélioration", "négligeable"), ("Des efforts", "négligeables")])
        return f"{n} non {a} {c.ch(['ce trimestre', 'depuis la rentrée', 'à souligner'])}", [a]

    @G(SEC, "negation", 1)
    def _n_rien(c, SEC=SEC):
        r = c.rng.random()
        if r < 0.5:
            pp = c.ch(["révisé", "appris", "rendu", "préparé", "relu", "corrigé"])
            lieu = " " + c.en() if SEC == "discipline" else ""
            return f"{c.S()} n'a rien {pp}{lieu} {c.ch(['ce trimestre', 'pour cette évaluation', 'depuis des semaines'])}", [pp]
        if r < 0.75:
            return f"{c.S()} {c.ch(['ne lâche rien', 'n’a rien lâché'.replace('’', chr(39))])}", None
        return f"{c.S()} ne comprend rien {c.ch(['aux consignes', 'au chapitre en cours', 'aux attentes'])}", ["comprend"]

    @G(SEC, "negation", 1)
    def _n_s_en_y(c):
        r = c.rng.random()
        if r < 0.5:
            pp = c.ch(["soucié", "préoccupé", "inquiété", "saisi", "servi", "plaint"])
            adv = c.ch(["pas", "jamais", "guère"])
            lead = c.ch(["", "Un accompagnement était proposé, mais ", "Malgré nos alertes, "])
            return f"{lead}{c.S()} ne s'en est {adv} {c.e(pp)}", [c.e(pp)]
        if r < 0.8:
            pp = c.ch(["intéressé", "préparé", "habitué", "investi", "résolu"])
            adv = c.ch(["pas", "jamais vraiment", "pas assez", "guère"])
            return f"{c.S()} ne s'y est {adv} {c.e(pp)}", [c.e(pp)]
        return f"{c.S()} n'y a pas consacré {c.ch(['assez de temps', 'suffisamment de temps', 'le temps nécessaire'])}", ["consacré"]


# finalisation des gabarits à nies calculés après coup (loin d'être, rien lâché)
def _nies_auto(txt):
    m = re.search(r"loin d'être (\w+)$", txt)
    if m:
        return [m.group(1)]
    m = re.search(r"lâch\w+", txt)
    if m:
        return [m.group(0)]
    raise ValueError(txt)


# ===================== professeur principal seul ============================
P = "professeur_principal"


@G(P, "negation", 3)
def _p_imp(c):
    r = c.rng.random()
    if r < 0.45:
        txt, mot = c.ch([x for x in IMPV if x[1]])
        lead = c.ch(["", c.code + ", ", "Surtout, ", "Au prochain trimestre, " if c.t < 3 else "Pour l'an prochain, "])
        return f"{lead}{txt}", [mot]
    if r < 0.65:
        return f"N'hésitez pas à {c.ch(INFPOSV)}", ["hésitez"]
    if r < 0.8:
        return f"N'oubliez pas {el('de', c.ch(OUBLIV))}", ["oubliez"]
    txt, mot = c.ch(IMPT)
    return f"{c.ch(['', c.code + ', ', 'Courage, '])}{txt}", [mot]


@G(P, "negation", 1)
def _p_rien_perdu(c):
    r = c.rng.random()
    if r < 0.5:
        suite = c.ch(["", ", à condition de se ressaisir", ", mais il faut réagir vite",
                      f" pour le {NEXT[c.t]} trimestre" if c.t < 3 else " pour l'an prochain",
                      ", à condition de travailler régulièrement"])
        return f"Rien n'est perdu{suite}", ["perdu"]
    if r < 0.75:
        return f"Rien n'est {c.ch(['encore joué', 'joué pour autant'])}", ["joué"]
    return f"Rien n'est acquis {c.ch(['pour autant', 'définitivement', 'à ce stade'])}", ["acquis"]


@G(P, "negation", 1)
def _p_manque_pas(c):
    q = c.ch(["qualités", "ressources", "potentiel", "talent", "bonne volonté", "idées",
              "capacités", "atouts"])
    return f"{c.S()} ne manque pas {el('de', q)}", ["manque"]


@G(P, "negation", 1)
def _p_personne(c):
    r = c.rng.random()
    if r < 0.35:
        return f"Personne ne doute de {c.ch(['ses capacités', 'son potentiel', 'sa bonne volonté'])}", ["doute"]
    if r < 0.55:
        n, g = c.ch(QNOUN)
        poss = "son" if (g == "m" or n[0] in VOY) else "sa"
        return f"Personne ne conteste {poss} {n}", ["conteste"]
    if r < 0.8:
        ind = c.e("indifférent")
        return f"{c.S()} ne laisse personne {ind}", [ind]
    v = c.ch(["écoute", "dérange", "gêne", "sollicite"])
    return f"{c.S()} {el('ne', v)} personne", [v]


@G(P, "negation", 1)
def _p_pas_de(c):
    n, mot = c.ch([("Pas assez de travail personnel", "travail"),
                   ("Toujours pas de progrès visibles", "progrès"),
                   ("Pas d'investissement réel", "investissement"),
                   ("Pas de véritable implication", "implication"),
                   ("Pas d'efforts notables", "efforts"),
                   ("Pas de régularité dans le travail", "régularité"),
                   ("Pas encore de méthode de travail", "méthode")])
    return f"{n} {c.ch(['ce trimestre', 'depuis la rentrée', 'dans la plupart des matières'])}", [mot]


@G(P, "negation", 1)
def _p_falloir_que(c):
    v = c.ch([("relâche ses efforts", "relâche"), ("se décourage", "décourage"),
              ("se disperse à nouveau", "disperse"), ("perde confiance", "perde")])
    if c.rng.random() < 0.5:
        return f"Il ne faudrait pas {el('que', c.S())} {v[0]}", [v[1]]
    return f"Il ne faudrait pas que les résultats {c.ch(['baissent', 'chutent', 'se dégradent'])}", None


@G(P, "negation", 1)
def _p_vous(c):
    r = c.rng.random()
    if r < 0.4:
        a = c.a(c.ch(QADJ))
        return f"{c.code}, vous n'êtes pas {c.ch(['assez', 'toujours', 'suffisamment'])} {a}", [a]
    if r < 0.7:
        rp = c.a(c.ch(REFLPP))
        return f"Vous ne vous êtes pas {c.ch(['assez', 'suffisamment', 'vraiment'])} {rp} ce trimestre", [rp]
    pp, obj = c.ch([("fourni", "le travail demandé"), ("rendu", "vos devoirs"),
                    ("révisé", "vos leçons"), ("tenu", "vos engagements"), ("saisi", "votre chance")])
    return f"Vous n'avez pas {pp} {obj}", [pp]


@G(P, "negation", 1)
def _p_orientation(c):
    s = c.suiv()
    if not s:
        return f"Le projet d'études supérieures n'est pas {c.ch(['assez précis', 'encore défini', 'réaliste en l’état'.replace('’', chr(39))])}", None
    r = c.rng.random()
    if r < 0.5:
        return f"Le passage en {s} n'est pas envisageable en l'état", ["envisageable"]
    return f"Ce niveau ne suffira pas en {s}", ["suffira"]


# ---- professeur principal : sans négation
@G(P, "affirmation", 3)
def _p_a_adj(c):
    p1, p2 = c.rng.sample(QADJ, 2); i, s = c.cadre()
    return f"{i}{c.S()} est {c.a(p1)} et {c.a(p2)}{s}", []


@G(P, "affirmation", 2)
def _p_a_refl(c):
    rp = c.a(c.ch(REFLPP)); i, s = c.cadre()
    return f"{i}{c.S()} s'est {c.ch(['bien', 'pleinement', 'davantage', 'réellement', 'sérieusement'])} {rp}{s}", []


@G(P, "affirmation", 2)
def _p_a_avoir(c):
    pp, obj = c.ch(AVPP); i, s = c.cadre()
    return f"{i}{c.S()} a {c.ch(['', 'bien ', 'enfin ', 'largement '])}{pp} {obj}{s}", []


@G(P, "affirmation", 2)
def _p_a_trim(c):
    q = c.ch(QUALIF_TRIM)
    suite = c.ch(["", f" pour {c.code}", " dans l'ensemble", ", porté par de bons résultats",
                  " malgré des résultats contrastés", ", à confirmer au prochain bilan"])
    return f"{q}{suite}", []


@G(P, "affirmation", 2)
def _p_a_preuve(c):
    (n1, _), (n2, _) = c.rng.sample(QNOUN, 2)
    return f"{c.S()} fait preuve {el('de', n1)} et {el('de', n2)}", []


@G(P, "affirmation", 1)
def _p_a_compar(c):
    if c.t == 1:
        return f"{c.S()} s'est {c.ch(['vite', 'rapidement', 'bien'])} {c.e('adapté')} au rythme de la {c.niveau}", []
    if c.rng.random() < 0.5:
        return f"{c.S()} est plus {c.a(c.ch(QADJ))} qu'au {PREV[c.t]} trimestre", []
    return f"{c.S()} est moins {c.a(c.ch(DEFADJ))} qu'au {PREV[c.t]} trimestre", []


@G(P, "affirmation", 2)
def _p_a_imp(c):
    lead = c.ch(["", c.code + ", ", "Courage : "])
    fin = "" if c.t == 3 else c.ch(["", f" au {NEXT[c.t]} trimestre"])
    txt = c.ch(POSIMPV)
    if c.g == "f":
        txt = txt.replace("restez concentré", "restez concentrée")
    return f"{lead}{txt}{fin}", []


@G(P, "affirmation", 1)
def _p_a_faut(c):
    return f"Il faut {c.ch(['maintenant', 'désormais', 'à présent'])} {c.ch(INFPOS + ['gagner en confiance', 'travailler plus régulièrement', 'consolider les acquis'])}", []


@G(P, "affirmation", 1)
def _p_a_gagner(c):
    n, _ = c.ch(QNOUN)
    return f"{c.S()} doit encore gagner en {n}", []


@G(P, "affirmation", 1)
def _p_a_resultats(c):
    return f"Les résultats sont {c.ch(RES_PL)} dans {c.ch(['toutes les disciplines', 'la plupart des matières', 'les matières scientifiques', 'les matières littéraires'])}", []


@G(P, "affirmation", 1)
def _p_a_orient(c):
    s = c.suiv()
    if not s:
        return f"Le projet d'études de {c.code} est {c.ch(['cohérent', 'mûrement réfléchi', 'ambitieux et réaliste'])}", []
    return f"Le passage en {s} est {c.ch(['envisageable', 'tout à fait possible', 'à préparer dès maintenant'])}", []


# ---- professeur principal : tournures trompeuses
@G(P, "piege", 1)
def _p_peu_a_peu(c):
    n, _ = c.ch(QNOUN)
    return c.ch([f"{c.S()} prend peu à peu confiance en {c.lui()}",
                 f"{c.S()} gagne peu à peu en {n}",
                 f"Les résultats s'améliorent peu à peu",
                 f"Peu à peu, {c.S()} trouve sa place dans la classe"]), []


@G(P, "piege", 1)
def _p_pas_a_pas(c):
    return c.ch([f"{c.S()} progresse pas à pas",
                 f"{c.S()} construit pas à pas {c.ch(['sa méthode', 'son projet', 'ses repères'])}",
                 f"Pas à pas, {c.S()} reprend confiance"]), []


@G(P, "piege", 1)
def _p_sans_cesse(c):
    return c.ch([f"{c.S()} travaille sans relâche",
                 f"{c.S()} cherche sans cesse à progresser",
                 f"{c.S()} s'investit sans relâche dans la vie de la classe",
                 f"{c.S()} se remet sans cesse en question",
                 f"{c.S()} a sans doute les moyens de réussir",
                 f"C'est sans doute le meilleur trimestre de {c.code}"]), []


@G(P, "piege", 2)
def _p_ne_que(c):
    r = c.rng.random()
    if r < 0.25:
        return c.ch(["Je ne peux que vous encourager à poursuivre",
                     "Je ne peux que vous féliciter", "On ne peut que s'en réjouir",
                     "L'équipe ne peut que saluer ces progrès"]), []
    if r < 0.5:
        return f"{c.S()} n'a qu'à poursuivre {c.ch(['ainsi', 'dans cette voie', 'sur cette lancée'])}", []
    if r < 0.75:
        return f"{c.S()} ne demande qu'à {c.ch(['progresser', 'bien faire', 'apprendre', 'réussir'])}", []
    return f"Il ne tient qu'à {c.lui()} de {c.ch(['réussir', 'confirmer ces progrès', 'viser plus haut'])}", []


@G(P, "piege", 1)
def _p_non_seulement(c):
    p1, p2 = c.rng.sample(QADJ, 2)
    if c.rng.random() < 0.6:
        return f"{c.S()} est non seulement {c.a(p1)} mais aussi {c.a(p2)}", []
    return f"Non seulement {c.S()} a progressé, mais {c.il()} aide aussi ses camarades", []


@G(P, "piege", 1)
def _p_plus_que(c):
    r = c.rng.random()
    if r < 0.4:
        return f"Des résultats plus que {c.ch(RES_PL)}", []
    if r < 0.7:
        return f"Un trimestre plus que {c.ch(RES_SG)}", []
    return f"{c.S()} est plus {c.a(c.ch(QADJ))} que jamais", []


@G(P, "piege", 1)
def _p_un_peu(c):
    return c.ch([f"{c.S()} est un peu {c.a(c.ch(DEFADJ))} en classe",
                 f"Les résultats sont un peu justes",
                 f"{c.S()} doit participer un peu plus",
                 f"Un peu plus de régularité serait bienvenu",
                 f"{c.S()} reste un peu {c.e('juste')} dans les matières scientifiques"]), []


@G(P, "piege", 1)
def _p_depuis_peu(c):
    return c.ch([f"Depuis peu, {c.S()} participe davantage",
                 f"Depuis peu, {c.S()} s'organise mieux",
                 f"Les progrès devraient se confirmer d'ici peu",
                 f"Un bilan d'étape sera fait sous peu avec {c.code} et sa famille"]), []


@G(P, "piege", 1)
def _p_expletif(c):
    r = c.rng.random()
    if r < 0.4:
        return f"Il faut se ressaisir avant qu'il ne soit trop tard", []
    if r < 0.7:
        return f"{c.S()} a mieux réussi qu'on ne l'espérait", []
    ref = f"au {PREV[c.t]} trimestre" if c.t > 1 else "en septembre"
    return f"{c.S()} est plus {c.a(c.ch(QADJ))} qu'{c.il()} ne l'était {ref}", []


@G(P, "piege", 1)
def _p_personne_nom(c):
    return f"{c.ch([c.code + ' est', 'C’est'.replace('’', chr(39))])} une personne {c.ch(['agréable', 'attachante', 'bienveillante', 'de confiance', 'discrète et fiable', 'généreuse'])}", []


@G(P, "piege", 1)
def _p_point(c):
    (n1, _), (n2, _) = c.rng.sample(QNOUN, 2)
    return c.ch([f"Les points forts de ce trimestre : {n1} et {n2}",
                 f"Le point à améliorer reste l'oral",
                 f"Un point positif : la qualité des devoirs maison",
                 f"Un point sera fait avec la famille à la mi-trimestre"]), []


@G(P, "piege", 1)
def _p_pas_mal(c):
    return c.ch([f"{c.S()} a fait pas mal de progrès",
                 f"Ses premiers pas en {c.niveau} sont {c.ch(['encourageants', 'prometteurs', 'réussis'])}",
                 f"{c.S()} a évité les faux pas de l'an dernier"]), []


# ===================== conseil de classe ====================================
K = "conseil_classe"
MENTIONS = [("félicitations", "f"), ("compliments", "m"), ("encouragements", "m")]


@G(K, "negation", 2)
def _k_accord(c):
    m, g = c.ch(MENTIONS); r = c.rng.random()
    if r < 0.3:
        return f"Le conseil ne peut pas accorder les {m} ce trimestre", ["accorder"]
    if r < 0.6:
        p = "accordées" if g == "f" else "accordés"
        return f"Les {m} n'ont pas été {p} en raison {c.ch(['du comportement', 'des absences', 'du manque d’assiduité'.replace('’', chr(39)), 'de résultats trop fragiles'])}", [p]
    if r < 0.8:
        return f"Pas de {m} ce trimestre", [m]
    (m1, _), (m2, _) = c.rng.sample(MENTIONS, 2)
    return f"Le conseil n'accorde ni {m1} ni {m2}", [m1, m2]


@G(K, "negation", 2)
def _k_divers(c):
    r = c.rng.random()
    if r < 0.15:
        return f"Le conseil ne doute pas que {c.S()} saura {c.ch(['rebondir', 'se ressaisir', 'réagir'])}", ["doute"]
    if r < 0.3:
        return f"Le conseil ne se satisfait pas de {c.ch(['ces résultats', 'ce bilan', 'ce trimestre'])}", ["satisfait"]
    if r < 0.42 and c.suiv():
        return f"Le conseil ne s'oppose pas au passage en {c.suiv()}", ["oppose"]
    if r < 0.55:
        return f"Le comportement de {c.code} n'est pas {c.ch(['acceptable', 'tolérable', 'admissible'])}", None
    if r < 0.65:
        return f"Le conseil ne tolérera plus {c.ch(['de tels écarts', 'ces bavardages', 'ces retards répétés'])}", ["tolérera"]
    if r < 0.75:
        return f"Aucune mention n'est attribuée ce trimestre", ["attribuée"]
    if r < 0.87:
        rp = c.a(c.ch(REFLPP))
        return f"Le conseil regrette que {c.S()} ne se soit pas davantage {rp}", [rp]
    return f"Le conseil ne renouvelle pas les {c.ch(['félicitations', 'compliments', 'encouragements'])} du {PREV.get(c.t, 'premier')} trimestre", ["renouvelle"]


@G(K, "negation", 2)
def _k_mise_en_garde(c):
    r = c.rng.random()
    if r < 0.45:
        n = c.ch(["travail", "sérieux", "rigueur", "régularité", "investissement", "assiduité"])
        return f"Mise en garde pour le manque {el('de', n)}", [n]
    if r < 0.75:
        a = c.ch(["acceptable", "conforme aux attentes", "toléré", "respectueux des règles"])
        return f"Mise en garde : un comportement non {a}", [a.split()[0]]
    return f"Mise en garde : {c.S()} ne fournit pas {c.ch(['un travail suffisant', 'le travail attendu', 'assez de travail'])}", ["fournit"]


@G(K, "affirmation", 3)
def _k_aff(c):
    r = c.rng.random()
    q = c.ch(["excellent", "remarquable", "très réussi", "solide", "brillant"])
    if r < 0.2:
        return f"Félicitations du conseil de classe pour un trimestre {q}", []
    if r < 0.35:
        return f"Compliments du conseil pour {c.ch(['un travail sérieux', 'de bons résultats', 'une belle implication', 'des progrès réguliers'])}", []
    if r < 0.5:
        return f"Encouragements du conseil : {c.S()} doit poursuivre ses efforts", []
    if r < 0.6:
        return f"Mise en garde pour le travail : {c.S()} doit se ressaisir rapidement", []
    if r < 0.67:
        return f"Mise en garde pour le comportement", []
    if r < 0.8:
        return f"Le conseil adresse ses {c.ch(['félicitations', 'compliments', 'encouragements'])} à {c.code}", []
    if r < 0.9 and c.suiv():
        return f"Avis favorable au passage en {c.suiv()}", []
    return f"Le conseil félicite {c.code} pour {c.ch(['sa régularité', 'ses progrès', 'son implication', 'son attitude exemplaire'])}", []


@G(K, "piege", 2)
def _k_piege(c):
    return c.ch([f"Le conseil ne peut que se réjouir de {c.ch(['ces progrès', 'ce redressement', 'ce bilan'])}",
                 f"Le conseil encourage {c.code} à continuer sans relâche",
                 f"Le conseil espère que les progrès se confirmeront d'ici peu",
                 f"Le conseil souhaite que {c.S()} se reprenne avant qu'il ne soit trop tard",
                 f"Les compliments sont plus que mérités",
                 f"Le conseil n'a qu'un souhait : que {c.S()} poursuive dans cette voie",
                 f"Le conseil salue non seulement les résultats mais aussi l'attitude de {c.code}",
                 f"Les encouragements saluent des progrès réalisés pas à pas",
                 f"Les résultats de {c.code} s'améliorent peu à peu, ce qui lui vaut les encouragements",
                 f"Le conseil fera le point au {NEXT.get(c.t, 'prochain')} trimestre"]), []


# ===================== vie scolaire =========================================
V = "vie_scolaire"


@G(V, "negation", 4)
def _v_neg(c):
    r = c.rng.random()
    if r < 0.1:
        return f"{c.S()} ne respecte pas {c.ch(['le règlement intérieur', 'les horaires', 'les consignes de sécurité'])}", ["respecte"]
    if r < 0.18:
        return f"{c.S()} n'a pas fait signer son carnet de correspondance", ["signer"]
    if r < 0.25:
        return f"Le carnet de correspondance n'est {c.ch(['jamais', 'pas toujours', 'pas'])} signé", ["signé"]
    if r < 0.33:
        return f"Les absences ne sont {c.ch(['pas toujours', 'pas', 'jamais'])} justifiées", ["justifiées"]
    if r < 0.4:
        return f"{c.ch(['Plusieurs', 'Trop de', 'Deux', 'Trois', 'Quatre'])} absences non justifiées ce trimestre", ["justifiées"]
    if r < 0.47:
        p = c.e("présenté")
        return f"{c.S()} ne s'est pas {p} {c.ch(['à la retenue', 'aux heures de permanence', 'au rattrapage', 'à sa convocation'])}", [p]
    if r < 0.53:
        return f"{c.S()} ne {c.ch(['bavarde', 'perturbe'])} plus en permanence", None
    if r < 0.6:
        n = c.ch(["absence", "retard", "sanction", "exclusion de cours", "oubli de carnet"])
        return f"Pas {el('de', n)} ce trimestre", [n.split()[0]]
    if r < 0.66:
        return f"Aucun {c.ch(['incident', 'retard', 'manquement'])} n'a été {c.ch(['signalé', 'relevé'])}", None
    if r < 0.71:
        return f"{c.S()} ne dérange personne en étude", ["dérange"]
    if r < 0.76:
        return f"{c.S()} n'apporte {c.ch(['jamais', 'pas toujours'])} son matériel", ["apporte"]
    if r < 0.81:
        a = c.a(("respectueux", "respectueuse"))
        return f"{c.S()} ne se montre pas toujours {a} envers les surveillants", [a]
    if r < 0.86:
        return f"{c.S()} n'a pas été {c.e('sanctionné')} ce trimestre", [c.e("sanctionné")]
    if r < 0.9:
        return f"{c.S()} ne s'est jamais {c.e('absenté')}", [c.e("absenté")]
    if r < 0.94:
        return f"Aucune sanction n'a été prononcée", ["prononcée"]
    if r < 0.97:
        return f"Le comportement au self n'est pas {c.ch(['correct', 'acceptable'])}", None
    return f"Les retards ne diminuent pas", ["diminuent"]


@G(V, "affirmation", 3)
def _v_aff(c):
    n = c.rng.randint(2, 9)
    return c.ch([f"Assiduité {c.ch(['exemplaire', 'irréprochable', 'correcte'])} ce trimestre",
                 f"{c.S()} est {c.a(('ponctuel', 'ponctuelle'))} et {c.a(('respectueux', 'respectueuse'))} des règles",
                 f"Comportement {c.ch(['correct', 'calme', 'agréable'])} en permanence",
                 f"{c.S()} a manqué {n} demi-journées ce trimestre",
                 f"{n} retards relevés ce trimestre",
                 f"{c.S()} fréquente régulièrement le CDI",
                 f"{c.S()} est {c.e('délégué')} de classe et assume ce rôle avec sérieux",
                 f"Les retards du matin doivent cesser",
                 f"{c.S()} a été {c.e('exclu')} de cours une fois pour bavardage",
                 f"Absences régulièrement justifiées par la famille"]), []


@G(V, "piege", 2)
def _v_piege(c):
    return c.ch([f"{c.S()} ne s'est {c.e('absenté')} qu'une seule fois",
                 f"{c.S()} n'a eu que {c.ch(['deux', 'trois', 'quelques'])} retards",
                 f"Les retards diminuent peu à peu",
                 f"{c.S()} est une personne sur qui l'on peut compter",
                 f"Les absences doivent être régularisées avant qu'il ne soit trop tard",
                 f"Le point sur les absences sera fait avec la famille",
                 f"{c.S()} est un peu trop {c.a(('bavard', 'bavarde'))} en permanence",
                 f"{c.S()} est depuis peu {c.e('délégué')} suppléant",
                 f"{c.S()} rappelle sans cesse les règles à ses camarades"]), []


# ===================== disciplines (gabarits propres) =======================
D = "discipline"


@G(D, "negation", 2)
def _d_rendu(c):
    t = c.ch(c.disc[2]); r = c.rng.random()
    if r < 0.4:
        return f"{cap(c.en())}, {c.S()} n'a pas rendu ses {t}", ["rendu"]
    if r < 0.7:
        return f"{c.S()} ne rend {c.ch(['jamais', 'pas', 'plus'])} ses {t} à temps", ["rend"]
    return f"{c.S()} ne travaille pas assez ses {t}", ["travaille"]


@G(D, "negation", 2)
def _d_maitrise(c):
    sk = c.ch(c.disc[3])
    r = c.rng.random()
    if r < 0.6:
        return f"{c.S()} ne maîtrise pas encore {sk}", ["maîtrise"]
    return f"{c.S()} ne connaît {c.ch(['pas', 'toujours pas', 'guère'])} {sk}", ["connaît"]


@G(D, "negation", 2)
def _d_divers(c):
    t = c.ch(c.disc[2]); r = c.rng.random()
    if r < 0.15:
        n, _ = c.ch(QNOUN)
        return f"Les {t} manquent {el('de', n)}", [n]
    if r < 0.3:
        return f"Rien n'a été rendu {c.en()} ce trimestre", ["rendu"]
    if r < 0.42:
        return f"Les bases {c.en()} ne sont pas {c.ch(['acquises', 'consolidées'])}", None
    if r < 0.52:
        return f"{c.S()} n'ose pas encore prendre la parole {c.en()}", ["ose"]
    if r < 0.62:
        return f"{c.S()} n'a pas encore trouvé ses marques {c.en()}", ["trouvé"]
    if r < 0.7:
        return f"Le niveau {c.en()} n'est plus suffisant", ["suffisant"]
    if r < 0.78:
        return f"{c.S()} n'exploite pas ses capacités {c.en()}", ["exploite"]
    if r < 0.86:
        return f"{c.S()} rend ses {t} sans {c.ch(['soin', 'application', 'relecture'])}", None
    if r < 0.93:
        return f"Le projet {c.en()} n'a pas abouti", ["abouti"]
    return f"Pas assez de travail personnel {c.en()}", ["travail"]


@G(D, "affirmation", 4)
def _d_aff(c):
    t = c.ch(c.disc[2]); sk = c.ch(c.disc[3])
    return c.ch([f"{cap(c.en())}, {c.S()} obtient de {c.ch(['bons', 'très bons', 'excellents'])} résultats",
                 f"Excellent travail {c.en()}",
                 f"Ses {t} témoignent d'un réel investissement",
                 f"{c.S()} s'est bien {c.a(c.ch(REFLPP))} {c.en()}",
                 f"{c.S()} maîtrise désormais {sk}",
                 f"{cap(c.en())}, {c.S()} participe volontiers et avec pertinence",
                 f"{c.S()} doit consolider {sk}",
                 f"{c.S()} est {c.a(c.ch(QADJ))} {c.en()}",
                 f"Des progrès nets {c.en()}, notamment dans les {t}",
                 f"{c.S()} a rattrapé son retard {c.en()}",
                 f"Bon ensemble {c.en()}, à poursuivre",
                 f"Il faut revoir {sk} avant l'évaluation"]), []


@G(D, "piege", 3)
def _d_piege(c):
    t = c.ch(c.disc[2]); sk = c.ch(c.disc[3])
    return c.ch([f"{c.S()} progresse pas à pas {c.en()}",
                 f"{c.S()} révise sans relâche ses {t}",
                 f"{c.S()} a fait pas mal de progrès {c.en()}",
                 f"{c.S()} n'a qu'à consolider {sk} pour réussir",
                 f"Non seulement {c.S()} réussit ses {t}, mais {c.il()} aide aussi ses camarades",
                 f"Ses premiers pas {c.en()} sont encourageants",
                 f"Ses résultats {c.en()} sont plus que {c.ch(RES_PL)}",
                 f"{c.S()} est un peu {c.e('juste')} {c.en()}",
                 f"{c.S()} a rejoint ce groupe depuis peu et s'adapte bien",
                 f"Un point fort {c.en()} : ses {t}",
                 f"{c.S()} a mieux réussi {c.en()} qu'on ne l'attendait",
                 f"{c.S()} maîtrise peu à peu {sk}",
                 f"{c.S()} s'entraîne sans cesse sur ses {t}",
                 f"{c.S()} ne pense qu'à progresser {c.en()}",
                 f"Les {t} sont sans doute son point fort"]), []


# --------------------------------------------------------------------------
# Production
# --------------------------------------------------------------------------
INTERDITS = set("""ne n pas de d se s en y le la les l un une des du au aux et ou
falloir faut faudra faudrait devoir doit doivent dû pouvoir peut peux pourra savoir sait su
laisser laisse faire fait vouloir veut aller va être est sont été avoir a ont eu
assez toujours très encore suffisamment vraiment beaucoup aucun aucune rien personne jamais
plus guère point peu non sans ni manque""".split()) - {"manque"}

MOT = re.compile(r"[a-zàâäéèêëîïôöùûüçœæ]+(?:-[a-zàâäéèêëîïôöùûüçœæ]+)*")


def mots(phrase):
    return MOT.findall(phrase.lower())


def produit_bulletin(rng, num, g, niveau, t, discs):
    """Phrases (section, genre, texte, nies) d'un bulletin."""
    out = []

    def tire(section, ctx, n):
        gabs = GAB[section]
        poids = [p for _, _, p in gabs]
        for _ in range(n):
            genre, f, _ = rng.choices(gabs, weights=poids)[0]
            txt, nies = f(ctx)
            if nies is None:
                nies = _nies_auto(txt) if ("loin d'être" in txt or "lâch" in txt) else _nies_derniers(txt)
            out.append((section, genre, txt, nies))

    c = Ctx(rng, num, g, t, niveau)
    tire(P, c, rng.randint(3, 5))
    c2 = Ctx(rng, num, g, t, niveau); c2.deja_nomme = rng.random() < 0.5
    tire(K, c2, rng.randint(1, 2))
    c3 = Ctx(rng, num, g, t, niveau); c3.deja_nomme = rng.random() < 0.5
    tire(V, c3, rng.randint(1, 2))
    for d in discs:
        cd = Ctx(rng, num, g, t, niveau); cd.disc = d; cd.deja_nomme = rng.random() < 0.6
        tire(D, cd, rng.randint(1, 3))
    return out


def _nies_derniers(txt):
    """Gabarits dont le mot nié est le dernier mot plein de la phrase
    (« n'est pas acceptable », « ne bavarde plus en permanence »...)."""
    regles = [
        (r"n'est pas (acceptable|tolérable|admissible|correct)$", 1),
        (r"ne (bavarde|perturbe) plus", 1),
        (r"n'a été (signalé|relevé)$", 1),
        (r"ne sont pas (acquises|consolidées)$", 1),
        (r"sans (soin|application|relecture)$", 1),
        (r"que les résultats (baissent|chutent|se dégradent)$", 1),
        (r"n'est pas (assez précis|encore défini|réaliste en l'état)$", 1),
    ]
    for rx, grp in regles:
        m = re.search(rx, txt)
        if m:
            mot = m.group(grp)
            if mot.startswith("se "):
                mot = mot[3:]
            mot = {"assez précis": "précis", "encore défini": "défini",
                   "réaliste en l'état": "réaliste"}.get(mot, mot)
            return [mot]
    raise ValueError("nies inconnus : " + txt)


def finalise(txt):
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = txt.replace(" ,", ",")
    txt = cap(txt)
    if txt[-1] not in ".!?":
        txt += "."
    return txt


def valide_cand(phrase, nies, genre):
    toks = mots(phrase)
    if genre == "negation" and not nies:
        return False
    if genre != "negation" and nies:
        return False
    for m in nies:
        if m != m.lower() or m in INTERDITS:
            return False
        if toks.count(m) != 1:
            return False
    return True


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : python -I test_conseils_classe.py <sortie.json>")
    sortie = sys.argv[1]
    rng = random.Random(GRAINE)

    cands = []          # (phrase, nies, cat, genre)
    vus = set()
    for num in range(1, NB_ELEVES + 1):
        g = rng.choice("mf")
        niveau = rng.choice(NIVEAUX)
        possibles = [d for d in DISC if niveau in d[4]]
        discs = rng.sample(possibles, min(len(possibles), rng.randint(2, 4)))
        for t in (1, 2, 3):
            for section, genre, txt, nies in produit_bulletin(rng, num, g, niveau, t, discs):
                phrase = finalise(txt)
                if phrase in vus or not valide_cand(phrase, nies, genre):
                    continue
                vus.add(phrase)
                cat = f"{section}/{genre}"
                cands.append((phrase, list(nies), cat, genre))

    neg = [i for i, x in enumerate(cands) if x[3] == "negation"]
    sans = [i for i, x in enumerate(cands) if x[3] != "negation"]
    if len(neg) < NB_NEG or len(sans) < NB_SANS:
        sys.exit(f"pas assez de candidats : {len(neg)} négations, {len(sans)} sans négation")
    choix = sorted(rng.sample(neg, NB_NEG) + rng.sample(sans, NB_SANS))
    donnees = [{"phrase": cands[i][0], "nies": cands[i][1], "cat": cands[i][2]} for i in choix]

    os.makedirs(os.path.dirname(os.path.abspath(sortie)), exist_ok=True)
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)

    # ---------------- vérifications finales ----------------
    with open(sortie, encoding="utf-8") as f:
        relu = json.load(f)           # JSON invalide -> exception
    erreurs = []
    if len(relu) != NB_TOTAL:
        erreurs.append(f"{len(relu)} phrases au lieu de {NB_TOTAL}")
    phrases = [d["phrase"] for d in relu]
    if len(set(phrases)) != len(phrases):
        erreurs.append("doublons")
    for d in relu:
        if set(d) != {"phrase", "nies", "cat"}:
            erreurs.append("clés : " + d["phrase"])
        toks = mots(d["phrase"])
        for m in d["nies"]:
            if m not in toks:
                erreurs.append(f"« {m} » absent de : {d['phrase']}")
        if re.search(r"\b(E\d+)\b", d["phrase"]) is None and re.search(r"[A-Z][a-z]+ [A-Z][a-z]+", d["phrase"]):
            pass
    nb_sans = sum(1 for d in relu if not d["nies"])
    if nb_sans < 0.4 * NB_TOTAL:
        erreurs.append(f"seulement {nb_sans} phrases sans négation")
    if erreurs:
        for e in erreurs[:20]:
            print("ERREUR :", e, file=sys.stderr)
        sys.exit(1)
    compte = {}
    for d in relu:
        compte[d["cat"]] = compte.get(d["cat"], 0) + 1
    for k in sorted(compte):
        print(f"{k}\t{compte[k]}")
    print(f"total\t{len(relu)}")


if __name__ == "__main__":
    main()
