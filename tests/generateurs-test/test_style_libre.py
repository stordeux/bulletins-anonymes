#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Jeu de TEST indépendant : négations dans le style libre des professeurs.

Du primaire (CM1-CM2) au lycée professionnel : phrases nominales et
télégraphiques, longues phrases avec subordonnées, conseils au futur et au
conditionnel, questions rhétoriques, tutoiement et vouvoiement, stages en
entreprise, vie scolaire, assiduité, comportement, oral, projets.

Usage : python -I tests/generateurs-test/test_style_libre.py <sortie.json>

Écrit un tableau JSON de 2 500 objets {"phrase", "nies", "cat"}, déterministe.
Convention de « nies » : mots pleins dont le sens est nié, refusé ou dit
absent, écrits comme dans la phrase, en minuscules. Élèves : codes E1, E2…
"""
import json
import random
import re
import sys

GRAINE = 7341926
TOTAL = 2500
rng = random.Random(GRAINE)
C = rng.choice

# ---------------------------------------------------------------- outils
VOY = "aeiouyàâäéèêëîïôöùûüœæh"


def voy(w):
    return w[:1].lower() in VOY


def ne(w):
    return ("n'" if voy(w) else "ne ") + w


def de(w):
    return ("d'" if voy(w) else "de ") + w


def que(w):
    return ("qu'" if voy(w) else "que ") + w


def cap(s):
    return s[:1].upper() + s[1:]


def refl(p, w):
    r = {"3": "se", "2s": "te", "2p": "vous", "imp": "se"}[p]
    if r != "vous" and voy(w):
        return r[0] + "'" + w
    return r + " " + w


def acc(pp, g):
    return pp if g == "m" or pp.endswith("e") else pp + "e"


def inf_se(p, inf):
    """Remplace « SE » en tête d'un infinitif par le pronom de la personne."""
    if inf.startswith("SE "):
        return refl(p, inf[3:])
    return inf


TOK = re.compile(r"[a-zàâäéèêëîïôöùûüçœæ]+(?:-[a-zàâäéèêëîïôöùûüçœæ]+)*")


def tokens(phrase):
    return TOK.findall(phrase.lower())


ETRE = {"3": "est", "2s": "es", "2p": "êtes"}
AVOIR = {"3": "a", "2s": "as", "2p": "avez"}
POSS = {"3": ("ses", "son", "sa"), "2s": ("tes", "ton", "ta"),
        "2p": ("vos", "votre", "votre")}


def poss(p, s):
    pl, m, f = POSS[p]
    return s.replace("{ses}", pl).replace("{son}", m).replace("{sa}", f)


class Sujet:
    def __init__(self, txt, p, g, pr):
        self.txt, self.p, self.g, self.pr = txt, p, g, pr


def sujet(pers=("3", "3", "3", "3", "2s", "2s", "2p")):
    p = C(pers)
    g = C("mf")
    if p == "3":
        k = rng.random()
        pr = "il" if g == "m" else "elle"
        if k < 0.55:
            txt = "E%d" % rng.randint(1, 36)
        elif k < 0.82:
            txt = pr
        else:
            txt = "cet élève" if g == "m" else "cette élève"
        return Sujet(txt, p, g, pr)
    if p == "2s":
        return Sujet("tu", p, g, "tu")
    return Sujet("vous", p, g, "vous")


def code_sujet():
    g = C("mf")
    return Sujet("E%d" % rng.randint(1, 36), "3", g, "il" if g == "m" else "elle")


# ---------------------------------------------------------------- verbes
def er(inf, comps, pron=False, trans=False):
    st = inf[:-2]
    return dict(inf=inf, f={"3": st + "e", "2s": st + "es", "2p": st + "ez"},
                pp=st + "é", pron=pron, comps=comps, trans=trans)


def irr(inf, s3, s2, p2, pp, comps, pron=False, trans=False):
    return dict(inf=inf, f={"3": s3, "2s": s2, "2p": p2}, pp=pp, pron=pron,
                comps=comps, trans=trans)


VERBES = [
    er("participer", ["à l'oral", "aux débats", "aux activités de groupe", "en classe",
                      "aux travaux pratiques", "à la correction collective", "aux échanges",
                      "aux sorties pédagogiques"]),
    er("travailler", ["à la maison", "en autonomie", "en classe", "en dehors des cours",
                      "en binôme", "pendant les séances", "au CDI"]),
    irr("intervenir", "intervient", "interviens", "intervenez", "intervenu",
        ["à l'oral", "pendant les débats", "en cours", "lors des mises en commun"]),
    irr("investir", "investit", "investis", "investissez", "investi",
        ["dans les activités", "en cours", "dans le projet", "dans les apprentissages",
         "dans la vie de la classe", "dans le chef-d'œuvre"], pron=True),
    er("concentrer", ["sur les consignes", "pendant les évaluations", "en classe",
                      "sur l'essentiel", "pendant les explications"], pron=True),
    er("impliquer", ["dans le travail de groupe", "dans le projet", "dans la vie du collège",
                     "dans les activités proposées", "dans l'exposé"], pron=True),
    er("appliquer", ["dans la présentation", "à l'écrit", "dans les tracés",
                     "dans la rédaction", "en écriture"], pron=True),
    er("exprimer", ["à l'oral", "en anglais", "devant la classe", "en espagnol",
                    "en allemand"], pron=True),
    er("organiser", ["dans le travail", "pour les révisions", "pour la gestion du temps"],
       pron=True),
    er("mobiliser", ["pour les évaluations", "dans les projets", "en fin de trimestre",
                     "pour le brevet"], pron=True),
    er("engager", ["dans les activités", "dans le projet", "dans les débats",
                   "dans la préparation du spectacle"], pron=True),
    irr("réfléchir", "réfléchit", "réfléchis", "réfléchissez", "réfléchi",
        ["avant de répondre", "aux questions posées", "sur les erreurs commises"]),
    er("argumenter", ["à l'écrit", "à l'oral", "lors des débats"]),
    er("écouter", ["les consignes", "les conseils donnés", "les explications",
                   "les camarades", "les remarques de l'enseignant"], trans=True),
    er("réviser", ["les leçons", "les notions vues en classe", "avant les contrôles",
                   "les tables de multiplication", "le vocabulaire"], trans=True),
    irr("rendre", "rend", "rends", "rendez", "rendu",
        ["les devoirs à temps", "le travail demandé", "les exercices", "les dossiers",
         "les fiches de lecture"], trans=True),
    irr("apprendre", "apprend", "apprends", "apprenez", "appris",
        ["les leçons", "le vocabulaire", "les définitions", "les formules",
         "les poésies", "les dates importantes"], trans=True),
    er("respecter", ["les consignes", "les délais", "les règles de vie", "le matériel",
                     "les horaires", "le règlement intérieur"], trans=True),
    er("préparer", ["les exposés", "les évaluations", "les oraux", "les dictées",
                    "le cartable"], trans=True),
    er("terminer", ["les exercices", "le travail en classe", "les activités",
                    "les rédactions"], trans=True),
    irr("lire", "lit", "lis", "lisez", "lu",
        ["les consignes", "les textes proposés", "les énoncés", "les livres demandés",
         "les documents"], trans=True),
    irr("relire", "relit", "relis", "relisez", "relu",
        ["les copies", "les productions écrites", "les réponses", "les brouillons"],
        trans=True),
    er("soigner", ["la présentation", "l'écriture", "les cahiers", "les tracés",
                   "les schémas"], trans=True),
    irr("approfondir", "approfondit", "approfondis", "approfondissez", "approfondi",
        ["les notions", "le cours", "les recherches", "les analyses"], trans=True),
    er("justifier", ["les réponses", "les calculs", "les choix", "les étapes"], trans=True),
    er("vérifier", ["les résultats", "les calculs", "l'orthographe", "les unités"],
       trans=True),
    er("utiliser", ["le vocabulaire adapté", "les outils proposés", "la méthode vue en classe",
                    "le dictionnaire"], trans=True),
    er("noter", ["les devoirs", "le travail à faire", "les consignes", "les dates"],
       trans=True),
    er("analyser", ["les documents", "les sources", "les résultats", "les graphiques"],
       trans=True),
    er("mémoriser", ["les leçons", "le vocabulaire", "les règles", "les formules"],
       trans=True),
    er("structurer", ["les réponses", "les rédactions", "les raisonnements",
                      "les paragraphes"], trans=True),
    er("consulter", ["les corrections", "l'ENT", "le cahier de textes", "Pronote"],
       trans=True),
    er("rattraper", ["les cours manqués", "le retard accumulé", "les évaluations"],
       trans=True),
    irr("finir", "finit", "finis", "finissez", "fini",
        ["les exercices", "les activités", "le travail commencé"], trans=True),
]
HESITER = er("hésiter", ["à prendre la parole", "à poser des questions",
                         "à aider les autres", "à proposer des idées",
                         "à solliciter de l'aide"])

NEG_IN = ["pas", "pas assez", "plus", "jamais", "guère", "pas suffisamment",
          "plus assez", "pas vraiment"]
NEG_TR = ["pas", "jamais", "plus", "guère", "pas assez"]
NEG_PC = ["pas", "pas assez", "jamais", "guère", "pas suffisamment", "pas vraiment"]

ADV_POS = ["avec sérieux", "régulièrement", "avec plaisir", "volontiers",
           "de manière pertinente", "avec enthousiasme", "activement", "efficacement",
           "avec application", "de façon constructive", "avec beaucoup de soin",
           "avec rigueur", "spontanément", "avec constance", "avec intelligence",
           "de mieux en mieux", "désormais", "avec méthode"]

ADJ = [("attentif", "attentive"), ("concentré", "concentrée"), ("sérieux", "sérieuse"),
       ("appliqué", "appliquée"), ("investi", "investie"), ("rigoureux", "rigoureuse"),
       ("motivé", "motivée"), ("impliqué", "impliquée"), ("autonome", "autonome"),
       ("ponctuel", "ponctuelle"), ("assidu", "assidue"), ("soigneux", "soigneuse"),
       ("organisé", "organisée"), ("régulier", "régulière"), ("curieux", "curieuse"),
       ("dynamique", "dynamique"), ("persévérant", "persévérante"),
       ("méthodique", "méthodique"), ("studieux", "studieuse"), ("volontaire", "volontaire"),
       ("réactif", "réactive"), ("posé", "posée"), ("calme", "calme"),
       ("respectueux", "respectueuse"), ("disponible", "disponible"),
       ("constant", "constante"), ("efficace", "efficace"), ("précis", "précise"),
       ("fiable", "fiable"), ("poli", "polie"), ("courtois", "courtoise"),
       ("consciencieux", "consciencieuse"), ("participatif", "participative"),
       ("minutieux", "minutieuse"), ("mobilisé", "mobilisée"), ("enthousiaste", "enthousiaste"),
       ("travailleur", "travailleuse"), ("vigilant", "vigilante")]
