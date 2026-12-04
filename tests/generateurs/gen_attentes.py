# -*- coding: utf-8 -*-
"""Générateur de phrases d'APPRENTISSAGE (appréciations de bulletins) pour le
détecteur des négations et des « attentes ».

Usage : python -I tests/generateurs/gen_attentes.py <sortie.json>

Chaque objet : {"phrase", "nies", "attendus", "cat"}.
- attendus : mots pleins présentés comme insuffisants, dont on attend davantage
  (tournures comparatives ou d'amélioration seulement) ;
- nies : mots pleins niés, refusés ou dits absents.
Codes d'élèves E1…E99, jamais de prénom. Graine fixe : sortie déterministe.
"""
import json
import os
import random
import re
import sys

R = random.Random(20261204)
VOY = "aeiouyéèêëàâäîïôöûüœh"
ELI = ("de", "ne", "se", "te", "que", "je", "le", "la", "me")


def el(w, nxt):
    """Élision : de/ne/se/te/que/le… devant voyelle ou h muet (pas devant un code E12)."""
    if w in ELI and nxt[:1].lower() in VOY and not re.match(r"E\d", nxt):
        return w[:-1] + "'" + nxt
    return w + " " + nxt


def ch(seq):
    return R.choice(seq)


# --------------------------------------------------------------------------
# Vocabulaire
# --------------------------------------------------------------------------
# Noms de qualités (genre/nombre) pour « plus de N », « manque de N »…
QUALITES = [tuple(x.split(":")) for x in """
rigueur:f méthode:f implication:f investissement:m travail:m concentration:f
attention:f soin:m régularité:f sérieux:m motivation:f participation:f
autonomie:f assiduité:f persévérance:f application:f précision:f constance:f
organisation:f écoute:f curiosité:f réflexion:f efforts:mp entrain:m
dynamisme:m énergie:f enthousiasme:m initiative:f ponctualité:f discipline:f
maturité:f confiance:f assurance:f rapidité:f vigilance:f patience:f calme:m
exigence:f ambition:f volonté:f ténacité:f endurance:f engagement:m
mobilisation:f clarté:f lisibilité:f propreté:f cohérence:f justesse:f
exactitude:f fluidité:f aisance:f spontanéité:f imagination:f créativité:f
originalité:f recul:m nuances:fp méthodologie:f entraînement:m lectures:fp
révisions:fp exercices:mp relecture:f vérifications:fp réactivité:f
efficacité:f présence:f retenue:f maîtrise:f politesse:f discrétion:f
modestie:f humilité:f coopération:f entraide:f solidarité:f ouverture:f
audace:f courage:m détermination:f combativité:f opiniâtreté:f conviction:f
sérénité:f lucidité:f finesse:f profondeur:f développement:m argumentation:f
explications:fp exemples:mp justifications:fp détails:mp précisions:fp
vocabulaire:m mémorisation:f ardeur:f zèle:m minutie:f ordre:m concision:f
prudence:f recherches:fp analyse:f structure:f logique:f cohésion:f
fiabilité:f souplesse:f vitesse:f puissance:f coordination:f expressivité:f
pratique:f sensibilité:f vivacité:f élan:m responsabilité:f sobriété:f
""".split()]

# Qualités d'attitude (pour « faire preuve de », « montrer », « travailler avec »)
PRATIQUES = set("""nuances lectures révisions exercices relecture vérifications explications exemples
justifications détails précisions recherches entraînement pratique mémorisation développement
vocabulaire structure analyse cohésion solidarité entraide efforts travail participation présence
coordination puissance vitesse souplesse lisibilité propreté argumentation méthodologie logique
fluidité ordre recul élan sobriété expressivité endurance""".split())
ATTITUDES = [q for q in QUALITES if q[0] not in PRATIQUES]

# « gagner en N »
GAGNER = """autonomie assurance confiance rigueur maturité précision aisance rapidité
efficacité fluidité clarté régularité concentration méthode maîtrise justesse
cohérence profondeur finesse sérénité lucidité vitesse souplesse puissance
coordination expressivité concision exactitude spontanéité vivacité constance
réactivité endurance""".split()

# « progresser en N »
PROGRESSER = """orthographe grammaire conjugaison calcul géométrie rédaction lecture
compréhension expression prononciation vocabulaire argumentation méthodologie
analyse raisonnement écriture syntaxe algèbre""".split()

# Objets « à améliorer » : (mot, genre-nombre, complément, verbes possibles)
V_SAVOIR = ["améliorer", "renforcer", "consolider", "travailler", "approfondir", "perfectionner", "affiner"]
V_ATTITUDE = ["améliorer", "renforcer", "développer"]
V_EFFORT = ["intensifier", "renforcer", "développer"]
AMEL = [
    ("expression", "f", " écrite", V_SAVOIR), ("expression", "f", " orale", V_SAVOIR),
    ("méthode", "f", "", V_SAVOIR), ("orthographe", "f", "", V_SAVOIR),
    ("organisation", "f", "", V_ATTITUDE), ("présentation", "f", "", ["améliorer", "soigner"]),
    ("rédaction", "f", "", V_SAVOIR), ("compréhension", "f", "", V_SAVOIR),
    ("bases", "fp", "", ["consolider", "renforcer"]),
    ("connaissances", "fp", "", ["consolider", "approfondir", "renforcer", "enrichir"]),
    ("vocabulaire", "m", "", ["enrichir", "améliorer", "travailler"]),
    ("syntaxe", "f", "", V_SAVOIR), ("prononciation", "f", "", V_SAVOIR),
    ("technique", "f", "", V_SAVOIR), ("lecture", "f", "", V_SAVOIR),
    ("raisonnement", "m", "", V_SAVOIR), ("argumentation", "f", "", V_SAVOIR),
    ("méthodologie", "f", "", V_SAVOIR), ("écriture", "f", "", V_SAVOIR),
    ("calcul", "m", " mental", V_SAVOIR), ("conjugaison", "f", "", V_SAVOIR),
    ("grammaire", "f", "", V_SAVOIR), ("analyse", "f", "", V_SAVOIR),
    ("maîtrise", "f", " des notions", ["consolider", "renforcer", "améliorer"]),
    ("acquis", "mp", "", ["consolider", "renforcer"]),
    ("notions", "fp", "", ["consolider", "approfondir", "renforcer"]),
    ("travail", "m", " personnel", ["intensifier", "renforcer", "améliorer"]),
    ("participation", "f", " orale", ["développer", "renforcer", "améliorer", "intensifier"]),
    ("investissement", "m", "", V_EFFORT), ("efforts", "mp", "", ["intensifier", "accentuer"]),
    ("régularité", "f", "", V_ATTITUDE), ("écoute", "f", "", V_ATTITUDE),
    ("concentration", "f", "", V_ATTITUDE), ("soin", "m", "", ["améliorer", "renforcer"]),
    ("autonomie", "f", "", V_ATTITUDE), ("confiance", "f", " en soi", ["renforcer", "développer"]),
    ("graphie", "f", "", ["améliorer", "soigner"]), ("lexique", "m", "", ["enrichir", "améliorer"]),
    ("géométrie", "f", "", V_SAVOIR), ("algèbre", "f", "", V_SAVOIR),
    ("argumentaire", "m", "", ["étoffer", "renforcer", "améliorer"]),
    ("copies", "fp", "", ["soigner", "améliorer"]),
]

