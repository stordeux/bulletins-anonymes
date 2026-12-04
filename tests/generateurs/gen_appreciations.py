# -*- coding: utf-8 -*-
"""Générateur de phrases de test : appréciations réalistes de bulletins (style Pronote).

Usage : python -I tests/generateurs/gen_appreciations.py <sortie.json>

Écrit un tableau JSON d'objets {"phrase", "nies", "cat"} (environ 10 000 phrases
distinctes, déterministe). « cat » = matière (ou vie scolaire, conseil de classe).
Jeu écrit sans lire le code testé.

Convention de « nies » : mots pleins dont le sens est nié, refusé ou dit absent,
tels qu'ils apparaissent dans la phrase, en minuscules. Dans les modèles ci-dessous,
ces mots sont entre crochets [ ].

Mini-langage des modèles :
  {S}            sujet : code E.. à la 1re mention (3e pers.), puis il/elle ; tu ; vous
  {PR}           pronom sujet (il/elle/tu/vous)
  {V:inf}        verbe conjugué au présent ;  {V*:inf} idem, verbe marqué nié
  {NV:inf:neg}   « ne + verbe + neg » ;        {NV*:...} idem, verbe marqué nié
  {IMP:inf}      impératif (tu/vous seulement) ; {NIMP:inf:neg}, {NIMP*:inf:neg}
  {INF:inf}      infinitif, pronom réfléchi accordé ; {INF*:inf} marqué nié
  {A:m/f}        adjectif accordé ; {UN} un/une ; {POS} son/ton/votre ;
  {POSF} sa/ta/votre ; {POSP} ses/tes/vos ; {LUI} lui/te/vous ; {LE} le/la/te/vous ;
  {SOI} lui/elle/toi/vous ; {D} « en <matière> »
Préfixe de type : E| éloge, C| critique, K| conseil.
"""
import json
import random
import re
import sys

GRAINE = 20261204
CIBLE = 10000

# --------------------------------------------------------------------------
# Conjugaison
# --------------------------------------------------------------------------
IRREG = {
    'être': ('est', 'es', 'êtes', 'sois', 'soyez'),
    'avoir': ('a', 'as', 'avez', 'aie', 'ayez'),
    'faire': ('fait', 'fais', 'faites', 'fais', 'faites'),
    'fournir': ('fournit', 'fournis', 'fournissez', 'fournis', 'fournissez'),
    'investir': ('investit', 'investis', 'investissez', 'investis', 'investissez'),
    'réussir': ('réussit', 'réussis', 'réussissez', 'réussis', 'réussissez'),
    'approfondir': ('approfondit', 'approfondis', 'approfondissez', 'approfondis', 'approfondissez'),
    'rendre': ('rend', 'rends', 'rendez', 'rends', 'rendez'),
    'apprendre': ('apprend', 'apprends', 'apprenez', 'apprends', 'apprenez'),
    'comprendre': ('comprend', 'comprends', 'comprenez', 'comprends', 'comprenez'),
    'prendre': ('prend', 'prends', 'prenez', 'prends', 'prenez'),
    'retenir': ('retient', 'retiens', 'retenez', 'retiens', 'retenez'),
    'venir': ('vient', 'viens', 'venez', 'viens', 'venez'),
    'écrire': ('écrit', 'écris', 'écrivez', 'écris', 'écrivez'),
    'lire': ('lit', 'lis', 'lisez', 'lis', 'lisez'),
    'relire': ('relit', 'relis', 'relisez', 'relis', 'relisez'),
    'poursuivre': ('poursuit', 'poursuis', 'poursuivez', 'poursuis', 'poursuivez'),
    'devoir': ('doit', 'dois', 'devez', None, None),
    'pouvoir': ('peut', 'peux', 'pouvez', None, None),
    'mettre': ('met', 'mets', 'mettez', 'mets', 'mettez'),
    'persévérer': ('persévère', 'persévères', 'persévérez', 'persévère', 'persévérez'),
    'lever': ('lève', 'lèves', 'levez', 'lève', 'levez'),
    'résoudre': ('résout', 'résous', 'résolvez', 'résous', 'résolvez'),
    'répéter': ('répète', 'répètes', 'répétez', 'répète', 'répétez'),
}

REFL = {'il': 'se', 'elle': 'se', 'tu': 'te', 'vous': 'vous'}
IDX = {'il': 0, 'elle': 0, 'tu': 1, 'vous': 2}


def analyse(inf):
    """'se concentrer' -> (True, 'concentrer') ; "s'investir" -> (True, 'investir')."""
    if inf.startswith('se '):
        return True, inf[3:]
    if inf.startswith("s'"):
        return True, inf[2:]
    return False, inf


def formes(base):
    if base in IRREG:
        return IRREG[base]
    assert base.endswith('er'), base
    r = base[:-2]
    return (r + 'e', r + 'es', r + 'ez', r + 'e', r + 'ez')


