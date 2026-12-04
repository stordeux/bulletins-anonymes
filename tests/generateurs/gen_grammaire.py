#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Générateur « grammaire » de phrases de test pour le détecteur de négations.

Une petite grammaire du français des bulletins (sujets, temps, verbes
réfléchis, accords, compléments, adverbes) produit des propositions
affirmatives, auxquelles on applique des transformations de négation
(ne…pas, ne…plus, ne…jamais, ne…guère, ne…point, ne…rien, ne…aucun,
ne…pas de, ne…ni…ni, sans + infinitif, sans + nom, manque de, peu + adjectif,
verbe + peu, non + participe, aucun en sujet, rien/personne ne…).
Chaque transformation sait quel mot plein devient nié.

Écrit indépendamment du code testé (aucun fichier de src/ ni de tests/ lu).

Usage : python -I tests/generateurs/gen_grammaire.py <sortie.json>
Sortie : tableau JSON d'objets {"phrase": ..., "nies": [...], "cat": ...}.
Déterministe (graine fixe), Python standard uniquement.
"""
import json
import random
import re
import sys

GRAINE = 20261204
CIBLE = 10000

# ---------------------------------------------------------------------------
# Typographie : élisions, contractions, assemblage
# ---------------------------------------------------------------------------
VOYELLES = "aeiouyàâäéèêëîïôöùûüœæ"
H_MUETS = ("hésit", "habitu", "honnêt", "humil", "heur", "histoir", "horair",
           "humour", "homogèn", "hétérogèn", "harmon", "hypoth")
ELID = {"ne": "n'", "de": "d'", "le": "l'", "la": "l'", "se": "s'", "te": "t'",
        "me": "m'", "que": "qu'", "je": "j'"}


def voyelle(mot):
    m = mot.lower()
    if not m:
        return False
    return m[0] in VOYELLES or m.startswith(H_MUETS)


def joindre(toks):
    t = []
    for x in toks:
        if x:
            t.extend(x.split(" "))
    res = []
    i = 0
    while i < len(t):
        a = t[i]
        b = t[i + 1] if i + 1 < len(t) else ""
        c = t[i + 2] if i + 2 < len(t) else ""
        if a in ("de", "à") and b == "les":
            res.append("des" if a == "de" else "aux")
            i += 2
            continue
        if a in ("de", "à") and b == "le" and not voyelle(c):
            res.append("du" if a == "de" else "au")
            i += 2
            continue
        res.append(a)
        i += 1
    out = ""
    colle = False
    for i, a in enumerate(res):
        nxt = res[i + 1] if i + 1 < len(res) else ""
        if a in ELID and voyelle(nxt):
            piece, g = ELID[a], True
        elif a == "si" and nxt in ("il", "ils"):
            piece, g = "s'", True
        else:
            piece, g = a, False
        if not out:
            out = piece
        elif a in (",", "."):
            out += a
        elif colle:
            out += piece
        else:
            out += " " + piece
        colle = g
    return out


def finaliser(toks):
    if not toks or toks[-1] not in (".", "!"):
        toks = list(toks) + ["."]
    s = joindre(toks)
    return s[0].upper() + s[1:]


def mots(phrase):
    return re.findall(r"\w+(?:-\w+)*", phrase.lower())


# ---------------------------------------------------------------------------
# Conjugaison
# ---------------------------------------------------------------------------
PERS = ("2s", "3s", "2p", "3p")
REFL = {"2s": "te", "3s": "se", "2p": "vous", "3p": "se"}
FUT_END = {"2s": "as", "3s": "a", "2p": "ez", "3p": "ont"}
COND_END = {"2s": "ais", "3s": "ait", "2p": "iez", "3p": "aient"}
CONS = "bcdfghjklmnpqrstvwxzç"

IRR = {
    "apprendre": ("apprends apprend apprenez apprennent", "appris", "apprendr"),
    "comprendre": ("comprends comprend comprenez comprennent", "compris", "comprendr"),
    "prendre": ("prends prend prenez prennent", "pris", "prendr"),
    "reprendre": ("reprends reprend reprenez reprennent", "repris", "reprendr"),
    "rendre": ("rends rend rendez rendent", "rendu", "rendr"),
    "défendre": ("défends défend défendez défendent", "défendu", "défendr"),
    "répondre": ("réponds répond répondez répondent", "répondu", "répondr"),
    "perdre": ("perds perd perdez perdent", "perdu", "perdr"),
    "lire": ("lis lit lisez lisent", "lu", "lir"),
    "relire": ("relis relit relisez relisent", "relu", "relir"),
    "écrire": ("écris écrit écrivez écrivent", "écrit", "écrir"),
    "faire": ("fais fait faites font", "fait", "fer"),
    "tenir": ("tiens tient tenez tiennent", "tenu", "tiendr"),
    "retenir": ("retiens retient retenez retiennent", "retenu", "retiendr"),
    "maintenir": ("maintiens maintient maintenez maintiennent", "maintenu", "maintiendr"),
    "obtenir": ("obtiens obtient obtenez obtiennent", "obtenu", "obtiendr"),
    "intervenir": ("interviens intervient intervenez interviennent", "intervenu",
                   "interviendr", "etre"),
    "suivre": ("suis suit suivez suivent", "suivi", "suivr"),
    "poursuivre": ("poursuis poursuit poursuivez poursuivent", "poursuivi", "poursuivr"),
    "mettre": ("mets met mettez mettent", "mis", "mettr"),
    "remettre": ("remets remet remettez remettent", "remis", "remettr"),
    "commettre": ("commets commet commettez commettent", "commis", "commettr"),
    "construire": ("construis construit construisez construisent", "construit", "construir"),
    "résoudre": ("résous résout résolvez résolvent", "résolu", "résoudr"),
    "atteindre": ("atteins atteint atteignez atteignent", "atteint", "atteindr"),
    "avoir": ("as a avez ont", "eu", "aur", "avoir", "aie ayez"),
    "être": ("es est êtes sont", "été", "ser", "avoir", "sois soyez"),
    "distraire": ("distrais distrait distrayez distraient", "distrait", "distrair"),
    "craindre": ("crains craint craignez craignent", "craint", "craindr"),
    "plaindre": ("plains plaint plaignez plaignent", "plaint", "plaindr"),
    "battre": ("bats bat battez battent", "battu", "battr"),
    "devoir": ("dois doit devez doivent", "dû", "devr"),
    "pouvoir": ("peux peut pouvez peuvent", "pu", "pourr"),
    "savoir": ("sais sait savez savent", "su", "saur"),
}
_CACHE = {}


def verbe(inf):
    if inf in _CACHE:
        return _CACHE[inf]
    if inf in IRR:
        e = IRR[inf]
        pres = e[0].split()
        pp, fut = e[1], e[2]
        aux = e[3] if len(e) > 3 else "avoir"
        imp = e[4].split() if len(e) > 4 else [pres[0], pres[2]]
    elif inf.endswith("er"):
        st = inf[:-2]
        fort, fut = st, inf
        if st.endswith("y") and not st.endswith("ey"):
            fort = st[:-1] + "i"
            fut = fort + "er"
        else:
            m = re.search(r"([eé])([%s])([rl]?)$" % CONS, st)
            if m:
                fort = st[:m.start(1)] + "è" + m.group(2) + m.group(3)
                if m.group(1) == "e":
                    fut = fort + "er"
        pres = [fort + "es", fort + "e", st + "ez", fort + "ent"]
        pp, aux = st + "é", "avoir"
        imp = [fort + "e", st + "ez"]
    elif inf.endswith("ir"):
        st = inf[:-2]
        pres = [st + "is", st + "it", st + "issez", st + "issent"]
        pp, fut, aux = st + "i", inf, "avoir"
        imp = [st + "is", st + "issez"]
    else:
        raise ValueError(inf)
    v = {"inf": inf, "pres": dict(zip(PERS, pres)), "pp": pp, "fut": fut,
         "imp": {"2s": imp[0], "2p": imp[1]}, "aux": aux}
    _CACHE[inf] = v
    return v


def spec(s):
    """« se concentrer » / « s'investir » / « travailler » -> (verbe, réfléchi)."""
    if s.startswith("se "):
        return verbe(s[3:]), True
    if s.startswith("s'"):
        return verbe(s[2:]), True
    return verbe(s), False


def conj(v, temps, p):
    if temps == "pres":
        return v["pres"][p]
    if temps == "fut":
        return v["fut"] + FUT_END[p]
    if temps == "cond":
        return v["fut"] + COND_END[p]
    raise ValueError(temps)


def accord_pp(pp, g, n):
    f = pp + ("e" if g == "f" else "")
    if n == "p" and not f.endswith("s"):
        f += "s"
    return f


ETRE, AVOIR, FAIRE = verbe("être"), verbe("avoir"), verbe("faire")
DEVOIR, POUVOIR, SAVOIR = verbe("devoir"), verbe("pouvoir"), verbe("savoir")


def gv(v, refl, temps, s, neg=None, adv=()):
    """Groupe verbal conjugué. neg : None (affirmatif), "" (ne seul), ou la
    particule (pas, plus, jamais, guère, point, rien). Renvoie (jetons, forme
    pleine du verbe)."""
    p = s.pers
    rp = [REFL[p]] if refl else []
    ne = ["ne"] if neg is not None else []
    part = [neg] if neg else []
    adv = list(adv)
    if temps == "pc":
        etre = refl or v["aux"] == "etre"
        aux = conj(ETRE if etre else AVOIR, "pres", p)
        pp = accord_pp(v["pp"], s.g, s.n) if etre else v["pp"]
        return ne + rp + [aux] + part + adv + [pp], pp
    f = conj(v, temps, p)
    return ne + rp + [f] + part + adv, f


# ---------------------------------------------------------------------------
# Sujets
# ---------------------------------------------------------------------------
class Sujet:
    __slots__ = ("toks", "pers", "g", "n", "pron", "chose", "groupe")

    def __init__(self, toks, pers, g, n, pron, chose=False, groupe="gen"):
        self.toks, self.pers, self.g, self.n = toks, pers, g, n
        self.pron, self.chose, self.groupe = pron, chose, groupe


def code(rng):
    return "E%d" % rng.randint(1, 99)


def sujet_personne(rng):
    r = rng.random()
    g = rng.choice(("m", "f"))
    il = "il" if g == "m" else "elle"
    if r < 0.42:
        return Sujet([code(rng)], "3s", g, "s", il)
    if r < 0.54:
        return Sujet([il], "3s", g, "s", il)
    if r < 0.62:
        t = rng.choice((["le", "élève"], ["cet", "élève"])) if g == "m" else \
            rng.choice((["la", "élève"], ["cette", "élève"]))
        return Sujet(t, "3s", g, "s", il)
    if r < 0.67:
        t, g = rng.choice(((["ce", "groupe"], "m"), (["le", "groupe"], "m"),
                           (["la", "classe"], "f"), (["cette", "classe"], "f")))
        return Sujet(t, "3s", g, "s", "il" if g == "m" else "elle")
    ils = "ils" if g == "m" else "elles"
    if r < 0.78:
        t = rng.choice(([ils], ["ces", "élèves"], ["les", "élèves"]))
        return Sujet(t, "3p", g, "p", ils)
    if r < 0.89:
        return Sujet(["tu"], "2s", g, "s", "tu")
    return Sujet(["vous"], "2p", g, "s", "vous")


def sujet_tv(rng):
    g = rng.choice(("m", "f"))
    if rng.random() < 0.5:
        return Sujet(["tu"], "2s", g, "s", "tu")
    return Sujet(["vous"], "2p", g, "s", "vous")