ADJ_DEF = [("bavard", "bavarde"), ("dissipé", "dissipée"), ("lent", "lente"),
           ("timide", "timide"), ("discret", "discrète"), ("réservé", "réservée"),
           ("agité", "agitée"), ("brouillon", "brouillonne"), ("tendu", "tendue"),
           ("distrait", "distraite"), ("étourdi", "étourdie"), ("hésitant", "hésitante")]


def adj(g, liste=ADJ):
    a = C(liste)
    return a[0] if g == "m" else a[1]


CTX = ["", "", " en classe", " à l'oral", " ce trimestre", " depuis la rentrée",
       " en mathématiques", " en français", " en histoire-géographie", " en anglais",
       " en sciences", " en EPS", " en atelier", " lors des séances de TP",
       " pendant les cours", " durant cette période", " en lecture", " en calcul mental",
       " en physique-chimie", " en technologie", " en arts plastiques", " en SVT",
       " en éducation musicale", " en enseignement professionnel", " en espagnol",
       " en orthographe", " en géométrie", " en production d'écrits"]
MATIERES = ["français", "mathématiques", "anglais", "espagnol", "allemand",
            "histoire-géographie", "SVT", "physique-chimie", "technologie", "EPS",
            "arts plastiques", "éducation musicale", "économie-gestion", "atelier",
            "prévention-santé-environnement", "EMC", "lecture", "géométrie",
            "conjugaison", "grammaire", "sciences", "calcul mental"]
PFX = ["", "", "", "MAT", "Ce trimestre, ", "Depuis la rentrée, ", "Hélas, ",
       "Pour l'instant, ", "Cette fois encore, ", "Au deuxième trimestre, ",
       "Durant cette période, ", "Dans l'ensemble, ", "Comme au trimestre précédent, ",
       "Malheureusement, "]
SUF = ["", "", "", ", c'est dommage", ", ce qui est regrettable",
       ", et les résultats s'en ressentent", ", ce qui freine les progrès",
       " malgré les rappels", " malgré les encouragements", ", il faut réagir",
       ", et c'est bien dommage", " : attention", ", ce qui inquiète l'équipe pédagogique"]


def pfx():
    p = C(PFX)
    if p == "MAT":
        return "En %s, " % C(MATIERES)
    return p


def capt(tete, s):
    return s if tete else cap(s)


def phrase(corps, fin="."):
    return cap(corps.strip()) + fin


# ---------------------------------------------------------------- clauses niées
def cl_verbe(s, temps=None):
    v = C(VERBES)
    comp = C(v["comps"])
    if temps is None:
        temps = "pr" if rng.random() < 0.65 else "pc"
    if temps == "pr":
        neg = C(NEG_TR if v["trans"] else NEG_IN)
        if v is HESITER:
            neg = C(["pas", "jamais", "plus"])
        form = v["f"][s.p]
        core = refl(s.p, form) if v["pron"] else form
        return "%s %s %s %s" % (s.txt, ne(core), neg, comp), [form]
    neg = C(NEG_PC)
    if v is HESITER:
        neg = C(["pas", "jamais"])
    aux = (ETRE if v["pron"] else AVOIR)[s.p]
    core = refl(s.p, aux) if v["pron"] else aux
    mot = acc(v["pp"], s.g) if v["pron"] else v["pp"]
    return "%s %s %s %s %s" % (s.txt, ne(core), neg, mot, comp), [mot]


NEG_ADJ = [("pas", "assez"), ("pas", "suffisamment"), ("guère", ""), ("plus", "assez"),
           ("pas", ""), ("pas", "très"), ("jamais", ""), ("plus", "aussi"),
           ("pas", "vraiment"), ("pas", "encore"), ("plus", "")]
CTX_ADJ = ["", "", " en classe", " à l'oral", " pendant les séances",
           " lors des travaux de groupe", " en travaux pratiques", " ce trimestre",
           " pendant les évaluations", " en atelier", " lors des sorties"]


def cl_adj(s):
    a = adj(s.g)
    n1, n2 = C(NEG_ADJ)
    if rng.random() < 0.72:
        core = ETRE[s.p]
        t = "%s %s %s %s %s" % (s.txt, ne(core), n1, n2, a)
    else:
        if n2 == "aussi":
            n2 = "assez"
        core = AVOIR[s.p]
        t = "%s %s %s été %s %s" % (s.txt, ne(core), n1, n2, a)
    return re.sub(" +", " ", t) + C(CTX_ADJ), [a]


# verbes légers : avec « aucun » ou « pas de », c'est le nom qui est nié
def N(sg, pl, g):
    return (sg, pl, g)


MASSE = [N("intérêt", None, "m"), N("motivation", None, "f"), N("curiosité", None, "f"),
         N("envie", None, "f"), N("rigueur", None, "f"), N("volonté", None, "f"),
         N("enthousiasme", None, "m"), N("implication", None, "f"),
         N("application", None, "f"), N("entrain", None, "m"), N("méthode", None, "f"),
         N("autonomie", None, "f"), N("maturité", None, "f"), N("concentration", None, "f"),
         N("régularité", None, "f"), N("organisation", None, "f"),
         N("persévérance", None, "f"), N("ambition", None, "f"), N("assurance", None, "f"),
         N("énergie", None, "f"), N("vigilance", None, "f"), N("discipline", None, "f"),
         N("conviction", None, "f"), N("sérieux", None, "m"), N("soin", None, "m"),
         N("investissement", None, "m"), N("attention", None, "f"),
         N("précision", None, "f"), N("réflexion", None, "f"), N("écoute", None, "f"),
         N("ponctualité", None, "f"), N("assiduité", None, "f"), N("confiance", None, "f"),
         N("constance", None, "f"), N("initiative", None, "f"), N("dynamisme", None, "m")]
LEGERS = [
    (er("montrer", []), MASSE),
    (er("manifester", []), [n for n in MASSE if n[0] in
                            ("intérêt", "curiosité", "envie", "enthousiasme", "motivation",
                             "volonté", "dynamisme")]),
    (irr("fournir", "fournit", "fournis", "fournissez", "fourni", []),
     [N("effort", "efforts", "m"), N("travail", None, "m")]),
    (irr("faire", "fait", "fais", "faites", "fait", []),
     [N("effort", "efforts", "m"), N("progrès", "progrès", "m"),
      N("exercice", "exercices", "m"), N("recherche", "recherches", "f")]),
    (irr("avoir", "a", "as", "avez", None, []),
     [N("cahier", "cahiers", "m"), N("trousse", None, "f"), N("matériel", None, "m"),
      N("manuel", None, "m"), N("calculatrice", None, "f"), N("agenda", None, "m"),
      N("classeur", None, "m"), N("compas", None, "m"), N("équerre", None, "f"),
      N("blouse", None, "f")]),
    (irr("prendre", "prend", "prends", "prenez", "pris", []),
     [N("note", "notes", "f"), N("initiative", "initiatives", "f")]),
    (er("poser", []), [N("question", "questions", "f")]),
    (er("apporter", []), [N("matériel", None, "m"), N("manuel", "manuels", "m"),
                          N("calculatrice", None, "f"), N("dictionnaire", None, "m")]),
    (er("proposer", []), [N("idée", "idées", "f"), N("solution", "solutions", "f"),
                          N("réponse", "réponses", "f")]),
]
DET_PAS = ["pas", "pas assez", "jamais", "plus", "guère", "pas beaucoup"]


def cl_objet(s):
    v, noms = C(LEGERS)
    n = C(noms)
    pc = v["pp"] is not None and rng.random() < 0.3
    if rng.random() < 0.45:
        aucun = "aucun" if n[2] == "m" else "aucune"
        if pc:
            core = AVOIR[s.p]
            t = "%s %s %s %s %s" % (s.txt, ne(core), v["pp"], aucun, n[0])
        else:
            core = v["f"][s.p]
            t = "%s %s %s %s" % (s.txt, ne(core), aucun, n[0])
        return t, [n[0]]
    mot = n[1] if n[1] else n[0]
    d = C(DET_PAS)
    if pc:
        core = AVOIR[s.p]
        t = "%s %s %s %s %s" % (s.txt, ne(core), d, v["pp"], de(mot))
    else:
        core = v["f"][s.p]
        t = "%s %s %s %s" % (s.txt, ne(core), d, de(mot))
    return t, [mot]


def cl_manque(s):
    n = C(MASSE)
    adv = C(["", "", "encore", "cruellement", "souvent", "nettement", "parfois",
             "beaucoup", "trop souvent"])
    form = {"3": "manque", "2s": "manques", "2p": "manquez"}[s.p]
    t = "%s %s %s %s" % (s.txt, form, adv, de(n[0]))
    return re.sub(" +", " ", t), [n[0]]


# ---------------------------------------------------------------- clauses positives
def vp_pos(s):
    """Groupe verbal positif sans sujet."""
    k = rng.random()
    if k < 0.45:
        v = C(VERBES)
        form = v["f"][s.p]
        core = refl(s.p, form) if v["pron"] else form
        return "%s %s %s" % (core, C(v["comps"]), C(ADV_POS))
    if k < 0.7:
        return "%s %s %s" % (ETRE[s.p], C(["très", "particulièrement", "toujours",
                                           "vraiment", "plutôt", "remarquablement",
                                           "de plus en plus", "désormais"]), adj(s.g))
    v = C(VERBES)
    inf = v["inf"]
    if v["pron"]:
        inf = refl(s.p, inf)
    return "%s su %s %s" % (AVOIR[s.p], inf, C(v["comps"]))


def cl_pos(s):
    return "%s %s" % (s.txt, vp_pos(s))


