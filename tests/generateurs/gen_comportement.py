#!/usr/bin/env python3
"""Jeu de TEST (évaluation finale seulement) : négations et attentes dans des
appréciations centrées sur le comportement, l'attitude, l'organisation et la
motivation (avis du conseil de classe, du CPE, encouragements, mises en garde).

Usage : python -I tests/generateurs-test/test_comportement.py sortie.json
Écrit exactement 2 500 phrases distinctes, déterministes (graine fixe).
Chaque objet : {"phrase", "nies", "attendus", "cat"}.
Écrit indépendamment des détecteurs et des autres jeux (aucun fichier lu).
"""
import json
import random
import re
import sys

GRAINE = 4122026
R = random.Random(GRAINE)
TOTAL = 2500
QUOTAS = {"attente": 700, "negation": 650, "negation+attente": 100,
          "piege": 650, "neutre": 400}

VOY = "aeiouyàâäéèêëîïôöûùüh"
INTERDITS = set("""faut faudra faudrait falloir doit dois devez devra devras devrez
devrait devrais devriez devoir peut peux pouvez pourra pourras pourrez pouvoir sait
sais savez savoir laisse laisser laissez fait fais faites faire va vas allez aller
veut veux voulez vouloir être est es êtes sois soyez soit avoir a as avez plus
davantage mieux assez très toujours encore beaucoup aucun aucune rien personne pas
ne ni peu sans jamais guère que""".split())


def el(court, suivant):
    """« ne » + « est » -> « n'est » ; « de » + « rigueur » -> « de rigueur »."""
    if suivant[0].lower() in VOY:
        return court[:-1] + "'" + suivant
    return court + " " + suivant


def ne(x):
    return el("ne", x)


def de(x):
    return el("de", x)


# ---------------------------------------------------------------- personnes
def personne():
    k = R.choice(["il", "elle", "code", "code", "tu", "tu", "vous", "vous"])
    g = "f" if k == "elle" else "m" if k == "il" else R.choice("mf")
    i = 0 if k in ("il", "elle", "code") else 1 if k == "tu" else 2
    pron = [("il" if g == "m" else "elle"), "tu", "vous"][i]
    return {"k": k, "g": g, "i": i, "code": "E%d" % R.randint(1, 400), "pron": pron}


def S(P, second=False):
    return P["code"] if P["k"] == "code" and not second else P["pron"]


def poss(P, genre, nom):
    i = P["i"]
    if genre == "pl":
        d = ["ses", "tes", "vos"][i]
    elif genre == "m" or nom[0] in VOY:
        d = ["son", "ton", "votre"][i]
    else:
        d = ["sa", "ta", "votre"][i]
    return d + " " + nom


def part(P):
    return ["de sa part", "de ta part", "de votre part"][P["i"]]


def obj(P, verbe):
    return el(["le" if P["g"] == "m" else "la", "te", "vous"][P["i"]], verbe) \
        if P["i"] < 2 else "vous " + verbe


TABLE = {
    "être": ("est", "es", "êtes"), "avoir": ("a", "as", "avez"),
    "devoir": ("doit", "dois", "devez"), "devra": ("devra", "devras", "devrez"),
    "devrait": ("devrait", "devrais", "devriez"),
    "gagnerait": ("gagnerait", "gagnerais", "gagneriez"),
    "faire": ("fait", "fais", "faites"), "fournir": ("fournit", "fournis", "fournissez"),
    "rendre": ("rend", "rends", "rendez"), "investir": ("investit", "investis", "investissez"),
    "pouvoir": ("peut", "peux", "pouvez"), "pourra": ("pourra", "pourras", "pourrez"),
    "réussira": ("réussira", "réussiras", "réussirez"),
    "intervenir": ("intervient", "interviens", "intervenez"),
    "prendre": ("prend", "prends", "prenez"), "agir": ("agit", "agis", "agissez"),
    "réfléchir": ("réfléchit", "réfléchis", "réfléchissez"),
    "tenir": ("tient", "tiens", "tenez"), "venir": ("vient", "viens", "venez"),
}


def V(P, inf):
    if inf in TABLE:
        return TABLE[inf][P["i"]]
    s = inf[:-2]
    return (s + "e", s + "es", s + "ez")[P["i"]]


def refl(P, forme):
    r = ["se", "te", "vous"][P["i"]]
    return "vous " + forme if r == "vous" else el(r, forme)


def refl_imp(P, forme):
    """Pronom réfléchi devant un impératif nié ou un subjonctif."""
    return refl(P, forme)


def imp(P, inf):
    """Impératif (tu, vous) ou subjonctif (3e personne : on ajoute « qu'il »)."""
    spec = {"être": ("soit", "sois", "soyez"), "poursuivre": ("poursuive", "poursuis", "poursuivez"),
            "essayer": ("essaie", "essaie", "essayez")}
    if inf in spec:
        return spec[inf][P["i"]]
    s = inf[:-2]
    return (s + "e", s + "e", s + "ez")[P["i"]]


def qu(P, texte):
    """Préfixe « qu'il / qu'elle » pour la 3e personne d'un ordre."""
    return ("qu'" + P["pron"] + " " + texte) if P["i"] == 0 else texte


def A(P, a):
    return a[0] if P["g"] == "m" else a[1]