# (jetons, genre, nombre, groupe d'adjectifs)
CHOSES = [
    (["le", "travail"], "m", "s", "gen"), (["le", "travail", "personnel"], "m", "s", "gen"),
    (["le", "travail", "écrit"], "m", "s", "gen"), (["les", "résultats"], "m", "p", "gen"),
    (["la", "participation"], "f", "s", "gen"), (["la", "participation", "orale"], "f", "s", "gen"),
    (["les", "efforts"], "m", "p", "gen"), (["le", "oral"], "m", "s", "gen"),
    (["le", "bilan"], "m", "s", "gen"), (["les", "évaluations"], "f", "p", "gen"),
    (["la", "moyenne"], "f", "s", "gen"), (["le", "niveau"], "m", "s", "gen"),
    (["les", "bases"], "f", "p", "gen"), (["les", "connaissances"], "f", "p", "gen"),
    (["la", "expression", "écrite"], "f", "s", "gen"), (["la", "expression", "orale"], "f", "s", "gen"),
    (["les", "travaux", "écrits"], "m", "p", "gen"), (["la", "rédaction"], "f", "s", "gen"),
    (["le", "raisonnement"], "m", "s", "gen"), (["les", "raisonnements"], "m", "p", "gen"),
    (["la", "compréhension", "écrite"], "f", "s", "gen"), (["le", "ensemble"], "m", "s", "gen"),
    (["le", "trimestre"], "m", "s", "gen"), (["la", "méthode", "de", "travail"], "f", "s", "gen"),
    (["les", "exposés"], "m", "p", "gen"), (["les", "notes"], "f", "p", "gen"),
    (["le", "investissement"], "m", "s", "gen"), (["les", "révisions"], "f", "p", "gen"),
    (["le", "cahier"], "m", "s", "tenue"), (["le", "classeur"], "m", "s", "tenue"),
    (["la", "présentation"], "f", "s", "tenue"), (["les", "copies"], "f", "p", "tenue"),
    (["la", "tenue", "de", "le", "cahier"], "f", "s", "tenue"), (["les", "devoirs"], "m", "p", "tenue"),
    (["la", "attitude"], "f", "s", "att"), (["le", "comportement"], "m", "s", "att"),
    (["la", "attitude", "en", "classe"], "f", "s", "att"), (["le", "comportement", "en", "classe"], "m", "s", "att"),
]


def sujet_chose(rng):
    t, g, n, grp = rng.choice(CHOSES)
    t = list(t)
    if rng.random() < 0.15 and grp != "att":
        t = t + ["de", code(rng)]
    pron = ("il" if g == "m" else "elle") + ("s" if n == "p" else "")
    return Sujet(t, "3s" if n == "s" else "3p", g, n, pron, True, grp)


def poss_tok(p, g, n, nxt):
    if n == "p":
        return {"2s": "tes", "3s": "ses", "2p": "vos", "3p": "leurs"}[p]
    if p == "2p":
        return "votre"
    if p == "3p":
        return "leur"
    if g == "f" and not voyelle(nxt):
        return {"2s": "ta", "3s": "sa"}[p]
    return {"2s": "ton", "3s": "son"}[p]


def rendre_tpl(tpl, p):
    """Gabarit : {se} pronom réfléchi, {ses} possessif pluriel, {son}/{sa}
    possessif singulier masculin/féminin."""
    t = tpl.split()
    out = []
    for i, x in enumerate(t):
        nxt = t[i + 1] if i + 1 < len(t) else ""
        if x == "{se}":
            out.append(REFL[p])
        elif x == "{ses}":
            out.append(poss_tok(p, "m", "p", nxt))
        elif x == "{son}":
            out.append(poss_tok(p, "m", "s", nxt))
        elif x == "{sa}":
            out.append(poss_tok(p, "f", "s", nxt))
        else:
            out.append(x)
    return out


# ---------------------------------------------------------------------------
# Adjectifs
# ---------------------------------------------------------------------------
def parse_adj(txt):
    out, vus = [], []
    for it in txt.split():
        if "/" in it:
            ms, fs = it.split("/")
        else:
            ms = it
            fs = ms if ms.endswith("e") else ms + "e"
        if ms not in vus:
            vus.append(ms)
            out.append((ms, fs))
    return out


def plur(w):
    if w.endswith(("s", "x")):
        return w
    if w.endswith("al"):
        return w[:-2] + "aux"
    return w + "s"


def adj(a, g, n):
    ms, fs = a
    if g == "m":
        return plur(ms) if n == "p" else ms
    return (fs if fs.endswith("s") else fs + "s") if n == "p" else fs


ADJ_PERS_POS = parse_adj("""attentif/attentive sérieux/sérieuse concentré appliqué
motivé investi impliqué autonome rigoureux/rigoureuse organisé régulier/régulière
assidu ponctuel/ponctuelle studieux/studieuse travailleur/travailleuse curieux/curieuse
dynamique volontaire persévérant calme agréable poli respectueux/respectueuse courtois
aimable bienveillant solidaire coopératif/coopérative sociable enthousiaste énergique
efficace méthodique soigneux/soigneuse précis minutieux/minutieuse
consciencieux/consciencieuse réfléchi mature responsable raisonnable constant fiable
discipliné actif/active réactif/réactive participatif/participative inventif/inventive
créatif/créative imaginatif/imaginative ingénieux/ingénieuse brillant doué capable
compétent vif/vive éveillé intéressé attentionné épanoui confiant courageux/courageuse
tenace ambitieux/ambitieuse exigeant patient ordonné engagé mobilisé déterminé ouvert
communicatif/communicative expressif/expressive convaincant disponible
accrocheur/accrocheuse combatif/combative scrupuleux/scrupuleuse entreprenant
débrouillard observateur/observatrice structuré modeste honnête sincère serein""")
ADJ_PERS_NEG = parse_adj("""bavard agité dissipé distrait passif/passive nonchalant
désinvolte étourdi rêveur/rêveuse dispersé éparpillé turbulent bruyant insolent impoli
négligent paresseux/paresseuse lent timide effacé irrégulier/irrégulière
inattentif/inattentive démotivé découragé perturbateur/perturbatrice insouciant
influençable fatigué inquiet/inquiète stressé impulsif/impulsive désordonné
brouillon/brouillonne hésitant susceptible provocateur/provocatrice désagréable
irrespectueux/irrespectueuse discret/discrète réservé""")
ADJ_GEN_POS = parse_adj("""satisfaisant suffisant régulier/régulière sérieux/sérieuse
rigoureux/rigoureuse solide correct convenable encourageant prometteur/prometteuse
remarquable honorable clair précis pertinent approfondi complet/complète abouti
structuré cohérent constant homogène fiable acceptable positif/positive stable efficace
maîtrisé adapté appréciable excellent bon/bonne constructif/constructive exact
méthodique détaillé argumenté original""")
ADJ_GEN_NEG = parse_adj("""insuffisant fragile irrégulier/irrégulière inégal
superficiel/superficielle approximatif/approximative confus brouillon/brouillonne décevant
inquiétant faible moyen/moyenne médiocre lacunaire sommaire incomplet/incomplète
alarmant préoccupant mitigé hétérogène juste""")
ADJ_TENUE_POS = parse_adj("""soigné propre lisible organisé ordonné structuré
complet/complète clair rigoureux/rigoureuse méthodique satisfaisant correct convenable
aéré""")
ADJ_TENUE_NEG = parse_adj("""négligé brouillon/brouillonne désordonné incomplet/incomplète
bâclé confus approximatif/approximative illisible""")
ADJ_ATT_POS = parse_adj("""correct convenable positif/positive constructif/constructive
exemplaire sérieux/sérieuse adapté satisfaisant agréable respectueux/respectueuse
responsable irréprochable mature""")
ADJ_ATT_NEG = parse_adj("""inquiétant préoccupant désinvolte insolent nonchalant
passif/passive inadapté irrespectueux/irrespectueuse""")

ABSOLUS = ["excellent", "remarquable", "brillant", "bon", "honorable", "complet",
           "exact", "doué", "capable", "original", "irréprochable", "exemplaire",
           "épanoui", "propre", "lisible", "aéré"]
PEU_EXCLU = ABSOLUS + ["correct", "suffisant", "stable", "juste", "moyen"]


def adjs_pour(s, pos):
    if not s.chose:
        return ADJ_PERS_POS if pos else ADJ_PERS_NEG
    return {"gen": (ADJ_GEN_POS, ADJ_GEN_NEG), "tenue": (ADJ_TENUE_POS, ADJ_TENUE_NEG),
            "att": (ADJ_ATT_POS, ADJ_ATT_NEG)}[s.groupe][0 if pos else 1]


# ---------------------------------------------------------------------------
# Verbes
# ---------------------------------------------------------------------------
INTR_POS = """travailler participer progresser réviser écouter avancer persévérer
s'investir s'impliquer s'appliquer s'exprimer s'organiser se_concentrer s'entraîner
s'améliorer se_mobiliser se_ressaisir se_motiver se_perfectionner s'engager s'exercer
se_préparer s'épanouir s'affirmer se_rattraper se_surpasser s'intégrer s'adapter
se_discipliner se_canaliser réussir réfléchir raisonner argumenter coopérer collaborer
communiquer intervenir répondre lire écrire étudier apprendre comprendre chercher
s'accrocher se_reprendre mûrir se_battre se_remobiliser se_responsabiliser se_dépasser
se_corriger réagir s'interroger anticiper""".split()
INTR_POS = [x.replace("_", " ") for x in INTR_POS]
INTR_NEG = """bavarder se_disperser s'agiter se_décourager se_relâcher se_dissiper
s'éparpiller se_démobiliser se_démotiver se_précipiter abandonner renoncer se_distraire
rêvasser chahuter s'absenter se_déconcentrer s'énerver s'emporter se_braquer tricher
se_plaindre s'isoler décrocher papoter""".split()
INTR_NEG = [x.replace("_", " ") for x in INTR_NEG]
FUT_OK = ["progresser", "réussir", "avancer", "s'améliorer", "se rattraper",
          "s'épanouir", "se ressaisir"]

MATIERES = ["français", "mathématiques", "anglais", "espagnol", "allemand",
            "histoire-géographie", "physique-chimie", "SVT", "technologie", "musique",
            "arts plastiques", "EPS", "latin", "sciences"]
COMPL = ["", "", "", "", "en classe", "en cours", "à l'oral", "à l'écrit", "ce trimestre",
         "depuis la rentrée", "pendant les cours", "à la maison", "lors des travaux de groupe",
         "dans cette matière", "en ce moment", "en séance"] + ["en " + m for m in MATIERES]
COMPL_PC = [c for c in COMPL if c not in ("en ce moment", "depuis la rentrée", "en séance")]

PREFIXES = ["Dans l'ensemble ,", "Malheureusement ,", "Hélas ,", "Pour l'instant ,",
            "Globalement ,", "Encore une fois ,", "Comme au trimestre précédent ,",
            "Cette fois encore ,", "Pour le moment ,", "D'une manière générale ,",
            "Toutefois ,", "Cependant ,", "En revanche ,", "Attention :", "Par ailleurs ,",
            "Il faut le souligner :", "Dommage :", "Au quotidien ,"]
PREF_FUT_NEG = ["À ce rythme ,", "Dans ces conditions ,", "Sinon ,", "Faute de réaction ,"]
PREF_FUT_AFF = ["Avec de la régularité ,", "Avec de la persévérance ,", "En continuant ainsi ,",
                "Avec un travail régulier ,", "Si les efforts se poursuivent ,"]


def P(x):
    return x.split() if x else []


# Objets : (déterminant P=possessif D=défini, nom, genre, nombre)
def O(txt):
    out = []
    for it in txt.split("|"):
        d, nom, g, n = it.strip().split(":")
        out.append((d, nom, g, n))
    return out