class Personne:
    def __init__(self, rng, kinds):
        self.kind = rng.choice(kinds)
        if self.kind == 'il':
            self.g = 'm'
        elif self.kind == 'elle':
            self.g = 'f'
        else:
            self.g = rng.choice('mf')
        self.code = 'E%d' % rng.randint(1, 99)
        self.mentionne = False

    @property
    def troisieme(self):
        return self.kind in ('il', 'elle')

    def sujet(self):
        if self.troisieme and not self.mentionne:
            self.mentionne = True
            return self.code
        return self.kind

    def present(self, inf, marque=False):
        refl, base = analyse(inf)
        v = formes(base)[IDX[self.kind]]
        if marque:
            v = '[' + v + ']'
        return (REFL[self.kind] + ' ' + v) if refl else v

    def neg_present(self, inf, neg, marque=False):
        return 'ne ' + self.present(inf, marque) + ' ' + neg

    def imperatif(self, inf):
        refl, base = analyse(inf)
        f = formes(base)
        v = f[3] if self.kind == 'tu' else f[4]
        if refl:
            v += '-toi' if self.kind == 'tu' else '-vous'
        return v

    def neg_imperatif(self, inf, neg, marque=False):
        refl, base = analyse(inf)
        f = formes(base)
        v = f[3] if self.kind == 'tu' else f[4]
        if marque:
            v = '[' + v + ']'
        if refl:
            v = REFL[self.kind] + ' ' + v
        return 'ne ' + v + ' ' + neg

    def infinitif(self, inf, marque=False):
        refl, base = analyse(inf)
        v = '[' + base + ']' if marque else base
        return (REFL[self.kind] + ' ' + v) if refl else v

    def adj(self, spec):
        m, f = spec.split('/')
        return m if self.g == 'm' else f

    def simple(self, nom):
        t = {
            'UN': ('un', 'une'),
            'POS': ('son', 'ton', 'votre'),
            'POSF': ('sa', 'ta', 'votre'),
            'POSP': ('ses', 'tes', 'vos'),
            'LUI': ('lui', 'te', 'vous'),
            'LE': ('le', 'la', 'te', 'vous'),
            'SOI': ('lui', 'elle', 'toi', 'vous'),
            'PR': None,
        }[nom]
        if nom == 'PR':
            return self.kind
        if nom == 'UN':
            return t[0] if self.g == 'm' else t[1]
        if nom in ('LE', 'SOI'):
            return t[{'il': 0, 'elle': 1, 'tu': 2, 'vous': 3}[self.kind]]
        return t[IDX[self.kind]]