# ---------------------------------------------------------------- lexique
ADJ = [("attentif", "attentive"), ("concentré", "concentrée"), ("investi", "investie"),
       ("ponctuel", "ponctuelle"), ("organisé", "organisée"), ("motivé", "motivée"),
       ("sérieux", "sérieuse"), ("appliqué", "appliquée"), ("respectueux", "respectueuse"),
       ("persévérant", "persévérante"), ("assidu", "assidue"), ("rigoureux", "rigoureuse"),
       ("soigneux", "soigneuse"), ("impliqué", "impliquée"), ("régulier", "régulière"),
       ("autonome", "autonome"), ("calme", "calme"), ("poli", "polie"),
       ("studieux", "studieuse"), ("méthodique", "méthodique"), ("volontaire", "volontaire"),
       ("patient", "patiente"), ("confiant", "confiante"), ("actif", "active"),
       ("discret", "discrète"), ("posé", "posée"), ("réactif", "réactive"),
       ("disponible", "disponible"), ("courtois", "courtoise"), ("énergique", "énergique")]
# adjectifs qui ne servent qu'aux phrases sans étiquette
ADJ_POS = [("agréable", "agréable"), ("dynamique", "dynamique"), ("souriant", "souriante"),
           ("curieux", "curieuse"), ("enthousiaste", "enthousiaste"), ("bienveillant", "bienveillante")]

NOMS = [("attention", "f"), ("concentration", "f"), ("rigueur", "f"), ("implication", "f"),
        ("méthode", "f"), ("organisation", "f"), ("autonomie", "f"), ("régularité", "f"),
        ("ponctualité", "f"), ("persévérance", "f"), ("motivation", "f"), ("assiduité", "f"),
        ("maturité", "f"), ("soin", "m"), ("investissement", "m"), ("intérêt", "m"),
        ("enthousiasme", "m"), ("engagement", "m"), ("curiosité", "f"), ("discipline", "f"),
        ("application", "f"), ("discrétion", "f"), ("écoute", "f"), ("ténacité", "f"),
        ("volonté", "f"), ("constance", "f"), ("vigilance", "f"), ("ardeur", "f"),
        ("entrain", "m"), ("calme", "m")]
NOMS_GAGNER = ["autonomie", "maturité", "confiance", "rigueur", "régularité", "assurance",
               "méthode", "efficacité", "concentration", "organisation", "aisance",
               "sérénité", "ponctualité", "persévérance", "précision"]
NOMS_AMELIORER = [("organisation", "f"), ("ponctualité", "f"), ("attitude", "f"),
                  ("comportement", "m"), ("assiduité", "f"), ("participation", "f"),
                  ("écoute", "f"), ("tenue", "f"), ("gestion du temps", "f"),
                  ("préparation", "f"), ("posture", "f"), ("investissement", "m"),
                  ("concentration", "f"), ("régularité", "f"), ("communication", "f")]

OUVERTURES = ["Avis du conseil de classe :", "Mise en garde :", "Comportement :",
              "Vie scolaire :", "Bilan du CPE :", "Attitude en classe :", "Orientation :",
              "Trimestre contrasté.", "Bilan mitigé.", "Bon trimestre dans l'ensemble.",
              "Lettre d'encouragement :", "Encouragements du conseil.",
              "Conseil de classe du deuxième trimestre :", "Remarque de la vie scolaire :",
              "Premier trimestre.", "Ensemble satisfaisant.", "Troisième trimestre :",
              "Observation du professeur principal :", "Message du CPE :",
              "Synthèse de l'équipe pédagogique :", "Attention.", "Trimestre irrégulier.",
              "Avertissement comportement :", "Point d'étape :", "Appréciation générale :",
              "Travail en groupe :", "Autonomie et organisation :", "Ponctualité :"]
FINS = ["Bon courage pour la suite.", "Le conseil de classe l'encourage.",
        "Bonne continuation.", "Les résultats sont encourageants.",
        "Le projet d'orientation se précise.", "Un entretien avec la famille est prévu.",
        "Le CPE reste disponible.", "Rendez-vous au prochain trimestre.",
        "Les bases sont solides.", "Courage !", "Le potentiel est réel.",
        "Une rencontre avec les parents est souhaitée.", "La famille sera informée.",
        "Avis favorable pour la seconde générale.", "Le stage en entreprise s'est bien passé.",
        "Un contrat de suivi est mis en place.", "Le tuteur suivra la situation.",
        "La moyenne générale reste correcte.", "Les capacités sont là.",
        "Le conseil compte sur un sursaut.", "Bravo pour le travail en sciences."]


def fautes(texte):
    """Une faute de frappe dans un mot long d'un texte sans étiquette."""
    mots = texte.split(" ")
    idx = [k for k, m in enumerate(mots) if len(m) >= 6 and m.isalpha()]
    if not idx:
        return texte
    k = R.choice(idx)
    m = mots[k]
    j = R.randrange(1, len(m) - 2)
    op = R.randrange(3)
    if op == 0:
        m = m[:j] + m[j + 1] + m[j] + m[j + 2:]
    elif op == 1:
        m = m[:j] + m[j] + m[j:]
    else:
        m = m[:j] + m[j + 1:]
    mots[k] = m
    return " ".join(mots)