TRANS = [
    ("réviser", O("P:leçons:f:p|P:cours:m:p|P:contrôles:m:p|D:notions:f:p|P:fiches:f:p")),
    ("apprendre", O("P:leçons:f:p|D:vocabulaire:m:s|D:formules:f:p|D:définitions:f:p|D:règles de grammaire:f:p")),
    ("rendre", O("P:devoirs:m:p|P:travaux:m:p|P:copies:f:p|D:travail demandé:m:s|P:exercices:m:p")),
    ("fournir", O("D:travail demandé:m:s|D:efforts nécessaires:m:p|D:travail attendu:m:s")),
    ("respecter", O("D:consignes:f:p|D:règles:f:p|D:délais:m:p|P:camarades:m:p|D:règlement:m:s|D:horaires:m:p")),
    ("écouter", O("D:conseils:m:p|D:explications:f:p|P:camarades:m:p|D:remarques:f:p")),
    ("suivre", O("D:conseils:m:p|D:consignes:f:p|D:cours:m:s")),
    ("terminer", O("P:exercices:m:p|P:travail:m:s|D:activités:f:p")),
    ("apporter", O("P:matériel:m:s|P:affaires:f:p|P:manuel:m:s|P:cahier:m:s|P:calculatrice:f:s")),
    ("oublier", O("P:matériel:m:s|P:affaires:f:p|P:carnet:m:s|P:trousse:f:s")),
    ("soigner", O("P:présentation:f:s|P:écriture:f:s|P:copies:f:p|P:cahier:m:s")),
    ("approfondir", O("P:connaissances:f:p|D:notions:f:p")),
    ("consolider", O("P:bases:f:p|P:acquis:m:p")),
    ("préparer", O("D:évaluations:f:p|P:contrôles:m:p|P:exposé:m:s|D:interrogations:f:p")),
    ("relire", O("P:copies:f:p|P:réponses:f:p|P:rédactions:f:p")),
    ("vérifier", O("P:calculs:m:p|P:résultats:m:p|P:réponses:f:p")),
    ("corriger", O("P:erreurs:f:p|P:fautes:f:p")),
    ("mémoriser", O("D:vocabulaire:m:s|D:formules:f:p|P:leçons:f:p|D:dates:f:p")),
    ("maîtriser", O("D:notions:f:p|D:bases:f:p|D:méthodes:f:p|D:outils:m:p")),
    ("comprendre", O("D:consignes:f:p|D:énoncés:m:p|D:enjeux:m:p")),
    ("lire", O("D:consignes:f:p|D:énoncés:m:p|D:documents:m:p")),
    ("organiser", O("P:travail:m:s|P:classeur:m:s|P:révisions:f:p")),
    ("gérer", O("P:temps:m:s|P:stress:m:s|P:émotions:f:p")),
    ("exploiter", O("P:capacités:f:p|P:potentiel:m:s|D:documents:m:p")),
    ("mobiliser", O("P:connaissances:f:p|P:acquis:m:p")),
    ("développer", O("P:compétences:f:p|P:idées:f:p|P:arguments:m:p")),
    ("structurer", O("P:réponses:f:p|P:écrits:m:p|P:raisonnements:m:p")),
    ("justifier", O("P:réponses:f:p|P:calculs:m:p|P:choix:m:p")),
    ("rédiger", O("P:réponses:f:p|P:conclusions:f:p")),
    ("accepter", O("D:remarques:f:p|D:critiques:f:p|D:conseils:m:p")),
    ("noter", O("D:devoirs:m:p|P:leçons:f:p")),
    ("achever", O("P:travail:m:s|P:exercices:m:p")),
    ("utiliser", O("P:connaissances:f:p|D:vocabulaire:m:s|P:brouillon:m:s")),
    ("appliquer", O("D:méthodes:f:p|D:consignes:f:p|D:conseils:m:p")),
    ("retenir", O("P:leçons:f:p|D:essentiel:m:s")),
    ("obtenir", O("D:résultats attendus:m:p")),
    ("atteindre", O("P:objectifs:m:p|D:objectifs fixés:m:p")),
    ("compléter", O("P:cahier:m:s|P:fiches:f:p|P:classeur:m:s")),
    ("recopier", O("P:cours:m:p|D:corrections:f:p")),
    ("ranger", O("P:affaires:f:p|P:matériel:m:s")),
    ("négliger", O("D:oral:m:s|P:travail:m:s|D:révisions:f:p")),
    ("lever", O("D:main:f:s")),
    ("tenir", O("P:cahier:m:s|P:engagements:m:p|P:classeur:m:s")),
    ("poursuivre", O("P:efforts:m:p")),
    ("relâcher", O("P:efforts:m:p")),
    ("sous-estimer", O("P:capacités:f:p")),
    ("enrichir", O("P:vocabulaire:m:s|P:copies:f:p")),
    ("élargir", O("P:connaissances:f:p")),
    ("accomplir", O("D:tâches demandées:f:p")),
    ("réinvestir", O("P:connaissances:f:p|P:acquis:m:p")),
    ("analyser", O("D:documents:m:p|D:textes:m:p")),
    ("interpréter", O("D:documents:m:p|D:graphiques:m:p")),
    ("résoudre", O("D:problèmes:m:p|D:exercices:m:p")),
    ("construire", O("P:raisonnements:m:p|P:réponses:f:p")),
    ("illustrer", O("P:propos:m:p")),
    ("solliciter", O("D:aide du professeur:f:s")),
    ("valoriser", O("P:travail:m:s")),
    ("remettre", O("P:devoirs:m:p|P:travaux:m:p")),
    ("présenter", O("P:travail:m:s|P:exposé:m:s")),
    ("défendre", O("P:idées:f:p|P:arguments:m:p")),
    ("perturber", O("D:cours:m:s|D:classe:f:s")),
    ("déranger", O("P:camarades:m:p|D:cours:m:s")),
    ("bâcler", O("P:travail:m:s|P:devoirs:m:p")),
    ("travailler", O("D:oral:m:s|P:orthographe:f:s|D:calcul mental:m:s|P:expression écrite:f:s")),
    ("rattraper", O("P:retard:m:s|D:cours manqués:m:p")),
    ("combler", O("P:lacunes:f:p")),
    ("surmonter", O("P:difficultés:f:p")),
    ("dépasser", O("P:difficultés:f:p|P:appréhensions:f:p")),
    ("copier", O("D:devoirs:m:p")),
    ("employer", O("D:vocabulaire adapté:m:s")),
    ("citer", O("P:sources:f:p")),
    ("maintenir", O("P:efforts:m:p")),
]
TRANS_NEG = ["oublier", "relâcher", "bâcler", "perturber", "déranger", "négliger",
             "sous-estimer"]


def np_obj(o, p):
    d, nom, g, n = o
    if d == "P":
        return [poss_tok(p, g, n, nom.split()[0])] + nom.split()
    art = "les" if n == "p" else ("le" if g == "m" else "la")
    return [art] + nom.split()


# Noms abstraits (qualités) : genre
QUAL = [("attention", "f"), ("concentration", "f"), ("rigueur", "f"), ("méthode", "f"),
        ("sérieux", "m"), ("motivation", "f"), ("implication", "f"), ("investissement", "m"),
        ("curiosité", "f"), ("intérêt", "m"), ("autonomie", "f"), ("organisation", "f"),
        ("régularité", "f"), ("assiduité", "f"), ("ponctualité", "f"), ("persévérance", "f"),
        ("application", "f"), ("soin", "m"), ("écoute", "f"), ("volonté", "f"),
        ("énergie", "f"), ("dynamisme", "m"), ("discipline", "f"), ("maturité", "f"),
        ("confiance", "f"), ("assurance", "f"), ("initiative", "f"), ("ambition", "f"),
        ("exigence", "f"), ("précision", "f"), ("clarté", "f"), ("réflexion", "f"),
        ("enthousiasme", "m"), ("entrain", "m"), ("patience", "f"), ("constance", "f"),
        ("ténacité", "f"), ("courage", "m"), ("humilité", "f"), ("créativité", "f"),
        ("imagination", "f"), ("logique", "f"), ("minutie", "f"), ("vigilance", "f"),
        ("conviction", "f"), ("ardeur", "f"), ("cohérence", "f"), ("méthodologie", "f"),
        ("efficacité", "f"), ("réactivité", "f"), ("sérénité", "f"), ("discernement", "m"),
        ("recul", "m"), ("aisance", "f"), ("fluidité", "f"), ("politesse", "f"),
        ("retenue", "f"), ("calme", "m"), ("sang-froid", "m"), ("travail", "m"),
        ("participation", "f"), ("ordre", "m"), ("détermination", "f"),
        ("combativité", "f"), ("lucidité", "f"), ("bienveillance", "f"), ("respect", "m"),
        ("honnêteté", "f"), ("originalité", "f"), ("entraînement", "m")]
GQ = dict(QUAL)
QUAL_MONTRER = ["intérêt", "motivation", "curiosité", "enthousiasme", "volonté", "rigueur",
                "sérieux", "investissement", "entrain", "autonomie", "implication",
                "ambition", "application", "ardeur", "assurance", "maturité", "dynamisme",
                "persévérance", "combativité", "détermination", "initiative", "patience",
                "créativité", "imagination", "réactivité"]
QUAL_PREUVE = ["rigueur", "méthode", "sérieux", "maturité", "curiosité", "persévérance",
               "autonomie", "patience", "courage", "volonté", "ténacité", "discernement",
               "créativité", "imagination", "lucidité", "bienveillance", "politesse",
               "retenue", "précision", "concentration", "attention", "application",
               "régularité", "assiduité", "exigence", "constance", "efficacité",
               "réactivité", "sang-froid", "originalité", "logique", "minutie",
               "vigilance", "détermination", "combativité", "humilité", "honnêteté"]
QUAL_MANQUE = [q for q, _ in QUAL]


def N(sg, pl, g):
    return (sg, pl, g)


# verbe léger -> noms (sg, pl ou None si indénombrable, genre)
LIGHT = [
    ("faire", [N("effort", "efforts", "m"), N("progrès", "progrès", "m"),
               N("erreur", "erreurs", "f")]),
    ("montrer", [N(q, None, GQ[q]) for q in QUAL_MONTRER]),
    ("manifester", [N(q, None, GQ[q]) for q in QUAL_MONTRER]),
    ("fournir", [N("effort", "efforts", "m"), N("travail", None, "m")]),
    ("avoir", [N("méthode", None, "f"), N("difficulté", "difficultés", "f"),
               N("lacune", "lacunes", "f"), N("ambition", None, "f"), N("rigueur", None, "f")]),
    ("rencontrer", [N("difficulté", "difficultés", "f"), N("problème", "problèmes", "m"),
                    N("obstacle", "obstacles", "m")]),
    ("éprouver", [N("difficulté", "difficultés", "f"), N("plaisir", None, "m")]),
    ("poser", [N("question", "questions", "f")]),
    ("prendre", [N("note", "notes", "f"), N("initiative", "initiatives", "f"),
                 N("risque", "risques", "m")]),
    ("commettre", [N("erreur", "erreurs", "f"), N("faute", "fautes", "f")]),
    ("demander", [N("aide", None, "f"), N("conseil", "conseils", "m"),
                  N("explication", "explications", "f")]),
    ("produire", [N("travail", None, "m")]),
]
IRR["produire"] = ("produis produit produisez produisent", "produit", "produir")
LIGHT_NEGNOUNS = ["erreur", "difficulté", "lacune", "problème", "obstacle", "faute", "risque"]


# ---------------------------------------------------------------------------
# Propositions (prédicat après le sujet) : renvoient (jetons, nies)
# ---------------------------------------------------------------------------
def adv_adj_neg(rng, a, pos):
    if not pos:
        return rng.choice(["", "", "très", "vraiment", "toujours"])
    if a[0] in ABSOLUS:
        return rng.choice(["", "toujours", "vraiment"])
    return rng.choice(["", "", "assez", "toujours", "très", "encore", "suffisamment",
                       "vraiment", "particulièrement"])


def cl_etre_adj(rng, s, mode):
    pos = rng.random() < 0.65
    a = rng.choice(adjs_pour(s, pos))
    af = adj(a, s.g, s.n)
    if mode is None:
        temps = rng.choice(["pres", "pres", "pres", "pc", "fut"])
        if pos:
            adv = rng.choice(["", "", "très", "assez", "toujours", "vraiment", "plutôt",
                              "particulièrement", "souvent", "globalement"])
        else:
            adv = rng.choice(["", "", "trop", "parfois", "souvent", "encore", "très",
                              "toujours", "assez"])
        if a[0] in ABSOLUS and adv in ("très", "assez", "plutôt", "trop"):
            adv = ""
        if temps == "fut" and not pos:
            temps = "pres"
        return _etre(s, temps, None, adv, af), []
    if mode == "pas":
        temps = rng.choice(["pres", "pres", "pc"])
        adv = adv_adj_neg(rng, a, pos)
    elif mode in ("jamais", "guère"):
        temps = rng.choice(["pres", "pres", "pc"])
        adv = ""
    else:
        temps, adv = "pres", ""
    return _etre(s, temps, mode, adv, af), [af]


AVANT_ETE = ("toujours", "vraiment", "encore", "souvent", "parfois", "globalement")


