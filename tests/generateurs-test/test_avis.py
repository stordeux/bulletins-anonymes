# -*- coding: utf-8 -*-
"""Jeu de test indépendant : avis et commentaires de vie scolaire.

Angle : vie scolaire, CPE, AED, professeurs documentalistes (CDI), internat,
sorties et voyages, délégués, association sportive, dispositifs d'aide
(devoirs faits, tutorat, PPRE). Langue orale et directe, tics de rédaction,
parenthèses, tirets, énumérations en ligne, « on », quelques anglicismes.

Usage : python -I tests/generateurs-test/test_avis.py <sortie.json>

Sortie : tableau JSON de 2 500 objets
{"phrase": ..., "nies": [...], "attendus": [...], "cat": ...}
cat : attente, negation, mixte (négation et attente), piege, neutre.
Évaluation finale uniquement : ne pas s'en servir pour régler un moteur.
"""
import json
import random
import re
import sys

GRAINE = 20261204
TOTAL = 2500
CIBLES = {"attente": 650, "negation": 650, "mixte": 120, "piege": 680, "neutre": 400}

rng = random.Random(GRAINE)

VOY = "aeiouyéèêëàâîïôû"


def voy(m):
    return m[0].lower() in VOY or m.lower().startswith("h") and m.lower() not in ("hand", "honte")


def de(m):
    return "d'" + m if voy(m) else "de " + m


def ne(v):
    return "n'" + v if voy(v) else "ne " + v


def art(n, g):
    if voy(n):
        return "l'" + n
    return ("la " if g == "f" else "le ") + n


def cap(s):
    return s[0].upper() + s[1:]


def un(g):
    return "une" if g == "f" else "un"


def ch(liste):
    return rng.choice(liste)


def mots(s):
    return re.findall(r"\w+", s.lower())


# ---------------------------------------------------------------- contextes
CONTEXTES = [
    {"pref": ["Vie scolaire :", "Avis vie scolaire :", "VS –", "Bureau VS :"],
     "lieux": ["en étude", "dans la cour", "au self", "dans les couloirs", "en permanence", "à la grille le matin"]},
    {"pref": ["Avis du CPE :", "Mot du CPE :", "CPE –", "Appréciation CPE :"],
     "lieux": ["en vie de classe", "au self", "en étude", "lors des récréations", "à la demi-pension"]},
    {"pref": ["AED :", "Remarque AED :", "Note de l'AED :", "Retour des AED :"],
     "lieux": ["en étude", "au self", "dans les couloirs", "à la grille", "pendant les interclasses"]},
    {"pref": ["CDI :", "Prof doc :", "Avis du CDI :", "Documentaliste :"],
     "lieux": ["au CDI", "en séance de recherche", "lors du club lecture", "pendant l'atelier presse", "sur le créneau EMI"]},
    {"pref": ["Internat :", "Point internat :", "Avis de l'internat :", "Maîtresse d'internat :"],
     "lieux": ["à l'internat", "le soir en étude", "au dortoir", "pendant les veillées", "au foyer de l'internat"]},
    {"pref": ["Sortie au musée :", "Voyage à Madrid :", "Séjour ski :", "Sortie théâtre :", "Voyage en Italie :", "Classe de mer :"],
     "lieux": ["pendant le voyage", "lors de la sortie", "dans le car", "pendant les visites", "à l'auberge", "sur les pistes"]},
    {"pref": ["Délégués :", "Rôle de délégué :", "Délégation de classe :", "Éco-délégués :"],
     "lieux": ["en conseil de classe", "lors des réunions de délégués", "auprès de la classe", "en CVC", "pendant les heures de vie de classe"]},
    {"pref": ["AS :", "AS hand :", "AS badminton :", "Association sportive :", "AS futsal :", "AS escalade :"],
     "lieux": ["aux entraînements", "en compétition", "le mercredi", "pendant le tournoi", "au gymnase", "au cross UNSS"]},
    {"pref": ["Devoirs faits :", "Tutorat :", "PPRE :", "Aide aux devoirs :", "Dispositif d'aide :", "Soutien :"],
     "lieux": ["en devoirs faits", "en tutorat", "pendant les séances", "en PPRE", "lors du soutien", "sur le créneau d'aide"]},
]
TICS = ["Attention :", "Bilan :", "Info :", "NB :", "Remarque :", "Pour info :", "Bilan du trimestre :"]
CLASSES = ["6e A", "6e C", "5e B", "5e D", "4e A", "4e C", "3e B", "3e E", "2nde 3", "2nde 7", "1re STMG", "1re G2", "Tle G4", "interne", "demi-pension", "ULIS"]
CLOTURES = [" À suivre.", " Courage !", " (Vu avec la famille.)", " (Deuxième rappel.)", " Merci.",
            " Bon courage pour la suite.", " Voir fiche de suivi.", " (Signalé au professeur principal.)"]


def lieu(ctx, p=0.6):
    return " " + ch(ctx["lieux"]) if rng.random() < p else ""


def sujet(g):
    code = "E%d" % rng.randint(1, 400)
    r = rng.random()
    if r < 0.4:
        s = code
    elif r < 0.6:
        s = "L'élève " + code
    elif r < 0.8:
        s = "%s (%s)" % (code, ch(CLASSES))
    else:
        s = "Elle" if g == "f" else "Il"
    return s, code


def pron(g):
    return "Elle" if g == "f" else "Il"


def gd(g, m, f=None):
    return (f if f is not None else m + "e") if g == "f" else m