ADJ = []
for t in """attentif/attentive rigoureux/rigoureuse concentré/concentrée investi/investie
régulier/régulière sérieux/sérieuse autonome soigneux/soigneuse appliqué/appliquée
précis/précise impliqué/impliquée motivé/motivée organisé/organisée méthodique
assidu/assidue persévérant/persévérante constant/constante ponctuel/ponctuelle
discipliné/disciplinée mature calme posé/posée réfléchi/réfléchie curieux/curieuse
dynamique actif/active participatif/participative travailleur/travailleuse
studieux/studieuse consciencieux/consciencieuse minutieux/minutieuse
vigilant/vigilante patient/patiente concis/concise clair/claire exigeant/exigeante
ambitieux/ambitieuse volontaire tenace endurant/endurante engagé/engagée
mobilisé/mobilisée rapide efficace réactif/réactive entreprenant/entreprenante
audacieux/audacieuse confiant/confiante affirmé/affirmée déterminé/déterminée
combatif/combative ordonné/ordonnée structuré/structurée prudent/prudente
discret/discrète respectueux/respectueuse poli/polie coopératif/coopérative
solidaire ouvert/ouverte disponible présent/présente enthousiaste énergique
inventif/inventive créatif/créative imaginatif/imaginative original/originale
spontané/spontanée expressif/expressive éloquent/éloquente nuancé/nuancée
lucide serein/sereine sociable vif/vive éveillé/éveillée diligent/diligente
zélé/zélée scrupuleux/scrupuleuse méticuleux/méticuleuse soigné/soignée
productif/productive fiable responsable raisonnable modeste humble
courageux/courageuse opiniâtre offensif/offensive cohérent/cohérente
convaincant/convaincante explicite indépendant/indépendante débrouillard/débrouillarde
précautionneux/précautionneuse persuasif/persuasive investigateur/investigatrice
attentionné/attentionnée assuré/assurée volontaire""".split():
    m, f = t.split("/") if "/" in t else (t, t)
    if (m, f) not in ADJ:
        ADJ.append((m, f))
ADJ_ECOLE = ADJ  # tous positifs, compatibles avec « plus X »

# Verbes : conjugaisons irrégulières (prés. 3, prés. 2s, prés. 2p, impér. 2s)
IRR = {
    "lire": ("lit", "lis", "lisez", "lis"), "relire": ("relit", "relis", "relisez", "relis"),
    "écrire": ("écrit", "écris", "écrivez", "écris"),
    "apprendre": ("apprend", "apprends", "apprenez", "apprends"),
    "comprendre": ("comprend", "comprends", "comprenez", "comprends"),
    "intervenir": ("intervient", "interviens", "intervenez", "interviens"),
    "courir": ("court", "cours", "courez", "cours"), "ouvrir": ("ouvre", "ouvres", "ouvrez", "ouvre"),
    "persévérer": ("persévère", "persévères", "persévérez", "persévère"),
    "essayer": ("essaie", "essaies", "essayez", "essaie"),
    "répondre": ("répond", "réponds", "répondez", "réponds"),
    "suivre": ("suit", "suis", "suivez", "suis"),
}
SECOND = {"investir", "réfléchir", "approfondir", "enrichir", "réussir", "agir", "épanouir", "ressaisir", "réagir"}


class Verbe:
    def __init__(self, s):
        self.pron = s.startswith("se ") or s.startswith("s'")
        self.inf = s[3:] if s.startswith("se ") else (s[2:] if s.startswith("s'") else s)
        i = self.inf
        if i in IRR:
            self.p3, self.p2, self.p5, self.i2 = IRR[i]
        elif i in SECOND:
            st = i[:-2]
            self.p3, self.p2, self.p5, self.i2 = st + "it", st + "is", st + "issez", st + "is"
        else:
            assert i.endswith("er"), i
            st = i[:-2]
            self.p3, self.p2, self.p5, self.i2 = st + "e", st + "es", st + "ez", st + "e"
        self.i5 = self.p5


def verbes(txt):
    out, vus = [], set()
    for s in txt.strip().split(","):
        s = s.strip()
        if s and s not in vus:
            vus.add(s)
            out.append(Verbe(s))
    return out