def _etre(s, temps, neg, adv, af):
    if temps == "pc" and adv in AVANT_ETE:
        toks, _ = gv(ETRE, False, temps, s, neg, [adv])
        return toks + [af]
    toks, _ = gv(ETRE, False, temps, s, neg)
    return toks + P(adv) + [af]


def cl_intr(rng, s, mode):
    pos = mode == "peu" or rng.random() < 0.68
    v, refl = spec(rng.choice(INTR_POS if pos else INTR_NEG))
    if mode is None:
        temps = rng.choice(["pres", "pres", "pc"])
        adv = rng.choice(["", "", "beaucoup", "davantage", "régulièrement", "bien",
                          "activement", "volontiers", "sérieusement", "toujours",
                          "assez", "souvent"]) if pos else \
            rng.choice(["", "beaucoup", "trop", "souvent", "parfois", "encore"])
        toks, f = gv(v, refl, temps, s, None, P(adv))
        nies = []
    elif mode == "peu":
        temps = rng.choice(["pres", "pres", "pc"])
        adv = rng.choice(["peu", "peu", "peu", "trop peu", "bien peu", "encore peu",
                          "très peu", "assez peu"])
        toks, f = gv(v, refl, temps, s, None, P(adv))
        nies = [f]
    else:
        if mode in ("plus", "point"):
            temps = "pres"
        else:
            temps = rng.choice(["pres", "pres", "pc"])
        adv = ""
        if mode == "pas" and pos:
            adv = rng.choice(["", "", "assez", "suffisamment", "toujours", "vraiment",
                              "beaucoup"] + (["encore"] if temps == "pc" else []))
        toks, f = gv(v, refl, temps, s, mode, P(adv))
        nies = [f]
    c = rng.choice(COMPL if temps == "pres" else COMPL_PC)
    return toks + P(c), nies


def cl_obj(rng, s, mode):
    inf, objs = rng.choice(TRANS)
    v = verbe(inf)
    o = rng.choice(objs)
    neg_sens = inf in TRANS_NEG
    if mode is None:
        temps = rng.choice(["pres", "pres", "pc"])
        adv = rng.choice(["", "souvent", "parfois", "encore", "trop souvent"]) if neg_sens else \
            rng.choice(["", "", "régulièrement", "toujours", "bien", "souvent",
                        "soigneusement", "systématiquement"])
        toks, f = gv(v, False, temps, s, None, P(adv))
        return toks + np_obj(o, s.pers), []
    if mode in ("plus", "point"):
        temps = "pres"
    else:
        temps = rng.choice(["pres", "pres", "pc"])
    adv = ""
    if mode == "pas" and not neg_sens:
        adv = rng.choice(["", "", "toujours", "assez", "suffisamment", "vraiment",
                          "systématiquement"] + (["encore"] if temps == "pc" else []))
    toks, f = gv(v, False, temps, s, mode, P(adv))
    return toks + np_obj(o, s.pers), [f]


def cl_light(rng, s, mode):
    """mode : None, 'pas_de', 'aucun'."""
    temps = rng.choice(["pres", "pres", "pc"])
    if rng.random() < 0.15:  # faire preuve de
        q = rng.choice(QUAL_PREUVE)
        g = GQ[q]
        if mode is None:
            toks, _ = gv(FAIRE, False, temps, s, None)
            r = rng.random()
            if r < 0.5:
                tail = ["preuve", "de", q]
            else:
                tail = ["preuve", "de", "un" if g == "m" else "une",
                        rng.choice([("réel", "réelle"), ("grand", "grande"),
                                    ("certain", "certaine")])[0 if g == "m" else 1], q]
            return toks + tail, []
        if mode == "pas_de":
            adv = rng.choice(["", "", "assez", "suffisamment", "toujours", "vraiment"])
            toks, _ = gv(FAIRE, False, temps, s, "pas", P(adv))
            return toks + ["preuve", "de", q], [q]
        toks, _ = gv(FAIRE, False, temps, s, "")
        return toks + ["preuve", "de", "aucun" if g == "m" else "aucune", q], [q]
    inf, noms = rng.choice(LIGHT)
    v = verbe(inf)
    sg, pl, g = rng.choice(noms)
    if mode is None:
        toks, _ = gv(v, False, temps, s, None)
        r = rng.random()
        if pl:
            if r < 0.5:
                tail = ["des", pl]
            elif r < 0.75:
                tail = ["beaucoup", "de", pl]
            else:
                tail = ["de", "nombreux" if g == "m" else "nombreuses", pl]
        else:
            tail = ["de", "le" if g == "m" else "la", sg] if r < 0.6 else ["beaucoup", "de", sg]
        return toks + tail, []
    if mode == "pas_de":
        if sg in LIGHT_NEGNOUNS:
            adv = rng.choice(["", "", "", "vraiment", "beaucoup"])
        else:
            adv = rng.choice(["", "", "assez", "suffisamment", "vraiment", "beaucoup",
                              "toujours"])
        toks, _ = gv(v, False, temps, s, "pas", P(adv))
        w = pl if pl else sg
        return toks + ["de", w], [w]
    toks, _ = gv(v, False, temps, s, "")
    return toks + ["aucun" if g == "m" else "aucune", sg], [sg]


NINI_LIEUX = [("en classe", "à la maison"), ("à l'oral", "à l'écrit"),
              ("en cours", "à la maison"), ("en classe", "en dehors"),
              ("pendant les cours", "pendant les travaux de groupe"),
              ("en classe", "en autonomie"), ("en séance", "à la maison"),
              ("pendant les cours", "pendant les évaluations")]
NINI_LIGHT = ["montrer", "manifester", "avoir", "PREUVE"]
NINI_NOMS = ["rigueur", "méthode", "motivation", "curiosité", "intérêt", "sérieux",
             "enthousiasme", "volonté", "application", "organisation", "régularité",
             "autonomie", "concentration", "maturité", "persévérance", "ambition",
             "entrain", "assiduité", "soin", "précision", "attention", "implication"]


def _partitif(q):
    return ["de", "le" if GQ[q] == "m" else "la", q]


def cl_nini(rng, s, mode):
    k = rng.random()
    temps = rng.choice(["pres", "pres", "pc"])
    if s.chose or 0.4 <= k < 0.7:
        a1, a2 = rng.sample(adjs_pour(s, True), 2)
        f1, f2 = adj(a1, s.g, s.n), adj(a2, s.g, s.n)
        if mode is None:
            toks, _ = gv(ETRE, False, temps, s, None)
            mid = rng.choice([[], ["à", "la", "fois"]])
            return toks + mid + [f1, "et", f2], []
        toks, _ = gv(ETRE, False, temps, s, "")
        return toks + ["ni", f1, "ni", f2], [f1, f2]
    if k < 0.4:
        lv = rng.choice(NINI_LIGHT)
        n1, n2 = rng.sample(NINI_NOMS, 2)
        if lv == "PREUVE":
            if mode is None:
                toks, _ = gv(FAIRE, False, temps, s, None)
                return toks + ["preuve", "de", n1, "et", "de", n2], []
            toks, _ = gv(FAIRE, False, temps, s, "")
            return toks + ["preuve", "ni", "de", n1, "ni", "de", n2], [n1, n2]
        v = verbe(lv)
        if mode is None:
            toks, _ = gv(v, False, temps, s, None)
            return toks + _partitif(n1) + ["et"] + _partitif(n2), []
        toks, _ = gv(v, False, temps, s, "")
        return toks + ["ni", n1, "ni", n2], [n1, n2]
    v, refl = spec(rng.choice(INTR_POS))
    l1, l2 = rng.choice(NINI_LIEUX)
    if mode is None:
        toks, f = gv(v, refl, temps, s, None)
        mid = rng.choice([["à", "la", "fois"] + P(l1) + ["et"] + P(l2),
                          P(l1) + ["et"] + P(l2),
                          ["aussi", "bien"] + P(l1) + ["que"] + P(l2)])
        return toks + mid, []
    toks, f = gv(v, refl, temps, s, "")
    return toks + ["ni"] + P(l1) + ["ni"] + P(l2), [f]


SANS_INF = [("{se} décourager", "décourager"), ("{se} laisser distraire", "distraire"),
            ("hésiter", "hésiter"), ("bavarder", "bavarder"), ("{se} disperser", "disperser"),
            ("relâcher {ses} efforts", "relâcher"), ("{se} précipiter", "précipiter"),
            ("faire de erreurs", "erreurs"), ("faire de efforts", "efforts"),
            ("avoir révisé", "révisé"), ("avoir appris {ses} leçons", "appris"),
            ("réfléchir", "réfléchir"), ("{se} plaindre", "plaindre"),
            ("rechigner", "rechigner"), ("demander de aide", "aide"),
            ("écouter les consignes", "écouter"), ("soigner {sa} présentation", "soigner"),
            ("vérifier {ses} réponses", "vérifier"), ("relire {sa} copie", "relire"),
            ("jamais {se} décourager", "décourager"), ("déranger la classe", "déranger"),
            ("perturber le cours", "perturber"), ("lever la main", "lever"),
            ("{se} laisser décourager", "décourager"), ("{se} relâcher", "relâcher"),
            ("respecter les consignes", "respecter"), ("prendre de notes", "notes"),
            ("chercher à comprendre", "chercher"), ("{se} poser de questions", "questions"),
            ("{se} démobiliser", "démobiliser"),
            ("{se} laisser déborder", "déborder"), ("{se} décourager face aux difficultés", "décourager"),
            ("ménager {ses} efforts", "ménager")]
SANS_MAIN = ["travailler", "participer", "progresser", "avancer", "s'investir",
             "persévérer", "réussir", "s'appliquer", "réviser", "répondre", "intervenir",
             "s'exprimer", "s'entraîner", "s'exercer", "rédiger"]


def cl_sans_inf(rng, s, mode):
    v, refl = spec(rng.choice(SANS_MAIN))
    temps = rng.choice(["pres", "pres", "pc"])
    adv = rng.choice(["", "", "", "régulièrement", "sérieusement", "beaucoup"])
    toks, _ = gv(v, refl, temps, s, None, P(adv))
    tpl, mot = rng.choice(SANS_INF)
    return toks + ["sans"] + rendre_tpl(tpl, s.pers), [mot]


SANS_GROUPES = [
    (["travailler", "rédiger", "raisonner", "argumenter", "répondre", "réviser",
      "s'exprimer", "écrire", "s'organiser"],
     ["méthode", "rigueur", "soin", "précision", "clarté", "logique", "cohérence",
      "réflexion", "recul", "discernement", "attention", "concentration", "régularité",
      "minutie", "ordre"], True),
    (["travailler", "participer", "s'investir", "intervenir", "s'exprimer", "s'entraîner",
      "s'exercer", "réviser", "lire"],
     ["conviction", "enthousiasme", "entrain", "motivation", "application", "ardeur",
      "ambition", "retenue", "plaisir", "énergie", "régularité", "constance"], True),
    (["progresser", "réussir", "avancer", "répondre", "lire", "rédiger", "raisonner",
      "s'exprimer", "s'adapter", "comprendre"],
     ["difficulté", "hésitation", "erreur", "effort", "peine", "aide"], False),
]
SANS_NOMINAL = [("un", "travail"), ("une", "participation"), ("un", "trimestre"),
                ("une", "attitude"), ("un", "investissement"), ("des", "copies rendues"),
                ("un", "oral"), ("une", "présentation"), ("des", "révisions")]


def cl_sans_nom(rng, s, mode):
    verbes, noms, avec_ok = rng.choice(SANS_GROUPES if mode else SANS_GROUPES[:2])
    v, refl = spec(rng.choice(verbes))
    temps = rng.choice(["pres", "pres", "pc"])
    toks, _ = gv(v, refl, temps, s, None)
    c = rng.choice(["", "", "", "en classe", "à l'oral", "ce trimestre", "à l'écrit"])
    if rng.random() < 0.3:
        n1, n2 = rng.sample(noms, 2)
        if mode is None:
            return toks + P(c) + ["avec", n1, "et", n2], []
        return toks + P(c) + ["sans", n1, "ni", n2], [n1, n2]
    n1 = rng.choice(noms)
    if mode is None:
        return toks + P(c) + ["avec", n1], []
    return toks + P(c) + ["sans", n1], [n1]