# ---------------------------------------------------------------- vocabulaire
ADJ_POS = [("attentif", "attentive"), ("ponctuel", "ponctuelle"), ("discret", "discrète"), ("investi", "investie"),
           ("motivé", "motivée"), ("concentré", "concentrée"), ("autonome", "autonome"), ("respectueux", "respectueuse"),
           ("assidu", "assidue"), ("organisé", "organisée"), ("sérieux", "sérieuse"), ("calme", "calme"),
           ("poli", "polie"), ("fiable", "fiable"), ("rigoureux", "rigoureuse"), ("appliqué", "appliquée"),
           ("impliqué", "impliquée"), ("vigilant", "vigilante"), ("soigneux", "soigneuse"), ("posé", "posée"),
           ("régulier", "régulière"), ("courtois", "courtoise"), ("responsable", "responsable"), ("patient", "patiente"),
           ("persévérant", "persévérante"), ("dynamique", "dynamique"), ("efficace", "efficace"), ("réactif", "réactive"),
           ("prudent", "prudente"), ("solidaire", "solidaire"), ("ordonné", "ordonnée"), ("matinal", "matinale")]
ADJ_NEG = [("bavard", "bavarde"), ("insolent", "insolente"), ("agité", "agitée"), ("bruyant", "bruyante"),
           ("distrait", "distraite"), ("désagréable", "désagréable"), ("impoli", "impolie"), ("dissipé", "dissipée"),
           ("brusque", "brusque"), ("nonchalant", "nonchalante"), ("provocateur", "provocatrice")]
ADJ_PEU = [a for a in ADJ_POS if a[0] in ("attentif", "investi", "motivé", "concentré", "impliqué", "soigneux",
                                          "régulier", "organisé", "assidu", "ponctuel", "appliqué", "dynamique",
                                          "rigoureux", "autonome", "fiable")] + [("bavard", "bavarde")]
ADJ_NEUTRE = ADJ_POS + [("souriant", "souriante"), ("serviable", "serviable"), ("agréable", "agréable"),
                        ("volontaire", "volontaire"), ("curieux", "curieuse"), ("enjoué", "enjouée"),
                        ("bavard", "bavarde"), ("agité", "agitée"), ("timide", "timide"), ("discret", "discrète")]

# noms d'attente (plus de X, davantage de X)
NOMS_PLUS = [("ponctualité", "f"), ("rigueur", "f"), ("sérieux", "m"), ("calme", "m"), ("discrétion", "f"),
             ("autonomie", "f"), ("implication", "f"), ("régularité", "f"), ("vigilance", "f"), ("politesse", "f"),
             ("investissement", "m"), ("concentration", "f"), ("maturité", "f"), ("assiduité", "f"),
             ("organisation", "f"), ("persévérance", "f"), ("courtoisie", "f"), ("respect", "m"), ("soin", "m"),
             ("méthode", "f"), ("patience", "f"), ("entrain", "m"), ("motivation", "f"), ("attention", "f"),
             ("écoute", "f"), ("sérénité", "f"), ("prudence", "f"), ("retenue", "f"), ("tact", "m"), ("engagement", "m")]
NOMS_AMEL = [("ponctualité", "f"), ("assiduité", "f"), ("tenue", "f"), ("attitude", "f"), ("organisation", "f"),
             ("régularité", "f"), ("politesse", "f"), ("comportement", "m"), ("investissement", "m"), ("soin", "m"),
             ("implication", "f"), ("planning", "m"), ("timing", "m"), ("présentation", "f"), ("langage", "m"),
             ("participation", "f")]
NOMS_GAGNER = ["maturité", "autonomie", "assurance", "rigueur", "discrétion", "confiance", "efficacité", "régularité",
               "sérénité", "aisance", "fiabilité", "réactivité", "endurance", "précision", "méthode", "constance"]
NOMS_MANQUE = ["sérieux", "rigueur", "méthode", "concentration", "motivation", "implication", "respect", "ponctualité",
               "discrétion", "organisation", "assiduité", "investissement", "soin", "régularité", "vigilance",
               "patience", "attention", "autonomie", "maturité", "entrain", "politesse", "écoute"]
NOMS_MONTRE = [("intérêt", "m"), ("motivation", "f"), ("envie", "f"), ("curiosité", "f"), ("investissement", "m"),
               ("entrain", "m"), ("enthousiasme", "m"), ("implication", "f"), ("initiative", "f"), ("volonté", "f"),
               ("effort", "m"), ("goût", "m")]
NOMS_NI = ["rigueur", "méthode", "sérieux", "motivation", "curiosité", "envie", "régularité", "organisation",
           "soin", "attention", "patience", "respect"]
NOMS_AUCUN = [("retard", "m"), ("absence", "f"), ("incident", "m"), ("oubli", "m"), ("exclusion", "f"),
              ("sanction", "f"), ("punition", "f"), ("avertissement", "m"), ("souci", "m"), ("rapport", "m"),
              ("conflit", "m"), ("dégradation", "f")]
OBJETS = [("carnet", "m"), ("agenda", "m"), ("badge", "m"), ("trousse", "f"), ("manuel", "m"), ("cahier", "m"),
          ("calculatrice", "f"), ("raquette", "f"), ("chasuble", "f"), ("gourde", "f"), ("dictionnaire", "m"),
          ("autorisation", "f"), ("casque", "m"), ("baudrier", "m"), ("clé", "f")]
FAIT_SES = ["devoirs", "exercices", "révisions", "fiches", "lectures", "recherches"]
VERBES_INTR = [("participe", "participe"), ("travaille", "travaille"), ("bavarde", "bavarde"),
               ("s'implique", "implique"), ("s'investit", "investit"), ("se concentre", "concentre"),
               ("s'applique", "applique"), ("écoute", "écoute"), ("se décourage", "décourage"),
               ("abandonne", "abandonne"), ("proteste", "proteste"), ("rechigne", "rechigne"),
               ("se plaint", "plaint"), ("râle", "râle"), ("triche", "triche"), ("s'énerve", "énerve"),
               ("se disperse", "disperse"), ("s'exprime", "exprime"), ("progresse", "progresse"),
               ("traîne", "traîne"), ("chahute", "chahute"), ("s'organise", "organise"), ("lâche", "lâche"),
               ("s'emporte", "emporte")]