ATT_V = verbes("""travailler, participer, réviser, lire, écrire, apprendre, s'investir, s'impliquer,
s'exprimer, s'entraîner, s'appliquer, se concentrer, s'organiser, s'engager, se mobiliser, s'exercer,
se documenter, se relire, relire, écouter, réfléchir, argumenter, justifier, détailler, développer,
rédiger, intervenir, s'interroger, échanger, coopérer, collaborer, communiquer, persévérer, chercher,
mémoriser, pratiquer, s'informer, vérifier, oser, s'affirmer, s'ouvrir, se dépenser, courir,
s'échauffer, dessiner, expérimenter, observer, manipuler, calculer, se préparer, anticiper, nuancer,
se corriger, se questionner, se motiver, se discipliner, se responsabiliser, s'accrocher, analyser,
raisonner, approfondir, expliquer, parler, nager, essayer, se dépasser, contribuer, illustrer""")
MIEUX_V = verbes("""s'organiser, écouter, se concentrer, travailler, réviser, apprendre, rédiger,
s'exprimer, se préparer, argumenter, justifier, raisonner, analyser, se relire, s'appliquer,
communiquer, expliquer, mémoriser, anticiper, s'échauffer, calculer""")
MAUVAIS_V = verbes("""bavarder, se disperser, se décourager, s'agiter, se dissiper, se déconcentrer,
s'énerver, chahuter, se précipiter, abandonner, renoncer, traîner, rêvasser, se démobiliser,
se relâcher, papoter, se dévaloriser, se démotiver, s'éparpiller, tricher, s'absenter, contester,
s'emporter, se braquer, se bloquer, paniquer""")
ELOGE_V = verbes("""progresser, réussir, comprendre, briller, exceller, s'épanouir, répondre, suivre""")
ADV = """régulièrement sérieusement attentivement activement efficacement rigoureusement
méthodiquement souvent spontanément soigneusement assidûment intensément posément calmement
fréquemment consciencieusement""".split()

MATIERES = ["mathématiques", "français", "anglais", "espagnol", "allemand", "italien",
            "histoire-géographie", "SVT", "physique-chimie", "technologie", "EPS",
            "arts plastiques", "éducation musicale", "latin", "EMC", "sciences"]

PREFIXES = ["bon trimestre", "trimestre correct", "des résultats encourageants", "ensemble satisfaisant",
            "des progrès", "des résultats honorables", "des capacités réelles", "un trimestre en demi-teinte",
            "des résultats fragiles", "ensemble moyen", "bilan mitigé", "travail convenable",
            "des efforts visibles", "un bon début d'année", "résultats corrects", "des qualités certaines",
            "un potentiel évident", "des notes en hausse", "un trimestre encourageant",
            "des résultats en baisse", "un ensemble fragile", "des bases solides", "un bon trimestre dans l'ensemble",
            "des résultats satisfaisants", "un travail sérieux", "une bonne participation"]
LIENS = [", mais ", " ; cependant, ", " ; toutefois, ", ", néanmoins ", " ; en revanche, ", ", mais "]
SUFFIXES = ["", "", "", " pour progresser", " afin de progresser", " au prochain trimestre",
            " pour réussir l'année prochaine", " à l'avenir", " dès maintenant"]
COMPL_V = ["", "", " en classe", " pendant les cours", " à l'oral", " au prochain trimestre",
           " pour progresser", " à la maison"]


# --------------------------------------------------------------------------
# Contexte (personne, genre, code)
# --------------------------------------------------------------------------
class Ctx:
    def __init__(self):
        self.p = ch([3, 3, 3, 3, 2, 5, 5])
        self.g = ch("mf")
        self.code = "E%d" % R.randint(1, 99)
        self.usecode = R.random() < 0.75
        self.named = False

    def S(self):
        if self.p == 2:
            return "tu"
        if self.p == 5:
            return "vous"
        if self.usecode and not self.named:
            self.named = True
            return self.code
        return "il" if self.g == "m" else "elle"

    def f(self, a, b, c):
        return {3: a, 2: b, 5: c}[self.p]

    def A(self, a):
        return a[1] if self.g == "f" else a[0]

    def refl(self):
        return self.f("se", "te", "vous")

    def rinf(self, v, generic=False):
        """infinitif avec pronom réfléchi accordé (« s'investir », « t'investir »…)."""
        if not v.pron:
            return v.inf
        r = "se" if generic else self.refl()
        return el(r, v.inf)

    def pres(self, v):
        form = self.f(v.p3, v.p2, v.p5)
        return (el(self.refl(), form) if v.pron else form), form

    def imp(self, v):
        form = v.i2 if self.p == 2 else v.i5
        return (form + ("-toi" if self.p == 2 else "-vous") if v.pron else form), form

    def poss(self, gn, mot):
        if gn.endswith("p"):
            return self.f("ses", "tes", "vos") + " " + mot
        if gn == "f" and mot[0] not in VOY:
            return self.f("sa", "ta", "votre") + " " + mot
        return self.f("son", "ton", "votre") + " " + mot

    def part(self):
        return self.f(" de sa part", " de ta part", " de votre part")

    def lui(self):
        return self.f("lui", "te", "vous")

    def montre(self):  # « s'est montré(e) »
        pp = "montrée" if self.g == "f" else "montré"
        return self.f("s'est ", "t'es ", "vous êtes ") + pp


def que(s):
    return el("que", s)


def dmot(gn, mot):  # article défini
    if gn.endswith("p"):
        return "les " + mot
    if mot[0] in VOY:
        return "l'" + mot
    return ("la " if gn == "f" else "le ") + mot


def indef(gn, mot):
    if gn.endswith("p"):
        return "des " + mot
    return ("une " if gn == "f" else "un ") + mot


def pl(a):
    if a.endswith("al"):
        return a[:-2] + "aux"
    return a if a[-1] in "sx" else a + "s"


def accord(base, gn):
    """accord d'un adjectif régulier (souhaitable, bienvenu…)"""
    a = base
    if gn.startswith("f") and not a.endswith("e"):
        a += "e"
    if gn.endswith("p"):
        a += "s"
    return a


def qte():
    return ch(["plus", "plus", "davantage", "davantage", "un peu plus", "encore plus", "bien plus", "beaucoup plus"])


def qadj():
    return ch(["plus", "plus", "plus", "un peu plus", "encore plus", "bien plus"])