def cl_manque(rng, s, mode):
    q = rng.choice(QUAL_MANQUE)
    tail = ["de", q]
    nies = [q]
    if rng.random() < 0.2:
        q2 = rng.choice([x for x in QUAL_MANQUE if x != q])
        tail += ["et", "de", q2]
        nies.append(q2)
    r = rng.random()
    if r < 0.6:
        temps = rng.choice(["pres", "pres", "pres", "pc"])
        adv = rng.choice(["", "", "encore", "parfois", "souvent", "toujours", "un peu",
                          "trop souvent", "beaucoup", "cruellement", "singulièrement"])
        toks, _ = gv(verbe("manquer"), False, temps, s, None, P(adv))
        return toks + tail, nies
    if r < 0.8:
        toks, _ = gv(verbe("avoir"), False, "pres", s, None)
        return toks + ["tendance", "à", "manquer"] + tail, nies
    toks, _ = gv(FAIRE, False, rng.choice(["pres", "pc"]), s, None)
    return toks + ["preuve", "de", "un", rng.choice(["", "", "certain", "réel"]), "manque"] + tail, nies


NE_MANQUE_PAS = ["qualités", "talent", "ressources", "potentiel", "idées", "énergie",
                 "imagination", "curiosité", "humour", "volonté", "capacités", "atouts",
                 "motivation", "enthousiasme", "intuition", "aisance", "dynamisme",
                 "bonnes idées", "facilités", "envie"]


def cl_ne_manque_pas(rng, s, mode):
    temps = rng.choice(["pres", "pres", "pres", "pc"])
    toks, f = gv(verbe("manquer"), False, temps, s, "pas")
    return toks + ["de"] + P(rng.choice(NE_MANQUE_PAS)), [f]


def cl_peu_adj(rng, s, mode):
    lst = [a for a in adjs_pour(s, True) if a[0] not in PEU_EXCLU]
    a = rng.choice(lst)
    af = adj(a, s.g, s.n)
    temps = rng.choice(["pres", "pres", "pres", "pc"])
    toks, _ = gv(ETRE, False, temps, s, None)
    adv = rng.choice(["peu", "peu", "peu", "trop peu", "bien peu", "encore peu",
                      "souvent peu", "assez peu", "très peu", "parfois peu"])
    return toks + P(adv) + [af], [af]


def cl_un_peu(rng, s, mode):
    a = rng.choice(adjs_pour(s, False))
    af = adj(a, s.g, s.n)
    temps = rng.choice(["pres", "pres", "pc"])
    toks, _ = gv(ETRE, False, temps, s, None)
    adv = rng.choice(["un peu", "un peu", "encore un peu", "parfois un peu", "souvent un peu"])
    return toks + P(adv) + [af], []


RIEN_V = ["apprendre", "retenir", "rendre", "réviser", "noter", "écrire", "préparer",
          "comprendre", "rédiger", "demander", "corriger", "terminer", "mémoriser",
          "produire", "lire", "fournir", "relire", "vérifier", "recopier", "approfondir",
          "proposer", "rattraper", "écouter", "rendre"]


def cl_rien(rng, s, mode):
    v = verbe(rng.choice(RIEN_V))
    temps = rng.choice(["pres", "pc", "pc"])
    toks, f = gv(v, False, temps, s, "rien")
    c = rng.choice(["", "", "en classe", "ce trimestre", "pendant les cours",
                    "à la maison", "de ce chapitre", "de la leçon"]
                   if temps == "pc" else
                   ["", "", "en classe", "pendant les cours", "à la maison", "en séance"])
    return toks + P(c), [f]


# Infinitifs (gabarit, mot nié)
INF_NEG = [("{se} décourager", "décourager"), ("{se} laisser distraire", "distraire"),
           ("{se} disperser", "disperser"), ("{se} relâcher", "relâcher"),
           ("relâcher {ses} efforts", "relâcher"), ("bavarder en classe", "bavarder"),
           ("bavarder", "bavarder"), ("{se} précipiter", "précipiter"),
           ("abandonner", "abandonner"), ("{se} contenter du minimum", "contenter"),
           ("{se} reposer sur {ses} acquis", "reposer"),
           ("sous-estimer {ses} capacités", "sous-estimer"),
           ("négliger le travail personnel", "négliger"),
           ("négliger {son} travail personnel", "négliger"), ("négliger l'oral", "négliger"),
           ("oublier {son} matériel", "oublier"), ("oublier {ses} affaires", "oublier"),
           ("bâcler {son} travail", "bâcler"), ("bâcler {ses} devoirs", "bâcler"),
           ("{se} laisser déborder", "déborder"), ("{se} laisser décourager", "décourager"),
           ("{se} démobiliser", "démobiliser"), ("{se} dissiper", "dissiper"),
           ("{se} éparpiller", "éparpiller"), ("perturber le cours", "perturber"),
           ("déranger {ses} camarades", "déranger"),
           ("remettre {son} travail à plus tard", "remettre"), ("rêvasser", "rêvasser"),
           ("{se} décourager face aux difficultés", "décourager"),
           ("hésiter à participer", "hésiter"), ("hésiter à poser des questions", "hésiter"),
           ("hésiter à demander de l'aide", "hésiter"),
           ("hésiter à {se} lancer à l'oral", "hésiter"),
           ("avoir peur de {se} tromper", "peur"), ("avoir peur de participer", "peur"),
           ("avoir peur de prendre la parole", "peur"), ("{se} agiter", "agiter"),
           ("{se} plaindre", "plaindre"),
           ("céder au découragement", "céder"), ("lâcher prise", "lâcher"),
           ("{se} démotiver", "démotiver")]
INF_POS = [("{se} concentrer davantage", "concentrer"), ("participer davantage", "participer"),
           ("{se} organiser", "organiser"), ("gérer {son} temps", "gérer"),
           ("soigner {sa} présentation", "soigner"), ("approfondir {ses} connaissances", "approfondir"),
           ("persévérer", "persévérer"), ("{se} investir davantage", "investir"),
           ("travailler plus régulièrement", "travailler"), ("relire {ses} copies", "relire"),
           ("réviser régulièrement", "réviser"), ("prendre la parole", "prendre"),
           ("poursuivre {ses} efforts", "poursuivre"), ("consolider {ses} bases", "consolider"),
           ("{se} mettre au travail", "mettre"), ("garder confiance", "garder"),
           ("vérifier {ses} résultats", "vérifier"), ("apprendre {ses} leçons", "apprendre"),
           ("rester concentré", "rester"), ("{se} ressaisir", "ressaisir")]
SAVOIR_INF = [("rédiger", "rédiger"), ("argumenter", "argumenter"),
              ("{se} organiser", "organiser"), ("gérer {son} temps", "gérer"),
              ("structurer {ses} réponses", "structurer"),
              ("justifier {ses} réponses", "justifier"), ("prendre des notes", "prendre"),
              ("{se} concentrer longtemps", "concentrer"),
              ("{se} exprimer à l'oral", "exprimer"),
              ("utiliser {ses} connaissances", "utiliser"),
              ("analyser un document", "analyser"),
              ("construire un raisonnement", "construire"),
              ("travailler en autonomie", "travailler"),
              ("résoudre un problème", "résoudre"), ("citer {ses} sources", "citer"),
              ("mémoriser {ses} leçons", "mémoriser"), ("relire {ses} copies", "relire"),
              ("organiser {son} classeur", "organiser"),
              ("rédiger une réponse construite", "rédiger"),
              ("interpréter un graphique", "interpréter")]
HESITER_A = ["participer", "poser des questions", "demander de l'aide", "prendre la parole",
             "{se} lancer", "solliciter {ses} professeurs", "proposer {ses} idées",
             "venir au tableau", "{se} tromper", "{se} porter volontaire"]


def cl_modal(rng, s, mode):
    r = rng.random()
    if mode is None:
        if r < 0.6:
            temps = rng.choice(["pres", "fut", "cond"])
            toks, _ = gv(DEVOIR, False, temps, s, None)
            if rng.random() < 0.3:
                toks += ["continuer", "à"]
            tpl, _ = rng.choice(INF_POS)
            return toks + rendre_tpl(tpl, s.pers), []
        toks, _ = gv(SAVOIR, False, "pres", s, None, P(rng.choice(["", "déjà", "bien"])))
        tpl, _ = rng.choice(SAVOIR_INF)
        return toks + rendre_tpl(tpl, s.pers), []
    if r < 0.5:
        temps = rng.choice(["pres", "pres", "fut", "cond"])
        toks, _ = gv(DEVOIR, False, temps, s, rng.choice(["pas", "pas", "plus", "jamais"]))
        tpl, mot = rng.choice(INF_NEG)
        return toks + rendre_tpl(tpl, s.pers), [mot]
    if r < 0.8:
        toks, _ = gv(SAVOIR, False, "pres", s, "pas",
                     P(rng.choice(["encore", "encore", "toujours", "vraiment"])))
        tpl, mot = rng.choice(SAVOIR_INF)
        return toks + rendre_tpl(tpl, s.pers), [mot]
    temps = rng.choice(["pres", "fut", "cond"])
    toks, _ = gv(DEVOIR, False, temps, s, "pas")
    return toks + ["hésiter", "à"] + rendre_tpl(rng.choice(HESITER_A), s.pers), ["hésiter"]


INF_FRAMES_SUJ = [("devoir", "pres", "veiller à"), ("devoir", "pres", "apprendre à"),
                  ("gagner", "cond", "à"), ("avoir", "cond", "intérêt à"),
                  ("devoir", "pres", "{se} efforcer de"), ("devoir", "fut", "prendre soin de"),
                  ("devoir", "cond", "veiller à"), ("devoir", "fut", "veiller à"),
                  ("penser", "pres", "à"), ("essayer", "pres", "de")]
INF_FRAMES_IMP = ["il faut veiller à", "attention à", "il est important de",
                  "il est essentiel de", "il faudra penser à", "il faudrait veiller à",
                  "il convient de", "mieux vaut", "il serait bon de", "l'objectif est de",
                  "il s'agit maintenant de", "il est indispensable de"]


def cl_infneg(rng, s, mode):
    inf, temps, cadre = rng.choice(INF_FRAMES_SUJ)
    toks, _ = gv(verbe(inf), False, temps, s, None)
    toks += rendre_tpl(cadre, s.pers)
    if mode is None:
        tpl, _ = rng.choice(INF_POS)
        return toks + rendre_tpl(tpl, s.pers), []
    tpl, mot = rng.choice(INF_NEG)
    return toks + ["ne", rng.choice(["pas", "pas", "plus", "jamais"])] + rendre_tpl(tpl, s.pers), [mot]


AFF_CLAUSES = [cl_etre_adj, cl_etre_adj, cl_intr, cl_intr, cl_obj, cl_light]


def cl_aff(rng, s):
    if s.chose:
        return cl_etre_adj(rng, s, None)
    return rng.choice(AFF_CLAUSES)(rng, s, None)


def envelopper(rng, s, toks, nies, combo=True):
    r = rng.random()
    if combo and r < 0.16:
        a, _ = cl_aff(rng, s)
        conn = rng.choice([[",", "mais"], [",", "mais"], [",", "cependant"], [",", "pourtant"],
                           [",", "et", "pourtant"]])
        return s.toks + a + conn + [s.pron] + toks, nies
    if combo and r < 0.26:
        a, _ = cl_aff(rng, s)
        return s.toks + toks + [",", "mais"] + [s.pron] + a, nies
    if r < 0.5:
        return P(rng.choice(PREFIXES)) + s.toks + toks, nies
    return s.toks + toks, nies


# ---------------------------------------------------------------------------
# Générateurs par catégorie : renvoient (jetons, nies)
# ---------------------------------------------------------------------------
def g_ne(mode):
    def f(rng):
        r = rng.random()
        if mode == "pas" and r < 0.08:  # futur
            s = sujet_personne(rng)
            v, refl = spec(rng.choice(FUT_OK))
            toks, fv = gv(v, refl, "fut", s, "pas")
            return P(rng.choice(PREF_FUT_NEG)) + s.toks + toks, [fv]
        if r < 0.4:
            s = sujet_chose(rng) if rng.random() < 0.35 else sujet_personne(rng)
            toks, nies = cl_etre_adj(rng, s, mode)
        elif r < 0.7:
            s = sujet_personne(rng)
            toks, nies = cl_intr(rng, s, mode)
        else:
            s = sujet_personne(rng)
            toks, nies = cl_obj(rng, s, mode)
        return envelopper(rng, s, toks, nies)
    return f