# --------------------------------------------------------------------------
# Modèles
# --------------------------------------------------------------------------
GEN_TRAVAIL = [
    # --- éloges sans négation
    "E|{S} {V:être} {A:sérieux/sérieuse} et {A:appliqué/appliquée}",
    "E|{S} {V:fournir} un travail régulier et soigné",
    "E|{S} {V:participer} activement à l'oral",
    "E|très bon trimestre",
    "E|excellent trimestre {D}",
    "E|bon trimestre dans l'ensemble",
    "E|ensemble très satisfaisant",
    "E|les résultats sont très encourageants",
    "E|{S} {V:progresser} régulièrement",
    "E|{POSF} participation est constante et pertinente",
    "E|{S} {V:montrer} beaucoup d'intérêt pour la matière",
    "E|travail sérieux et régulier",
    "E|{S} {V:être} toujours {A:attentif/attentive} en classe",
    "E|des progrès nets ce trimestre",
    "E|{S} {V:s'investir} pleinement dans les activités proposées",
    "E|{POSP} efforts portent leurs fruits",
    "E|{S} {V:être} {UN} élève {A:motivé/motivée} et {A:curieux/curieuse}",
    "E|les résultats sont excellents",
    "E|{S} {V:avoir} acquis de solides connaissances {D}",
    "E|{S} {V:travailler} avec régularité",
    "E|{S} {V:progresser} pas à pas",
    "E|les progrès arrivent peu à peu",
    "E|{S} {V:être} {A:autonome/autonome} et {A:efficace/efficace}",
    "E|{S} {V:réussir} très bien les évaluations",
    "E|bon investissement en classe",
    "E|{S} {V:maîtriser} les notions étudiées",
    "E|on ne peut que se réjouir de ces progrès",
    "E|des résultats solides et réguliers",
    "E|{S} {V:être} {UN} élève {A:agréable/agréable} et {A:volontaire/volontaire}",
    "E|trimestre très satisfaisant {D}",
    "E|belle progression ce trimestre",
    "E|les efforts fournis sont réels",
    # --- éloges avec négation grammaticale
    "E|{S} {NV*:oublier:jamais} {POS} matériel",
    "E|{S} {NV:être:jamais} [{A:découragé/découragée}] par la difficulté",
    "E|{S} {V:travailler} sans jamais {INF*:se décourager}",
    "E|{S} {NV*:hésiter:pas} à poser des questions",
    "E|{S} {NV:se laisser:jamais} [distraire]",
    "E|{S} {NV:avoir:aucune} [difficulté] {D}",
    "E|{S} {V:réussir} les exercices sans [difficulté]",
    "E|{S} {NV*:relâcher:jamais} {POSP} efforts",
    # --- critiques sans négation
    "C|les résultats sont insuffisants",
    "C|résultats trop faibles {D}",
    "C|{S} {V:être} trop {A:bavard/bavarde}",
    "C|le travail reste un peu juste",
    "C|les résultats restent un peu justes",
    "C|trimestre décevant",
    "C|{S} {V:se disperser} trop souvent",
    "C|{POSF} moyenne est faible",
    "C|le travail personnel est insuffisant",
    "C|{S} {V:avoir} des difficultés {D}",
    "C|des lacunes importantes subsistent",
    "C|attitude passive en classe",
    "C|{S} {V:être} trop souvent {A:absent/absente}",
    "C|les résultats sont en baisse",
    "C|{S} {V:être} un peu {A:dissipé/dissipée}",
    "C|le niveau reste fragile",
    "C|{S} {V:être} {A:capable/capable} de mieux",
    "C|le travail est irrégulier",
    "C|{S} {V:pouvoir} mieux faire",
    "C|l'investissement est insuffisant",
    "C|les notes sont faibles",
    "C|{S} {V:être} un peu trop {A:discret/discrète} à l'oral",
    "C|le bilan est un peu juste",
    # --- critiques avec négation
    "C|{S} {NV:être:pas assez} [{A:attentif/attentive}]",
    "C|{S} {NV:être:pas suffisamment} [{A:concentré/concentrée}] en classe",
    "C|{S} {NV*:travailler:pas assez}",
    "C|{S} {NV*:travailler:guère} à la maison",
    "C|{S} {NV*:participer:guère} à l'oral",
    "C|{S} {NV*:participer:plus} en classe",
    "C|{S} {NV*:apprendre:pas} {POSP} leçons",
    "C|{S} {NV*:apprendre:jamais} {POSP} leçons",
    "C|{S} {NV*:rendre:pas} {POSP} devoirs à temps",
    "C|{S} {NV:avoir:pas} [fourni] le travail demandé",
    "C|{S} {NV:avoir:pas} [rendu] le dernier devoir maison",
    "C|{S} {NV:montrer:aucun} [intérêt] pour la matière",
    "C|{S} {NV:faire:pas} de [efforts]",
    "C|{S} {NV:faire:aucun} [effort]",
    "C|{S} {NV:montrer:ni} [rigueur] ni [méthode]",
    "C|{S} {V:manquer} de [rigueur]",
    "C|{S} {V:manquer} de [concentration]",
    "C|{S} {V:manquer} de [méthode] dans {POS} travail",
    "C|{S} {V:manquer} de [confiance] en {SOI}",
    "C|{S} {V:manquer} de [régularité]",
    "C|manque de [travail] personnel",
    "C|manque de [sérieux] {D}",
    "C|manque de [concentration] en classe",
    "C|un manque de [rigueur] regrettable",
    "C|{S} {V:travailler} sans [méthode]",
    "C|{S} {V:être} peu [{A:investi/investie}]",
    "C|{S} {V:être} peu [{A:attentif/attentive}] en classe",
    "C|{S} {V:sembler} peu [{A:motivé/motivée}]",
    "C|{S} {V:être} peu [{A:soigneux/soigneuse}]",
    "C|{S} {V*:participer} peu",
    "C|{S} {V*:s'investir} trop peu",
    "C|{S} {V*:travailler} trop peu",
    "C|trop peu de [travail] personnel",
    "C|trop peu de [participation] à l'oral",
    "C|trop peu de [régularité] dans le travail",
    "C|peu de [travail] à la maison",
    "C|les résultats sont loin d'être [satisfaisants]",
    "C|{S} {V:être} loin d'être [{A:sérieux/sérieuse}]",
    "C|le travail est loin d'être [suffisant]",
    "C|travail insuffisamment [approfondi]",
    "C|leçons insuffisamment [apprises]",
    "C|{S} {V:être} insuffisamment [{A:préparé/préparée}] aux évaluations",
    "C|devoirs non [rendus]",
    "C|travail non [terminé]",
    "C|{S} {NV*:retenir:rien} des leçons",
    "C|{S} {NV*:écrire:rien} pendant les cours",
    "C|aucun [progrès] ce trimestre",
    "C|{S} {NV:avoir:aucune} [méthode] de travail",
    "C|{S} {NV:avoir:ni} [cahier] ni [manuel]",
    "C|{S} {V:venir} en cours sans [matériel]",
    "C|{S} {NV*:écouter:pas} les consignes",
    "C|{S} {NV:être:pas encore} [{A:autonome/autonome}]",
    "C|{S} {NV:être:pas} [{A:sérieux/sérieuse}]",
    "C|{S} {NV*:se concentrer:pas assez}",
    "C|{S} {NV*:s'impliquer:guère}",
    "C|{S} {NV*:lever:jamais} la main",
    "C|{S} {NV*:réviser:pas} avant les évaluations",
    "C|le travail personnel n'est pas [suffisant]",
    "C|les leçons ne sont pas [apprises]",
    "C|le cours n'est pas [appris]",
    "C|les consignes ne sont pas [respectées]",
    # --- conseils sans négation
    "K|il faudra davantage de rigueur",
    "K|il {LUI} faudra fournir plus de travail",
    "K|{S} {V:devoir} {INF:s'investir} davantage",
    "K|il {LUI} faut {INF:se concentrer} davantage",
    "KP|{IMP:continuer} ainsi",
    "KP|il faut continuer ainsi",
    "K|{IMP:persévérer}",
    "K|encore un effort",
    "K|bon courage pour la suite",
    "KP|à poursuivre",
    "KP|il faudra maintenir ces efforts",
    "K|{IMP:s'entraîner} régulièrement",
    "K|{IMP:être} plus {A:rigoureux/rigoureuse}",
    "K|il faudra être plus {A:rigoureux/rigoureuse}",
    "K|attention aux bavardages",
    "K|attention à la présentation des copies",
    "K|un peu plus de rigueur serait souhaitable",
    "KP|je ne peux que {LE} encourager à continuer",
    "KP|on ne peut que {LE} féliciter",
    "K|{IMP:travailler} plus régulièrement",
    "K|{S} {V:devoir} apprendre {POSP} leçons plus régulièrement",
    "K|{S} {V:devoir} gagner en autonomie",
    "K|{IMP:prendre} confiance en {SOI}",
    "KP|{S} {V:pouvoir} viser plus haut",
    "K|{IMP:rester} {A:concentré/concentrée}",
    "K|c'est le moment de {INF:se mettre} au travail",
    "KP|{IMP:poursuivre} dans cette voie",
    "KP|il faut garder ce rythme",
    "K|un travail plus régulier est attendu",
    # --- conseils avec négation
    "K|{NIMP*:hésiter:pas} à participer",
    "K|{NIMP*:hésiter:pas} à demander de l'aide",
    "K|{NIMP*:se décourager:pas}",
    "K|{NIMP:se laisser:pas} [distraire]",
    "KP|{NIMP*:relâcher:pas} {POSP} efforts",
    "KP|il ne faut pas [relâcher] les efforts",
    "KP|il ne faudra pas [relâcher] ces efforts",
    "K|il ne faut pas avoir [peur]",
    "K|il ne faut pas se [décourager]",
    "K|il faudra travailler sans se [disperser]",
    "K|{S} {V:devoir} {INF:se concentrer} sans {INF:se laisser} [distraire]",
    "K|{S} {NV:devoir:plus} [bavarder] en classe",
    "K|la régularité est un point à ne pas [négliger]",
    "K|attention à ne pas [confondre] vitesse et précipitation",
    "K|{S} {V:devoir} veiller à ne pas [oublier] {POS} matériel",
    "K|{S} {NV:devoir:pas} [hésiter] à poser des questions",
    "KP|{S} {NV:devoir:pas} {INF*:se reposer} sur {POSP} acquis",
    "KP|il ne faut pas se [reposer] sur les acquis",
    "K|ne pas [hésiter] à demander de l'aide",
    "K|{NIMP*:négliger:pas} le travail à la maison",
    "K|le travail à la maison est à ne pas [négliger]",
]