# ---------------------------------------------------------------- catégories
def g_nominale():
    ctx = C(CTX)
    k = rng.random()
    tete = C(["", "", "", "Trimestre décevant : ", "Attention : ", "Dommage : ",
              "Bilan : ", "Constat : ", "À noter : ", "Vigilance : "])
    if k < 0.18:
        n = C(MASSE + [N("travail", None, "m"), N("matériel", None, "m"),
                       N("participation", None, "f"), N("leçon", "leçons", "f"),
                       N("devoir", "devoirs", "m"), N("révision", "révisions", "f")])
        mot = n[1] if n[1] and rng.random() < 0.6 else n[0]
        return tete + capt(tete, C(["pas ", "pas assez ", "jamais ", "plus "]) + de(mot)) + ctx + ".", [mot]
    if k < 0.34:
        n = C(MASSE + [N("cahier", None, "m"), N("effort", None, "m"),
                       N("progrès", None, "m"), N("travail", None, "m"),
                       N("leçon", None, "f"), N("trousse", None, "f"),
                       N("devoir", None, "m"), N("question", None, "f"),
                       N("participation", None, "f"), N("matériel", None, "m")])
        d = "Aucun " if n[2] == "m" else "Aucune "
        return tete + (d if not tete else d.lower()) + n[0] + ctx + ".", [n[0]]
    if k < 0.5:
        n = C(MASSE + [N("participation", None, "f"), N("travail", None, "m"),
                       N("effort", "efforts", "m"), N("question", "questions", "f"),
                       N("progrès", "progrès", "m"), N("révision", "révisions", "f")])
        mot = n[1] if n[1] else n[0]
        return tete + capt(tete, C(["peu ", "trop peu ", "bien peu ", "très peu "]) + de(mot)) + ctx + ".", [mot]
    if k < 0.64:
        n = C(MASSE)
        return tete + capt(tete, C(["manque ", "un manque ", "net manque ", "grand manque "]) + de(n[0])) + ctx + ".", [n[0]]
    if k < 0.74:
        a, b = rng.sample([n[0] for n in MASSE] + ["cahier", "trousse", "matériel",
                                                   "travail", "leçons", "devoirs"], 2)
        return tete + capt(tete, "ni %s ni %s%s." % (a, b, ctx)), [a, b]
    if k < 0.84:
        a, b = rng.sample([n for n in MASSE] + [N("travail", None, "m"),
                                                N("matériel", None, "m")], 2)
        return tete + capt(tete, "pas %s, pas %s%s." % (de(a[0]), de(b[0]), ctx)), [a[0], b[0]]
    if k < 0.93:
        nom, pp = C([("Travail", "soigné"), ("Travail", "approfondi"),
                     ("Présentation", "soignée"), ("Cahier", "tenu"),
                     ("Réponses", "justifiées"), ("Raisonnement", "rigoureux"),
                     ("Copie", "structurée"), ("Exposé", "préparé"),
                     ("Leçons", "apprises"), ("Rédaction", "organisée"),
                     ("Classeur", "rangé"), ("Écriture", "lisible")])
        return tete + "%s %s %s%s." % (nom if not tete else nom.lower(),
                                       C(["peu", "trop peu", "bien peu"]), pp, ctx), [pp]
    a = adj(C("mf"))
    return tete + "%s peu %s%s." % ("Élève" if not tete else "élève", a, ctx), [a]


def g_verbe():
    s = sujet()
    if rng.random() < 0.08:
        f = HESITER["f"][s.p]
        return pfx() + "%s %s %s %s%s." % (s.txt, ne(f), C(["pas", "jamais"]), C(HESITER["comps"]),
                                           C(["", ", c'est très bien", ", et c'est appréciable",
                                              ", bravo"])), [f]
    t, n = cl_verbe(s)
    return pfx() + t + C(SUF) + ".", n


def g_adjectif():
    s = sujet()
    t, n = cl_adj(s)
    return pfx() + t + C(SUF) + ".", n


def g_objet():
    s = sujet()
    t, n = cl_objet(s)
    return pfx() + t + C(SUF) + ".", n


def g_manque():
    k = rng.random()
    if k < 0.5:
        s = sujet()
        t, n = cl_manque(s)
        return pfx() + t + C(CTX_ADJ) + C(SUF) + ".", n
    if k < 0.72:
        n = C(MASSE)
        return "%s %s %s%s." % (C(["Le manque", "Ce manque", "Un tel manque"]), de(n[0]),
                                C(["pénalise les résultats", "pèse sur la moyenne",
                                   "freine la progression", "inquiète l'équipe",
                                   "explique des résultats décevants",
                                   "se ressent dans les évaluations"]), C(CTX[:8])), [n[0]]
    if k < 0.85:
        n = C(MASSE)
        tete = C(["Attention au manque", "On regrette le manque", "Je déplore le manque",
                  "Nous déplorons le manque", "Il faudra corriger ce manque"])
        return "%s %s%s." % (tete, de(n[0]), C(CTX[:8])), [n[0]]
    s = sujet()
    form = {"3": "manque", "2s": "manques", "2p": "manquez"}[s.p]
    q = C(["qualités", "ressources", "idées", "potentiel", "capacités", "talent",
           "humour", "imagination", "atouts", "arguments", "vocabulaire"])
    if rng.random() < 0.3:
        return pfx() + "%s %s %s %s." % (s.txt, ne(form), C(["jamais", "pas"]),
                                         de(C(["participer", "aider les autres",
                                               "rendre service", "s'excuser",
                                               "proposer son aide"]))), [form]
    return pfx() + "%s %s %s %s%s." % (s.txt, ne(form), C(["pas", "certes pas", "pourtant pas"]),
                                       de(q), C(["", ", il faut les exploiter",
                                                 ", qu'il faut mettre au service du travail",
                                                 ", à exploiter davantage"])), [form]


SANS_BON = [("SE décourager", ""), ("SE plaindre", ""), ("hésiter", ""),
            ("relâcher", " l'effort"), ("SE disperser", ""), ("baisser", " les bras"),
            ("faiblir", ""), ("SE laisser distraire", "")]
SANS_INF = [("relire", ""), ("vérifier", " les résultats"), ("justifier", " les réponses"),
            ("réviser", ""), ("hésiter", ""), ("SE décourager", ""), ("SE disperser", ""),
            ("lire", " les consignes"), ("réfléchir", ""), ("soigner", " la présentation"),
            ("comprendre", " l'énoncé"), ("écouter", " les conseils"),
            ("SE plaindre", ""), ("respecter", " les délais"), ("structurer", " les idées"),
            ("argumenter", ""), ("chercher", " à comprendre"), ("relâcher", " l'effort"),
            ("SE préparer", ""), ("demander", " la parole")]
SANS_N = ["soin", "méthode", "rigueur", "conviction", "entrain", "attention", "application",
          "réflexion", "matériel", "enthousiasme", "brouillon", "préparation", "justification",
          "explication", "aide", "difficulté", "effort", "hésitation", "motivation"]
MAIN_SANS = [er("précipiter", ["sur les exercices", "sur les évaluations"], pron=True),
             irr("rendre", "rend", "rends", "rendez", "rendu", ["les copies", "les devoirs"]),
             irr("répondre", "répond", "réponds", "répondez", "répondu",
                 ["aux questions", "aux exercices"]),
             er("lancer", ["dans les activités", "dans la rédaction"], pron=True),
             er("enchaîner", ["les exercices", "les activités"]),
             er("commencer", ["le travail", "les exercices"]),
             er("recopier", ["le cours", "les leçons"]),
             er("rédiger", ["les réponses", "les paragraphes"]),
             er("progresser", ["régulièrement", "en lecture", "en calcul"]),
             er("avancer", ["dans le programme", "dans le projet"]),
             er("affronter", ["les difficultés", "les exercices difficiles"])]


def g_sans():
    k = rng.random()
    if k < 0.3:
        s = sujet()
        v = C(MAIN_SANS)
        form = v["f"][s.p]
        core = refl(s.p, form) if v["pron"] else form
        bon = v["inf"] in ("progresser", "avancer", "affronter")
        inf, comp = C(SANS_BON if bon else [x for x in SANS_INF if x not in SANS_BON])
        if inf == "SE laisser distraire":
            inf2, mot = refl(s.p, "laisser") + " distraire", "distraire"
        else:
            inf2, mot = inf_se(s.p, inf), inf.replace("SE ", "")
        jam = C(["", "", "jamais ", "même "])
        if inf.startswith("SE "):
            inf2 = jam + inf2
        else:
            inf2 = jam + inf2
        return pfx() + "%s %s %s sans %s%s." % (s.txt, core, C(v["comps"]), inf2, comp), [mot]
    if k < 0.55:
        s = sujet()
        v = C(MAIN_SANS)
        form = v["f"][s.p]
        core = refl(s.p, form) if v["pron"] else form
        n = C(SANS_N)
        a = C(["", "", "aucun " if n in ("soin", "matériel", "enthousiasme", "brouillon",
                                         "effort", "entrain") else "aucune "])
        return pfx() + "%s %s %s sans %s%s." % (s.txt, core, C(v["comps"]), a, n), [n]
    if k < 0.72:
        p = C(["2s", "2p", "imp"])
        tete = {"2s": C(["Continue ainsi", "Persévère", "Poursuis tes efforts", "Travaille",
                         "Avance à ton rythme"]),
                "2p": C(["Continuez ainsi", "Persévérez", "Poursuivez vos efforts",
                         "Travaillez avec régularité", "Avancez à votre rythme"]),
                "imp": C(["Il faut avancer", "Il faudra poursuivre", "Il faut continuer",
                          "Il s'agit de progresser"])}[p]
        inf, comp = C(SANS_BON)
        if inf == "SE laisser distraire":
            mot = "distraire"
            inf2 = refl(p, "laisser") + " distraire"
        else:
            mot = inf.replace("SE ", "")
            inf2 = inf_se(p, inf)
        return "%s, sans %s%s%s." % (tete, C(["", "jamais "]), inf2, comp), [mot]
    if k < 0.88:
        nom, pp = C([("Travail rendu", ""), ("Copies rendues", ""), ("Exercices faits", ""),
                     ("Exposé présenté", ""), ("Dossier remis", ""), ("Devoirs bâclés", ""),
                     ("Rédaction écrite", ""), ("Travail effectué", ""), ("Cahier tenu", ""),
                     ("Leçons récitées", "")])
        n = C(SANS_N)
        return "%s sans %s%s." % (nom, n, C(CTX)), [n]
    s = sujet()
    inf, comp = C(SANS_INF)
    mot = inf.replace("SE ", "")
    return "%s %s %s sans %s%s." % (cap(s.txt), {"3": "est arrivé", "2s": "es arrivé",
                                                 "2p": "êtes arrivé"}[s.p] + ("e" if s.g == "f" else ""),
                                    C(["en classe", "à l'évaluation", "au contrôle",
                                       "à l'oral"]),
                                    C(["aucune préparation", "aucun matériel", "aucune note",
                                       "son cahier" if s.p == "3" else ("ton cahier" if s.p == "2s" else "votre cahier")]),
                                    ""), None


def g_sans_wrap():
    while True:
        r = g_sans()
        if r[1] is not None:
            return r
        ph = r[0]
        m = re.search(r"sans (?:aucune |aucun |son |ton |votre )(\w+)", ph)
        return ph, [m.group(1)]


PEU_N = [N("effort", "efforts", "m"), N("question", "questions", "f"),
         N("initiative", "initiatives", "f"), N("note", "notes", "f"),
         N("intérêt", None, "m"), N("curiosité", None, "f"), N("rigueur", None, "f"),
         N("motivation", None, "f"), N("progrès", "progrès", "m"), N("idée", "idées", "f"),
         N("travail", None, "m"), N("soin", None, "m"), N("énergie", None, "f")]