def g_clause(cl, mode, chose=0.0, combo=True):
    def f(rng):
        s = sujet_chose(rng) if rng.random() < chose else sujet_personne(rng)
        toks, nies = cl(rng, s, mode)
        return envelopper(rng, s, toks, nies, combo)
    return f


def g_peu_adj(rng):
    r = rng.random()
    if r < 0.25:
        k = rng.random()
        if k < 0.5:
            g = rng.choice("mf")
            a = rng.choice([x for x in ADJ_PERS_POS if x[0] not in PEU_EXCLU])
            af = adj(a, g, "s")
            debut = rng.choice([["élève"], [code(rng), ":", "élève"], ["une", "élève"] if g == "f" else ["un", "élève"]])
            return debut + [rng.choice(["peu", "peu", "trop peu", "encore peu"]), af], [af]
        nom, g, n, grp = rng.choice([("travail", "m", "s", "gen"), ("résultats", "m", "p", "gen"),
                                     ("participation", "f", "s", "gen"), ("attitude", "f", "s", "att"),
                                     ("copies", "f", "p", "tenue"), ("cahier", "m", "s", "tenue"),
                                     ("comportement", "m", "s", "att"), ("trimestre", "m", "s", "gen"),
                                     ("travail personnel", "m", "s", "gen"), ("investissement", "m", "s", "gen")])
        s = Sujet([], "3s", g, n, "", True, grp)
        a = rng.choice([x for x in adjs_pour(s, True) if x[0] not in PEU_EXCLU])
        af = adj(a, g, n)
        return P(nom) + [rng.choice(["peu", "peu", "trop peu", "bien peu"]), af], [af]
    s = sujet_chose(rng) if rng.random() < 0.35 else sujet_personne(rng)
    toks, nies = cl_peu_adj(rng, s, "peu")
    return envelopper(rng, s, toks, nies)


def g_un_peu(rng):
    s = sujet_chose(rng) if rng.random() < 0.4 else sujet_personne(rng)
    toks, _ = cl_un_peu(rng, s, None)
    return envelopper(rng, s, toks, [])


def g_manque(rng):
    r = rng.random()
    q = rng.choice(QUAL_MANQUE)
    if r < 0.55:
        s = sujet_personne(rng)
        toks, nies = cl_manque(rng, s, None)
        return envelopper(rng, s, toks, nies)
    if r < 0.7:
        verbe_ = rng.choice(["pénalise", "freine", "handicape", "limite", "fragilise",
                             "dessert", "ralentit"])
        obj = rng.choice([[code(rng)], ["ses", "progrès"], ["ses", "résultats"],
                          ["le", "travail", "de", code(rng)], ["cet", "élève"],
                          ["cette", "élève"]])
        det = rng.choice([["un"], ["le"], ["ce"]])
        return det + ["manque", "de", q] + [verbe_] + obj, [q]
    if r < 0.85:
        debut = rng.choice([["on", "note"], ["on", "regrette"], ["on", "observe"],
                            ["on", "constate"], ["je", "regrette"], ["on", "remarque"],
                            ["je", "note"], ["nous", "notons"]])
        return debut + ["un"] + P(rng.choice(["", "", "certain", "réel", "net"])) + \
            ["manque", "de", q] + P(rng.choice(["", "", "", "en classe", "ce trimestre", "à l'oral"])), [q]
    if r < 0.93:
        return ["manque", "de", q] + P(rng.choice(["", "", "en classe", "ce trimestre",
                                                   "préjudiciable", "à corriger"])), [q]
    return ["le", "manque", "de", q] + rng.choice([["reste", "un", "frein"], ["est", "regrettable"],
                                                   ["pénalise", code(rng)], ["est", "flagrant"],
                                                   ["coûte", "des", "points"]]), [q]


def g_ne_manque_pas(rng):
    if rng.random() < 0.25:
        nom, g = rng.choice([("qualités", "f"), ("idées", "f"), ("capacités", "f"),
                             ("ressources", "f"), ("atouts", "m"), ("moyens", "m"),
                             ("compétences", "f"), ("efforts", "m")])
        temps = rng.choice(["pres", "pres", "fut"])
        s = Sujet([], "3p", g, "p", "")
        toks, f = gv(verbe("manquer"), False, temps, s, "pas")
        det = rng.choice([["les"], ["ses"], ["les"]])
        return P(rng.choice(["", "", "Courage :", "Pourtant ,"])) + det + [nom] + toks, [f]
    s = sujet_personne(rng)
    toks, nies = cl_ne_manque_pas(rng, s, None)
    return envelopper(rng, s, toks, nies)


NON_N = [("devoir", "devoirs", "m", ["rendu", "terminé", "corrigé"]),
         ("leçon", "leçons", "f", ["appris", "révisé"]),
         ("exercice", "exercices", "m", ["terminé", "traité", "corrigé"]),
         ("travail", "travaux", "m", ["rendu", "terminé", "achevé", "remis"]),
         ("absence", "absences", "f", ["justifié"]),
         ("retard", "retards", "m", ["justifié"]),
         ("notion", "notions", "f", ["maîtrisé", "acquis", "compris"]),
         ("compétence", "compétences", "f", ["acquis", "maîtrisé", "validé"]),
         ("copie", "copies", "f", ["rendu", "relu"]),
         ("consigne", "consignes", "f", ["respecté", "lu"]),
         ("fiche", "fiches", "f", ["complété", "rempli"]),
         ("évaluation", "évaluations", "f", ["préparé", "rattrapé"]),
         ("contrôle", "contrôles", "m", ["rattrapé", "préparé"]),
         ("document", "documents", "m", ["rendu", "complété"]),
         ("exposé", "exposés", "m", ["préparé"]),
         ("dossier", "dossiers", "m", ["remis", "terminé"]),
         ("activité", "activités", "f", ["terminé"]),
         ("objectif", "objectifs", "m", ["atteint"]),
         ("connaissance", "connaissances", "f", ["consolidé", "acquis"]),
         ("cours", "cours", "m", ["rattrapé", "recopié"]),
         ("punition", "punitions", "f", ["rendu"]),
         ("autorisation", "autorisations", "f", ["signé"]),
         ("coupon", "coupons", "m", ["signé", "rendu"])]
NON_SG = [("carnet", "m", ["signé"]), ("travail personnel", "m", ["fourni"]),
          ("matériel", "m", ["apporté"]), ("cahier", "m", ["tenu", "complété"]),
          ("brouillon", "m", ["rendu"])]


def g_non_participe(rng):
    r = rng.random()
    if r < 0.2:
        nom, g, pps = rng.choice(NON_SG)
        pp = rng.choice(pps)
        debut = rng.choice([[], [], ["encore", "un"] if g == "m" else ["encore", "une"],
                            [code(rng), ":"]])
        return debut + P(nom) + ["non", pp] + P(rng.choice(["", "", "à plusieurs reprises", "ce trimestre"])), [pp]
    sg, pl, g, pps = rng.choice(NON_N)
    pp = rng.choice(pps)
    if r < 0.35:
        ppa = accord_pp(pp, g, "s")
        return P(sg) + ["non", ppa], [ppa]
    ppa = accord_pp(pp, g, "p")
    k = rng.random()
    if k < 0.2:
        toks = [pl, "non", ppa]
    elif k < 0.45:
        toks = P(rng.choice(["plusieurs", "trop de", "encore des", "beaucoup de",
                             "de nombreux" if g == "m" else "de nombreuses", "quelques",
                             "encore trop de", "plusieurs fois des"])) + [pl, "non", ppa]
    elif k < 0.75:
        s = sujet_personne(rng)
        v = rng.choice([("avoir", "pres", ["encore", "des"]), ("accumuler", "pres", ["les"]),
                        ("avoir", "pres", ["trop", "de"]), ("avoir", "pc", ["des"])])
        t, _ = gv(verbe(v[0]), False, v[1], s, None)
        if v[0] == "avoir" and v[1] == "pc":
            t = t[:-1] + ["accumulé"]
        return envelopper(rng, s, t + v[2] + [pl, "non", ppa], [ppa], combo=False)
    else:
        toks = P(rng.choice(["on relève", "on déplore", "on compte", "je relève", "on note"])) + \
            P(rng.choice(["des", "plusieurs", "trop de", "encore des"])) + [pl, "non", ppa]
    toks += P(rng.choice(["", "", "", "ce trimestre", "depuis la rentrée", "cette période"]))
    return toks, [ppa]


AUCUN_N = [("effort", "m"), ("progrès", "m"), ("travail", "m"), ("retard", "m"),
           ("absence", "f"), ("oubli", "m"), ("bavardage", "m"), ("incident", "m"),
           ("problème de comportement", "m"), ("difficulté", "f"), ("participation", "f"),
           ("initiative", "f"), ("investissement", "m"), ("sanction", "f"),
           ("implication", "f"), ("amélioration", "f"), ("évolution", "f"),
           ("intérêt", "m"), ("motivation", "f"), ("travail personnel", "m"),
           ("devoir maison", "m"), ("souci", "m"), ("remarque", "f"),
           ("exclusion de cours", "f"), ("observation", "f")]


def g_aucun_sujet(rng):
    if rng.random() < 0.3:
        s = Sujet([], "3s", "m", "s", "")
        v, refl = spec(rng.choice(INTR_POS + INTR_NEG))
        toks, f = gv(v, refl, "pres", s, "")
        debut = rng.choice([["aucun", "élève"], ["aucun", "élève", "de", "ce", "groupe"],
                            ["aucune", "élève"], ["aucun", "élève", "de", "cette", "classe"]])
        return P(rng.choice(["", "", "Dans ce groupe ,", "En classe ,", "Pour l'instant ,"])) + \
            debut + toks + P(rng.choice(COMPL[:8])), [f]
    nom, g = rng.choice(AUCUN_N)
    tete = nom.split()[0]
    debut = P(rng.choice(["", "", "", "toujours", "encore"]))
    if not debut and rng.random() < 0.15:
        debut = [code(rng), ":"]
    fin = P(rng.choice(["", "ce trimestre", "depuis la rentrée", "en classe", "à l'oral",
                        "à signaler", "en cours", "depuis plusieurs semaines",
                        "pour le moment", "cette période"]))
    return debut + ["aucun" if g == "m" else "aucune"] + P(nom) + fin, [tete]


RIEN_PRED = [("est perdu", "perdu"), ("est joué", "joué"), ("est acquis", "acquis"),
             ("est encore perdu", "perdu"), ("est encore joué", "joué"),
             ("est définitivement perdu", "perdu"), ("est impossible", "impossible"),
             ("est figé", "figé"), ("est gagné d'avance", "gagné"),
             ("est encore décidé", "décidé"), ("a été rendu ce trimestre", "rendu"),
             ("a été rendu", "rendu"), ("a été appris", "appris"), ("a été révisé", "révisé"),
             ("est insurmontable", "insurmontable"), ("est irrémédiable", "irrémédiable"),
             ("est encore compromis", "compromis"),
             ("sera perdu", "perdu"), ("est définitif", "définitif")]
RIEN_V2 = [("justifie", ["ce comportement", "ces bavardages", "ces retards", "ces absences",
                         "cette attitude", "un tel relâchement", "ces oublis répétés",
                         "cette insolence"]),
           ("excuse", ["ce comportement", "ces retards", "cette attitude", "ces absences"]),
           ("remplace", ["un travail régulier", "l'entraînement", "la pratique",
                         "les révisions", "l'effort personnel"]),
           ("empêche", ["@ de progresser", "@ de réussir", "@ de rebondir"]),
           ("s'oppose", ["à sa réussite", "à ses progrès", "à la réussite de @"])]
PERSONNE_V = [("doute", ["de ses capacités", "de son sérieux", "de sa bonne volonté",
                         "des capacités de @", "du sérieux de @", "de son potentiel"]),
              ("conteste", ["son sérieux", "ses qualités", "son investissement",
                            "les qualités de @", "ses progrès"]),
              ("bavarde", ["dans ce groupe", "pendant les évaluations"]),
              ("ignore", ["ses efforts", "les efforts de @"])]