COMPORTEMENT = [
    "E|comportement exemplaire",
    "E|{S} {V:respecter} les règles de vie de la classe",
    "E|attitude très positive en classe",
    "E|{S} {V:être} {UN} élève {A:agréable/agréable} et {A:respectueux/respectueuse}",
    "E|bonne ponctualité",
    "E|{S} {V:être} {A:poli/polie} et {A:serviable/serviable}",
    "E|aucune [absence] ce trimestre",
    "E|aucun [retard] ce trimestre",
    "E|{S} {NV*:perturber:jamais} le cours",
    "E|{S} {NV*:arriver:jamais} en retard",
    "C|trop de bavardages",
    "C|nombreuses absences ce trimestre",
    "C|comportement à améliorer",
    "C|{S} {V:bavarder} beaucoup trop",
    "C|{S} {V:être} souvent {A:agité/agitée}",
    "C|plusieurs retards ce trimestre",
    "C|attitude parfois insolente envers les adultes",
    "C|{S} {NV*:respecter:pas} le règlement intérieur",
    "C|{S} {NV*:respecter:pas} les horaires",
    "C|absences non [justifiées]",
    "C|retards non [justifiés]",
    "C|carnet de correspondance non [signé]",
    "C|{S} {NV*:écouter:pas} les remarques des adultes",
    "C|{S} {NV:être:pas} [{A:respectueux/respectueuse}] envers {POSP} camarades",
    "C|manque de [respect] envers les adultes",
    "C|{S} {NV:être:pas toujours} [{A:ponctuel/ponctuelle}]",
    "K|{S} {V:devoir} veiller à {POSF} ponctualité",
    "K|attention au comportement en classe",
    "K|un comportement plus calme est attendu",
    "K|la ponctualité est à ne pas [négliger]",
    "K|{NIMP*:oublier:pas} de faire signer {POS} carnet",
    "K|{S} {NV:devoir:plus} [perturber] le cours",
]