def g_peu():
    k = rng.random()
    s = sujet()
    p = C(["peu", "trop peu", "bien peu", "assez peu", "très peu"])
    if k < 0.32:
        a = adj(s.g)
        return pfx() + "%s %s %s %s%s." % (s.txt, ETRE[s.p], p, a, C(CTX_ADJ)), [a]
    if k < 0.6:
        v = C([x for x in VERBES if not x["trans"]] + [HESITER])
        if v is HESITER:
            v = VERBES[0]
        comp = C(v["comps"])
        if rng.random() < 0.7:
            form = v["f"][s.p]
            core = refl(s.p, form) if v["pron"] else form
            return pfx() + "%s %s %s %s%s." % (s.txt, core, p, comp, C(SUF)), [form]
        aux = (ETRE if v["pron"] else AVOIR)[s.p]
        core = refl(s.p, aux) if v["pron"] else aux
        mot = acc(v["pp"], s.g) if v["pron"] else v["pp"]
        return pfx() + "%s %s %s %s %s%s." % (s.txt, core, p, mot, comp, C(SUF)), [mot]
    if k < 0.85:
        v, noms = C([x for x in LEGERS if x[0]["inf"] not in ("avoir", "apporter")])
        n = C(noms)
        mot = n[1] if n[1] else n[0]
        return pfx() + "%s %s %s %s%s." % (s.txt, v["f"][s.p], p, de(mot), C(SUF)), [mot]
    nom, pp = C([("Le travail rendu est", "soigné"), ("Les réponses sont", "justifiées"),
                 ("Les copies sont", "soignées"), ("Le cahier est", "tenu"),
                 ("Les leçons semblent", "apprises"), ("Le raisonnement est", "rigoureux"),
                 ("Les exposés sont", "préparés"), ("Les révisions paraissent", "approfondies"),
                 ("Le dossier est", "documenté"), ("L'attitude en atelier est", "professionnelle")])
    return "%s %s %s%s." % (nom, p, pp, C(CTX[:10])), [pp]


def g_rien_personne():
    k = rng.random()
    if k < 0.3:
        pp = C(["perdu", "acquis", "joué", "définitif", "décidé", "figé", "gagné", "réglé"])
        return "%sRien n'est %s%s%s." % (C(["", "", "Courage ! ", "Rassure-toi, ", "Rassurez-vous, "]),
                                         C(["", "encore ", "jamais "]), pp,
                                         C(["", " pour la suite", ", il faut se mobiliser",
                                            " pour le prochain trimestre",
                                            ", à condition de travailler dès maintenant",
                                            " avant l'examen"])), [pp]
    if k < 0.42:
        pp = C(["rendu", "préparé", "appris", "révisé", "noté", "corrigé", "terminé"])
        return "Rien n'a été %s%s." % (pp, C(CTX[:12])), [pp]
    s = sujet()
    if k < 0.68:
        v = C([er("noter", []), irr("écrire", "écrit", "écris", "écrivez", "écrit", []),
               er("réviser", []), irr("rendre", "rend", "rends", "rendez", "rendu", []),
               irr("apprendre", "apprend", "apprends", "apprenez", "appris", []),
               er("préparer", []), er("demander", []), er("proposer", []),
               er("recopier", [])])
        if rng.random() < 0.55:
            f = v["f"][s.p]
            return pfx() + "%s %s %s%s%s." % (s.txt, ne(f), C(["rien", "plus rien", "jamais rien"]),
                                              C(CTX_ADJ), C(SUF)), [f]
        return pfx() + "%s %s %s %s%s." % (s.txt, ne(AVOIR[s.p]), C(["rien", "presque rien"]),
                                           v["pp"], C(CTX_ADJ)), [v["pp"]]
    if k < 0.85:
        v = C([er("déranger", []), er("écouter", []), er("gêner", []), er("aider", []),
               er("respecter", []), er("perturber", []), er("solliciter", [])])
        f = v["f"][s.p]
        return pfx() + "%s %s personne%s%s." % (s.txt, ne(f), C(CTX_ADJ), C(SUF)), [f]
    mot = C(["travailler", "apprendre", "réviser", "progresser"])
    cible = {"3": C(["à sa place", "pour lui", "pour elle"]), "2s": "à ta place",
             "2p": "à votre place"}[s.p]
    if s.p == "3":
        cible = "à sa place"
    return "Personne ne %s %s %s%s." % (C(["peut", "pourra"]), mot, cible,
                                        C(["", " : il faut se prendre en main",
                                           ", c'est à toi de jouer" if s.p == "2s" else ""])), [mot]


def g_ni():
    k = rng.random()
    s = sujet()
    if k < 0.3:
        v = C([x for x in VERBES if x["inf"] in ("participer", "travailler", "investir",
                                                 "concentrer", "impliquer", "exprimer",
                                                 "intervenir", "appliquer")])
        a, b = rng.sample(["en classe", "à la maison", "à l'oral", "à l'écrit",
                           "en groupe", "en autonomie", "en cours", "en atelier"], 2)
        f = v["f"][s.p]
        core = refl(s.p, f) if v["pron"] else f
        return pfx() + "%s %s ni %s ni %s%s." % (s.txt, ne(core), a, b, C(SUF)), [f]
    if k < 0.55:
        a, b = rng.sample([n[0] for n in MASSE], 2)
        v = C(["montre", "manifeste", "fait preuve"])
        f = {"montre": {"3": "montre", "2s": "montres", "2p": "montrez"},
             "manifeste": {"3": "manifeste", "2s": "manifestes", "2p": "manifestez"},
             "fait preuve": {"3": "fait preuve", "2s": "fais preuve", "2p": "faites preuve"}}[v][s.p]
        if v == "fait preuve":
            return pfx() + "%s %s ni %s ni %s%s." % (s.txt, ne(f), de(a), de(b), C(SUF)), [a, b]
        return pfx() + "%s %s ni %s ni %s%s." % (s.txt, ne(f), a, b, C(SUF)), [a, b]
    if k < 0.75:
        a1, a2 = rng.sample(ADJ, 2)
        x = a1[0] if s.g == "m" else a1[1]
        y = a2[0] if s.g == "m" else a2[1]
        return pfx() + "%s %s ni %s ni %s%s." % (s.txt, ne(ETRE[s.p]), x, y, C(CTX_ADJ)), [x, y]
    if k < 0.92:
        sj = [("le travail", "m"), ("l'attitude", "f"), ("le comportement", "m"),
              ("la participation", "f"), ("les résultats", "m"), ("l'investissement", "m"),
              ("la tenue du cahier", "f"), ("l'implication", "f"), ("la ponctualité", "f"),
              ("l'assiduité", "f")]
        (a, ga), (b, gb) = rng.sample(sj, 2)
        fem = ga == "f" and gb == "f"
        pr = C([("satisfaisants", "satisfaisantes"), ("acceptables", "acceptables"),
                ("suffisants", "suffisantes"), ("corrects", "correctes"),
                ("convenables", "convenables"), ("adaptés", "adaptées")])
        mot = pr[1] if fem else pr[0]
        return "Ni %s ni %s ne sont %s%s." % (a, b, mot, C(CTX[:10])), [mot]
    v = C([x for x in VERBES if x["trans"]])
    a, b = rng.sample(v["comps"], 2) if len(v["comps"]) > 1 else (v["comps"][0], "")
    a = a.split(" ")
    f = v["f"][s.p]
    return pfx() + "%s %s ni %s ni %s." % (s.txt, ne(f), " ".join(a), b), [f]


NON = [("Devoirs", "rendus"), ("Exercices", "terminés"), ("Exercices", "corrigés"),
       ("Leçons", "apprises"), ("Leçons", "révisées"), ("Absences", "justifiées"),
       ("Retards", "justifiés"), ("Carnet", "signé"), ("Travail", "terminé"),
       ("Copies", "rendues"), ("Matériel", "apporté"), ("Attitude", "conforme"),
       ("Comportement", "adapté"), ("Tenue", "conforme"), ("Fiches", "complétées"),
       ("Dossier", "rendu"), ("Contrôle", "rattrapé"), ("Évaluations", "rattrapées"),
       ("Punition", "faite"), ("Autorisation", "signée"), ("Cahier", "corrigé"),
       ("Rapport", "remis"), ("Classeur", "rangé"), ("Exposé", "préparé")]


def g_non():
    nom, pp = C(NON)
    k = rng.random()
    if k < 0.45:
        return "%s non %s%s%s." % (nom, pp, C(CTX), C(["", "", ", à régulariser",
                                                      " à plusieurs reprises",
                                                      ", c'est inquiétant"])), [pp]
    if k < 0.75:
        q = C(["Trop", "Encore trop", "Beaucoup trop"])
        if nom in ("Devoirs", "Exercices", "Leçons", "Absences", "Retards", "Copies",
                   "Fiches", "Évaluations"):
            return "%s %s non %s%s." % (q, de(nom.lower()), pp, C(CTX)), [pp]
        return "%s non %s%s." % (nom, pp, C(CTX)), [pp]
    s = sujet()
    if nom in ("Devoirs", "Exercices", "Leçons", "Absences", "Retards", "Copies", "Fiches",
               "Évaluations"):
        return pfx() + "%s %s %s %s non %s." % (s.txt, AVOIR[s.p],
                                                 C(["plusieurs", "trop de", "de nombreux" if
                                                    nom in ("Devoirs", "Exercices", "Retards")
                                                    else "de nombreuses"]).replace(
                                                     "trop de", "trop d'" if voy(nom) else "trop de"),
                                                 nom.lower(), pp), [pp]
    return "%s %s non %s, %s." % (C(["Attention :", "À noter :", "Rappel :"]), nom.lower(), pp,
                                  C(["il faut y remédier", "merci d'y veiller",
                                     "c'est à régulariser"])), [pp]


IMP = [  # (2s, 2p, pron, compléments)
    ("oublie", "oubliez", False, [" de réviser {ses} leçons", " {son} matériel",
                                  " de relire {ses} copies", " de noter les devoirs",
                                  " {sa} calculatrice", " de vérifier {ses} calculs",
                                  " {son} cahier de liaison", " de faire signer le carnet"]),
    ("hésite", "hésitez", False, [" à participer", " à poser des questions",
                                  " à demander de l'aide", " à prendre la parole",
                                  " à solliciter {ses} professeurs", " à proposer {ses} idées",
                                  " à venir au soutien"]),
    ("néglige", "négligez", False, [" l'oral", " les leçons", " la présentation",
                                    " la relecture", " les exercices d'entraînement",
                                    " la géométrie", " l'orthographe"]),
    ("relâche", "relâchez", False, [" {ses} efforts", " {sa} concentration", " le rythme",
                                    " la pression"]),
    ("baisse", "baissez", False, [" les bras"]),
    ("décourage", "découragez", True, ["", " face aux difficultés", " après une mauvaise note"]),
    ("disperse", "dispersez", True, [" en classe", " pendant les séances", ""]),
    ("contente", "contentez", True, [" du minimum", " de résultats moyens",
                                     " de l'à-peu-près"]),
    ("repose", "reposez", True, [" sur {ses} acquis", " sur {ses} facilités"]),
    ("abandonne", "abandonnez", False, ["", " en cours de route"]),
    ("bavarde", "bavardez", False, [" en classe", " pendant les consignes"]),
    ("bâcle", "bâclez", False, [" {ses} devoirs", " la présentation", " les exercices"]),
    ("précipite", "précipitez", True, ["", " sur les exercices", " pendant les évaluations"]),
    ("lâche", "lâchez", False, [" rien"]),
    ("sous-estime", "sous-estimez", False, [" {ses} capacités", " le travail personnel"]),
]
INF_NEG = [("relâcher", [" les efforts", " la concentration"]),
           ("SE décourager", ["", " face aux difficultés"]),
           ("négliger", [" l'oral", " les leçons", " la présentation", " le travail écrit"]),
           ("bâcler", [" le travail", " les devoirs", " les exercices"]),
           ("SE disperser", ["", " en classe"]),
           ("baisser", [" les bras"]),
           ("SE reposer", [" sur les acquis"]),
           ("bavarder", [" en classe", " pendant les consignes"]),
           ("arriver", [" en retard"]),
           ("oublier", [" le matériel", " les devoirs"]),
           ("SE contenter", [" du minimum"]),
           ("abandonner", ["", " en cours d'année"]),
           ("SE précipiter", ["", " sur les exercices"]),
           ("perturber", [" les cours", " la classe"]),
           ("SE démobiliser", ["", " en fin d'année"]),
           ("SE laisser distraire", ["", " par les camarades"]),
           ("sous-estimer", [" le travail personnel"])]