# ---------------------------------------------------------------- négations
def n_adj(P, s):
    a = A(P, R.choice(ADJ))
    mod = R.choice(["pas", "pas assez", "jamais", "guère", "pas du tout", "pas vraiment"])
    compl = R.choice(["", "", " en classe", " pendant les cours", " en travail de groupe",
                      " ce trimestre", " face aux consignes"])
    return f"{s} {ne(V(P, 'être'))} {mod} {a}{compl}", [a], []


def n_aucun(P, s):
    nom, g = R.choice(NOMS)
    au = "aucun" if g == "m" else "aucune"
    compl = R.choice(["", " en classe", " pour la matière", " pour le travail demandé",
                      " ce trimestre", " lors des activités"])
    if R.random() < 0.5:
        v = R.choice(["montrer", "manifester", "témoigner"])
        coeur = f"{V(P, v)} {au} {nom}" if v != "témoigner" else f"{V(P, v)} d'{au} {nom}"
    else:
        coeur = f"{V(P, 'faire')} preuve d'{au} {nom}"
    return f"{s} {ne(coeur)}{compl}", [nom], []


def n_efforts(P, s):
    cas = [("faire", "pas d'efforts", "efforts"), ("faire", "aucun effort", "effort"),
           ("faire", "pas assez d'efforts", "efforts"), ("fournir", "aucun effort", "effort"),
           ("fournir", "pas assez d'efforts", "efforts"), ("poser", "jamais de questions", "questions"),
           ("poser", "pas assez de questions", "questions"), ("poser", "aucune question", "question"),
           ("prendre", "aucune initiative", "initiative"), ("prendre", "jamais de notes", "notes"),
           ("prendre", "pas de notes", "notes"), ("apporter", "aucune réponse", "réponse"),
           ("proposer", "jamais d'idées", "idées"), ("rendre", "aucun devoir", "devoir")]
    v, reste, lab = R.choice(cas)
    compl = R.choice(["", "", " en classe", " ce trimestre", " malgré les rappels", " à l'oral"])
    return f"{s} {ne(V(P, v))} {reste}{compl}", [lab], []


def n_manque(P, s):
    nom, _ = R.choice(NOMS)
    adv = R.choice(["", "", "cruellement ", "visiblement ", "nettement ", "toujours "])
    compl = R.choice(["", "", " en classe", " dans son travail" if P["i"] == 0 else "",
                      " face aux difficultés", " ce trimestre"])
    return f"{s} {V(P, 'manquer')} {adv}{de(nom)}{compl}", [nom], []


def n_nini(P, s):
    (n1, _), (n2, _) = R.sample(NOMS, 2)
    if R.random() < 0.5:
        t = f"{s} {ne(V(P, 'montrer'))} ni {n1} ni {n2}"
    else:
        t = f"{s} {ne(V(P, 'faire'))} preuve ni {de(n1)} ni {de(n2)}"
    return t, [n1, n2], []


VERBES_NEG = [("participer", False, lambda P: "à l'oral"), ("participer", False, lambda P: "en classe"),
              ("écouter", False, lambda P: "les consignes"),
              ("respecter", False, lambda P: "le règlement intérieur"),
              ("respecter", False, lambda P: "les horaires"),
              ("apporter", False, lambda P: poss(P, "m", "matériel")),
              ("rendre", False, lambda P: poss(P, "pl", "devoirs") + " à temps"),
              ("investir", True, lambda P: "en classe"),
              ("impliquer", True, lambda P: "dans les travaux de groupe"),
              ("concentrer", True, lambda P: "en cours"),
              ("réviser", False, lambda P: poss(P, "pl", "leçons")),
              ("travailler", False, lambda P: "à la maison"),
              ("bavarder", False, lambda P: "en classe"),
              ("écouter", False, lambda P: poss(P, "pl", "camarades")),
              ("tenir", False, lambda P: poss(P, "m", "agenda") + " à jour"),
              ("préparer", False, lambda P: poss(P, "pl", "contrôles")),
              ("relire", False, lambda P: poss(P, "pl", "copies")),
              ("soigner", False, lambda P: poss(P, "f", "présentation")),
              ("lever", False, lambda P: "la main avant de parler"),
              ("organiser", True, lambda P: "pour les évaluations"),
              ("appliquer", True, lambda P: "dans les exercices")]
TABLE["relire"] = ("relit", "relis", "relisez")


def n_verbe(P, s):
    inf, r, compl = R.choice(VERBES_NEG)
    f = V(P, inf)
    coeur = refl(P, f) if r else f
    mod = R.choice(["pas", "jamais", "guère", "pas assez", "plus", "pas toujours"])
    if mod == "pas toujours":
        mod = "pas"
    return f"{s} {ne(coeur)} {mod} {compl(P)}", [f], []


def n_nini_verbe(P, s):
    cas = [("travailler", "ni en classe ni à la maison"), ("participer", "ni à l'oral ni à l'écrit"),
           ("travailler", "ni seul ni en groupe"), ("écouter", "ni les consignes ni les conseils"),
           ("respecter", "ni les horaires ni le matériel")]
    inf, reste = R.choice(cas)
    f = V(P, inf)
    return f"{s} {ne(f)} {reste}", [f], []