SPEC = {
    'francais': ('en français', [
        "E|les rédactions sont riches et bien construites",
        "E|{S} {V:avoir} une très bonne expression écrite",
        "E|{S} {V:lire} avec plaisir",
        "E|bonne maîtrise de l'orthographe",
        "E|les analyses de texte sont pertinentes",
        "E|{S} {V:s'exprimer} avec aisance à l'oral",
        "C|l'orthographe reste fragile",
        "C|l'expression écrite est maladroite",
        "C|les rédactions sont trop courtes",
        "C|les lectures sont superficielles",
        "C|{S} {NV*:relire:pas} {POSP} copies",
        "C|les règles de grammaire ne sont pas [maîtrisées]",
        "C|{S} {NV*:lire:jamais} les œuvres demandées",
        "C|manque de [vocabulaire]",
        "C|rédactions insuffisamment [développées]",
        "C|l'orthographe est loin d'être [maîtrisée]",
        "C|trop peu de [lectures] personnelles",
        "K|{IMP:lire} davantage pour enrichir {POS} vocabulaire",
        "K|{IMP:relire} {POSP} copies avec attention",
        "K|il faudra soigner l'orthographe",
        "K|{NIMP*:négliger:pas} l'orthographe",
        "K|la relecture est à ne pas [négliger]",
    ]),
    'maths': ('en mathématiques', [
        "E|les démonstrations sont rigoureuses",
        "E|{S} {V:maîtriser} bien le calcul littéral",
        "E|très bons résultats en géométrie",
        "E|{S} {V:avoir} de bonnes capacités de raisonnement",
        "E|{S} {V:résoudre} les problèmes avec méthode",
        "C|le calcul mental reste fragile",
        "C|les erreurs de calcul sont trop nombreuses",
        "C|les résultats en géométrie sont faibles",
        "C|{S} {NV*:justifier:pas} {POSP} réponses",
        "C|les propriétés ne sont pas [apprises]",
        "C|rédaction des solutions insuffisamment [justifiée]",
        "C|manque de [rigueur] dans les calculs",
        "C|{S} {NV*:vérifier:jamais} {POSP} résultats",
        "C|les théorèmes du cours ne sont pas [connus]",
        "C|{S} {NV:avoir:pas} [compris] les fractions",
        "C|exercices non [corrigés]",
        "K|{IMP:s'entraîner} régulièrement au calcul mental",
        "K|il faudra apprendre les propriétés du cours",
        "K|{NIMP*:négliger:pas} la rédaction",
        "K|il ne faut pas [négliger] les justifications",
        "K|{IMP:vérifier} {POSP} résultats",
    ]),
    'histoire-geo': ('en histoire-géographie', [
        "E|bonnes connaissances en histoire",
        "E|les croquis sont soignés",
        "E|{S} {V:maîtriser} bien les repères chronologiques",
        "E|{S} {V:analyser} les documents avec finesse",
        "C|les connaissances restent superficielles",
        "C|les dates sont mal connues",
        "C|les repères ne sont pas [maîtrisés]",
        "C|croquis insuffisamment [légendés]",
        "C|manque de [connaissances]",
        "C|les cartes sont loin d'être [soignées]",
        "C|{S} {NV*:apprendre:pas} les définitions",
        "C|{S} {NV*:utiliser:pas} les documents",
        "K|{IMP:apprendre} les définitions",
        "K|le vocabulaire est à ne pas [négliger]",
        "K|il faudra apprendre les repères",
    ]),
    'svt': ('en SVT', [
        "E|les comptes rendus d'expériences sont précis",
        "E|{S} {V:se montrer} {A:curieux/curieuse} en TP",
        "E|très bonnes observations au microscope",
        "C|les schémas sont imprécis",
        "C|les connaissances restent fragiles",
        "C|les schémas ne sont pas [légendés]",
        "C|les comptes rendus sont insuffisamment [rédigés]",
        "C|manque de [précision] dans les observations",
        "C|{S} {NV*:apprendre:pas} le vocabulaire scientifique",
        "K|{IMP:soigner} les schémas",
        "K|il faudra apprendre le vocabulaire scientifique",
        "K|la précision des schémas est à ne pas [négliger]",
    ]),
    'physique-chimie': ('en physique-chimie', [
        "E|bonne démarche expérimentale",
        "E|{S} {V:manipuler} avec soin en TP",
        "E|les conversions d'unités sont maîtrisées",
        "C|les conversions d'unités posent problème",
        "C|les calculs sont souvent faux",
        "C|les formules ne sont pas [connues]",
        "C|{S} {NV*:respecter:pas} les consignes de sécurité en TP",
        "C|manque de [soin] en TP",
        "C|calculs non [justifiés]",
        "C|{S} {NV*:indiquer:jamais} les unités",
        "K|{IMP:apprendre} les formules du cours",
        "K|{NIMP*:oublier:pas} les unités",
        "K|attention aux unités",
    ]),
    'anglais': ('en anglais', [
        "E|bonne prononciation",
        "E|{S} {V:participer} volontiers à l'oral",
        "E|très bonne compréhension orale",
        "C|l'oral reste hésitant",
        "C|le vocabulaire est limité",
        "C|{S} {NV*:prendre:jamais} la parole",
        "C|le vocabulaire n'est pas [appris]",
        "C|manque de [vocabulaire]",
        "C|les verbes irréguliers ne sont pas [maîtrisés]",
        "C|la compréhension écrite est insuffisamment [travaillée]",
        "K|{NIMP*:hésiter:pas} à prendre la parole",
        "K|il ne faut pas avoir [peur] de l'oral",
        "K|{IMP:apprendre} les verbes irréguliers",
    ]),
    'espagnol': ('en espagnol', [
        "E|bonne aisance à l'oral",
        "E|{S} {V:s'exprimer} avec spontanéité",
        "E|la conjugaison est bien maîtrisée",
        "C|la conjugaison reste fragile",
        "C|l'accent est encore approximatif",
        "C|la conjugaison n'est pas [maîtrisée]",
        "C|{S} {NV*:participer:jamais} à l'oral",
        "C|manque de [vocabulaire]",
        "C|les leçons de conjugaison ne sont pas [apprises]",
        "K|{IMP:réviser} la conjugaison",
        "K|{NIMP*:hésiter:pas} à prendre la parole",
        "K|l'apprentissage du vocabulaire est à ne pas [négliger]",
    ]),
    'allemand': ('en allemand', [
        "E|les déclinaisons sont bien maîtrisées",
        "E|bonne prononciation",
        "E|{S} {V:progresser} nettement à l'oral",
        "C|les déclinaisons restent fragiles",
        "C|le genre des noms est mal connu",
        "C|les déclinaisons ne sont pas [maîtrisées]",
        "C|le genre des noms n'est pas [appris]",
        "C|{S} {NV*:prendre:guère} la parole",
        "C|manque de [vocabulaire]",
        "K|{IMP:apprendre} le genre des noms",
        "K|{NIMP*:négliger:pas} les déclinaisons",
    ]),
    'eps': ('en EPS', [
        "E|très bon engagement physique",
        "E|{S} {V:s'investir} pleinement dans toutes les activités",
        "E|bon esprit d'équipe",
        "E|{S} {V:progresser} nettement en natation",
        "C|attitude passive en cours",
        "C|{S} {V:être} souvent {A:dispensé/dispensée}",
        "C|{S} {V:venir} souvent sans [tenue] de sport",
        "C|{S} {NV*:s'échauffer:pas} correctement",
        "C|manque d'[engagement]",
        "C|dispenses non [justifiées]",
        "C|{S} {NV:être:pas assez} [{A:investi/investie}] en natation",
        "C|{S} {NV*:respecter:pas} les règles du jeu",
        "K|{NIMP*:oublier:pas} {POSF} tenue de sport",
        "K|{IMP:s'engager} davantage dans les sports collectifs",
        "K|l'échauffement est à ne pas [négliger]",
    ]),
    'musique': ('en éducation musicale', [
        "E|belle participation au chant choral",
        "E|{S} {V:chanter} avec justesse",
        "E|bonne écoute en classe",
        "C|les connaissances en histoire des arts sont fragiles",
        "C|la voix reste timide",
        "C|{S} {NV*:participer:pas} aux activités de chant",
        "C|manque d'[écoute]",
        "C|{S} {NV*:chanter:jamais}",
        "C|le vocabulaire musical n'est pas [maîtrisé]",
        "K|{NIMP*:hésiter:pas} à chanter",
        "K|il faudra apprendre le vocabulaire musical",
    ]),
    'arts-plastiques': ('en arts plastiques', [
        "E|productions originales et soignées",
        "E|{S} {V:faire} preuve de créativité",
        "E|{S} {V:présenter} des travaux personnels et réfléchis",
        "C|les travaux sont souvent inachevés",
        "C|les productions manquent un peu d'originalité",
        "C|les productions ne sont pas [terminées]",
        "C|{S} {NV*:apporter:jamais} {POS} matériel",
        "C|travaux non [rendus]",
        "C|manque d'[imagination]",
        "C|travaux insuffisamment [aboutis]",
        "K|{IMP:prendre} le temps de terminer {POSP} travaux",
        "K|{NIMP*:oublier:pas} {POS} matériel d'arts plastiques",
    ]),
    'technologie': ('en technologie', [
        "E|bon travail en projet",
        "E|{S} {V:maîtriser} bien les outils numériques",
        "E|{S} {V:travailler} efficacement en groupe",
        "C|le dossier est incomplet",
        "C|le travail en groupe est difficile",
        "C|le dossier n'est pas [terminé]",
        "C|{S} {NV*:s'impliquer:guère} dans le projet de groupe",
        "C|manque d'[autonomie]",
        "C|dossier non [rendu]",
        "C|le cahier des charges n'est pas [respecté]",
        "K|{IMP:s'impliquer} davantage dans le projet",
        "K|la tenue du dossier est à ne pas [négliger]",
    ]),
}