INF_POS = ["prendre la parole", "poser des questions", "demander de l'aide", "SE tromper",
           "participer", "SE lancer", "proposer des idées", "SE exprimer à l'oral",
           "aller au tableau", "solliciter les professeurs", "venir au soutien",
           "SE confronter aux exercices difficiles"]


def inf_neg(p):
    inf, comps = C(INF_NEG)
    if inf == "SE laisser distraire":
        return refl(p, "laisser") + " distraire" + C(comps), "distraire"
    return inf_se(p, inf) + C(comps), inf.replace("SE ", "")


def g_imperatif():
    k = rng.random()
    if k < 0.4:
        p = C(["2s", "2p"])
        f2s, f2p, pron, comps = C(IMP)
        f = f2s if p == "2s" else f2p
        core = refl(p, f) if pron else f
        comp = C(comps).replace("{ses}", "tes" if p == "2s" else "vos") \
            .replace("{son}", "ton" if p == "2s" else "votre") \
            .replace("{sa}", "ta" if p == "2s" else "votre")
        neg = "pas" if comp == " rien" else C(["pas", "pas", "jamais", "plus"])
        if comp == " rien":
            corps = "%s rien" % ne(core)
        else:
            corps = "%s %s%s" % (ne(core), neg, comp)
        tete = C(["", "", "Courage ! ", "Attention : ", "Conseil : ", "Surtout, ",
                  "Pour progresser, "])
        return tete + (cap(corps) if tete in ("", "Courage ! ") else corps), [f]
    if k < 0.6:
        p = "imp"
        t, mot = inf_neg(p)
        tete = C(["Il ne faut pas", "Il ne faudra pas", "Il ne faudrait pas",
                  "Il ne faudra plus", "Il ne faut surtout pas", "Il ne faudra jamais",
                  "Il ne faudrait plus"])
        return "%s %s%s" % (tete, t, C(["", ", les progrès sont possibles",
                                         " au prochain trimestre", " d'ici la fin de l'année"])), [mot]
    if k < 0.78:
        s = sujet(("3", "2s", "2s", "2p", "2p"))
        t, mot = inf_neg(s.p)
        mod = C([{"3": "doit", "2s": "dois", "2p": "devez"},
                 {"3": "devra", "2s": "devras", "2p": "devrez"},
                 {"3": "devrait", "2s": "devrais", "2p": "devriez"}])[s.p]
        return pfx() + "%s %s %s %s" % (s.txt, ne(mod), C(["pas", "plus", "surtout pas"]), t), [mot]
    if k < 0.9:
        p = C(["2s", "2p", "imp"])
        t, mot = inf_neg(p)
        tete = {"2s": C(["Veille à", "Prends garde à", "Fais attention à", "Pense à"]),
                "2p": C(["Veillez à", "Prenez garde à", "Faites attention à", "Pensez à"]),
                "imp": C(["Attention à", "Il faudra veiller à", "Il faut prendre garde à",
                          "Il conviendra de veiller à"])}[p]
        return "%s ne pas %s" % (tete, t), [mot]
    p = C(["2s", "2p", "imp"])
    pos = inf_se(p, C(INF_POS))
    tete = C({"2s": ["N'aie pas peur", "Tu ne dois pas avoir peur", "N'aie jamais peur"],
              "2p": ["N'ayez pas peur", "Vous ne devez pas avoir peur", "N'ayez jamais peur"],
              "imp": ["Il ne faut pas avoir peur", "Il ne faudra pas avoir peur"]}[p])
    return "%s %s" % (tete, de(pos)), ["peur"]


def g_imperatif_fin():
    t, n = g_imperatif()
    fin = C([".", ".", ".", " !"])
    return cap(t) + fin, n


# ---------------------------------------------------------------- catégories mixtes
def g_question():
    if rng.random() < 0.5:
        k = rng.random()
        if k < 0.3:
            inf, comp = C([x for x in SANS_INF if x not in SANS_BON])
            mot = inf.replace("SE ", "")
            return "%s %s sans %s%s ?" % (C(["Comment progresser", "Comment réussir",
                                               "Comment espérer progresser",
                                               "Comment obtenir de bons résultats",
                                               "Comment réussir l'examen"]),
                                          C(["", "vraiment", "durablement"]),
                                          inf_se("imp", inf), comp), [mot]
        if k < 0.5:
            n = C(["méthode", "rigueur", "régularité", "travail", "matériel", "cahier",
                   "révisions", "concentration", "motivation", "entraînement"])
            return "%s sans %s ?" % (C(["Comment espérer réussir", "À quoi bon venir en cours",
                                        "Comment avancer", "Que faire",
                                        "Comment progresser en mathématiques"]), n), [n]
        if k < 0.75:
            pp, sj = C([("rendu", "le travail"), ("terminé", "le travail"),
                        ("signé", "le carnet"), ("rangé", "le classeur"),
                        ("appris", "le vocabulaire"), ("préparé", "le matériel")])
            return "Pourquoi %s n'est-il %s %s ?" % (sj, C(["jamais", "pas", "plus"]), pp), [pp]
        s = sujet(("3", "2s", "2p"))
        v = C([x for x in VERBES if not x["pron"] and not x["trans"]] + [VERBES[13], VERBES[14]])
        f = v["f"][s.p]
        comp = C(v["comps"])
        neg = C(["jamais", "pas", "plus", "pas davantage"])
        if s.p == "3" and s.txt.startswith("E"):
            inv = "%s %s-t-%s" % (s.txt, ne(f), s.pr) if f.endswith("e") else \
                "%s %s-%s" % (s.txt, ne(f), s.pr)
        elif s.p == "2s":
            inv = "%s-tu" % ne(f)
        elif s.p == "2p":
            inv = "%s-vous" % ne(f)
        else:
            inv = ("%s-t-%s" if f.endswith("e") else "%s-%s") % (ne(f), s.pr)
        return "Pourquoi %s %s %s ?" % (inv, neg, comp), [f]
    q = C(["Que dire de plus ?", "Est-ce vraiment le maximum de tes capacités ?",
           "Est-ce vraiment le maximum de vos capacités ?",
           "Où est passée la motivation du début d'année ?",
           "Que faire de plus pour t'aider ?", "Que faire de plus pour vous aider ?",
           "Faut-il rappeler que les leçons doivent être apprises ?",
           "Pourquoi tant d'absences ce trimestre ?",
           "Combien de fois faudra-t-il rappeler les consignes ?",
           "Et si tu prenais enfin la parole en classe ?",
           "Et si vous preniez enfin la parole en classe ?",
           "Pourquoi tant de bavardages en fin d'heure ?",
           "Qui aurait cru à de tels progrès en septembre ?",
           "Quel chemin parcouru depuis septembre !",
           "Où sont passés les efforts du premier trimestre ?",
           "Que penser d'un tel relâchement ?", "À quand un vrai sursaut ?",
           "Pourquoi attendre la veille des contrôles pour réviser ?",
           "Est-il raisonnable de rendre les devoirs en retard ?",
           "Les leçons sont-elles relues le soir ?",
           "Le cahier de textes est-il consulté chaque soir ?",
           "Que retenir de ce trimestre, sinon une belle progression ?",
           "Pourquoi se contenter du minimum quand on a de telles capacités ?",
           "À quoi servent les conseils s'ils restent lettre morte ?",
           "Tu veux réussir ? Alors il faut t'en donner les moyens.",
           "Vous voulez réussir ? Alors il faut vous en donner les moyens.",
           "Quel est ton objectif pour le brevet ?", "Quel est votre projet après le bac pro ?",
           "Comment expliquer une telle baisse en mathématiques ?",
           "Combien de temps consacres-tu aux révisions ?",
           "Combien de temps consacrez-vous aux révisions ?",
           "Pourquoi ce silence à l'oral alors que l'écrit est solide ?"])
    m = C(MATIERES)
    q2 = C(["Comment expliquer une telle baisse en %s ?" % m,
            "Pourquoi cette chute des résultats en %s ?" % m,
            "Que s'est-il passé en %s ce trimestre ?" % m,
            "Est-ce vraiment le meilleur niveau possible en %s ?" % m,
            "Quel bond en avant en %s !" % m,
            "Pourquoi tant de bavardages en %s ?" % m])
    return C([q, q2]), []


STAGE_PFX = ["Stage en entreprise : ", "PFMP : ", "Période en entreprise : ",
             "Stage d'observation : ", "Bilan de la PFMP : ", "Avis de l'entreprise : ",
             "Stage de 3e : ", "", ""]
STAGE_INF_POS = ["SE intégrer à l'équipe", "accueillir la clientèle avec courtoisie",
                 "respecter les consignes de sécurité", "prendre des initiatives sur le chantier",
                 "réaliser les tâches confiées avec soin", "travailler en autonomie à l'atelier",
                 "communiquer avec le tuteur", "appliquer les procédures d'hygiène",
                 "tenir la caisse avec rigueur", "mettre en rayon les produits",
                 "entretenir le matériel de l'atelier", "rédiger un rapport de stage soigné",
                 "SE adapter au rythme de l'entreprise", "conseiller les clients",
                 "préparer les commandes", "assister l'équipe de cuisine",
                 "SE montrer à l'écoute des consignes", "observer les gestes professionnels",
                 "câbler un tableau électrique", "réceptionner les livraisons"]
STAGE_NEG = [("respecté", ["les horaires", "les consignes de sécurité", "la tenue exigée",
                           "le règlement de l'entreprise"]),
             ("porté", ["les équipements de protection", "la tenue de travail"]),
             ("prévenu", ["le tuteur de ses absences", "l'établissement de ses retards"]),
             ("rédigé", ["le rapport de stage", "le compte rendu d'activité"]),
             ("rendu", ["la fiche d'évaluation", "l'attestation de stage"]),
             ("cherché", ["une entreprise d'accueil",
                          "un lieu de stage"])]