def n_sans(P, s):
    cas = [
        (lambda: f"{s} {V(P, 'travailler')} vite", [("sans soin", "soin"), ("sans méthode", "méthode"),
                                                     ("sans " + refl_inf(P, "relire"), "relire")]),
        (lambda: f"{s} {V(P, 'rendre')} {poss(P, 'pl', 'devoirs')}", [("sans soin", "soin"),
                                                                     ("sans " + refl_inf(P, "relire"), "relire")]),
        (lambda: f"{s} {V(P, 'intervenir')} souvent", [("sans lever la main", "lever"),
                                                      ("sans réfléchir", "réfléchir")]),
        (lambda: f"{s} {V(P, 'bavarder')} en classe", [("sans " + refl_inf(P, "soucier") + " des autres", "soucier"),
                                                      ("sans écouter les consignes", "écouter")]),
        (lambda: f"{s} {V(P, 'arriver')} en cours", [("sans le matériel demandé", "matériel"),
                                                    ("sans excuse valable", "excuse")]),
        (lambda: f"{s} {V(P, 'assister')} aux cours", [("sans prendre de notes", "notes"),
                                                      ("sans jamais participer", "participer")]),
        (lambda: f"{s} {V(P, 'travailler')} avec sérieux", [("sans " + refl_inf(P, "laisser") + " distraire", "distraire")]),
        (lambda: f"{s} {V(P, 'passer')} les heures d'étude", [("sans rien faire", None),
                                                              ("sans ouvrir un livre", "ouvrir")]),
    ]
    main, options = R.choice(cas)
    texte, lab = R.choice(options)
    if lab is None:
        return None
    return f"{main()} {texte}", [lab], []


def refl_inf(P, inf):
    return refl(P, inf)


def n_peu(P, s):
    c = R.random()
    if c < 0.45:
        a = A(P, R.choice(ADJ))
        v = R.choice(["être", "être", "sembler", "paraître"])
        if v == "paraître":
            f = ("paraît", "parais", "paraissez")[P["i"]]
        else:
            f = V(P, v)
        compl = R.choice(["", " en classe", " ce trimestre", " dans le travail de groupe"])
        return f"{s} {f} {R.choice(['peu', 'très peu', 'bien peu'])} {a}{compl}", [a], []
    if c < 0.8:
        nom, _ = R.choice(NOMS)
        v = R.choice(["montrer", "manifester"])
        return f"{s} {V(P, v)} {R.choice(['peu', 'très peu', 'bien peu'])} {de(nom)}", [nom], []
    inf = R.choice(["participer", "travailler", "bavarder"])
    f = V(P, inf)
    compl = {"participer": " à l'oral", "travailler": " à la maison", "bavarder": ""}[inf]
    return f"{s} {f} {R.choice(['peu', 'très peu'])}{compl}", [f], []


def n_ordre(P, s):
    cas = [("hésiter", False, lambda: "à " + R.choice(["poser des questions", "demander de l'aide",
                                                         "prendre la parole", "solliciter " + poss(P, 'pl', 'professeurs'),
                                                         "venir au CDI", "consulter le CPE"])),
           ("oublier", False, lambda: R.choice(["de réviser régulièrement", "de noter les devoirs",
                                                "d'apporter " + poss(P, 'm', 'matériel'),
                                                "de relire " + poss(P, 'pl', 'copies'),
                                                poss(P, 'm', 'carnet de correspondance'),
                                                poss(P, 'pl', 'affaires de sport')])),
           ("décourager", True, lambda: R.choice(["", "face aux difficultés", "après un échec"])),
           ("relâcher", False, lambda: poss(P, "pl", "efforts")),
           ("baisser", False, lambda: "les bras"),
           ("négliger", False, lambda: poss(P, "pl", "leçons")),
           ("disperser", True, lambda: "en classe")]
    inf, r, reste = R.choice(cas)
    f = imp(P, inf)
    coeur = refl_imp(P, f) if r else f
    mod = "jamais" if R.random() < 0.15 else "pas"
    t = f"{ne(coeur)} {mod} {reste()}".rstrip()
    return qu(P, t), [f], []


def n_impers(P, s):
    cas = [("il ne faut pas avoir peur " + de(R.choice(["poser des questions", "prendre la parole",
                                                        "demander de l'aide", "se tromper", "participer"])), "peur"),
           ("il ne faut pas se décourager", "décourager"), ("il ne faut pas baisser les bras", "baisser"),
           ("il ne faut surtout pas relâcher les efforts", "relâcher"),
           ("rien n'est perdu", "perdu"), ("rien n'est encore perdu", "perdu"),
           ("rien n'est joué", "joué"), ("rien n'est acquis", "acquis"),
           ("il ne faut pas négliger les leçons", "négliger"),
           ("aucun retard ce trimestre", "retard"), ("aucune absence à déplorer", "absence"),
           ("aucun incident ce trimestre", "incident"), ("personne ne doute de vos capacités" if P["i"] == 2
                                                        else "personne ne doute de ses capacités", "doute")]
    t, lab = R.choice(cas)
    return t, [lab], []


def n_manque_pas(P, s):
    x = R.choice(["qualités", "ressources", "atouts", "capacités", "potentiel", "idées", "talent"])
    return f"{s} {ne(V(P, 'manquer'))} pas {de(x)}", [V(P, "manquer")], []