# --------------------------------------------------------------------------
# Propositions d'ATTENTE : renvoient (texte, nies, attendus)
# --------------------------------------------------------------------------
def att_nom(c):
    t0 = R.randrange(11)
    w, gn = ch(ATTITUDES) if t0 in (4, 5, 8) else ch(QUALITES)
    q = qte()
    qn = q + " " + el("de", w)
    plur = gn.endswith("p")
    t = t0
    if w in ("efforts", "travail") and R.random() < 0.5:
        verbe = ch(["fournir", "faire"]) if w == "efforts" else "fournir"
        return f"{c.S()} {c.f(ch(['doit', 'devra']), ch(['dois', 'devras']), ch(['devez', 'devrez']))} {verbe} {qn}", [], [w]
    if t == 0:
        return f"j'attends {qn}{ch(['', c.part()])}", [], [w]
    if t == 1:
        return f"il {ch(['faudra', 'faudrait', 'faut'])} {qn}", [], [w]
    if t == 2:
        return f"il {c.lui()} {ch(['faudra', 'faudrait', 'faut'])} {qn}", [], [w]
    if t == 3:
        adj = ch(["souhaitable", "nécessaire", "indispensable", "attendu", "bienvenu", "utile"])
        adj = accord(adj, gn) if adj in ("attendu", "bienvenu") else adj + ("s" if plur else "")
        et = ch(["serait", "est", "sera"])
        et = {"serait": "seraient", "est": "sont", "sera": "seront"}[et] if plur else et
        return f"{qn} {et} {adj}", [], [w]
    if t == 4:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} faire preuve {el('de', qn)}", [], [w]
    if t == 5:
        return f"{c.S()} {c.f('devra', 'devras', 'devrez')} {ch(['montrer', 'manifester', 'témoigner'])} {qn}" \
            .replace("témoigner " + q, "témoigner " + el("de", q)), [], [w]
    if t == 6 and w != "travail":
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} {ch(['apporter', 'mettre'])} {qn} dans {c.poss('m', 'travail')}", [], [w]
    if t == 7:
        return f"{qn} {c.lui()} {'permettraient' if plur else 'permettrait'} de progresser", [], [w]
    if t == 8:
        return f"{c.S()} {c.f('gagnerait', 'gagnerais', 'gagneriez')} à montrer {qn}", [], [w]
    if t == 9:
        w2, gn2 = ch(QUALITES)
        if w2 == w:
            return None
        return f"il {ch(['faudra', 'faudrait'])} {q} {el('de', w)} et {el('de', w2)}", [], [w, w2]
    return f"{ch(['je souhaite', 'j’aimerais voir'.replace('’', chr(39)), 'on attend'])} {qn}{ch(['', c.part()])}", [], [w]


def att_adj(c):
    a = ch(ADJ)
    A = c.A(a)
    q = qadj()
    t = R.randrange(9)
    if c.p != 3 and t >= 6:
        t2 = R.randrange(4)
        if t2 == 0:
            return f"{c.f('', 'sois', 'soyez')} {q} {A}", [], [A]
        if t2 == 1:
            return f"{c.f('', 'essaie', 'essayez')} d'être {q} {A}", [], [A]
        if t2 == 2:
            return f"il {c.lui()} faut être {q} {A}", [], [A]
        return f"il faut être {q} {A}", [], [A]
    if t == 0:
        return f"{c.S()} {c.f(ch(['doit', 'devra']), ch(['dois', 'devras']), ch(['devez', 'devrez']))} être {q} {A}", [], [A]
    if t == 1:
        return f"{c.S()} {c.f(ch(['doit', 'devra']), ch(['dois', 'devras']), ch(['devez', 'devrez']))} {c.refl()} montrer {q} {A}", [], [A]
    if t == 2:
        return f"{c.S()} {c.f('gagnerait', 'gagnerais', 'gagneriez')} à être {q} {A}", [], [A]
    if t == 3:
        return f"il {ch(['faudrait', 'faudra', 'faut'])} {que(c.S())} {c.f('soit', 'sois', 'soyez')} {q} {A}", [], [A]
    if t == 4:
        return f"{c.S()} {c.f('progressera', 'progresseras', 'progresserez')} en étant {q} {A}", [], [A]
    if t == 5:
        b = ch(ADJ)
        B = c.A(b)
        if B == A:
            return None
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} être plus {A} et plus {B}", [], [A, B]
    return f"{c.S()} {c.f('doit', 'dois', 'devez')} apprendre à être {q} {A}", [], [A]


def att_verbe(c):
    v = ch(ATT_V)
    t = R.randrange(10)
    cp = ch(COMPL_V)
    dav = ch(["davantage", "davantage", "plus"])
    if c.p != 3 and t >= 7:
        txt, form = c.imp(v)
        t2 = R.randrange(3)
        if t2 == 0:
            return f"{txt} {dav}{cp}", [], [form]
        if t2 == 1:
            return f"{txt} plus {ch(ADV)}", [], [form]
        v2 = ch(MIEUX_V)
        txt, form = c.imp(v2)
        return f"{txt} mieux{cp}", [], [form]
    ri = c.rinf(v)
    doit = c.f(ch(["doit", "devra", "devrait"]), ch(["dois", "devras", "devrais"]), ch(["devez", "devrez", "devriez"]))
    if t == 0:
        return f"{c.S()} {doit} {ri} {dav}{cp}", [], [v.inf]
    if t == 1:
        return f"{c.S()} {doit} davantage {ri}{cp}", [], [v.inf]
    if t == 2:
        ri = c.rinf(v, generic=(c.p == 3))
        return f"il {ch(['faut', 'faudrait', 'faudra'])} {ri} {dav}{cp}", [], [v.inf]
    if t == 3:
        v2 = ch(MIEUX_V)
        return f"{c.S()} {doit} mieux {c.rinf(v2)}{cp}", [], [v2.inf]
    if t == 4:
        return f"{c.S()} {doit} {ri} plus {ch(ADV)}", [], [v.inf]
    if t == 5:
        return f"{c.S()} {c.f('gagnerait', 'gagnerais', 'gagneriez')} à {ri} davantage{cp}", [], [v.inf]
    if t == 6:
        pr = c.f("l'", "t'", "vous ")
        return f"je ne peux que {pr}encourager à {ri} davantage", [], [v.inf]
    return f"{c.S()} {doit} {ri} {dav}{cp}", [], [v.inf]