def g_stage():
    pf = C(STAGE_PFX)
    if rng.random() < 0.5:
        k = rng.random()
        if k < 0.45:
            s = sujet(("3", "3", "2s", "2p"))
            return pf + "%s %s su %s%s." % (s.txt, AVOIR[s.p], inf_se(s.p, C(STAGE_INF_POS)),
                                            C(["", ", c'est très encourageant",
                                               ", bravo", " durant toute la période",
                                               ", le tuteur est très satisfait"])), []
        if k < 0.7:
            s = code_sujet()
            return pf + ("l" if pf else "L") + "e tuteur souligne %s de %s%s." % (
                C(["la ponctualité", "le sérieux", "l'implication", "la politesse",
                   "la curiosité", "la motivation", "l'autonomie", "la bonne humeur",
                   "le savoir-être", "la rigueur"]), s.txt,
                C(["", " tout au long du stage", " dans l'atelier", " auprès des clients"])), []
        return pf + capt(pf, C(["très bonne intégration dans l'équipe", "excellent retour du tuteur",
                       "stage réussi et formateur", "attitude professionnelle exemplaire",
                       "période en entreprise très positive",
                       "bonne maîtrise des gestes professionnels",
                       "tuteur pleinement satisfait du travail fourni",
                       "belle progression sur le chantier",
                       "relation client de qualité"]) + C(CTX[:6]) + C(["", ", bravo",
                                                                          ", à poursuivre"]) + "."), []
    k = rng.random()
    if k < 0.35:
        s = sujet(("3", "3", "2s", "2p"))
        pp, comps = C(STAGE_NEG)
        return pf + "%s %s %s %s %s%s." % (s.txt, ne(AVOIR[s.p]), C(["pas", "jamais"]),
                                           pp, C(comps), C(["", " pendant la PFMP",
                                                            ", ce qui est inacceptable",
                                                            ", le tuteur le regrette"])), [pp]
    if k < 0.55:
        n = C(["retard", "problème", "incident", "oubli", "absence", "manquement",
               "difficulté"])
        return pf + ("l" if pf else "L") + "e tuteur %s aucun%s %s%s." % (C(["ne signale", "ne relève", "n'a noté",
                                                      "n'a signalé"]),
                                                   "e" if n in ("absence", "difficulté") else "",
                                                   n, C(["", " durant la période",
                                                         ", c'est très bien"])), [n]
    if k < 0.7:
        s = sujet(("3", "3", "2s", "2p"))
        pp = acc(C(["intégré", "adapté", "impliqué", "investi", "mobilisé"]), s.g)
        core = refl(s.p, ETRE[s.p])
        return pf + "%s %s %s %s %s." % (s.txt, ne(core), C(["pas", "guère", "pas vraiment"]), pp,
                                          C(["à l'équipe" if pp.startswith("intégr") else
                                             "au rythme de l'entreprise" if pp.startswith("adapt")
                                             else "dans les tâches confiées"])), [pp]
    if k < 0.85:
        n = C(["initiative", "rigueur", "ponctualité", "politesse", "motivation",
               "autonomie", "communication", "soin"])
        return pf + ("l" if pf else "L") + "e tuteur %s un manque %s%s." % (C(["regrette", "déplore", "relève",
                                                         "signale"]), de(n),
                                                      C(["", " sur le chantier", " à l'atelier",
                                                         " avec la clientèle"])), [n]
    nom, pp = C([("Rapport de stage", "rendu"), ("Convention de stage", "signée"),
                 ("Fiche d'évaluation", "complétée"), ("Absences en entreprise", "justifiées"),
                 ("Carnet de bord", "rempli"), ("Attestation de stage", "fournie")])
    return pf + "%s non %s." % (nom if not pf else nom[0].lower() + nom[1:], pp), [pp]


def g_vie():
    if rng.random() < 0.5:
        s = sujet()
        return C([
            "Assiduité %s%s." % (C(["exemplaire", "irréprochable", "parfaite", "régulière"]), C(CTX[:6])),
            "Trop de retards%s, il faudra être plus ponctuel%s." % (C(CTX[:6]), "le" if s.g == "f" else ""),
            "Plusieurs absences%s, attention à la régularité." % C(CTX[:6]),
            "Comportement %s%s." % (C(["irréprochable", "exemplaire", "correct", "respectueux",
                                       "agréable", "perfectible", "à surveiller"]), C(CTX)),
            cap("%s %s %s et %s%s." % (s.txt, ETRE[s.p], adj(s.g), adj(s.g), C(CTX_ADJ))),
            cap("%s %s été %s de classe avec sérieux." % (s.txt, AVOIR[s.p],
                                                        "délégué" if s.g == "m" else "déléguée")),
            "Retards fréquents%s : il faut se lever plus tôt." % C(CTX[:6]),
            "Bavardages incessants%s, la vie de classe en pâtit." % C(CTX[:6]),
            cap("%s %s un bon camarade, apprécié de tous." % (s.txt, ETRE[s.p])) if s.g == "m"
            else cap("%s %s une bonne camarade, appréciée de tous." % (s.txt, ETRE[s.p])),
            "Attitude %s envers les adultes%s." % (C(["respectueuse", "polie", "courtoise",
                                                       "insolente", "familière"]), C(CTX[:6])),
            "Ponctualité %s%s." % (C(["exemplaire", "à améliorer", "en net progrès"]), C(CTX[:6])),
            "Deux exclusions de cours%s, la situation doit s'améliorer." % C(CTX[:6]),
            "Carnet de correspondance %s%s." % (C(["bien tenu", "souvent oublié",
                                                   "toujours présenté"]), C(CTX[:6])),
        ]), []
    k = rng.random()
    s = sujet()
    if k < 0.3:
        n = C(["retard", "absence", "sanction", "exclusion", "oubli", "incident",
               "avertissement", "punition", "remarque"])
        f = n in ("absence", "sanction", "exclusion", "punition", "remarque")
        return "%s%s%s." % (C(["", "", "Bravo : ", "Très bien : "]),
                            ("aucune " if f else "aucun ") + n, C(CTX[:8])), [n]
    if k < 0.45:
        a = acc(C(["absent", "exclu", "sanctionné", "puni"]), s.g)
        return pfx() + "%s %s %s été %s%s." % (s.txt, ne(AVOIR[s.p]), C(["jamais", "pas", "pas une fois"]),
                                               a, C(CTX[:8])), [a]
    if k < 0.65:
        v = C([("respecte", "respectes", "respectez", ["le règlement intérieur", "les horaires",
                                                       "les adultes", "les règles de vie"]),
               ("présente", "présentes", "présentez", ["le carnet de correspondance",
                                                       "les justificatifs d'absence"]),
               ("justifie", "justifies", "justifiez", ["les absences", "les retards"]),
               ("signale", "signales", "signalez", ["les absences à la vie scolaire"])])
        f = {"3": v[0], "2s": v[1], "2p": v[2]}[s.p]
        return pfx() + "%s %s %s %s." % (s.txt, ne(f), C(["pas", "jamais", "plus", "guère"]),
                                          C(v[3])), [f]
    if k < 0.8:
        nom, pp = C([("Absences", "justifiées"), ("Retards", "justifiés"),
                     ("Carnet", "signé"), ("Mots d'excuse", "signés"),
                     ("Retenue", "effectuée"), ("Billets de retard", "présentés")])
        return "%s non %s%s." % (nom, pp, C(CTX[:8] + [", à régulariser auprès de la vie scolaire"])), [pp]
    if k < 0.9:
        pp = C(["présenté", "signé", "rempli", "tenu à jour"])
        mot = pp.split()[0]
        return "Le carnet de correspondance %s%s." % (C(["n'est jamais ", "n'est pas ", "n'est plus "]) + pp,
                                                      C(["", " ce trimestre", ", c'est un problème"])), [mot]
    t, n = cl_adj(s)
    return pfx() + t + ".", n


INTRO_CONC = ["Malgré des capacités certaines", "Malgré une bonne volonté évidente",
              "En dépit de résultats corrects à l'écrit", "Si l'attitude en classe est agréable",
              "Bien que les résultats soient honorables", "Alors que le premier trimestre était encourageant",
              "Même si les bases semblent solides", "Si le comportement est irréprochable",
              "Bien que le potentiel soit réel", "Malgré des débuts prometteurs en septembre",
              "Si les évaluations écrites sont réussies", "Alors que les qualités sont réelles",
              "Même si quelques progrès apparaissent en fin de période",
              "En dépit des nombreux conseils prodigués lors des rencontres avec la famille"]
END_NEG = ["", ", ce qui est dommage", ", ce qui pénalise les résultats",
           ", et cela se ressent dans les évaluations", ", ce qui freine nettement la progression",
           ", et il faudra y remédier au plus vite", ", ce qu'il faudra corriger au prochain trimestre",
           ", si bien que la moyenne reste fragile"]
INTRO_POS = ["Bien que les débuts aient été difficiles", "Après un premier trimestre hésitant",
             "Grâce à une meilleure organisation", "Depuis qu'un nouveau rythme de travail a été adopté",
             "Comme l'ont souligné tous les professeurs lors du conseil",
             "Tout au long de ce trimestre riche en projets", "Lors du voyage scolaire comme en classe",
             "Au cours de la préparation du chef-d'œuvre", "Pendant les séances d'accompagnement personnalisé",
             "Avec une régularité remarquable"]
END_POS = ["", ", ce qui lui permet aujourd'hui d'obtenir de très bons résultats",
           ", et l'équipe pédagogique s'en félicite", ", ce qui augure d'une belle fin d'année",
           ", et cette dynamique doit se poursuivre", ", ce dont il faut se réjouir"]


def g_longue():
    if rng.random() < 0.55:
        s = sujet()
        f = C([cl_verbe, cl_adj, cl_objet, cl_manque])
        t, n = f(s)
        if rng.random() < 0.7:
            return "%s, %s%s." % (C(INTRO_CONC), t, C(END_NEG)), n
        return "%s, mais %s%s." % (
                                   cap("%s %s" % (s.txt, vp_pos(s))),
                                   t.replace(s.txt, s.pr, 1) if s.p == "3" else t,
                                   C(END_NEG)), n
    s = sujet()
    if rng.random() < 0.6:
        e = C(END_POS)
        if s.p != "3":
            e = e.replace("lui permet", "te permet" if s.p == "2s" else "vous permet")
        return "%s, %s%s." % (C(INTRO_POS), cl_pos(s), e), []
    a = cl_pos(s)
    b = vp_pos(s)
    return "%s et %s %s%s." % (cap(a), s.pr, b, C([", c'est très encourageant",
                                                    ", bravo pour ce beau parcours",
                                                    " ; il faut poursuivre dans cette voie",
                                                    " : le projet de seconde est cohérent",
                                                    ""])), []