def n_passe(P, s):
    cas = [("rendu", poss(P, "pl", "devoirs")), ("respecté", "le règlement intérieur"),
           ("apporté", poss(P, "m", "matériel")), ("justifié", poss(P, "pl", "absences")),
           ("signé", poss(P, "m", "carnet")), ("rattrapé", poss(P, "pl", "cours")),
           ("respecté", "les délais"), ("préparé", poss(P, "m", "exposé"))]
    pp, c = R.choice(cas)
    mod = R.choice(["pas", "jamais", "toujours pas"])
    return f"{s} {ne(V(P, 'avoir'))} {mod} {pp} {c}", [pp], []


def n_etat(P, s):
    cas = [("attitude", "f", "acceptable", "acceptable"), ("comportement", "m", "adapté", "adapté"),
           ("cahier", "m", "tenu", "tenu"), ("matériel", "m", "complet", "complet"),
           ("tenue", "f", "correcte", "correcte"), ("travail", "m", "régulier", "régulier"),
           ("attitude", "f", "constructive", "constructive"),
           ("comportement", "m", "tolérable", "tolérable")]
    nom, g, a, lab = R.choice(cas)
    mod = R.choice(["pas", "jamais", "plus", "pas toujours"])
    if mod == "pas toujours":
        mod = "pas"
    t = f"{poss(P, g, nom)} {ne('est')} {mod} {a}"
    if R.random() < 0.3:
        x = R.choice([("retards", "justifiés"), ("absences", "justifiées"), ("devoirs", "faits")])
        t = f"{poss(P, 'pl', x[0])} ne sont pas {x[1]}"
        lab = x[1]
    return t, [lab], []


NEG = [(n_adj, 4), (n_aucun, 3), (n_efforts, 3), (n_manque, 3), (n_nini, 2), (n_verbe, 5),
       (n_nini_verbe, 1), (n_sans, 3), (n_peu, 3), (n_ordre, 3), (n_impers, 2),
       (n_manque_pas, 1), (n_passe, 2), (n_etat, 2)]


# ---------------------------------------------------------------- attentes
def modal(P):
    m = R.choice(["devoir", "devoir", "devra", "devrait", "gagnerait"])
    f = V(P, m)
    return f + " à" if m == "gagnerait" else f


def a_plus_adj(P, s):
    a = A(P, R.choice(ADJ))
    c = R.random()
    compl = R.choice(["", "", " en classe", " pendant les cours", " dans le travail personnel",
                      " lors des évaluations", " en travail de groupe"])
    if c < 0.45:
        t = f"{s} {modal(P)} être {R.choice(['plus', 'davantage', 'bien plus'])} {a}{compl}"
    elif c < 0.65:
        t = f"il {R.choice(['faut', 'faudra', 'faudrait'])} être plus {a}{compl}"
    elif c < 0.85:
        t = qu(P, f"{imp(P, 'être')} plus {a}{compl}")
    else:
        if P["i"] == 0:
            t = f"{s} {V(P, 'pouvoir')} mieux faire en étant plus {a}"
        else:
            t = f"{s} {V(P, 'réussira')} en étant plus {a}"
    return t, [], [a]


INF_DAV = [("investir", True, "en classe"), ("impliquer", True, "dans le travail"),
           ("travailler", False, "à la maison"), ("participer", False, "à l'oral"),
           ("appliquer", True, ""), ("concentrer", True, "en cours"),
           ("exprimer", True, "à l'oral"), ("engager", True, "dans les activités"),
           ("réviser", False, "avant les contrôles"), ("écouter", False, "en classe"),
           ("investir", True, "dans les projets"), ("travailler", False, "")]


def a_davantage(P, s):
    inf, r, compl = R.choice(INF_DAV)
    adv = R.choice(["davantage", "davantage", "plus"])
    c = R.random()
    if c < 0.55:
        core = refl(P, inf) if r else inf
        t, lab = f"{s} {modal(P)} {core} {adv} {compl}", inf
    elif c < 0.75:
        core = ("s'" + inf if inf[0] in VOY else "se " + inf) if r else inf
        t, lab = f"il {R.choice(['faut', 'faudra', 'faudrait'])} {core} {adv} {compl}", inf
    else:
        if r:
            return None
        f = imp(P, inf)
        t, lab = qu(P, f"{f} {adv} {compl}"), f
    return t.rstrip(), [], [lab]


def a_mieux(P, s):
    cas = [("organiser", True, ""), ("organiser", True, "dans le travail personnel"),
           ("concentrer", True, "en classe"), ("préparer", False, poss(P, "pl", "contrôles")),
           ("gérer", False, poss(P, "m", "temps")), ("écouter", False, "les consignes"),
           ("tenir", False, poss(P, "m", "cahier")), ("canaliser", False, poss(P, "f", "énergie")),
           ("respecter", False, "les horaires"), ("répartir", False, poss(P, "m", "travail"))]
    inf, r, compl = R.choice(cas)
    core = refl(P, inf) if r else inf
    if R.random() < 0.75:
        t = f"{s} {modal(P)} mieux {core} {compl}"
    else:
        core = ("s'" + inf if inf[0] in VOY else "se " + inf) if r else inf
        if compl.split(" ")[0] in ("son", "sa", "ses", "ton", "ta", "tes", "votre", "vos"):
            return None
        t = f"il {R.choice(['faut', 'faudra'])} mieux {core} {compl}"
    return t.rstrip(), [], [inf]