def att_gagner(c):
    w = ch(GAGNER)
    t = R.randrange(5)
    if t == 0:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} gagner en {w}", [], [w]
    if t == 1:
        return f"{c.S()} {c.f('devra', 'devras', 'devrez')} encore gagner en {w}", [], [w]
    if t == 2:
        return f"il {ch(['faut', 'faudra', 'faudrait'])} gagner en {w}", [], [w]
    if t == 3:
        return f"il {c.lui()} {ch(['faut', 'faudra'])} gagner en {w}", [], [w]
    return f"{c.S()} {c.f('gagnerait', 'gagnerais', 'gagneriez')} à gagner en {w}", [], [w]


def att_progresser(c):
    w = ch(PROGRESSER)
    t = R.randrange(4)
    if t == 0:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} progresser en {w}", [], [w]
    if t == 1:
        return f"{c.S()} {c.f('devra', 'devras', 'devrez')} encore progresser en {w}", [], [w]
    if t == 2:
        return f"il {ch(['faut', 'faudra'])} progresser en {w}", [], [w]
    return f"des progrès sont attendus en {w}", [], [w]


def att_ameliorer(c):
    w, gn, cpl, vs = ch(AMEL)
    vb = ch(vs)
    plur = gn.endswith("p")
    t = R.randrange(5)
    if t == 0:
        return f"{dmot(gn, w)}{cpl} {'sont' if plur else 'est'} à {vb}", [], [w]
    if t == 1:
        return f"{c.poss(gn, w)}{cpl} {'sont' if plur else 'est'} à {vb}", [], [w]
    if t == 2:
        return f"{c.poss(gn, w)}{cpl} {'restent' if plur else 'reste'} à {vb}", [], [w]
    if t == 3:
        return f"{c.S()} {c.f('a', 'as', 'avez')} {indef(gn, w)}{cpl} à {vb}", [], [w]
    return f"{indef(gn, w)}{cpl} à {vb}", [], [w]


ATTENTES = [(att_nom, "attente_nom", 30), (att_adj, "attente_adjectif", 25), (att_verbe, "attente_verbe", 25),
            (att_gagner, "attente_gagner_en", 7), (att_progresser, "attente_progresser_en", 5),
            (att_ameliorer, "attente_a_ameliorer", 12)]


# --------------------------------------------------------------------------
# Propositions de NÉGATION
# --------------------------------------------------------------------------
def neg_adj(c):
    a = c.A(ch(ADJ))
    m = ch(["assez", "suffisamment", "toujours", "", "encore assez", "vraiment"])
    m = (m + " ") if m else ""
    return f"{c.S()} {el('ne', c.f('est', 'es', 'êtes'))} pas {m}{a}", [a], []


def neg_manque(c):
    w, gn = ch(QUALITES)
    t = R.randrange(5)
    if t <= 1:
        return f"{c.S()} {c.f('manque', 'manques', 'manquez')} {ch(['', 'encore ', 'parfois ', 'souvent '])}{el('de', w)}", [w], []
    if t == 2:
        return f"un manque {el('de', w)} {ch(['pénalise', 'freine', 'limite'])} {c.poss('mp', 'résultats')}", [w], []
    if t == 3:
        return f"le manque {el('de', w)} est {ch(['regrettable', 'préjudiciable', 'pénalisant'])}", [w], []
    return f"{c.poss('m', 'travail')} manque {el('de', w)}", [w], []


def neg_verbe(c):
    v = ch(ATT_V)
    vp, form = c.pres(v)
    m = ch([" pas assez", " pas suffisamment", " jamais", " pas", " pas encore assez", " guère"])
    return f"{c.S()} {el('ne', vp)}{m}{ch(COMPL_V)}", [form], []


def neg_ne_plus(c):
    t = R.randrange(4)
    if t == 0:
        v = ch(ATT_V)  # négatif : ne travaille plus
    else:
        v = ch(MAUVAIS_V)  # éloge : ne bavarde plus
    vp, form = c.pres(v)
    fin = ch(["", "", "", " en classe", " pendant les cours", " depuis la rentrée", " du tout"])
    if R.random() < 0.15:
        return f"{c.S()} {el('ne', c.refl() + ' laisse' if c.p != 5 else 'vous laissez')} plus distraire", ["distraire"], []
    return f"{c.S()} {el('ne', vp)} plus{fin}", [form], []


def neg_efforts2(c):
    m = ch(["pas assez", "pas suffisamment", "pas", "plus", "pas encore assez"])
    w = ch(["efforts", "efforts", "progrès"])
    return f"{c.S()} {el('ne', c.f('fait', 'fais', 'faites'))} {m} {el('de', w)}", [w], []


def neg_sans(c):
    v = ch(MAUVAIS_V)
    t = R.randrange(4)
    sv = c.rinf(v, generic=(c.p == 3))
    if t == 0:
        return f"il faut {ch(['travailler', 'persévérer', 'continuer', 'avancer'])} sans {sv}", [v.inf], []
    if t == 1:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} {ch(['travailler', 'persévérer', 'continuer', 'avancer', 'rester concentré' if c.g == 'm' else 'rester concentrée'])} sans {c.rinf(v)}", [v.inf], []
    if t == 2:
        return f"{c.S()} {c.f('travaille', 'travailles', 'travaillez')} sans {c.f('se', 'te', 'vous')} laisser distraire", ["distraire"], []
    return f"{c.S()} {c.f('progresse', 'progresses', 'progressez')} sans {c.rinf(v)}", [v.inf], []