CONSEIL_SPEC = [
    "EP|félicitations du conseil de classe",
    "EP|le conseil de classe adresse ses félicitations",
    "EP|compliments du conseil de classe",
    "EP|encouragements du conseil de classe",
    "EP|le conseil de classe {LE} encourage à poursuivre ainsi",
    "E|bon trimestre dans toutes les matières",
    "E|résultats très satisfaisants dans l'ensemble des matières",
    "C|avertissement pour le travail",
    "C|avertissement pour le comportement",
    "C|mise en garde pour le travail",
    "C|trimestre très insuffisant dans plusieurs matières",
    "C|des résultats en baisse dans plusieurs matières",
    "C|le conseil de classe ne peut pas [accorder] les encouragements",
    "C|les efforts ne sont pas [suffisants] pour obtenir les encouragements",
    "C|résultats inégaux selon les matières",
    "K|le conseil attend un sursaut au prochain trimestre",
    "K|le conseil de classe ne [doute] pas de {POSP} capacités",
    "K|le conseil de classe compte sur {SOI} pour le trimestre prochain",
]

CATS = list(SPEC) + ['vie-scolaire', 'conseil-de-classe']


def pool(cat):
    """Liste (type, texte) des modèles utilisables pour la catégorie."""
    if cat == 'vie-scolaire':
        mods, d = COMPORTEMENT, ''
    elif cat == 'conseil-de-classe':
        mods = CONSEIL_SPEC * 2 + GEN_TRAVAIL + COMPORTEMENT
        d = "dans l'ensemble des matières"
    else:
        d, spec = SPEC[cat]
        mods = spec * 3 + GEN_TRAVAIL + COMPORTEMENT[:12]
    out = []
    for m in mods:
        t, txt = m.split('|', 1)
        out.append((t[0], txt.replace('{D}', d).replace('  ', ' ').strip(), t.endswith('P')))
    return out