def a_plus_nom(P, s):
    nom, g = R.choice(NOMS)
    plus = R.choice(["plus", "davantage"])
    bienvenu = "bienvenue" if g == "f" else "bienvenu"
    c = R.random()
    if c < 0.08:
        t, nom = f"{s} {modal(P)} {R.choice(['fournir', 'faire'])} plus d'efforts", "efforts"
    elif c < 0.25:
        t = f"j'attends {plus} {de(nom)} {part(P)}"
    elif c < 0.4:
        t = f"il {R.choice(['faudra', 'faudrait'])} {plus} {de(nom)}"
    elif c < 0.55:
        t = f"plus {de(nom)} serait {R.choice(['souhaitable', bienvenu, 'nécessaire'])}"
    elif c < 0.7:
        t = f"un peu plus {de(nom)} serait {R.choice(['souhaitable', bienvenu])}"
    elif c < 0.85:
        t = f"{s} {modal(P)} montrer {plus} {de(nom)}"
    else:
        t = f"{s} {modal(P)} faire preuve de {plus} {de(nom)}"
    return t, [], [nom]


def a_gagner(P, s):
    nom = R.choice(NOMS_GAGNER)
    c = R.random()
    if c < 0.6:
        m = V(P, R.choice(["devoir", "devra", "devrait"]))
        t = f"{s} {m} {R.choice(['', 'encore ', 'désormais '])}gagner en {nom}"
    elif c < 0.85:
        t = f"il {R.choice(['faut', 'faudra'])} gagner en {nom}"
    else:
        t = f"{s} {V(P, 'gagnerait')} à progresser en {nom}"
    return t, [], [nom]


def a_ameliorer(P, s):
    nom, g = R.choice(NOMS_AMELIORER)
    tete = poss(P, g, nom) if R.random() < 0.75 else ("la " if g == "f" else "le ") + nom
    if tete.startswith(("la ", "le ")) and nom[0] in VOY:
        tete = "l'" + nom
    lab = nom.split()[0]
    t = f"{tete} {R.choice(['est à améliorer', 'reste à améliorer', 'est encore à améliorer', 'doit être améliorée' if g == 'f' else 'doit être amélioré'])}"
    return t, [], [lab]


def a_progresser(P, s):
    nom = R.choice(NOMS_GAGNER)
    m = modal(P)
    t = f"{s} {m} {R.choice(['progresser en', 'faire des progrès en', 'progresser encore en'])} {nom}"
    return t, [], [nom]


ATT = [(a_plus_adj, 5), (a_davantage, 4), (a_mieux, 3), (a_plus_nom, 5), (a_gagner, 3),
       (a_ameliorer, 3), (a_progresser, 2)]


# ---------------------------------------------------------------- pièges et neutres
def p_deplus(P, s):
    if R.random() < 0.7:
        return f"{s} {V(P, 'être')} de plus en plus {A(P, R.choice(ADJ))}"
    inf = R.choice(["participer", "investir", "impliquer", "affirmer"])
    f = V(P, inf)
    core = refl(P, f) if inf in ("investir", "impliquer", "affirmer") else f
    return f"{s} {core} de plus en plus"


def p_plusque(P, s):
    cas = [("attitude", "f", "satisfaisante"), ("comportement", "m", "correct"),
           ("investissement", "m", "satisfaisant"), ("travail", "m", "honorable"),
           ("assiduité", "f", "exemplaire")]
    nom, g, a = R.choice(cas)
    if R.random() < 0.7:
        return f"{poss(P, g, nom)} est plus {el('que', a)}"
    return f"{s} {V(P, 'être')} plus {el('que', A(P, R.choice(ADJ)))}"


def p_superl(P, s):
    a = A(P, R.choice(ADJ))
    det = "le" if P["g"] == "m" else "la"
    return f"{s} {V(P, 'être')} {det} plus {a} {R.choice(['du groupe', 'de la classe', 'de la promotion'])}"