def neg_imper(c):
    if c.p == 3:
        t = R.randrange(3)
        v = ch(MAUVAIS_V)
        if t == 0:
            return f"il ne faut pas {c.rinf(v, generic=True)}", [v.inf], []
        if t == 1:
            return f"{c.S()} ne doit pas {c.rinf(v)}", [v.inf], []
        return f"il ne faut pas hésiter à {c.rinf(ch(ATT_V), generic=True)}", ["hésiter"], []
    t = R.randrange(6)
    if t == 0:
        v = ch(MAUVAIS_V)
        form = v.i2 if c.p == 2 else v.i5
        vp = el(c.refl(), form) if v.pron else form
        return f"{el('ne', vp)} pas", [form], []
    if t == 1:
        h = c.f("", "hésite", "hésitez")
        return f"n'{h} pas à {c.rinf(ch(ATT_V))}", [h], []
    if t == 2:
        r = c.f("", "relâche", "relâchez")
        return f"ne {r} pas {c.f('', 'tes', 'vos')} efforts", [r], []
    if t == 3:
        r = c.f("", "néglige", "négligez")
        return f"ne {r} pas {ch(['l’oral', 'les leçons', 'l’écrit', 'les exercices'])}".replace("’", "'"), [r], []
    if t == 4:
        r = c.f("", "contente", "contentez")
        return f"ne {c.refl()} {r} pas du minimum", [r], []
    v = ch(MAUVAIS_V)
    return f"{c.S()} ne {c.f('', 'dois', 'devez')} pas {c.rinf(v)}", [v.inf], []


def neg_ni(c):
    a, b = c.A(ch(ADJ)), c.A(ch(ADJ))
    if a == b:
        return None
    return f"{c.S()} {el('ne', c.f('est', 'es', 'êtes'))} ni {a} ni {b}", [a, b], []


def neg_constat(c):
    t = R.randrange(4)
    if t == 0:
        a = ch(["suffisant", "régulier", "sérieux", "soigné", "approfondi", "rigoureux"])
        a2 = a if a.endswith("x") else a
        return f"{c.poss('m', 'travail')} {ch(['personnel ', ''])}n'est pas {ch(['assez ', 'toujours ', ''])}{a2}", [a2], []
    if t == 1:
        a = ch(["satisfaisants", "suffisants", "réguliers", "encourageants"])
        return f"les résultats ne sont pas {ch(['', 'encore ', 'toujours '])}{a}", [a], []
    if t == 2:
        a = ch(["suffisante", "régulière", "constante", "active", "pertinente"])
        return f"la participation n'est pas {ch(['', 'assez ', 'toujours '])}{a}", [a], []
    a = ch(["soigné", "suffisant", "régulier", "rigoureux"])
    return f"le travail rendu n'est pas {ch(['', 'assez ', 'toujours '])}{a}", [a], []


NEGATIONS = [(neg_adj, "negation_adjectif", 18), (neg_manque, "negation_manque", 18),
             (neg_verbe, "negation_verbe", 18), (neg_ne_plus, "negation_ne_plus", 16),
             (neg_efforts2, "negation_nom", 6), (neg_sans, "negation_sans", 8),
             (neg_imper, "negation_imperatif", 10), (neg_ni, "negation_ni", 4),
             (neg_constat, "negation_constat", 6)]
NEG_POUR_MIXTE = [g for g in NEGATIONS if g[0] not in (neg_ne_plus,)]


# --------------------------------------------------------------------------
# Propositions SANS attente ni négation (éloges et pièges)
# --------------------------------------------------------------------------
def p_dpe(c):
    t = R.randrange(4)
    if t == 0:
        return f"{c.S()} {c.f('est', 'es', 'êtes')} de plus en plus {c.A(ch(ADJ))}"
    if t == 1:
        vp, _ = c.pres(ch(ATT_V))
        return f"{c.S()} {vp} de plus en plus"
    if t == 2:
        return f"{c.S()} {c.f('se montre', 'te montres', 'vous montrez')} de plus en plus {c.A(ch(ADJ))}"
    return f"{c.poss('mp', 'résultats')} sont de plus en plus {ch(['solides', 'réguliers', 'encourageants', 'satisfaisants'])}"


def p_plus_que(c):
    t = R.randrange(5)
    adj = ch(["satisfaisant", "correct", "honorable", "encourageant", "convenable"])
    if t == 0:
        return f"un trimestre plus {el('que', adj)}"
    if t == 1:
        return f"{c.poss('mp', 'résultats')} sont plus {el('que', pl(adj))}"
    if t == 2:
        return f"le travail fourni est plus {el('que', adj)}"
    if t == 3:
        return f"{c.S()} {c.f('obtient', 'obtiens', 'obtenez')} des résultats plus {el('que', pl(adj))}"
    return f"{c.poss('m', 'investissement')} est plus {el('que', ch(['remarquable', 'louable', 'appréciable']))}"


def p_superlatif(c):
    a = ch(ADJ)
    if R.random() < 0.5:
        un = "l'une" if c.g == "f" else "l'un"
        return f"{c.S()} {c.f('est', 'es', 'êtes')} {un} des élèves les plus {pl(c.A(a))} de la classe"
    le = "la" if c.g == "f" else "le"
    return f"{c.S()} {c.f('est', 'es', 'êtes')} {le} plus {c.A(a)} {ch(['du groupe', 'de la classe'])}"


def p_continuer(c):
    if c.p != 3 and R.random() < 0.6:
        return ch([c.f("", "continue ainsi", "continuez ainsi"), c.f("", "continue comme ça", "continuez comme cela"),
                   c.f("", "poursuis tes efforts", "poursuivez vos efforts"), "encore bravo",
                   c.f("", "garde cette motivation", "gardez cette motivation"),
                   c.f("", "garde cette dynamique", "gardez cette dynamique"),
                   c.f("", "persévère dans cette voie", "persévérez dans cette voie"),
                   c.f("", "maintiens ce niveau", "maintenez ce niveau")])
    t = R.randrange(7)
    if t == 0:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} continuer à travailler ainsi"
    if t == 1:
        return f"il faut garder cette {ch(['motivation', 'dynamique', 'énergie', 'rigueur'])}"
    if t == 2:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} maintenir ce niveau"
    if t == 3:
        return f"il faut poursuivre dans cette voie"
    if t == 4:
        return f"les efforts sont à poursuivre"
    if t == 5:
        return f"{c.S()} {c.f('doit', 'dois', 'devez')} rester aussi {c.A(ch(ADJ))}"
    return "encore bravo"