POOLS = {c: pool(c) for c in CATS}

# --------------------------------------------------------------------------
# Rendu
# --------------------------------------------------------------------------
JETON = re.compile(r"\{([^{}]+)\}")
H_ASPIRE = ('hauteur', 'haut', 'honte', 'hâte', 'hasard')
ELISION = re.compile(r"\b(ne|se|te|de|que|le|la|me|je) (\[?)(?=([aeiouyéèêàâîôûœh]\w*))")


def eliser(t):
    def rep(m):
        if m.group(3) in H_ASPIRE:
            return m.group(0)
        return m.group(1)[:-1] + "'" + m.group(2)
    t = ELISION.sub(rep, t)
    t = re.sub(r"\bsi (\[?)il", r"s'\1il", t)
    return t


def rendre_modele(txt, p):
    def rep(m):
        parts = m.group(1).split(':')
        k = parts[0]
        if k == 'S':
            return p.sujet()
        if k in ('V', 'V*'):
            return p.present(parts[1], k == 'V*')
        if k in ('NV', 'NV*'):
            return p.neg_present(parts[1], parts[2], k == 'NV*')
        if k == 'IMP':
            return p.imperatif(parts[1])
        if k in ('NIMP', 'NIMP*'):
            return p.neg_imperatif(parts[1], parts[2], k == 'NIMP*')
        if k in ('INF', 'INF*'):
            return p.infinitif(parts[1], k == 'INF*')
        if k == 'A':
            return p.adj(parts[1])
        return p.simple(k)
    return JETON.sub(rep, txt)


CONTRASTE = [" mais ", ", mais ", ". Cependant, ", " ; cependant, ", ". Toutefois, ",
             " ; toutefois, ", ". Néanmoins, ", ", néanmoins "]
VERS_CONSEIL = [". ", " : ", " ; ", ". ", ". "]
MEME_SUJET = [" et ", " et ", " car ", ", ", " ; "]
MEME_AUTRE = [", ", " ; ", ". "]
CONSEIL_CONSEIL = [". ", " et ", " ; "]

SEQUENCES = [
    ('E',), ('C',), ('K',),
    ('E', 'C'), ('C', 'E'), ('E', 'K'), ('C', 'K'), ('E', 'E'), ('C', 'C'),
    ('E', 'C', 'K'), ('C', 'E', 'K'), ('E', 'E', 'K'), ('C', 'C', 'K'), ('E', 'K', 'K'),
    ('E', 'C', 'K', 'K'), ('E', 'E', 'C', 'K'), ('C', 'C', 'E', 'K'), ('E', 'C', 'C', 'K'),
]
POIDS_SEQ = [4, 3, 2, 6, 3, 6, 6, 3, 3, 8, 4, 4, 5, 3, 3, 3, 2, 3]

MOTS_LIBRES = {'classe', 'trimestre', 'conseil', 'matières', 'ensemble', 'davantage',
               'toujours', 'souvent', 'pendant'}
MOT = re.compile(r"[a-zàâäçéèêëîïôöùûüœæ]+")


def capitaliser(t):
    t = t[0].upper() + t[1:]
    return re.sub(r"([.!?] )(\[?)([a-zàâéèêîôûç])",
                  lambda m: m.group(1) + m.group(2) + m.group(3).upper(), t)