def p_continue(P, s):
    c = R.random()
    if c < 0.3:
        return qu(P, f"{imp(P, 'continuer')} ainsi")
    if c < 0.55:
        return qu(P, f"{imp(P, 'poursuivre')} {poss(P, 'pl', 'efforts')}")
    if c < 0.75:
        return f"il faut {R.choice(['garder cette motivation', 'maintenir ces efforts', 'conserver cette dynamique', 'garder ce cap'])}"
    if c < 0.9:
        return qu(P, f"{imp(P, 'garder')} {R.choice(['cette dynamique', "cet état d'esprit", 'ce rythme', 'cette énergie'])}")
    return f"il faut continuer {R.choice(['ainsi', 'sur cette lancée', 'dans cette voie'])}"


def p_neque(P, s):
    c = R.random()
    if c < 0.4:
        return f"je ne peux que {obj(P, 'encourager')} à {R.choice(['poursuivre dans cette voie', 'persévérer', 'continuer ainsi'])}"
    if c < 0.7:
        return f"le conseil ne peut que {R.choice(['saluer', obj(P, 'féliciter') + ' pour'])} {poss(P, 'm', R.choice(['sérieux', 'engagement', 'parcours']))}"
    if c < 0.85:
        return f"{s} {ne(V(P, 'penser'))} qu'à {refl(P, 'amuser')}"
    return f"{s} {ne(V(P, 'avoir'))} qu'une envie : réussir"


def p_sanscesse(P, s):
    inf = R.choice(["bavarder", "progresser", "interrompre", "agiter", "questionner", "chercher"])
    f = V(P, inf)
    if inf in ("agiter",):
        f = refl(P, f)
    compl = {"interrompre": None, "chercher": " à comprendre"}.get(inf, "")
    if compl is None:
        f = ("interrompt", "interromps", "interrompez")[P["i"]]
        compl = " les autres"
    return f"{s} {f} sans cesse{compl}"


def p_peuapeu(P, s):
    cas = [f"{s} {V(P, 'prendre')} peu à peu confiance", f"{s} {V(P, 'progresser')} peu à peu",
           f"{s} {V(P, 'trouver')} peu à peu {poss(P, 'f', 'place')}",
           f"{s} {V(P, 'avancer')} pas à pas", f"{s} {refl(P, V(P, 'affirmer'))} peu à peu",
           f"{s} {V(P, 'gagner')} peu à peu en assurance"]
    return R.choice(cas)


def p_sansdoute(P, s):
    return R.choice([f"{s} {V(P, 'avoir')} sans doute les moyens de réussir",
                     f"{s} {V(P, 'pouvoir')} sans doute viser une seconde générale",
                     f"{s} {V(P, 'être')} sans conteste {A(P, R.choice(ADJ))}",
                     f"{s} {V(P, 'avoir')} sans doute trouvé {poss(P, 'm', 'rythme')}"])


def p_constat(P, s):
    a = A(P, R.choice(ADJ))
    quand = R.choice(["ce trimestre", "depuis la rentrée", "qu'au premier trimestre",
                      "depuis janvier", "que l'an dernier", "depuis les vacances"])
    c = R.random()
    if c < 0.35:
        return f"{s} {V(P, 'être')} {R.choice(['plus', 'bien plus', 'nettement plus'])} {a} {quand}"
    if c < 0.55:
        f = V(P, "investir") if R.random() < 0.5 else V(P, "impliquer")
        return f"{s} {refl(P, f)} davantage {quand}"
    if c < 0.7:
        return f"{s} {V(P, 'faire')} plus d'efforts {quand}"
    if c < 0.85:
        return f"{s} {refl(P, V(P, 'organiser'))} mieux {quand}"
    return f"{s} {V(P, 'participer')} davantage à l'oral {quand}"


def p_unpeujuste(P, s):
    return R.choice([f"{poss(P, 'pl', 'résultats')} restent un peu justes",
                     "la moyenne est un peu juste", f"{s} {V(P, 'être')} un peu juste en mathématiques",
                     "le bilan reste un peu juste"])


def p_nonseul(P, s):
    a1, a2 = R.sample(ADJ + ADJ_POS, 2)
    return f"non seulement {s} {V(P, 'être')} {A(P, a1)}, mais {S(P, True)} {V(P, 'être')} aussi {A(P, a2)}"


def p_deplus2(P, s):
    return f"de plus, {s} {V(P, 'être')} {R.choice(['toujours', 'très', 'vraiment'])} {A(P, R.choice(ADJ))}"


def p_avertir(P, s):
    return R.choice(["attention aux bavardages", "attention aux oublis de matériel",
                     "le conseil adresse une mise en garde pour le comportement",
                     "une mise en garde est donnée pour les retards",
                     "vigilance sur la ponctualité", "prudence avec les écrans en classe"])


PIEGES = [(p_deplus, 4), (p_plusque, 3), (p_superl, 2), (p_continue, 4), (p_neque, 3),
          (p_sanscesse, 3), (p_peuapeu, 3), (p_sansdoute, 2), (p_constat, 5), (p_unpeujuste, 2),
          (p_nonseul, 2), (p_deplus2, 2), (p_avertir, 2)]


def u_adj(P, s):
    a1, a2 = R.sample(ADJ + ADJ_POS, 2)
    return f"{s} {V(P, 'être')} {A(P, a1)} et {A(P, a2)}"


def u_preuve(P, s):
    nom, _ = R.choice(NOMS)
    return f"{s} {V(P, 'faire')} preuve {de(nom)} {R.choice(['en classe', 'au quotidien', 'dans le travail en groupe'])}"


def u_divers(P, s):
    return R.choice([f"{poss(P, 'm', 'comportement')} est exemplaire",
                     f"{s} {V(P, 'participer')} volontiers à l'oral",
                     f"{s} {V(P, 'travailler')} avec sérieux et régularité",
                     f"le CPE salue {poss(P, 'f', 'assiduité')}",
                     f"{s} {V(P, 'avoir')} toute {poss(P, 'f', 'place')} en seconde générale",
                     f"{s} {V(P, 'aider')} volontiers {poss(P, 'pl', 'camarades')}",
                     f"{s} {V(P, 'respecter')} les règles de vie de la classe",
                     f"{s} {V(P, 'apporter')} toujours {poss(P, 'm', 'matériel')}",
                     f"{poss(P, 'm', 'projet')} d'orientation est réfléchi",
                     f"{s} {refl(P, V(P, 'organiser'))} efficacement",
                     "félicitations du conseil de classe", "encouragements du conseil de classe",
                     "avis favorable pour un passage en seconde générale",
                     f"{s} {V(P, 'être')} {R.choice(['toujours', 'très', 'parfaitement'])} {A(P, R.choice(ADJ))}"])


NEUTRES = [(u_adj, 3), (u_preuve, 2), (u_divers, 4)]


def tirer(liste):
    tot = sum(p for _, p in liste)
    x = R.uniform(0, tot)
    for f, p in liste:
        x -= p
        if x <= 0:
            return f
    return liste[-1][0]


# ---------------------------------------------------------------- assemblage
def clause_vide(P, second):
    s = S(P, second)
    if R.random() < 0.6:
        return tirer(PIEGES)(P, s)
    return tirer(NEUTRES)(P, s)


def capitaliser(t):
    t = re.sub(r"\s+", " ", t).strip()
    t = t[0].upper() + t[1:]
    return re.sub(r"([.!?] )(\w)", lambda m: m.group(1) + m.group(2).upper(), t)


def assembler(P, morceaux):
    """morceaux : liste de textes ; les étiquettes sont gérées à part."""
    t = ""
    for k, m in enumerate(morceaux):
        if k == 0:
            t = m
        else:
            con = R.choice([", mais ", ", et ", " ; ", ". ", ". "])
            t += con + m
    return t


def phrase(cat):
    P = personne()
    nies, att, textes = [], [], []

    def ajoute(gen, second):
        res = gen(P, S(P, second))
        if res is None:
            return False
        t, n, a = res
        textes.append(t)
        nies.extend(n)
        att.extend(a)
        return True

    if cat == "negation":
        if not ajoute(tirer(NEG), False):
            return None
    elif cat == "attente":
        if not ajoute(tirer(ATT), False):
            return None
    elif cat == "negation+attente":
        if R.random() < 0.7:
            ok = ajoute(tirer(NEG), False) and ajoute(tirer(ATT), True)
        else:
            ok = ajoute(tirer(ATT), False) and ajoute(tirer(NEG), True)
        if not ok:
            return None
    elif cat == "piege":
        textes.append(tirer(PIEGES)(P, S(P)))
    else:
        textes.append(tirer(NEUTRES)(P, S(P)))
    # proposition supplémentaire sans étiquette
    if R.random() < (0.35 if cat != "negation+attente" else 0.1):
        extra = clause_vide(P, True)
        if R.random() < 0.5:
            textes.append(extra)
        else:
            textes.insert(0, clause_vide(P, False))
            if P["k"] == "code" and textes[1].startswith(P["code"] + " "):
                textes[1] = P["pron"] + textes[1][len(P["code"]):]
            # la proposition étiquetée garde le pronom : sujet code -> pronom
    if cat in ("piege", "neutre") and R.random() < 0.3:
        textes.append(clause_vide(P, True))
    corps = assembler(P, textes)
    ouv = R.choice(OUVERTURES) if R.random() < 0.4 else ""
    fin = R.choice(FINS) if R.random() < 0.35 else ""
    if ouv and R.random() < 0.15:
        ouv = fautes(ouv)
    if fin and R.random() < 0.2:
        fin = fautes(fin)
    t = (ouv + " " if ouv else "") + corps
    t = t.rstrip() + R.choice([".", ".", ".", " !"]) if not t.endswith((".", "!")) else t
    if fin:
        t += " " + fin
    return capitaliser(t), nies, att


def mots(t):
    return re.findall(r"[a-zàâäçéèêëîïôöûùüÿœæ]+", t.lower())


def valide(t, nies, att):
    n = len(t.split())
    if n < 5 or n > 40:
        return False
    toks = mots(t)
    for w in nies + att:
        if w != w.lower() or w in INTERDITS or toks.count(w) != 1:
            return False
    if set(nies) & set(att) or len(set(nies)) != len(nies) or len(set(att)) != len(att):
        return False
    if re.search(r"\s[,.;:]|  |\b(\w+) \1\b", t):
        return False
    return True


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : test_comportement.py sortie.json")
    sortie, vus = [], set()
    for cat, q in QUOTAS.items():
        n, essais = 0, 0
        while n < q:
            essais += 1
            if essais > 200000:
                sys.exit(f"ERREUR : trop d'essais pour {cat}")
            r = phrase(cat)
            if r is None:
                continue
            t, nies, att = r
            if t in vus or not valide(t, nies, att):
                continue
            vus.add(t)
            sortie.append({"phrase": t, "nies": nies, "attendus": att, "cat": cat})
            n += 1
    R.shuffle(sortie)
    texte = json.dumps(sortie, ensure_ascii=False, indent=1)
    # vérifications finales sur le JSON relu
    try:
        donnees = json.loads(texte)
    except ValueError as e:
        sys.exit(f"ERREUR : JSON invalide ({e})")
    if len(donnees) != TOTAL:
        sys.exit(f"ERREUR : {len(donnees)} phrases au lieu de {TOTAL}")
    if len({d["phrase"] for d in donnees}) != TOTAL:
        sys.exit("ERREUR : doublon")
    for d in donnees:
        toks = mots(d["phrase"])
        for w in d["nies"] + d["attendus"]:
            if w not in toks:
                sys.exit(f"ERREUR : « {w} » absent de : {d['phrase']}")
        if set(d["nies"]) & set(d["attendus"]):
            sys.exit(f"ERREUR : mot nié et attendu : {d['phrase']}")
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(texte + "\n")
    comptes = {}
    for d in donnees:
        comptes[d["cat"]] = comptes.get(d["cat"], 0) + 1
    print(json.dumps(comptes, ensure_ascii=False))


if __name__ == "__main__":
    main()