def p_progres(c):
    t = R.randrange(9)
    if t == 0:
        return f"{c.S()} {c.f('est', 'es', 'êtes')} plus {c.A(ch(ADJ))} {ch(['ce trimestre', 'depuis la rentrée', 'depuis janvier'])}"
    if t == 1:
        return f"{c.S()} {c.montre()} plus {c.A(ch(ADJ))} {ch(['qu’au premier trimestre', 'que précédemment', 'qu’en début d’année'])}".replace("’", "'")
    if t == 2:
        return f"{c.S()} {c.f('est', 'es', 'êtes')} plus à l'aise {ch(['qu’au premier trimestre', 'qu’en début d’année', 'à l’oral'])}".replace("’", "'")
    if t == 3:
        vp, _ = c.pres(ch(ATT_V))
        return f"{c.S()} {vp} davantage {ch(['depuis la rentrée', 'ce trimestre', 'depuis janvier'])}"
    if t == 4:
        return f"{c.S()} {c.f('a', 'as', 'avez')} gagné en {ch(GAGNER)}"
    if t == 5:
        return f"{c.S()} {c.f('a', 'as', 'avez')} {ch(['nettement ', 'bien ', ''])}progressé en {ch(PROGRESSER)}"
    if t == 6:
        w, gn, cpl, _ = ch(AMEL)
        pp = accord("amélioré", gn)
        aux = "se sont" if gn.endswith("p") else "s'est"
        return f"{c.poss(gn, w)}{cpl} {aux} {ch(['nettement ', ''])}{pp}"
    if t == 7:
        vp, _ = c.pres(ch(MIEUX_V))
        return f"{c.S()} {vp} mieux {ch(['qu’avant', 'qu’au premier trimestre', 'désormais'])}".replace("’", "'")
    return f"{c.poss('mp', 'résultats')} sont plus réguliers {ch(['qu’au premier trimestre', 'ce trimestre'])}".replace("’", "'")


def p_de_plus(c):
    t = R.randrange(3)
    if t == 0:
        return f"de plus, {c.S()} {c.f('aide', 'aides', 'aidez')} volontiers {c.poss('mp', 'camarades')}"
    if t == 1:
        return f"de plus, {c.poss('f', 'participation')} est {ch(['excellente', 'très appréciée', 'constante'])}"
    return f"en plus, {c.S()} {c.f('est', 'es', 'êtes')} {c.A(ch(ADJ))}"


def p_ne_que(c):
    pr = c.f("le", "te", "vous")
    return ch([f"je ne peux que {el(pr, 'encourager')} à poursuivre ainsi", f"je ne peux que {el(pr, 'féliciter')}",
               f"je ne peux que {el(pr, 'encourager')} à continuer"])


def p_eloge(c):
    t = R.randrange(8)
    if t == 0:
        a, b = c.A(ch(ADJ)), c.A(ch(ADJ))
        return f"{c.S()} {c.f('est', 'es', 'êtes')} {a} et {b}" if a != b else None
    if t == 1:
        return f"{ch(['très bon', 'excellent', 'bon'])} trimestre en {ch(MATIERES)}"
    if t == 2:
        return ch(["bravo pour ce trimestre", "félicitations pour ces résultats", "excellent travail",
                   "très bon trimestre", "un trimestre remarquable", "des résultats excellents"])
    if t == 3:
        w, gn = ch(ATTITUDES)
        return f"{c.S()} {c.f('travaille', 'travailles', 'travaillez')} avec {w}" if not gn.endswith("p") else None
    if t == 4:
        w, gn = ch(ATTITUDES)
        return f"{c.S()} {c.f('fait', 'fais', 'faites')} preuve {el('de', w)}" if not gn.endswith("p") else None
    if t == 5:
        w, gn = ch(ATTITUDES)
        return f"{c.S()} {c.f('montre', 'montres', 'montrez')} beaucoup {el('de', w)}"
    if t == 6:
        vp, _ = c.pres(ch(ELOGE_V))
        return f"{c.S()} {vp} {ch(['très bien', 'avec aisance', 'brillamment', 'avec régularité'])}"
    return f"{c.S()} {c.f('a', 'as', 'avez')} {ch(['de bonnes bases', 'des capacités certaines', 'un bon niveau', 'de réelles qualités'])}"


NEUTRES = [(p_dpe, "piege_de_plus_en_plus", 16), (p_plus_que, "piege_plus_que", 10),
           (p_superlatif, "piege_superlatif", 8), (p_continuer, "piege_continuer", 16),
           (p_progres, "piege_constat_progres", 20), (p_de_plus, "piege_de_plus", 6),
           (p_ne_que, "piege_ne_que", 4), (p_eloge, "eloge", 20)]


def tirer(groupes):
    tot = sum(g[2] for g in groupes)
    x = R.uniform(0, tot)
    for g in groupes:
        x -= g[2]
        if x <= 0:
            return g
    return groupes[-1]


def finir(txt):
    txt = txt.strip()
    return txt[0].upper() + txt[1:] + "."


def matiere(c):
    return f"en {ch(MATIERES)}, " if R.random() < 0.2 else ""