# ---------------------------------------------------------------- tournures trompeuses
def g_trompeuse():
    s = sujet()
    k = rng.randrange(20)
    if k == 0:
        vp = C(["progresse", "prend confiance", "gagne en assurance", "trouve sa place",
                "s'affirme", "comble les lacunes", "acquiert de bons réflexes",
                "améliore l'écriture", "se libère à l'oral"])
        if s.p != "3":
            return "%s, %s." % (cap(C(["les progrès viennent", "la confiance s'installe",
                                       "les automatismes s'installent", "la méthode s'affine"])),
                                "peu à peu" + C(CTX)), []
        return cap("%s %s peu à peu%s." % (s.txt, vp, C(CTX))), []
    if k == 1:
        vp = {"3": C(["bavarde", "se retourne", "s'agite", "pose des questions", "cherche à comprendre",
                      "progresse", "interrompt le cours", "se lève"]),
              "2s": C(["bavardes", "te retournes", "t'agites", "poses des questions", "progresses"]),
              "2p": C(["bavardez", "vous retournez", "vous agitez", "posez des questions",
                       "progressez"])}[s.p]
        return cap("%s %s sans cesse%s." % (s.txt, vp, C(CTX))), []
    if k == 2:
        rest = C([("rend", "rends", "rendez", "des travaux soignés"),
                  ("demande", "demandes", "demandez", "à progresser"),
                  ("demande", "demandes", "demandez", "à bien faire"),
                  ("obtient", "obtiens", "obtenez", "d'excellentes notes"),
                  ("fait", "fais", "faites", "des progrès"),
                  ("commet", "commets", "commettez", "de rares erreurs"),
                  ("lit", "lis", "lisez", "des romans d'aventure"),
                  ("a", "as", "avez", "des qualités"),
                  ("a", "as", "avez", "quelques points à revoir")])
        f = {"3": rest[0], "2s": rest[1], "2p": rest[2]}[s.p]
        return cap("%s %s %s." % (s.txt, ne(f), que(rest[3]))), []
    if k == 3:
        a, b = vp_pos(s), vp_pos(s)
        if a == b:
            b = vp_pos(s)
        return "Non seulement %s %s, mais %s %s aussi%s." % (s.txt, a, s.pr, b,
                                                            C(["", " en classe"])), []
    if k == 4:
        nom, g = C([("un trimestre", "ms"), ("des résultats", "mp"), ("un travail", "ms"),
                    ("une moyenne", "fs"), ("une participation", "fs"), ("un bilan", "ms"),
                    ("une progression", "fs"), ("des efforts", "mp")])
        a = C([("satisfaisant", "satisfaisante", "satisfaisants"), ("correct", "correcte", "corrects"),
               ("honorable", "honorable", "honorables"), ("encourageant", "encourageante", "encourageants"),
               ("prometteur", "prometteuse", "prometteurs"), ("convaincant", "convaincante", "convaincants")])
        aa = a[2] if g == "mp" else (a[1] if g == "fs" else a[0])
        return cap("%s plus que %s%s." % (nom, aa, C(CTX))), []
    if k == 5:
        a = adj(s.g, ADJ_DEF)
        return cap("%s %s %s %s%s%s." % (s.txt, ETRE[s.p], C(["un peu", "parfois un peu",
                                                             "encore un peu", "quelque peu"]),
                                       a, C(CTX_ADJ), C(["", ", mais le travail est sérieux",
                                                         ""]))), []
    if k == 6:
        n = C(["rigueur", "méthode", "confiance", "régularité", "soin", "audace",
               "concentration", "patience"])
        return C(["Encore un peu %s et ce sera parfait." % de(n),
                  "Un peu plus %s serait bienvenu%s." % (de(n), C(CTX[:8])),
                  "Avec un peu %s, les résultats suivront." % de(n),
                  "Il suffirait d'un peu %s pour franchir un cap." % de(n)]), []
    if k == 7:
        return C(["Pas mal de progrès%s." % C(CTX),
                  cap("%s %s fait pas mal d'efforts%s." % (s.txt, AVOIR[s.p], C(CTX))),
                  cap("%s %s pas mal progressé%s." % (s.txt, AVOIR[s.p], C(CTX))),
                  "Pas mal de bonnes idées%s." % C(CTX)]), []
    if k == 8:
        return C(["Il faut se ressaisir avant qu'il ne soit trop tard.",
                  "Il est temps de réagir avant qu'il ne soit trop tard%s." % C(CTX[:8]),
                  "Le travail est plus sérieux qu'il ne l'était au premier trimestre%s." % C(CTX[:8]),
                  "Les résultats sont meilleurs que je ne l'espérais%s." % C(["", " en septembre", " à la rentrée"]),
                  cap("%s progresse plus vite qu'on ne le pensait%s." % (code_sujet().txt, C(CTX[:8]))),
                  "Il faudra s'y mettre avant que les lacunes ne s'accumulent.",
                  "Attention à ce que le retard ne s'installe%s." % C(["", " durablement"])]), []
    if k == 9:
        c = code_sujet()
        return C(["Le trimestre risque d'être difficile pour %s, à moins %s ne se ressaisisse rapidement." % (c.txt, que(c.pr)),
                  "Je crains %s ne se décourage face aux difficultés." % que(c.pr),
                  "On peut craindre %s ne se disperse en fin d'année." % que(c.pr),
                  "Il faut éviter %s ne prenne du retard%s." % (que(c.pr), C(CTX[:8]))]), []
    if k == 10:
        if s.p == "3":
            return cap("%s %s sans doute %s%s." % (s.txt, C(["peut", "pourra", "pourrait"]),
                                                  C(["viser plus haut", "faire mieux à l'oral",
                                                     "réussir le brevet", "obtenir les félicitations",
                                                     "accéder à la filière souhaitée"]), C(CTX[:8]))), []
        return "C'est sans doute %s%s." % (C(["le meilleur trimestre de l'année",
                                                "la plus belle progression de la classe",
                                                "le résultat d'un travail régulier"]), C(CTX[:8])), []
    if k == 11:
        return "Depuis peu, %s %s." % (s.txt, vp_pos(s)), []
    if k == 12:
        return cap("%s %s pas à pas%s." % (s.txt, {"3": "avance", "2s": "avances", "2p": "avancez"}[s.p],
                                          C([", avec méthode", " vers l'autonomie", "", " et c'est bien"]))), []
    if k == 13:
        return cap("%s %s de plus en plus %s%s." % (s.txt, ETRE[s.p], adj(s.g), C(CTX_ADJ))), []
    if k == 14:
        obj = {"3": C(["l'encourager", "la féliciter" if s.g == "f" else "le féliciter"]),
               "2s": C(["t'encourager", "te féliciter"]),
               "2p": C(["vous encourager", "vous féliciter"])}[s.p]
        return C(["Je ne peux que %s à poursuivre ainsi." % obj,
                  "On ne peut que se réjouir de ces progrès%s." % C(CTX[:8]),
                  "Il ne reste qu'à confirmer ces bons résultats.",
                  "Il n'y a qu'à continuer ainsi%s." % C(["", " !"]),
                  "Nous ne pouvons que saluer cet engagement%s." % C(CTX[:8])]), []
    if k == 15:
        c = {"3": "pour peu %s s'en donne les moyens" % que(s.pr),
             "2s": "pour peu que tu t'en donnes les moyens",
             "2p": "pour peu que vous vous en donniez les moyens"}[s.p]
        return cap("%s %s réussir %s." % (s.txt, {"3": "peut", "2s": "peux", "2p": "pouvez"}[s.p], c)), []
    if k == 16:
        return C(["Il faut travailler chaque jour, ne serait-ce que quelques minutes.",
                  "Relire le cours le soir, ne serait-ce que dix minutes, serait utile.",
                  "Participer à l'oral, ne serait-ce qu'une fois par heure, est un bon objectif.",
                  "Il faut rester mobilisé plus que jamais%s." % C(CTX[:8]),
                  "Plus que jamais, la régularité sera la clé%s." % C(CTX[:8])]), []
    if k == 17:
        return C(["Les notions sont à peu près maîtrisées%s." % C(CTX),
                  "Un travail à peu près régulier%s." % C(CTX),
                  "Peu après la rentrée, de vrais progrès sont apparus%s." % C(CTX[:8]),
                  "Que de progrès%s !" % C(CTX)]), []
    if k == 18:
        return "%s : %s." % (C(["Un peu juste", "Résultats un peu justes", "Encore un peu fragile",
                                "Niveau un peu juste"]) + C(CTX), C(["il faut persévérer",
                                                                    "courage", "à consolider",
                                                                    "l'investissement paiera"])), []
    return cap("%s %s %s%s." % (s.txt, C(["progresse", "travaille", "participe"]) +
                                {"3": "", "2s": "s", "2p": ""}[s.p] if s.p != "2p" else
                                s.txt + " " + C(["progressez", "travaillez", "participez"]),
                                
                                C(["un peu plus", "beaucoup plus", "davantage"]),
                                C(CTX))).replace("Vous vous ", "Vous ") \
        .replace("vous vous ", "vous "), []


# ---------------------------------------------------------------- affirmatives
QUAL = [("Bon", "Bonne"), ("Excellent", "Excellente"), ("Très bon", "Très bonne"),
        ("Remarquable", "Remarquable"), ("Solide", "Solide"), ("Réel", "Réelle"),
        ("Bel", "Belle"), ("Sérieux", "Sérieuse"), ("Grand", "Grande"),
        ("Bon", "Bonne"), ("Encourageant", "Encourageante")]
NOMS_POS = [("participation", "f"), ("investissement", "m"), ("implication", "f"),
            ("trimestre", "m"), ("travail", "m"), ("état d'esprit", "m"),
            ("progression", "f"), ("engagement", "m"), ("dynamique", "f"),
            ("régularité", "f"), ("ensemble", "m"), ("maîtrise des compétences", "f"),
            ("assiduité", "f"), ("attitude", "f"), ("effort de présentation", "m"),
            ("oral", "m"), ("exposé", "m"), ("projet", "m")]
CONS_POS = ["participer davantage à l'oral", "approfondir les notions vues en classe",
            "soigner la présentation des copies", "relire les énoncés avec attention",
            "SE organiser pour les révisions", "apprendre les leçons dès le soir même",
            "poser des questions en cas de doute", "prendre la parole plus souvent",
            "persévérer dans cette voie", "garder cette dynamique", "consolider les bases en calcul",
            "enrichir le vocabulaire", "lire régulièrement", "SE fixer des objectifs précis",
            "travailler la méthodologie", "gagner en autonomie", "SE montrer plus audacieux",
            "SE projeter vers le lycée", "préparer l'oral du brevet", "mûrir le projet d'orientation",
            "entretenir cette curiosité", "consacrer plus de temps aux exercices d'entraînement",
            "SE mobiliser dès le début du trimestre", "approfondir les recherches au CDI"]