VERBES_PLUS = [("bavarde", "bavarde"), ("chahute", "chahute"), ("traîne", "traîne"), ("s'énerve", "énerve"),
               ("râle", "râle"), ("travaille", "travaille"), ("participe", "participe"), ("vient", "vient"),
               ("s'implique", "implique"), ("s'emporte", "emporte")]
SANS_INF = [("se laisser distraire", "distraire"), ("bavarder", "bavarder"), ("rechigner", "rechigner"),
            ("protester", "protester"), ("se plaindre", "plaindre"), ("râler", "râler"), ("hésiter", "hésiter"),
            ("s'énerver", "énerver"), ("se décourager", "décourager"), ("tricher", "tricher"),
            ("se disperser", "disperser"), ("traîner", "traîner"), ("chahuter", "chahuter"), ("broncher", "broncher"),
            ("s'agacer", "agacer"), ("se précipiter", "précipiter")]
SANS_ACT = [("travaille en étude", None), ("a suivi toutes les visites", None), ("a participé au tournoi", None),
            ("accepte les remarques", None), ("range le matériel du gymnase", None), ("a couru le cross", None),
            ("a tenu son rôle de délégué", "a tenu son rôle de déléguée"), ("prépare ses exposés au CDI", None),
            ("fait ses exercices en devoirs faits", None), ("a respecté le planning du séjour", None),
            ("accepte de changer de place", None), ("rejoint le dortoir à l'heure", None),
            ("aide ses camarades en tutorat", None), ("a porté les sacs du groupe", None)]
HESITE_INF = ["venir demander de l'aide", "poser des questions", "aider ses camarades", "prendre la parole",
              "venir au CDI", "emprunter des livres", "proposer ses idées", "venir voir la vie scolaire",
              "donner un coup de main", "signaler un problème", "relancer les AED", "solliciter le tuteur"]
RIEN_PP = ["perdu", "acquis", "joué", "figé", "définitif", "gagné", "simple", "écrit"]
JAMAIS_PP = [("sanctionné", "sanctionnée"), ("exclu", "exclue"), ("absent", "absente"), ("collé", "collée"),
             ("puni", "punie"), ("retenu", "retenue"), ("convoqué", "convoquée"), ("signalé", "signalée")]
PEUR_INF = ["demander de l'aide", "poser des questions", "prendre la parole", "venir au bureau de la vie scolaire",
            "se tromper", "parler aux AED", "solliciter le CPE", "lever la main"]
VEILLER_INF = [("courir", "courir"), ("crier", "crier"), ("bavarder", "bavarder"), ("traîner", "traîner"),
               ("chahuter", "chahuter"), ("se disperser", "disperser"), ("s'isoler", "isoler"),
               ("se précipiter", "précipiter"), ("s'emporter", "emporter"), ("bousculer", "bousculer")]
VERBES_DAV = [("s'impliquer", "impliquer"), ("s'investir", "investir"), ("participer", "participer"),
              ("travailler", "travailler"), ("s'appliquer", "appliquer"), ("s'organiser", "organiser"),
              ("se concentrer", "concentrer"), ("s'exprimer", "exprimer"), ("lire", "lire"), ("réviser", "réviser"),
              ("s'entraîner", "entraîner"), ("écouter", "écouter"), ("anticiper", "anticiper"), ("s'engager", "engager"),
              ("communiquer", "communiquer"), ("coopérer", "coopérer")]
MIEUX = [("gérer", "son temps"), ("gérer", "son planning"), ("gérer", "son timing"), ("organiser", "son casier"),
         ("préparer", "son sac"), ("tenir", "son carnet"), ("écouter", "les consignes"), ("ranger", "ses affaires"),
         ("respecter", "les horaires"), ("canaliser", "son énergie"), ("contrôler", "ses réactions"),
         ("maîtriser", "son langage"), ("choisir", "sa place en étude"), ("doser", "ses efforts"),
         ("répartir", "son travail"), ("utiliser", "son agenda")]
ADJ_COMPORT = ["responsable", "mature", "posé", "calme", "respectueux", "discret", "adapté", "sérieux", "réfléchi",
               "courtois", "constructif"]
BULLETS_AMEL = ["ponctualité", "matériel", "attitude", "tenue", "organisation", "politesse", "régularité",
                "concentration", "langage", "assiduité", "soin"]
BULLETS_POS = ["ponctualité", "politesse", "entraide", "bonne humeur", "esprit d'équipe", "fair-play",
               "engagement", "sens de l'écoute", "autonomie", "fiabilité"]
NOMBRES = ["deux", "trois", "quatre", "cinq", "six", "huit", "dix", "douze", "quinze", "vingt"]


# ---------------------------------------------------------------- attentes
# Chaque fabrique : f(g, S, code, ctx) -> (texte, nies, attendus)