def remplir(txt, rng):
    return [code(rng) if x == "@" else x for x in txt.split()]


def g_rien_personne(rng):
    pref = P(rng.choice(["", "", "", "Courage ,", "Courage :", "Attention :",
                         "Le trimestre a été difficile , mais", "Les résultats sont fragiles , mais",
                         "Pour %s ," % code(rng), "Il faut persévérer :", "Rassurez-vous :",
                         "Rassure-toi :", "Il reste du travail , mais", "Pour l'instant ,"]))
    r = rng.random()
    if r < 0.5:
        pred, mot = rng.choice(RIEN_PRED)
        return pref + ["rien", "ne"] + pred.split() + P(rng.choice(["", "", "pour l'instant"])), [mot]
    if r < 0.75:
        v, compls = rng.choice(RIEN_V2)
        if v.startswith("s'"):
            return pref + ["rien", "ne", "se", v[2:]] + remplir(rng.choice(compls), rng), [v[2:]]
        return pref + ["rien", "ne", v] + remplir(rng.choice(compls), rng), [v]
    v, compls = rng.choice(PERSONNE_V)
    return pref + ["personne", "ne", v] + remplir(rng.choice(compls), rng), [v]


IMP_NEG = [("se décourager", "", "V"), ("se disperser", "", "V"), ("se relâcher", "", "V"),
           ("relâcher", "{ses} efforts", "V"), ("hésiter", "à participer", "V"),
           ("hésiter", "à poser des questions", "V"), ("hésiter", "à demander de l'aide", "V"),
           ("hésiter", "à {se} lancer à l'oral", "V"),
           ("hésiter", "à solliciter {ses} professeurs", "V"),
           ("hésiter", "à prendre la parole", "V"),
           ("négliger", "{son} travail personnel", "V"), ("négliger", "les révisions", "V"),
           ("oublier", "{son} matériel", "V"), ("oublier", "{ses} affaires", "V"),
           ("abandonner", "", "V"), ("renoncer", "", "V"),
           ("se contenter", "du minimum", "V"), ("se reposer", "sur {ses} acquis", "V"),
           ("se précipiter", "", "V"), ("sous-estimer", "{ses} capacités", "V"),
           ("bâcler", "{ses} devoirs", "V"), ("bavarder", "en classe", "V"),
           ("s'agiter", "", "V"), ("se démobiliser", "", "V"), ("s'éparpiller", "", "V"),
           ("se laisser", "distraire", "distraire"), ("se laisser", "décourager", "décourager"),
           ("se laisser", "déborder", "déborder"), ("craindre", "de {se} tromper", "V"),
           ("avoir", "peur de {se} tromper", "peur"), ("avoir", "peur de participer", "peur"),
           ("avoir", "peur de l'erreur", "peur"),
           ("baisser", "les bras", "V"), ("lâcher", "maintenant", "V"),
           ("se démotiver", "", "V"), ("se décourager", "face aux difficultés", "V")]
IMP_ETRE = parse_adj("timide découragé inquiet/inquiète impatient défaitiste pessimiste "
                     "négligent dispersé passif/passive")
IMP_AFF = [("persévérer", ""), ("continuer", "ainsi"), ("continuer", "{ses} efforts"),
           ("poursuivre", "{ses} efforts"), ("s'accrocher", ""), ("se concentrer", "davantage"),
           ("s'investir", "davantage"), ("garder", "confiance"), ("travailler", "régulièrement"),
           ("oser", "prendre la parole"), ("soigner", "{sa} présentation"),
           ("réviser", "régulièrement {ses} leçons"), ("participer", "davantage"),
           ("s'appuyer", "sur {ses} réussites"), ("se mettre", "au travail"),
           ("se ressaisir", ""), ("approfondir", "{ses} connaissances"),
           ("maintenir", "{ses} efforts"), ("rester", "concentré"), ("rester", "motivé"),
           ("prendre", "le temps de relire {ses} copies"), ("relire", "{ses} copies"),
           ("s'organiser", "mieux"), ("tenir", "bon")]
IMP_QUEUES = [[], [], [], [",", "les", "progrès", "viendront"], [",", "le", "travail", "finira", "par", "payer"],
              [",", "c'est", "en", "bonne", "voie"], [",", "la", "réussite", "est", "à", "portée"]]


def g_imperatif(neg):
    def f(rng):
        s = sujet_tv(rng)
        p = s.pers
        queue = list(rng.choice(IMP_QUEUES))
        if neg:
            if rng.random() < 0.12:
                a = rng.choice(IMP_ETRE)
                af = adj(a, s.g, "s")
                return ["ne", ETRE["imp"][p], "pas", af] + queue + ["."], [af]
            vs, tail, mot = rng.choice(IMP_NEG)
            v, refl = spec(vs)
            fi = v["imp"][p]
            toks = ["ne"] + ([REFL[p]] if refl else []) + [fi, "pas"] + rendre_tpl(tail, p)
            return toks + queue + ["."], [fi if mot == "V" else mot]
        vs, tail = rng.choice(IMP_AFF)
        v, refl = spec(vs)
        fi = v["imp"][p]
        if refl:
            fi = fi + ("-toi" if p == "2s" else "-vous")
        t = rendre_tpl(tail, p)
        if vs == "rester":
            t = [adj((t[0], t[0] + "e"), s.g, "s")]
        return [fi] + t + queue + [rng.choice([".", "!"])], []
    return f


def g_il_faut(neg):
    def f(rng):
        temps = rng.choice(["faut", "faut", "faudra", "faudrait"])
        if neg:
            part = rng.choice(["pas", "pas", "plus", "jamais"])
            if rng.random() < 0.2:
                return ["il", "ne", temps, "pas", "hésiter", "à"] + rendre_tpl(rng.choice(HESITER_A), "3s"), ["hésiter"]
            tpl, mot = rng.choice(INF_NEG)
            return P(rng.choice(["", "", "", "Pour progresser ,", "Désormais ,", "Attention :"])) + \
                ["il", "ne", temps, part] + rendre_tpl(tpl, "3s"), [mot]
        tpl, _ = rng.choice(INF_POS)
        return P(rng.choice(["", "", "Pour progresser ,", "Désormais ,"])) + ["il", temps] + rendre_tpl(tpl, "3s"), []
    return f


def g_infneg_imp(rng):
    cadre = rng.choice(INF_FRAMES_IMP)
    tpl, mot = rng.choice(INF_NEG)
    return P(cadre) + ["ne", rng.choice(["pas", "pas", "plus", "jamais"])] + rendre_tpl(tpl, "3s"), [mot]


def g_infneg(rng):
    if rng.random() < 0.35:
        return g_infneg_imp(rng)
    s = sujet_personne(rng)
    toks, nies = cl_infneg(rng, s, "neg")
    return envelopper(rng, s, toks, nies)


def g_modal(rng):
    if rng.random() < 0.3:
        return g_il_faut(True)(rng)
    s = sujet_personne(rng)
    toks, nies = cl_modal(rng, s, "neg")
    return envelopper(rng, s, toks, nies)


QUE_INF = ["progresser", "réussir", "{se} améliorer", "gagner en assurance",
           "en tirer profit", "{se} réjouir de ces résultats", "réussir l'an prochain",
           "consolider ces bons résultats", "progresser encore"]


def g_ne_que(rng):
    r = rng.random()
    pref = P(rng.choice(["", "", "", "Bravo ,", "Très bon trimestre :", "Belle progression :",
                         "Félicitations :", "Bon trimestre :"]))
    if r < 0.3:
        k = rng.random()
        verbe_ = rng.choice(["encourager", "féliciter", "inviter"])
        suite = {"encourager": ["", "à continuer", "à poursuivre dans cette voie",
                                "à persévérer", "à garder ce cap"],
                 "féliciter": ["", "pour ce trimestre", "pour ces progrès"],
                 "inviter": ["à continuer ainsi", "à poursuivre ces efforts"]}[verbe_]
        if k < 0.35:
            obj = [rng.choice(["te", "vous", "le", "la"]), verbe_]
        else:
            obj = [verbe_, code(rng)]
        return pref + ["je", "ne", "peux", "que"] + obj + P(rng.choice(suite)), []
    if r < 0.5:
        fin = rng.choice([["se", "réjouir", "de", "ces", "progrès"], ["saluer", "ces", "efforts"],
                          ["féliciter", code(rng)], ["souligner", "le", "sérieux", "de", code(rng)],
                          ["apprécier", "son", "investissement"], ["encourager", code(rng), "à", "continuer"],
                          ["saluer", "le", "travail", "de", code(rng)], ["se", "féliciter", "de", "ce", "trimestre"]])
        return pref + ["on", "ne", "peut", "que"] + fin, []
    if r < 0.75:
        s = sujet_personne(rng)
        toks, _ = gv(POUVOIR, False, rng.choice(["pres", "pres", "fut"]), s, "")
        return envelopper(rng, s, toks + ["que"] + rendre_tpl(rng.choice(QUE_INF), s.pers), [], combo=False)
    if r < 0.88:
        sujet, n = rng.choice([(["ces", "efforts"], "p"), (["ce", "travail"], "s"),
                               (["cette", "régularité"], "s"), (["cette", "attitude"], "s"),
                               (["ce", "sérieux"], "s"), (["ces", "progrès"], "p"),
                               (["cela"], "s"), (["cet", "investissement"], "s")])
        v = "peut" if n == "s" else "peuvent"
        fin = rng.choice([["porter", "ses" if n == "s" else "leurs", "fruits"],
                          ["être", "bénéfique" + ("s" if n == "p" else "")],
                          ["payer"]])
        return pref + sujet + ["ne", v, "que"] + fin, []
    s = sujet_personne(rng)
    if rng.random() < 0.5:
        toks, _ = gv(AVOIR, False, "pres", s, "")
        fin = rng.choice([["continuer", "ainsi"], ["poursuivre", "dans", "cette", "voie"],
                          ["maintenir"] + rendre_tpl("{ses} efforts", s.pers)])
        return envelopper(rng, s, toks + ["que", "à"] + fin, [], combo=False)
    return pref + ["il", "ne", "reste", "que", "à"] + rng.choice(
        [["confirmer", "ces", "progrès"], ["poursuivre", "dans", "cette", "voie"],
         ["transformer", "l'essai"], ["confirmer", "au", "prochain", "trimestre"]]), []


def g_piege(rng):
    k = rng.randrange(11)
    s = sujet_personne(rng)
    vpos = lambda: spec(rng.choice(INTR_POS))
    if k == 0:
        v, refl = vpos()
        t, _ = gv(v, refl, "pres", s, None)
        return s.toks + t + ["pas", "à", "pas"], []
    if k == 1:
        v, refl = spec(rng.choice(["progresser", "s'affirmer", "s'améliorer", "s'épanouir",
                                   "s'investir", "se concentrer", "avancer", "s'intégrer"]))
        t, _ = gv(v, refl, rng.choice(["pres", "pc"]), s, None)
        return ["peu", "à", "peu", ","] + s.toks + t, []
    if k == 2:
        t, _ = gv(verbe("prendre"), False, rng.choice(["pres", "pc"]), s, None)
        return s.toks + t + P(rng.choice(["confiance", "de l'assurance", "de l'aisance"])) + ["peu", "à", "peu"], []
    if k == 3:
        v, refl = spec(rng.choice(INTR_POS + INTR_NEG))
        t, _ = gv(v, refl, "pres", s, None)
        return s.toks + t + ["sans", "cesse"], []
    if k == 4:
        a1, a2 = rng.sample(ADJ_PERS_POS, 2)
        t, _ = gv(ETRE, False, "pres", s, None)
        return ["non", "seulement"] + s.toks + t + [adj(a1, s.g, s.n), ",", "mais"] + [s.pron] + t + \
            ["aussi", adj(a2, s.g, s.n)], []
    if k == 5:
        a1, a2 = rng.sample(ADJ_PERS_POS, 2)
        t, _ = gv(ETRE, False, "pres", s, None)
        return s.toks + t + ["non", "seulement", adj(a1, s.g, s.n), "mais", "aussi", adj(a2, s.g, s.n)], []
    if k == 6:
        t, _ = gv(FAIRE, False, "pc", s, None)
        return s.toks + t + ["pas", "mal", "de", rng.choice(["progrès", "efforts"])] + \
            P(rng.choice(["", "ce trimestre", "en " + rng.choice(MATIERES)])), []
    if k == 7:
        if rng.random() < 0.5:
            t, _ = gv(ETRE, False, "pres", s, None)
            return s.toks + t + ["plus", adj(rng.choice(ADJ_PERS_POS), s.g, s.n), "que", "jamais"], []
        v, refl = vpos()
        t, _ = gv(v, refl, "pres", s, None)
        return s.toks + t + ["plus", "que", "jamais"], []
    if k == 8:
        v1, r1 = vpos()
        v2, r2 = spec(rng.choice(["progresser", "réussir", "s'améliorer", "avancer", "s'épanouir"]))
        t1, _ = gv(v1, r1, "pres", s, None)
        t2, _ = gv(v2, r2, "pres", s, None)
        return ["plus"] + s.toks + t1 + [",", "plus"] + [s.pron] + t2, []
    if k == 9:
        if rng.random() < 0.5:
            t, _ = gv(ETRE, False, "pres", s, None)
            return s.toks + t + ["de", "plus", "en", "plus", adj(rng.choice(ADJ_PERS_POS), s.g, s.n)], []
        v, refl = vpos()
        t, _ = gv(v, refl, "pres", s, None)
        return s.toks + t + ["de", "plus", "en", "plus"], []
    a = rng.choice(ADJ_PERS_NEG)
    v, refl = vpos()
    t, _ = gv(v, refl, "pres", s, None)
    return ["bien", "que", adj(a, s.g, s.n), ","] + s.toks + t + P(rng.choice(["", "volontiers", "régulièrement"])), []