def generer_une(rng, cat, sans_neg):
    kinds = ['il', 'elle', 'vous'] if cat in ('vie-scolaire', 'conseil-de-classe') \
        else ['il', 'il', 'elle', 'elle', 'tu', 'vous', 'vous']
    p = Personne(rng, kinds)
    seq = rng.choices(SEQUENCES, POIDS_SEQ)[0]
    pl = POOLS[cat]
    choisis = []
    for t in seq:
        cands = [m for m in pl if m[0] == t and m[1] not in choisis]
        if 'C' in seq:  # pas d'éloge appuyé ni de « continuez » après une critique
            cands = [m for m in cands if not m[2]]
        if p.troisieme:
            cands = [m for m in cands if 'IMP:' not in m[1] and 'IMP*:' not in m[1]]
        if sans_neg:
            cands = [m for m in cands if '[' not in m[1]]
        if not cands:
            return None
        choisis.append(rng.choice(cands)[1])
    morceaux = []
    rendus = []
    for i, txt in enumerate(choisis):
        if i > 0:
            a, b = seq[i - 1], seq[i]
            if b == 'K' and a == 'K':
                c = rng.choice(CONSEIL_CONSEIL)
            elif b == 'K':
                c = rng.choice(VERS_CONSEIL)
            elif a != b and 'K' not in (a, b):
                c = rng.choice(CONTRASTE)
            elif txt.startswith('{S}'):
                c = rng.choice(MEME_SUJET)
            else:
                c = rng.choice(MEME_AUTRE)
            morceaux.append(c)
        r = rendre_modele(txt, p)
        rendus.append(r)
        morceaux.append(r)
    # Pas deux propositions qui reprennent le même mot long (évite les redites
    # et les contradictions du type « ne perturbe jamais » / « ne doit plus perturber »).
    vus_mots = {}
    for i, r in enumerate(rendus):
        for w in set(MOT.findall(r.replace('[', '').replace(']', '').lower())):
            if len(w) >= 6 and w not in MOTS_LIBRES:
                cle = w[:6]
                if vus_mots.get(cle, i) != i:
                    return None
                vus_mots[cle] = i
    t = ''.join(morceaux)
    t = eliser(t)
    fin = ' !' if (seq[-1] == 'K' and rng.random() < 0.25) else '.'
    t = capitaliser(t) + fin
    nies = [w.lower() for w in re.findall(r"\[([^\[\]]+)\]", t)]
    phrase = t.replace('[', '').replace(']', '')
    # Rejet des cas ambigus : un mot nié qui apparaît aussi ailleurs non nié.
    toks = MOT.findall(phrase.lower())
    for w in set(nies):
        if toks.count(w) != nies.count(w):
            return None
    return phrase, nies


def generer():
    rng = random.Random(GRAINE)
    vus = set()
    out = []
    essais = 0
    while len(out) < CIBLE:
        essais += 1
        if essais > CIBLE * 50:
            raise SystemExit('trop d’essais : pas assez de phrases distinctes')
        cat = CATS[len(out) % len(CATS)] if rng.random() < 0.5 else rng.choice(CATS)
        r = generer_une(rng, cat, rng.random() < 0.42)
        if r is None or r[0] in vus:
            continue
        vus.add(r[0])
        out.append({'phrase': r[0], 'nies': r[1], 'cat': cat})
    return out


def verifier(chemin):
    with open(chemin, encoding='utf-8') as f:
        data = json.load(f)  # erreur si JSON invalide
    erreurs = []
    if not isinstance(data, list):
        erreurs.append('pas un tableau')
        data = []
    vus = set()
    for i, o in enumerate(data):
        ph = o.get('phrase')
        if not isinstance(ph, str) or not isinstance(o.get('nies'), list) or not isinstance(o.get('cat'), str):
            erreurs.append('objet %d mal formé' % i)
            continue
        if ph in vus:
            erreurs.append('doublon : %s' % ph)
        vus.add(ph)
        toks = set(MOT.findall(ph.lower()))
        for w in o['nies']:
            if w != w.lower() or w not in toks:
                erreurs.append('mot nié absent (%s) : %s' % (w, ph))
        if '[' in ph or ']' in ph or '{' in ph or '}' in ph:
            erreurs.append('reste de balise : %s' % ph)
    sans = sum(1 for o in data if not o.get('nies'))
    if data and sans < 0.35 * len(data):
        erreurs.append('moins de 35 %% sans négation (%d/%d)' % (sans, len(data)))
    if erreurs:
        for e in erreurs[:30]:
            print('ERREUR', e, file=sys.stderr)
        raise SystemExit('%d erreur(s)' % len(erreurs))
    return data, sans


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage : gen_appreciations.py <sortie.json>')
    data = generer()
    with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    data, sans = verifier(sys.argv[1])
    print('%d phrases, %d sans négation (%.1f %%)' % (len(data), sans, 100.0 * sans / len(data)))


if __name__ == '__main__':
    main()