def a_etre_plus(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    v = ch(["doit être", "devra être", "devrait être", "gagnerait à être", "doit se montrer", "devra se montrer"])
    return "%s %s plus %s%s." % (S, v, a, lieu(ctx)), [], [a]


def a_sois(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    if rng.random() < 0.5:
        return "%s : sois plus %s%s !" % (code, a, lieu(ctx)), [], [a]
    return "Sois plus %s%s, %s !" % (a, lieu(ctx), code), [], [a]


def a_attends(g, S, code, ctx):
    n, _ = ch(NOMS_PLUS)
    v = ch(["J'attends plus", "J'attends davantage", "On attend plus", "On attend davantage", "On aimerait plus",
            "Nous attendons plus"])
    fin = ch([" de la part de " + code, lieu(ctx, 1.0), " de %s%s" % (code, lieu(ctx))])
    return "%s %s%s." % (v, de(n), fin), [], [n]


def a_faudra(g, S, code, ctx):
    n, _ = ch(NOMS_PLUS)
    v = ch(["Il faudra plus", "Il faut davantage", "Il faudrait plus", "Il faudra davantage", "Il faut plus"])
    return "%s %s%s, %s." % (v, de(n), lieu(ctx), code), [], [n]


def a_davantage(g, S, code, ctx):
    v, m = ch(VERBES_DAV)
    mod = ch(["doit", "devra", "devrait", "gagnerait à"])
    if rng.random() < 0.7:
        return "%s %s %s davantage%s." % (S, mod, v, lieu(ctx)), [], [m]
    return "%s %s davantage %s%s." % (S, mod, v, lieu(ctx)), [], [m]


def a_mieux(g, S, code, ctx):
    v, o = ch(MIEUX)
    mod = ch(["doit", "devra", "devrait", "doit apprendre à"])
    return "%s %s mieux %s %s%s." % (S, mod, v, o, lieu(ctx, 0.3)), [], [v]


def a_gagner(g, S, code, ctx):
    n = ch(NOMS_GAGNER)
    mod = ch(["doit gagner", "devra gagner", "devrait gagner", "doit encore gagner"])
    return "%s %s en %s%s." % (S, mod, n, lieu(ctx)), [], [n]


def a_ameliorer(g, S, code, ctx):
    n, gn = ch(NOMS_AMEL)
    l = lieu(ctx)
    if rng.random() < 0.5:
        t = "%s%s est à améliorer." % (cap(art(n, gn)), l)
    else:
        t = "%s%s doit être %s." % (cap(art(n, gn)), l, "améliorée" if gn == "f" else "amélioré")
    if rng.random() < 0.5:
        t = "%s : %s" % (code, t[0].lower() + t[1:])
    return t, [], [n]


def a_souhaitable(g, S, code, ctx):
    n, gn = ch(NOMS_PLUS)
    deb = ch(["Plus", "Davantage", "Un peu plus"])
    e = "e" if gn == "f" else ""
    fin = ch(["serait souhaitable", "serait bienvenu" + e, "serait apprécié" + e, "est attendu" + e])
    return "%s %s%s %s, %s." % (deb, de(n), lieu(ctx), fin, code), [], [n]


def a_comport(g, S, code, ctx):
    a = ch(ADJ_COMPORT)
    if rng.random() < 0.5:
        v = "On attend de %s un comportement plus %s" % (code, a)
    else:
        v = "%s doit adopter un comportement plus %s" % (S, a)
    return "%s%s." % (v, lieu(ctx)), [], [a]


def a_preuve(g, S, code, ctx):
    n, _ = ch(NOMS_PLUS)
    mod = ch(["doit faire preuve", "devra faire preuve", "devrait faire preuve"])
    return "%s %s de plus %s%s." % (S, mod, de(n), lieu(ctx)), [], [n]


def a_puces(g, S, code, ctx):
    k = rng.choice([2, 3, 3, 4])
    items = rng.sample(BULLETS_AMEL, k)
    deb = ch(["À améliorer :", "%s – à améliorer :" % code])
    return "%s %s." % (deb, " ".join("- " + i for i in items)), [], items


def a_il_faut_etre(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    v = ch(["Il faut être plus", "Il faudra être plus", "Il faut se montrer plus", "Il faudrait se montrer plus"])
    return "%s %s%s, %s." % (v, a, lieu(ctx), code), [], [a]


ATTENTES = [a_etre_plus, a_sois, a_attends, a_faudra, a_davantage, a_mieux, a_gagner, a_ameliorer,
            a_souhaitable, a_comport, a_preuve, a_puces, a_il_faut_etre]


# ---------------------------------------------------------------- négations
def n_est_pas(g, S, code, ctx):
    a = ch(ADJ_POS + ADJ_NEG)[g == "f"]
    adv = ch(["pas", "jamais", "pas du tout", "plus"])
    return "%s n'est %s %s%s." % (S, adv, a, lieu(ctx)), [a], []


def n_pas_du_tout(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    return "%s : pas %s du tout%s." % (code, a, lieu(ctx)), [a], []


def n_peu(g, S, code, ctx):
    a = ch(ADJ_PEU)[g == "f"]
    if rng.random() < 0.5:
        return "%s est peu %s%s." % (S, a, lieu(ctx)), [a], []
    return "Élève peu %s%s." % (a, lieu(ctx)), [a], []


def n_manque(g, S, code, ctx):
    n = ch(NOMS_MANQUE)
    r = rng.random()
    if r < 0.5:
        return "%s manque %s%s." % (S, de(n), lieu(ctx)), [n], []
    if r < 0.8:
        return "Manque %s%s." % (de(n), lieu(ctx)), [n], []
    return "%s : manque %s%s." % (code, de(n), lieu(ctx)), [n], []


def n_aucun_montre(g, S, code, ctx):
    n, gn = ch(NOMS_MONTRE)
    v = ch(["ne montre", "ne manifeste", "ne témoigne"])
    if n == "effort":
        v = ch(["ne fait", "ne fournit"])
    return "%s %s %s %s%s." % (S, v, "aucune" if gn == "f" else "aucun", n, lieu(ctx)), [n], []


def n_aucun_constat(g, S, code, ctx):
    n, gn = ch(NOMS_AUCUN)
    au = "aucune" if gn == "f" else "aucun"
    r = rng.random()
    if r < 0.4:
        return "%s %s%s ce trimestre." % (cap(au), n, lieu(ctx)), [n], []
    if r < 0.7:
        return "%s : %s %s%s, top !" % (code, au, n, lieu(ctx)), [n], []
    return "Pas %s%s pour %s." % (de(n), lieu(ctx), code), [n], []


def n_ni(g, S, code, ctx):
    a, b = rng.sample(NOMS_NI, 2)
    v = ch(["ne montre", "ne fait preuve", "n'affiche"])
    if v == "ne fait preuve":
        return "%s ne fait preuve ni %s ni %s%s." % (S, de(a), de(b), lieu(ctx)), [a, b], []
    return "%s %s ni %s ni %s%s." % (S, v, a, b, lieu(ctx)), [a, b], []


def n_ni_objets(g, S, code, ctx):
    (a, _), (b, _) = rng.sample(OBJETS, 2)
    return "%s : ni %s ni %s %s." % (code, a, b, ch(["ce matin", "aujourd'hui", "au départ du car", "à l'entraînement"])), [a, b], []


def n_pas_de(g, S, code, ctx):
    o, go = ch(OBJETS)
    t = ch(["ce matin", "aujourd'hui", "lundi", "pour la troisième fois", "au départ du car", "à l'entraînement",
            "encore une fois"])
    r = rng.random()
    if r < 0.4:
        return "Pas %s %s pour %s." % (de(o), t, code), [o], []
    poss = "sa" if go == "f" and not voy(o) else "son"
    v = ch(["n'a pas", "n'avait pas", "n'a jamais"])
    return "%s %s %s %s %s." % (S, v, poss, o, t), [o], []


def n_fait_ses(g, S, code, ctx):
    o = ch(FAIT_SES)
    adv = ch(["pas", "jamais", "plus"])
    return "%s ne fait %s ses %s%s." % (S, adv, o, lieu(ctx)), [o], []


def n_verbe(g, S, code, ctx):
    v, m = ch(VERBES_INTR)
    adv = ch(["pas", "jamais", "pas du tout", "pas vraiment"])
    if adv == "pas vraiment":
        adv = "pas"
    return "%s %s %s%s." % (S, ne(v), adv, lieu(ctx)), [m], []


def n_verbe_plus(g, S, code, ctx):
    v, m = ch(VERBES_PLUS)
    return "%s %s plus%s depuis %s." % (S, ne(v), lieu(ctx), ch(["janvier", "la rentrée", "les vacances", "le conseil"])), [m], []


def n_plus_retard(g, S, code, ctx):
    t = ch(["le matin", "en étude", "à la grille", "aux entraînements", "le lundi"])
    return "%s n'est plus en retard %s." % (S, t), ["retard"], []


def n_jamais_retard(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    return "%s : jamais en retard, toujours %s%s." % (code, a, lieu(ctx)), ["retard"], []


def n_sans(g, S, code, ctx):
    act = ch(SANS_ACT)
    act = act[1] if (g == "f" and act[1]) else act[0]
    i, m = ch(SANS_INF)
    return "%s %s sans %s." % (S, act, i), [m], []


def n_hesite(g, S, code, ctx):
    i = ch(HESITE_INF)
    r = rng.random()
    if r < 0.5:
        return "%s n'hésite pas à %s%s." % (S, i, lieu(ctx)), ["hésite"], []
    if r < 0.8:
        return "N'hésite pas à %s, %s !" % (i, code), ["hésite"], []
    return "Il ne faut pas hésiter à %s%s, %s." % (i, lieu(ctx), code), ["hésiter"], []


def n_rien(g, S, code, ctx):
    p = ch(RIEN_PP)
    suite = ch([", courage !", " pour le trimestre prochain.", " : on compte sur toi.", ", à %s de jouer." % code,
                " (à rediscuter en vie de classe)."])
    return "Rien n'est %s%s" % (p, suite), [p], []


def n_jamais_ete(g, S, code, ctx):
    p = ch(JAMAIS_PP)[g == "f"]
    adv = ch(["jamais", "pas", "pas une seule fois"])
    return "%s n'a %s été %s%s." % (S, adv, p, lieu(ctx)), [p], []


def n_peur(g, S, code, ctx):
    w = ch(["peur", "honte"])
    i = ch(PEUR_INF)
    if rng.random() < 0.6:
        return "Il ne faut pas avoir %s de %s%s, %s." % (w, i, lieu(ctx), code), [w], []
    return "%s ne doit pas avoir %s de %s." % (S, w, i), [w], []


def n_veiller(g, S, code, ctx):
    i, m = ch(VEILLER_INF)
    deb = ch(["%s doit veiller à ne pas" % S, "Penser à ne pas", "Attention à ne pas", "%s devra veiller à ne pas" % S])
    return "%s %s%s." % (deb, i, lieu(ctx)), [m], []


NEGATIONS = [n_est_pas, n_pas_du_tout, n_peu, n_manque, n_aucun_montre, n_aucun_constat, n_ni, n_ni_objets,
             n_pas_de, n_fait_ses, n_verbe, n_verbe_plus, n_plus_retard, n_jamais_retard, n_sans, n_hesite,
             n_rien, n_jamais_ete, n_peur, n_veiller]


# ---------------------------------------------------------------- pièges
def p_de_plus_en_plus(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    return "%s est de plus en plus %s%s." % (S, a, lieu(ctx)), [], []


def p_plus_que(g, S, code, ctx):
    x = ch(["correct", "satisfaisant", "honorable", "convenable", "positif", "encourageant"])
    n = ch(["Comportement", "Investissement", "Engagement", "Bilan"])
    return "%s%s plus que %s pour %s." % (n, lieu(ctx), x, code), [], []


def p_le_plus(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    gr = ch(["du groupe", "de l'équipe", "de l'internat", "de la classe", "du car"])
    return "%s est %s plus %s %s." % (S, "la" if g == "f" else "le", a, gr), [], []


def p_constat_plus(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    r = rng.random()
    if r < 0.4:
        return "%s est plus %s ce trimestre%s." % (S, a, lieu(ctx)), [], []
    if r < 0.7:
        return "Plus %s depuis janvier%s, bravo %s !" % (a, lieu(ctx), code), [], []
    return "%s est bien plus %s qu'en septembre." % (S, a), [], []


def p_gagne_en(g, S, code, ctx):
    n = ch(NOMS_GAGNER)
    v = ch(["a gagné", "a beaucoup gagné", "a nettement gagné", "a progressé"])
    return "%s %s en %s%s." % (S, v, n, lieu(ctx)), [], []


def p_continue(g, S, code, ctx):
    r = rng.random()
    if r < 0.4:
        return "%s : continue ainsi !" % code, [], []
    if r < 0.7:
        return "Bon trimestre%s, continue comme ça %s !" % (lieu(ctx), code), [], []
    return "Il faut que %s continue sur cette lancée%s." % (code, lieu(ctx)), [], []


def p_a_revoir(g, S, code, ctx):
    c = ch(["Retards répétés le lundi", "Tenue de sport oubliée deux fois", "Carnet mal tenu", "Bavardages au self",
            "Langage familier avec les AED", "Chahut dans le car", "Casier en désordre", "Retour tardif au dortoir",
            "Portable sorti en étude", "Attitude limite en CVC"])
    return "%s – %s. À revoir." % (code, c), [], []


def p_consigne(g, S, code, ctx):
    c = ch(["doit respecter le règlement", "doit rendre son autorisation de sortie avant vendredi",
            "doit se présenter au bureau de la vie scolaire", "doit apporter sa tenue de sport le mercredi",
            "devra rattraper l'heure de colle", "doit signer la charte du CDI", "doit ranger son casier",
            "doit respecter les horaires de l'internat", "doit rapporter les livres empruntés"])
    return "%s %s." % (S, c), [], []


def p_sans_doute(g, S, code, ctx):
    r = rng.random()
    if r < 0.5:
        role = ch([gd(g, "délégué"), "capitaine de l'équipe", gd(g, "tuteur", "tutrice"), gd(g, "élu", "élue") + " au CVC"])
        return "%s sera sans doute %s l'an prochain." % (S, role), [], []
    return "Sans doute le meilleur trimestre de %s%s." % (code, lieu(ctx)), [], []


def p_juste(g, S, code, ctx):
    n = ch(["Travail", "Préparation", "Organisation", "Investissement", "Matériel"])
    return "%s : %s%s un peu juste." % (code, n.lower(), lieu(ctx)), [], []


def p_ne_que(g, S, code, ctx):
    r = rng.random()
    if r < 0.3:
        return "%s : je ne peux que %s." % (code, ch(["l'encourager", "le féliciter" if g == "m" else "la féliciter",
                                                       "saluer son sérieux"])), [], []
    if r < 0.55:
        return "Bon trimestre%s pour %s, on ne peut que s'en réjouir." % (lieu(ctx), code), [], []
    if r < 0.8:
        return "%s n'a eu qu'un retard ce trimestre." % S, [], []
    return "%s n'est %s qu'une fois%s." % (S, gd(g, "venu"), lieu(ctx, 1.0)), [], []


def p_plus_de_qte(g, S, code, ctx):
    k = ch(NOMBRES)
    r = rng.random()
    if r < 0.4:
        return "Plus de %s passages au CDI ce mois-ci pour %s, bravo !" % (k, code), [], []
    if r < 0.7:
        return "%s a couru plus de %s kilomètres au cross." % (S, k), [], []
    return "%s : plus de %s retards ce trimestre." % (code, k), [], []


def p_en_plus(g, S, code, ctx):
    a = ch(ADJ_NEUTRE)[g == "f"]
    r = rng.random()
    if r < 0.5:
        return "%s est %s%s ; en plus, %s aide ses camarades." % (S, a, lieu(ctx), pron(g).lower()), [], []
    return "%s est %s. De plus, %s s'investit à l'AS." % (S, a, pron(g).lower()), [], []


def p_non_seulement(g, S, code, ctx):
    a, b = rng.sample(ADJ_POS, 2)
    return "%s est non seulement %s mais aussi %s%s." % (S, a[g == "f"], b[g == "f"], lieu(ctx)), [], []


def p_ameliore(g, S, code, ctx):
    n, gn = ch(NOMS_AMEL)
    e = "e" if gn == "f" else ""
    v = ch(["s'est améliorée" if e else "s'est amélioré", "a été améliorée" if e else "a été amélioré",
            "s'est nettement améliorée" if e else "s'est nettement amélioré"])
    return "%s : %s%s %s ce trimestre." % (code, art(n, gn), lieu(ctx), v), [], []


def p_davantage_constat(g, S, code, ctx):
    r = rng.random()
    if r < 0.35:
        return "%s s'implique davantage depuis la rentrée." % S, [], []
    if r < 0.7:
        return "%s participe davantage %s." % (S, ch(["aux entraînements", "en vie de classe", "au club lecture",
                                                         "en devoirs faits", "aux veillées"])), [], []
    return "%s est davantage %s depuis janvier." % (S, gd(g, "impliqué")), [], []


def p_que_jamais(g, S, code, ctx):
    a = ch(ADJ_POS)[g == "f"]
    return "%s : plus %s que jamais%s !" % (code, a, lieu(ctx)), [], []


def p_personne(g, S, code, ctx):
    r = ch(["une personne ressource pour la classe", "une personne de confiance à l'internat",
            "une personne sur qui compter en AS", "une personne très appréciée des AED"])
    return "%s est %s." % (S, r), [], []


def p_points(g, S, code, ctx):
    items = rng.sample(BULLETS_POS, rng.choice([2, 3, 3, 4]))
    deb = ch(["Points positifs :", "Atouts :", "Bilan :", "%s –" % code])
    return "%s %s." % (deb, " ".join("- " + i for i in items)) + (" (%s)" % code if not deb.startswith("E") else ""), [], []


def p_mieux_constat(g, S, code, ctx):
    r = rng.random()
    if r < 0.4:
        return "%s a fait mieux qu'au premier trimestre%s." % (S, lieu(ctx)), [], []
    if r < 0.7:
        return "Ça va mieux%s depuis la rentrée pour %s." % (lieu(ctx), code), [], []
    return "Beaucoup mieux%s, %s !" % (lieu(ctx, 1.0), code), [], []


PIEGES = [p_de_plus_en_plus, p_plus_que, p_le_plus, p_constat_plus, p_gagne_en, p_continue, p_a_revoir,
          p_consigne, p_sans_doute, p_juste, p_ne_que, p_plus_de_qte, p_en_plus, p_non_seulement, p_ameliore,
          p_davantage_constat, p_que_jamais, p_personne, p_points, p_mieux_constat]


# ---------------------------------------------------------------- neutres
def u_adj(g, S, code, ctx):
    a, b = rng.sample(ADJ_NEUTRE, 2)
    return "%s est %s et %s%s." % (S, a[g == "f"], b[g == "f"], lieu(ctx)), [], []


def u_eleve(g, S, code, ctx):
    a, b, c = rng.sample(ADJ_NEUTRE, 3)
    return "%s : élève %s, %s et %s%s." % (code, a[g == "f"], b[g == "f"], c[g == "f"], lieu(ctx)), [], []


def u_bilan_ok(g, S, code, ctx):
    items = rng.sample(["ponctualité", "matériel", "travail", "attitude", "tenue", "carnet", "politesse"], 3)
    st = ["OK", "correct", "en progrès", "à surveiller", "top", "bien"]
    return "%s – %s." % (code, " ".join("- %s %s" % (i, ch(st)) for i in items)), [], []


def u_attention(g, S, code, ctx):
    k = ch(NOMBRES)
    c = ch(["retards", "oublis de carnet", "passages à l'infirmerie", "bavardages signalés", "sorties de cours",
            "retours tardifs au dortoir"])
    return "Attention : %s %s%s pour %s." % (k, c, lieu(ctx), code), [], []


def u_delegue(g, S, code, ctx):
    a = ch(ADJ_NEUTRE)[g == "f"]
    return "%s : %s %s, à l'écoute de la classe%s." % (code, gd(g, "délégué"), a, lieu(ctx)), [], []


def u_ras(g, S, code, ctx):
    return "%s : RAS%s." % (code, lieu(ctx)), [], []


def u_sejour(g, S, code, ctx):
    a = ch(ADJ_NEUTRE)[g == "f"]
    return "%s s'est %s %s pendant tout le séjour." % (S, gd(g, "montré"), a), [], []


def u_participation(g, S, code, ctx):
    q = ch(["Très bonne participation", "Belle énergie", "Excellent état d'esprit", "Bel investissement",
            "Super ambiance", "Attitude exemplaire"])
    fin = ch(["top !", "bon job !", "good job !", "nice !", "bravo.", "merci !"])
    return "%s%s, %s – %s" % (q, lieu(ctx, 1.0), code, fin), [], []


def u_cdi(g, S, code, ctx):
    return "%s vient %s au CDI (%s)." % (S, ch(["souvent", "régulièrement", "chaque midi", "le jeudi"]),
                                         ", ".join(rng.sample(["mangas", "BD", "romans", "magazines", "docs", "jeux"], 3))), [], []


def u_bavardages(g, S, code, ctx):
    c = ch(["Bavardages répétés", "Retards fréquents", "Oublis de matériel", "Chahut", "Agitation",
            "Quelques tensions"])
    s = ch(["Mot aux parents.", "Vu avec l'élève.", "Rendez-vous avec le CPE.", "On en reparle au conseil.",
            "Signalé au PP."])
    return "%s%s (%s). %s" % (c, lieu(ctx, 1.0), code, s), [], []


def u_on(g, S, code, ctx):
    c = ch(["On note des retards fréquents le lundi", "On compte sur %s pour le cross" % code,
            "On a vu %s très à l'aise pendant les visites" % code, "On retrouve %s chaque soir en étude" % code,
            "On a confié le planning des veillées à %s" % code, "On remarque une belle entraide autour de %s" % code])
    if "%s" % code not in c:
        c += " (%s)" % code
    return c + ".", [], []


def u_as(g, S, code, ctx):
    c = ch(["a été %s de l'équipe" % gd(g, "capitaine", "capitaine"), "a arbitré les matchs du midi",
            "a obtenu son PSC1", "a représenté le collège au départemental", "a animé le club lecture",
            "a encadré les 6e pendant le cross", "a tenu la buvette du tournoi", "a géré le planning du foyer"])
    return "%s %s%s." % (S, c, ch(["", " – bravo", " (super feeling avec le groupe)", ", top"])), [], []


def u_tutorat(g, S, code, ctx):
    c = ch(["Séances suivies avec régularité", "Présence assidue", "Travail sérieux", "Bonne dynamique",
            "Méthodes de travail en place", "Objectifs du PPRE atteints"])
    return "%s%s pour %s." % (c, lieu(ctx), code), [], []


NEUTRES = [u_adj, u_eleve, u_bilan_ok, u_attention, u_delegue, u_ras, u_sejour, u_participation, u_cdi,
           u_bavardages, u_on, u_as, u_tutorat]


# ---------------------------------------------------------------- mixtes
def mixte(g, S, code, ctx):
    neg = ch(NEGATIONS)(g, S, code, ctx)
    att = ch([a_etre_plus, a_davantage, a_mieux, a_gagner, a_attends, a_faudra, a_ameliorer, a_preuve,
              a_souhaitable])(g, pron(g), code, ctx)
    if neg is None or att is None:
        return None
    lien = ch([" ", " – ", " Bilan : "])
    return neg[0] + lien + att[0], neg[1], att[2]


FABRIQUES = {"attente": ATTENTES, "negation": NEGATIONS, "mixte": [mixte], "piege": PIEGES, "neutre": NEUTRES}

# ---------------------------------------------------------------- contrôles
MARQUEURS = {"ne", "n", "pas", "sans", "manque", "manquer", "peu", "aucun", "aucune", "rien", "jamais", "ni",
             "plus", "davantage", "mieux", "moins", "améliorer", "amélioré", "améliorée", "gagner", "gagné",
             "attends", "attend", "attendu", "faut", "faudra", "faudrait", "doit", "devra", "devrait", "sois",
             "souhaitable", "personne", "guère", "non", "jamais"}
INTERDITS = {"falloir", "faut", "faudra", "faudrait", "devoir", "doit", "devra", "devrait", "pouvoir", "peut",
             "savoir", "laisser", "faire", "fait", "aller", "vouloir", "être", "été", "est", "avoir", "a", "eu",
             "plus", "davantage", "mieux", "assez", "très", "toujours", "encore", "beaucoup", "aucun", "aucune",
             "rien", "personne", "pas", "ne", "ni", "peu", "sans", "jamais"}
NOMS_FAMILLE = {"petit", "blanc", "martin", "bonnet", "fontaine", "chevalier", "robin",
                "roux", "brun", "noir", "fort", "grand", "long", "sage", "joli", "doux", "berger", "boucher",
                "moulin", "renard", "cousin", "roche", "carré", "lyon", "paris", "noël", "clément", "marchand"}


def compte(phrase, w):
    return mots(phrase).count(w)


def acceptable(phrase, nies, att, cat):
    for w in nies + att:
        if w != w.lower() or compte(phrase, w) != 1 or w in INTERDITS:
            return False
    if set(nies) & set(att):
        return False
    if set(mots(phrase)) & NOMS_FAMILLE:
        return False
    if cat == "neutre" and set(mots(phrase)) & MARQUEURS:
        return False
    if cat == "attente" and (nies or not att):
        return False
    if cat == "negation" and (att or not nies):
        return False
    if cat == "mixte" and not (nies and att):
        return False
    if cat in ("piege", "neutre") and (nies or att):
        return False
    return True


def habille(texte, ctx, cat):
    r = rng.random()
    if r < 0.5:
        texte = ch(ctx["pref"]) + " " + texte
    elif r < 0.62:
        texte = ch(TICS) + " " + texte
    if rng.random() < 0.12 and texte.endswith("."):
        texte += ch(CLOTURES)
    return texte


def genere():
    vus = set()
    sortie = []
    for cat, cible in CIBLES.items():
        n, essais = 0, 0
        while n < cible:
            essais += 1
            if essais > 200000:
                raise SystemExit("ERREUR : impossible de remplir la catégorie " + cat)
            g = ch(["m", "f"])
            S, code = sujet(g)
            ctx = ch(CONTEXTES)
            r = ch(FABRIQUES[cat])(g, S, code, ctx)
            if r is None:
                continue
            texte, nies, att = r
            phrase = habille(texte, ctx, cat)
            phrase = re.sub(r"\s+", " ", phrase).strip()
            if phrase in vus or not acceptable(phrase, nies, att, cat):
                continue
            vus.add(phrase)
            sortie.append({"phrase": phrase, "nies": list(nies), "attendus": list(att), "cat": cat})
            n += 1
    rng.shuffle(sortie)
    return sortie


def verifie(chemin):
    def erreur(msg):
        raise SystemExit("ERREUR : " + msg)
    try:
        with open(chemin, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:  # noqa
        erreur("JSON invalide (%s)" % e)
    if not isinstance(data, list) or len(data) != TOTAL:
        erreur("nombre de phrases %s au lieu de %d" % (len(data) if isinstance(data, list) else "?", TOTAL))
    vus = set()
    for o in data:
        p = o["phrase"]
        if p in vus:
            erreur("doublon : " + p)
        vus.add(p)
        if set(o["nies"]) & set(o["attendus"]):
            erreur("mot à la fois nié et attendu : " + p)
        for w in o["nies"] + o["attendus"]:
            if compte(p, w) < 1:
                erreur("mot « %s » absent de : %s" % (w, p))
            if compte(p, w) > 1:
                erreur("mot « %s » présent plusieurs fois dans : %s" % (w, p))
            if w in INTERDITS:
                erreur("mot interdit « %s » dans : %s" % (w, p))
    return data


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -I test_avis.py <sortie.json>")
    data = genere()
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    data = verifie(sys.argv[1])
    compte_cat = {}
    for o in data:
        compte_cat[o["cat"]] = compte_cat.get(o["cat"], 0) + 1
    print("%d phrases écrites dans %s" % (len(data), sys.argv[1]))
    for c, k in compte_cat.items():
        print("  %-9s %d" % (c, k))


if __name__ == "__main__":
    main()