def g_affirmation(rng):
    r = rng.random()
    if r < 0.5:
        s = sujet_chose(rng) if rng.random() < 0.25 else sujet_personne(rng)
        toks, _ = cl_aff(rng, s)
        if rng.random() < 0.2:
            t2, _ = cl_aff(rng, s)
            toks = toks + ["et"] + [s.pron] + t2
        return envelopper(rng, s, toks, [], combo=False)
    if r < 0.56:
        s = sujet_personne(rng)
        v, refl = spec(rng.choice(FUT_OK))
        toks, _ = gv(v, refl, "fut", s, None, P(rng.choice(["", "", "encore", "davantage"])))
        return P(rng.choice(PREF_FUT_AFF)) + s.toks + toks, []
    if r < 0.64:
        return g_imperatif(False)(rng)
    if r < 0.7:
        return g_il_faut(False)(rng)
    if r < 0.78:
        s = sujet_personne(rng)
        cl = rng.choice([cl_modal, cl_infneg, cl_nini, cl_sans_nom])
        toks, _ = cl(rng, s, None)
        return envelopper(rng, s, toks, [], combo=False)
    if r < 0.84:
        cadre = rng.choice(INF_FRAMES_IMP)
        tpl, _ = rng.choice(INF_POS)
        return P(cadre) + rendre_tpl(tpl, "3s"), []
    if r < 0.92:
        nom, g, n, grp = rng.choice([("travail", "m", "s", "gen"), ("résultats", "m", "p", "gen"),
                                     ("trimestre", "m", "s", "gen"), ("attitude", "f", "s", "att"),
                                     ("participation", "f", "s", "gen"), ("ensemble", "m", "s", "gen"),
                                     ("bilan", "m", "s", "gen"), ("copies", "f", "p", "tenue"),
                                     ("comportement", "m", "s", "att"), ("élève", rng.choice("mf"), "s", "pers")])
        if grp == "pers":
            a = rng.choice(ADJ_PERS_POS + ADJ_PERS_NEG)
        else:
            s = Sujet([], "3s", g, n, "", True, grp)
            a = rng.choice(adjs_pour(s, rng.random() < 0.7))
        adv = rng.choice(["", "", "très", "assez", "plutôt", "globalement"])
        if a[0] in ABSOLUS:
            adv = ""
        debut = [code(rng), ":"] if rng.random() < 0.2 else []
        return debut + P(nom) + P(adv) + [adj(a, g, n)], []
    sg, pl, g, pps = rng.choice(NON_N)
    ppa = accord_pp(rng.choice(pps), g, "p")
    return [pl, rng.choice(["bien", "toujours", "régulièrement", "systématiquement"]), ppa], []


# ---------------------------------------------------------------------------
# Quotas
# ---------------------------------------------------------------------------
QUOTAS = [
    ("ne_pas", 800, g_ne("pas")),
    ("ne_plus", 300, g_ne("plus")),
    ("ne_jamais", 300, g_ne("jamais")),
    ("ne_guere", 220, g_ne("guère")),
    ("ne_point", 150, g_ne("point")),
    ("ne_rien", 250, g_clause(cl_rien, "rien")),
    ("ne_aucun", 350, g_clause(cl_light, "aucun")),
    ("ne_pas_de", 400, g_clause(cl_light, "pas_de")),
    ("ne_ni_ni", 300, g_clause(cl_nini, "ni", chose=0.15)),
    ("sans_inf", 300, g_clause(cl_sans_inf, "sans")),
    ("sans_nom", 300, None),
    ("manque_de", 350, g_manque),
    ("ne_manque_pas", 120, g_ne_manque_pas),
    ("peu_adj", 300, g_peu_adj),
    ("verbe_peu", 250, g_clause(cl_intr, "peu")),
    ("non_participe", 250, g_non_participe),
    ("aucun_sujet", 180, g_aucun_sujet),
    ("rien_personne_ne", 150, g_rien_personne),
    ("imperatif_neg", 250, g_imperatif(True)),
    ("modal_neg", 300, g_modal),
    ("infinitif_neg", 250, g_infneg),
    ("affirmation", 3300, g_affirmation),
    ("affirmation_un_peu", 200, g_un_peu),
    ("affirmation_ne_que", 150, g_ne_que),
    ("affirmation_piege", 280, g_piege),
]


def g_sans_nom(rng):
    if rng.random() < 0.18:
        det, nom = rng.choice(SANS_NOMINAL)
        noms = SANS_GROUPES[0][1] + SANS_GROUPES[1][1]
        n1 = rng.choice(noms)
        return [det] + P(nom) + ["sans", n1] + P(rng.choice(["", "", "ce trimestre"])), [n1]
    s = sujet_personne(rng)
    toks, nies = cl_sans_nom(rng, s, "sans")
    return envelopper(rng, s, toks, nies)


QUOTAS = [(c, n, g_sans_nom if f is None else f) for c, n, f in QUOTAS]


# ---------------------------------------------------------------------------
# Vérifications
# ---------------------------------------------------------------------------
INTERDITS = ["ne", "n", "pas", "de", "d", "se", "s", "plus", "jamais", "guère", "point",
             "rien", "aucun", "aucune", "personne", "ni", "sans", "non", "peu",
             "être", "est", "sont", "été", "a", "ont", "avoir", "eu", "faire", "fait", "fais",
             "font", "faites", "falloir", "faut", "doit", "pouvoir", "peut",
             "savoir", "sait", "laisser", "laisse", "aller", "va", "vouloir", "veut",
             "assez", "toujours", "très", "encore", "suffisamment", "vraiment"]


def compter_vocabulaire():
    verbes = []
    for x in INTR_POS + INTR_NEG + [t for t, _ in TRANS] + [l for l, _ in LIGHT] + RIEN_V + \
            [v for v, _, _ in IMP_NEG] + [v for v, _ in IMP_AFF] + SANS_MAIN:
        x = x[3:] if x.startswith("se ") else (x[2:] if x.startswith("s'") else x)
        if x not in verbes and x not in ("être", "avoir", "faire", "laisser"):
            verbes.append(x)
    adjs = []
    for lst in (ADJ_PERS_POS, ADJ_PERS_NEG, ADJ_GEN_POS, ADJ_GEN_NEG, ADJ_TENUE_POS,
                ADJ_TENUE_NEG, ADJ_ATT_POS, ADJ_ATT_NEG, IMP_ETRE):
        for ms, _ in lst:
            if ms not in adjs:
                adjs.append(ms)
    noms = []

    def aj(w):
        w = w.split()[0]
        if w not in noms:
            noms.append(w)
    for q, _ in QUAL:
        aj(q)
    for _, objs in TRANS:
        for o in objs:
            aj(o[1])
    for _, ns in LIGHT:
        for sg, _, _ in ns:
            aj(sg)
    for sg, _, _, _ in NON_N:
        aj(sg)
    for sg, _, _ in NON_SG:
        aj(sg)
    for n, _ in AUCUN_N:
        aj(n)
    for n in NE_MANQUE_PAS:
        aj(n)
    for t, _, _, _ in CHOSES:
        aj(t[1])
    for grp in SANS_GROUPES:
        for n in grp[1]:
            aj(n)
    return len(verbes), len(adjs), len(noms)


def verifier(chemin, n_attendu):
    with open(chemin, encoding="utf-8") as fh:
        data = json.load(fh)  # JSON invalide -> exception
    assert isinstance(data, list) and len(data) == n_attendu, "nombre d'entrées"
    vus = set()
    erreurs = []
    for e in data:
        ph, nies = e["phrase"], e["nies"]
        if ph in vus:
            erreurs.append("doublon : " + ph)
        vus.add(ph)
        toks = mots(ph)
        for w in nies:
            if w != w.lower():
                erreurs.append("majuscule dans nies : %s | %s" % (w, ph))
            if w.lower() not in toks:
                erreurs.append("mot absent : %s | %s" % (w, ph))
            if w in INTERDITS:
                erreurs.append("mot interdit : %s | %s" % (w, ph))
        if e["cat"].startswith("affirmation") and nies:
            erreurs.append("affirmation avec nies : " + ph)
        if not e["cat"].startswith("affirmation") and not nies:
            erreurs.append("négation sans nies : " + ph)
        if "  " in ph or " ," in ph or " ." in ph:
            erreurs.append("espaces : " + ph)
    aff = sum(1 for e in data if e["cat"].startswith("affirmation"))
    if aff < 0.35 * len(data):
        erreurs.append("trop peu d'affirmations : %d" % aff)
    nv, na, nn = compter_vocabulaire()
    if nv < 150 or na < 120 or nn < 150:
        erreurs.append("vocabulaire insuffisant : %d verbes, %d adjectifs, %d noms" % (nv, na, nn))
    if erreurs:
        for x in erreurs[:30]:
            print("ERREUR", x, file=sys.stderr)
        sys.exit("vérification échouée (%d erreurs)" % len(erreurs))
    return aff, (nv, na, nn)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : python -I gen_grammaire.py <sortie.json>")
    sortie = sys.argv[1]
    rng = random.Random(GRAINE)
    vus = set()
    res = []
    compte = {}
    for cat, n, fn in QUOTAS:
        k = essais = 0
        while k < n and essais < n * 80:
            essais += 1
            toks, nies = fn(rng)
            ph = finaliser(toks)
            if ph in vus:
                continue
            vus.add(ph)
            res.append({"phrase": ph, "nies": list(dict.fromkeys(nies)), "cat": cat})
            k += 1
        compte[cat] = k
    # complément éventuel jusqu'à la cible
    bouche = [("affirmation", g_affirmation), ("ne_pas", g_ne("pas"))]
    i = 0
    while len(res) < CIBLE:
        cat, fn = bouche[i % 2]
        i += 1
        toks, nies = fn(rng)
        ph = finaliser(toks)
        if ph in vus:
            continue
        vus.add(ph)
        res.append({"phrase": ph, "nies": list(dict.fromkeys(nies)), "cat": cat})
        compte[cat] += 1
    rng.shuffle(res)
    with open(sortie, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("[\n")
        fh.write(",\n".join(json.dumps(e, ensure_ascii=False) for e in res))
        fh.write("\n]\n")
    aff, voc = verifier(sortie, len(res))
    print("%d phrases (%d affirmations, %.1f %%) ; vocabulaire : %d verbes, %d adjectifs, %d noms"
          % (len(res), aff, 100.0 * aff / len(res), voc[0], voc[1], voc[2]))
    for cat, _, _ in QUOTAS:
        print("  %-20s %5d" % (cat, compte[cat]))


if __name__ == "__main__":
    main()