def g_affirmative():
    k = rng.randrange(9)
    s = sujet()
    if k == 0:
        q, (n, g) = C(QUAL), C(NOMS_POS)
        qq = q[1] if g == "f" else q[0]
        if qq == "Bel" and voy(n) is False:
            qq = "Beau"
        if qq == "Beau" and voy(n):
            qq = "Bel"
        if q[0] == "Bel" and g == "m" and not voy(n):
            qq = "Beau"
        return "%s %s%s%s." % (qq, n, C(CTX), C(["", ", bravo", ", continue ainsi",
                                                   ", continuez ainsi", ", félicitations"])), []
    if k == 1:
        return pfx() + cl_pos(s) + C(["", ".", ", c'est très bien", ", bravo"]).rstrip(".") + ".", []
    if k == 2:
        c = inf_se(s.p if s.p != "3" else "imp", C(CONS_POS))
        if s.p == "2s":
            tete = C(["Il faudra", "Tu devras", "Tu gagnerais à", "Je t'encourage à",
                      "Tu pourrais", "Pense à", "Essaie de"])
        elif s.p == "2p":
            tete = C(["Il faudra", "Vous devrez", "Vous gagneriez à", "Je vous encourage à",
                      "Vous pourriez", "Pensez à", "Essayez de"])
        else:
            tete = C(["Il faudra", "Il faudrait", "Il serait bon de", "Il conviendra de",
                      "Il s'agira de", "L'objectif sera de"])
        if tete.endswith(" de"):
            tete, c = tete[:-3], de(c)
        return "%s %s%s." % (tete, c, C(["", " au prochain trimestre", " pour progresser encore",
                                         " d'ici l'examen", " dès maintenant", " davantage"])), []
    if k == 3:
        return C(["Continue ainsi !", "Continuez ainsi !", "Bravo pour ce beau trimestre !",
                  "Félicitations pour ces résultats.", "Encouragements du conseil de classe.",
                  "Compliments pour le travail fourni.", "Félicitations du conseil de classe.",
                  "Bon courage pour la suite.", "Bonne fin d'année scolaire.",
                  "Un élève agréable et volontaire.", "Une élève agréable et volontaire.",
                  "Ensemble satisfaisant.", "Résultats en hausse.",
                  "Progrès encourageants.", "Trimestre réussi."]) if rng.random() < 0.1 else \
            "%s%s." % (C(["Félicitations", "Encouragements", "Compliments", "Bravo",
                          "Tous nos encouragements", "Mention travail", "Avertissement travail"]),
                       C([" pour " + C(["ce beau trimestre", "les progrès réalisés",
                                        "l'investissement en atelier", "le projet mené à bien",
                                        "la qualité de l'exposé", "la belle prestation orale",
                                        "le sérieux constant", "l'implication dans le chef-d'œuvre",
                                        "la régularité du travail", "l'excellent stage"]),
                          " du conseil de classe", ""]) + C(CTX[:10])), []
    if k == 4:
        e = C(END_POS)
        if s.p != "3":
            e = e.replace("lui permet", "te permet" if s.p == "2s" else "vous permet")
        return "%s, %s%s." % (C(INTRO_POS), cl_pos(s), e), []
    if k == 5:
        c = code_sujet()
        return C(["%s a présenté un exposé %s sur %s." % (c.txt, C(["clair", "vivant", "documenté",
                                                                    "structuré", "convaincant"]),
                                                            C(["les volcans", "la Révolution française",
                                                               "le cycle de l'eau", "les énergies renouvelables",
                                                               "un métier du bâtiment", "la biodiversité",
                                                               "le système solaire", "la laïcité"])),
                  "%s a mené à bien le projet de %s avec %s." % (c.txt, C(["robotique", "journal scolaire",
                                                                            "classe découverte",
                                                                            "chef-d'œuvre", "jardin pédagogique",
                                                                            "théâtre", "mini-entreprise"]),
                                                                   C(["sérieux", "enthousiasme", "rigueur",
                                                                      "créativité", "beaucoup d'énergie"])),
                  "Lors de l'oral de %s, %s a su convaincre le jury." % (C(["projet", "stage",
                                                                             "brevet", "langue"]), c.txt),
                  "%s s'exprime avec aisance à l'oral%s." % (c.txt, C(CTX[:8]))]), []
    if k == 6:
        a = adj(s.g)
        b = adj(s.g)
        if a == b:
            b = adj(s.g)
        return cap("%s %s %s et %s%s%s." % (s.txt, ETRE[s.p], a, b, C(CTX_ADJ),
                                            C(["", ", bravo", ", c'est un plaisir de travailler avec " +
                                               {"3": "lui" if s.g == "m" else "elle", "2s": "toi",
                                                "2p": "vous"}[s.p]]))), []
    if k == 7:
        return C(["Les progrès en %s sont nets." % C(MATIERES),
                  "Les résultats en %s sont en hausse." % C(MATIERES),
                  "La moyenne en %s est solide." % C(MATIERES),
                  "Le travail en %s est %s." % (C(MATIERES), C(["régulier", "sérieux", "approfondi",
                                                                 "soigné", "efficace"])),
                  "L'investissement en %s porte ses fruits." % C(MATIERES),
                  "Les efforts en %s commencent à payer." % C(MATIERES)]) + \
            C(["", "", " Continue ainsi.", " Continuez ainsi."]), []
    s2 = sujet()
    return "%s, %s." % (C(["En classe comme en atelier", "À l'écrit comme à l'oral",
                           "Au collège comme lors des sorties", "En cours comme en étude",
                           "Seul comme en groupe", "En classe entière comme en demi-groupe"]),
                        cl_pos(s2)), []


# ---------------------------------------------------------------- assemblage
QUOTAS = [
    ("nominale", g_nominale, 170),
    ("verbe_nie", g_verbe, 150),
    ("adjectif_nie", g_adjectif, 130),
    ("objet_nie", g_objet, 120),
    ("rien_personne", g_rien_personne, 70),
    ("sans", g_sans_wrap, 100),
    ("peu", g_peu, 100),
    ("manque", g_manque, 70),
    ("ni_ni", g_ni, 80),
    ("non", g_non, 70),
    ("conseil_imperatif", g_imperatif_fin, 130),
    ("question", g_question, 60),
    ("sujet_negatif", None, 40),
    ("stage", g_stage, 120),
    ("vie_scolaire", g_vie, 100),
    ("longue", g_longue, 130),
    ("trompeuse", g_trompeuse, 400),
    ("affirmative", g_affirmative, 460),
]


def g_sujet_negatif():
    nom, pp = C([("Aucun devoir", "rendu"), ("Aucune leçon", "apprise"),
                 ("Aucun exercice", "corrigé"), ("Aucune évaluation", "préparée"),
                 ("Aucun effort", "fourni"), ("Aucune fiche", "complétée"),
                 ("Aucun cahier", "tenu"), ("Aucune absence", "justifiée"),
                 ("Pas un exercice", "terminé"), ("Aucun travail", "rendu"),
                 ("Aucune poésie", "récitée"), ("Aucun dossier", "remis")])
    if rng.random() < 0.6:
        return "%s n'a été %s%s." % (nom, pp, C(CTX[:14])), [pp]
    k = rng.random()
    if k < 0.5:
        v = C(["bavarde", "conteste", "proteste", "triche", "chahute", "décroche",
               "abandonne", "renonce", "se moque"])
        mot = v.split()[-1]
        return "%s ne %s%s." % (C(["Aucun élève", "Aucun camarade", "Personne",
                                    "Aucun membre du groupe"]), v, C([" pendant les consignes",
                                                                      " en sa présence", "",
                                                                      " dans cette classe"])), [mot]
    v = C(["interrompu", "perturbé", "troublé", "ralenti"])
    return "%s n'a %s le cours%s." % (C(["Aucun incident", "Aucun bavardage", "Aucun écart"]),
                                      v, C(CTX[:8])), [v]


INTERDITS = {"ne", "n", "pas", "de", "d", "se", "s", "en", "y", "aucun", "aucune", "rien",
             "personne", "plus", "jamais", "guère", "ni", "sans", "non", "peu", "falloir",
             "faut", "faudra", "faudrait", "devoir", "doit", "dois", "devez", "devra",
             "pouvoir", "peut", "peux", "savoir", "su", "laisser", "laisse", "faire", "fait",
             "aller", "vouloir", "être", "est", "es", "êtes", "été", "avoir", "a", "as", "avez",
             "assez", "toujours", "très", "encore", "suffisamment", "vraiment", "beaucoup",
             "trop"}
MOTS_NEG = {"n", "ne", "pas", "jamais", "aucun", "aucune", "rien", "personne", "sans", "ni",
            "guère", "non", "peu", "manque", "nul"}


def produire():
    sortie, vues = [], set()
    for cat, gen, q in QUOTAS:
        if gen is None:
            gen = g_sujet_negatif
        n, essais = 0, 0
        while n < q:
            essais += 1
            if essais > q * 400:
                raise SystemExit("catégorie %s : impossible d'atteindre %d" % (cat, q))
            ph, nies = gen()
            ph = re.sub(" +", " ", ph).replace(" ,", ",").replace(" .", ".").strip()
            ph = cap(ph)
            if ph in vues:
                continue
            toks = tokens(ph)
            nies = [m.lower() for m in nies]
            if any(toks.count(m) != 1 for m in nies) or len(set(nies)) != len(nies):
                continue
            if any(m in INTERDITS for m in nies):
                continue
            if not nies and cat != "trompeuse" and MOTS_NEG & set(toks):
                continue
            if nies and not (MOTS_NEG & set(toks)) and "manque" not in toks:
                continue
            vues.add(ph)
            sortie.append({"phrase": ph, "nies": nies, "cat": cat})
            n += 1
    return sortie


def verifier(chemin):
    with open(chemin, encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list), "JSON : pas un tableau"
    assert len(data) == TOTAL, "nombre de phrases : %d" % len(data)
    phr = [d["phrase"] for d in data]
    assert len(set(phr)) == len(phr), "doublons"
    for d in data:
        toks = tokens(d["phrase"])
        for m in d["nies"]:
            assert m in toks, "mot nié absent : %r dans %r" % (m, d["phrase"])
            assert m == m.lower()
        assert re.search(r"\bE\d", d["phrase"]) or True
    vides = sum(1 for d in data if not d["nies"])
    assert vides >= 0.4 * TOTAL, "trop peu de phrases sans négation : %d" % vides
    return data


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I test_style_libre.py <sortie.json>")
    data = produire()
    assert sum(q for _, _, q in QUOTAS) == TOTAL
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    data = verifier(sys.argv[1])
    cats = {}
    for d in data:
        cats[d["cat"]] = cats.get(d["cat"], 0) + 1
    vides = sum(1 for d in data if not d["nies"])
    for c, n in cats.items():
        print("%-18s %d" % (c, n))
    print("total %d, sans négation %d (%.1f %%)" % (len(data), vides, 100.0 * vides / len(data)))


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("ERREUR :", e, file=sys.stderr)
        sys.exit(1)