# --------------------------------------------------------------------------
# Phrases complètes
# --------------------------------------------------------------------------
def phrase_attente():
    c = Ctx()
    fn, cat, _ = tirer(ATTENTES)
    x = R.random()
    t0 = None
    if 0.3 <= x < 0.38:  # proposition neutre d'abord : elle nomme l'élève
        t0 = tirer(NEUTRES)[0](c)
        if t0 is None:
            return None
    r = fn(c)
    if r is None:
        return None
    t, n, a = r
    if x < 0.3:
        t = ch(PREFIXES) + ch(LIENS) + t
    elif t0 is not None:
        t = t0 + ch([", mais ", " ; cependant, "]) + t
    else:
        t = matiere(c) + t
    if not t.endswith(("plus", "davantage", "mieux")) and R.random() < 0.3:
        t += ch(SUFFIXES)
    return finir(t), n, a, cat


def phrase_negation():
    c = Ctx()
    fn, cat, _ = tirer(NEGATIONS)
    r = fn(c)
    if r is None:
        return None
    t, n, a = r
    x = R.random()
    if x < 0.2 and fn is not neg_imper:
        t = ch(PREFIXES) + ch(LIENS) + t
    else:
        t = matiere(c) + t
    return finir(t), n, a, cat


def phrase_mixte():
    c = Ctx()
    t = R.randrange(10)
    if t == 0 and c.p != 3:  # n'hésitez pas à … davantage
        v = ch(ATT_V)
        h = c.f("", "hésite", "hésitez")
        return finir(f"n'{h} pas à {c.rinf(v)} {ch(['davantage', 'plus'])}{ch(COMPL_V)}"), [h], [v.inf], "negation_et_attente"
    if t == 1:  # … davantage sans se disperser
        v, m = ch(ATT_V), ch(MAUVAIS_V)
        if v.inf == m.inf:
            return None
        gen = c.p == 3 and R.random() < 0.5
        if gen:
            s = f"il faut {c.rinf(v, True)} davantage sans {c.rinf(m, True)}"
        else:
            s = f"{c.S()} {c.f('doit', 'dois', 'devez')} {c.rinf(v)} davantage sans {c.rinf(m)}"
        return finir(s), [m.inf], [v.inf], "negation_et_attente"
    if t == 2 and c.p != 3:  # ne te décourage pas et sois plus …
        m = ch(MAUVAIS_V)
        form = m.i2 if c.p == 2 else m.i5
        vp = el(c.refl(), form) if m.pron else form
        a = c.A(ch(ADJ))
        return finir(f"{el('ne', vp)} pas et {c.f('', 'sois', 'soyez')} plus {a}"), [form], [a], "negation_et_attente"
    fn_n = tirer(NEG_POUR_MIXTE)[0]
    fn_a = tirer(ATTENTES)[0]
    inverse = R.random() < 0.3
    if inverse:  # l'ordre d'appel fixe qui nomme l'élève
        r2 = fn_a(c)
        r1 = fn_n(c)
    else:
        r1 = fn_n(c)
        r2 = fn_a(c)
    if r1 is None or r2 is None:
        return None
    t1, n1, _ = r1
    t2, _, a2 = r2
    if set(n1) & set(a2):
        return None
    s = (t2 + " ; " + t1) if inverse else (t1 + ch([" ; ", " : "]) + t2)
    return finir(matiere(c) + s), n1, a2, "negation_et_attente"


def phrase_neutre():
    c = Ctx()
    fn, cat, _ = tirer(NEUTRES)
    t = fn(c)
    if t is None:
        return None
    x = R.random()
    if x < 0.25:
        t2 = tirer(NEUTRES)[0](c)
        if t2 is None:
            return None
        t = t + ch([" ; ", ", ", " : "]) + t2
    elif x < 0.4:
        t = ch(PREFIXES) + ch([" ; ", ", ", " : "]) + t
    else:
        t = matiere(c) + t
    return finir(t), [], [], cat


CIBLES = [(phrase_attente, 3700), (phrase_mixte, 300), (phrase_negation, 1700), (phrase_neutre, 4300)]


def verifier(donnees):
    vus = set()
    for o in donnees:
        p = o["phrase"]
        if p in vus:
            raise SystemExit("doublon : " + p)
        vus.add(p)
        toks = set(re.findall(r"[a-zà-ÿœæç]+", p.lower()))
        for k in ("nies", "attendus"):
            for w in o[k]:
                if w != w.lower() or w not in toks:
                    raise SystemExit(f"mot « {w} » ({k}) absent de : {p}")
        if set(o["nies"]) & set(o["attendus"]):
            raise SystemExit("mot nié et attendu : " + p)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I gen_attentes.py <sortie.json>")
    noms = {w for w, _ in QUALITES} | set(GAGNER) | set(PROGRESSER) | {a[0] for a in AMEL}
    verbes_tous = {v.inf for v in ATT_V + MIEUX_V + MAUVAIS_V + ELOGE_V}
    assert len(noms) >= 120, len(noms)
    assert len(ADJ) >= 100, len(ADJ)
    assert len(verbes_tous) >= 100, len(verbes_tous)
    out, vus = [], set()
    for gen, n in CIBLES:
        k, essais = 0, 0
        while k < n:
            essais += 1
            if essais > n * 200:
                raise SystemExit(f"{gen.__name__} : pas assez de phrases distinctes")
            r = gen()
            if r is None:
                continue
            p, ni, at, cat = r
            p = re.sub(r"\s+", " ", p).replace(" ,", ",")
            if p in vus:
                continue
            vus.add(p)
            out.append({"phrase": p, "nies": list(ni), "attendus": list(at), "cat": cat})
            k += 1
    R.shuffle(out)
    verifier(out)
    texte = json.dumps(out, ensure_ascii=False, indent=1)
    verifier(json.loads(texte))
    d = os.path.dirname(os.path.abspath(sys.argv[1]))
    os.makedirs(d, exist_ok=True)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(texte)
    with open(sys.argv[1], encoding="utf-8") as f:
        verifier(json.load(f))
    cats = {}
    for o in out:
        cats[o["cat"]] = cats.get(o["cat"], 0) + 1
    print(f"{len(out)} phrases ; noms {len(noms)}, adjectifs {len(ADJ)}, verbes {len(verbes_tous)}")
    for k in sorted(cats):
        print(f"  {k:28s} {cats[k]}")


if __name__ == "__main__":
    main()
