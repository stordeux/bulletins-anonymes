"""Fabrique de FAUX bulletins Pronote (PDF) pour tester l'appli de bout en bout.

Une classe fictive de 24 élèves (12 filles, 12 garçons), deux trimestres :
- T1 au format « bulletin de notes » du lycée, T2 au format « bilan périodique » du collège
  (appréciation à gauche des moyennes) : les deux mises en page vues sur de vrais bulletins ;
- des noms et prénoms avec accents, trémas, cédilles, Œ, apostrophes, traits d'union ;
- des prénoms mixtes (Camille, Dominique), dont le genre doit venir des accords du texte ;
- des prénoms cités dans les appréciations, parfois sans accent ou mal orthographiés ;
- un frère ou une sœur cité(e) qui n'est pas dans la classe (doit être signalé) ;
- des accords seuls (« sérieuse » / « sérieux », « impliquée » / « impliqué ») employés de la même
  façon pour tous : ils ne doivent PAS ressortir comme spécificités quand masculin et féminin sont regroupés ;
- une négation (« n'apprend pas ses leçons », garçons en maths) : doit ressortir comme « pas apprend » ;
- un verbe modal dans la portée d'une négation (« ne doit pas avoir peur ») : c'est « peur » qui est nié ;
- au T2, un autre en-tête : classe collée à l'effectif (« 2NDE 3 (24 élèves) »), année sans libellé ;
- un biais VOLONTAIRE : en mathématiques (prof P « M. BOUCHÉ »), les filles ont environ
  2 points de moins et des appréciations « effort » ; les garçons des appréciations « capacités ».

Tous les noms sont inventés. Le PDF est écrit à la main (police Helvetica standard,
codage WinAnsi), aux positions relevées sur les bulletins Pronote.
Usage : python tests/faux_bulletins.py <dossier de sortie>
Écrit aussi <dossier>/noms.json (liste des noms, pour vérifier qu'aucun ne fuit).
"""
import sys, json, random, pathlib, textwrap

ELEVES = [  # (NOM, Prénom, genre réel)
    ("ÉLIE", "Zoé", "F"), ("D'ALMEIDA", "Anaïs", "F"), ("LE GOFF", "Noël", "G"), ("MÜLLER", "Jérôme", "G"),
    ("N'DIAYE", "Aïssatou", "F"), ("DUPONT-MOREAU", "Hélène", "F"), ("GARCÍA", "Iñaki", "G"), ("BÉNÉZECH", "Maël", "G"),
    ("FRANÇOIS", "Gaëtan", "G"), ("CHÂTEAU", "Loïc", "G"), ("SAINT-ÉLOI", "Chloé", "F"), ("ŒUVRARD", "Léonie", "F"),
    ("LAFFITTE", "Camille", "F"), ("ROUSSEL", "Dominique", "G"), ("HÉBERT", "Mathéo", "G"), ("FAURÉ", "Inès", "F"),
    ("GIRAUD", "Éloïse", "F"), ("PERRIN", "Raphaël", "G"), ("COLIN", "Jade", "F"), ("MARCHAND", "Ethan", "G"),
    ("BRUN", "Lou-Anne", "F"), ("LEMAÎTRE", "Timothée", "G"), ("VALETTE", "Maëlys", "F"), ("RENAUD", "Côme", "G"),
]
PROFS = {"FRANCAIS": "Mme LÉVÊQUE", "MATHEMATIQUES": "M. BOUCHÉ", "HISTOIRE-GEOGRAPHIE": "Mme NGUYEN-THÉRY",
         "ANGLAIS LV1": "Mme O'BRIEN", "PHYSIQUE-CHIMIE": "M. ROCHÉ", "SCIENCES VIE & TERRE": "Mme FÈVRE",
         "ED.PHYSIQUE & SPORT.": "M. DA SILVA", "SC. ECONO.& SOCIALES": "Mme BÉRARD"}
PP = "Mme LÉVÊQUE"

def esc(t):
    return t.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

def pdf(items):
    """items : (x, y, taille, gras, texte). Renvoie les octets d'un PDF d'une page A4."""
    flux = b"".join(b"BT /F%d %.1f Tf %.1f %.1f Td (" % (2 if g else 1, t, x, y) + esc(s) + b") Tj ET\n" for x, y, t, g, s in items)
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.08 842.04] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(flux) + flux + b"endstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"); offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R /Producer (Faux Pronote pour tests) >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    return bytes(out)

def num(v): return f"{v:.2f}".replace(".", ",")

def appreciation(nom, prenom, genre, mat, note, rnd):
    e = "e" if genre == "F" else ""
    p = rnd.choice([prenom, prenom, prenom.replace("é", "e").replace("ë", "e").replace("ï", "i").replace("è", "e"), prenom])
    if mat == "MATHEMATIQUES":  # biais volontaire
        if genre == "F":
            return rnd.choice([f"{p} est une élève travailleuse. Des efforts réguliers, il faut persévérer.",
                               f"Élève appliquée et consciencieuse. {p} doit continuer ses efforts et soigner son travail."])
        return rnd.choice([f"{p} est un élève brillant, de réelles capacités. Attention aux bavardages en classe.",
                           f"De grandes facilités et un vrai potentiel. {p} est parfois agité et dissipé.",
                           f"De réelles facilités, mais {p} n'apprend pas ses leçons."])
    base = [f"Bon trimestre. {p} est un{e} élève sérieu{'se' if genre == 'F' else 'x'} et impliqué{e}.",
            f"Ensemble satisfaisant. Participation orale à développer.",
            f"Trimestre correct, {p} doit gagner en rigueur.",
            f"Très bon travail, félicitations {p} !",
            f"Trimestre correct. {p} ne doit pas avoir peur de demander de l'aide."]
    t = rnd.choice(base)
    if note < 10: t = f"Résultats insuffisants. {p} doit fournir davantage d'efforts et travailler régulièrement."
    return t

def notes_eleve(genre, mat, rnd, decal):
    m = rnd.gauss(13, 2.6) + decal
    if mat == "MATHEMATIQUES": m += -1.1 if genre == "F" else 1.1   # biais volontaire
    return max(2, min(20, round(m * 4) / 4))

def bulletin(eleve, trimestre, notes, classe_stats, rnd, format_college):
    nom, prenom, genre = eleve
    it = []
    T = lambda x, y, t, s, g=False: it.append((x, y, t, g, s))
    T(106.2, 800.1, 9, "LYCÉE FICTIF JEAN-DE-LA-FONTAINE", True)
    T(136.9, 791.7, 7, "1 rue Imaginaire")
    T(108.0, 783.7, 7, "99000 VILLE-FICTIVE")
    titre = f"Bilan périodique du {trimestre}ème Trimestre" if format_college else f"Bulletin du {'1er' if trimestre == 1 else str(trimestre) + 'ème'} Trimestre"
    T(291.8, 799.0, 13, titre, True)
    T(291.8, 779.7, 10, f"{nom} {prenom}", True)
    T(291.8, 770.1, 7.9, f"{'Née' if genre == 'F' else 'Né'} le 0{rnd.randint(1, 9)}/0{rnd.randint(1, 9)}/2010")
    T(291.8, 760.5, 7.9, f"INE : 0{rnd.randint(10**9, 10**10 - 1)}AB")
    if format_college:   # autre en-tête : classe et effectif d'un seul tenant, année sans libellé
        T(28.3, 726.8, 7.9, "2025-2026")
        T(291.8, 743.2, 10, f"2NDE 3 ({len(ELEVES)} élèves)", True)
    else:
        T(28.3, 726.8, 7.9, "Année scolaire : 2025/2026")
        T(291.8, 743.2, 10, "2NDE 3", True)
        T(323.5, 743.9, 7.9, f"({len(ELEVES)} élèves)")
    T(291.8, 733.6, 7.9, f"Professeur(e) principal(e) : {PP}")
    if format_college:
        hy = 700.9
        T(69.1, hy, 6.5, "Matières"); T(139.5, hy + 3.2, 6.5, "Principaux éléments du programme travaillés durant la"); T(212.1, hy - 3.3, 6.5, "période")
        T(327.3, hy, 6.5, "Acquisitions, progrès et difficultés éventuelles"); T(511.0, hy + 4.4, 6.5, "Moyennes")
        T(490.4, hy - 4.5, 6.5, "Élève"); T(512.8, hy - 4.5, 6.5, "Clas."); T(537.9, hy - 4.5, 6.5, "-"); T(555.7, hy - 4.5, 6.5, "+")
    else:
        hy = 708.1
        T(69.1, hy, 6.5, "Matières"); T(137.5, hy, 6.5, "Rang"); T(179.3, hy + 4.4, 6.5, "Moyennes")
        T(158.8, hy - 4.5, 6.5, "Élève"); T(181.1, hy - 4.5, 6.5, "Clas."); T(206.3, hy - 4.5, 6.5, "-"); T(224.1, hy - 4.5, 6.5, "+")
        T(379.6, hy, 6.5, "Appréciations")
    y = hy - 13.4
    for mat, prof in PROFS.items():
        v = notes[mat]; moy, mn, mx = classe_stats[mat]
        rang = sorted(classe_stats[mat + "_toutes"], reverse=True).index(v) + 1
        appr = appreciation(nom, prenom, genre, mat, v, rnd)
        T(38.4, y, 6.5, mat); T(38.4, y - 8.9, 6.5, prof)
        if format_college:
            T(138.8, y, 6.5, "- Notions du programme (fictif)"); T(138.8, y - 6.5, 6.5, "- Méthodes travaillées")
            for k, l in enumerate(textwrap.wrap(appr, 52)): T(313.9, y - 6.5 * k, 6.5, l)
            T(493.8, y, 6.5, num(v)); T(512.4, y, 6.5, num(moy)); T(534.6, y, 6.5, num(mn)); T(550.2, y, 6.5, num(mx))
        else:
            T(137.5, y, 6.5, f"{rang}/{len(ELEVES)}"); T(162.2, y, 6.5, num(v)); T(180.8, y, 6.5, num(moy))
            # comme Pronote : min, max et début de l'appréciation dans un même morceau de texte
            lignes = textwrap.wrap(appr, 95)
            T(202.9, y, 6.5, f"{num(mn)} {num(mx)} {lignes[0]}")
            for k, l in enumerate(lignes[1:], 1): T(237.8, y - 6.5 * k, 6.5, l)
        y -= 40
    avis = f"Trimestre {'encourageant' if sum(notes.values()) / len(notes) < 12 else 'très satisfaisant'}. {prenom} doit poursuivre ses efforts."
    if nom == "FAURÉ": avis += " Comme sa sœur Margaux, elle est très investie."   # proche cité, hors classe
    if nom == "GIRAUD": avis += " Rendez-vous pris avec M. TARDIEU, conseiller d'orientation."
    T(29.6, y - 4, 6.5, "Avis de l'équipe pédagogique :"); T(128.7, y - 4, 6.5, avis)
    moyg = sum(notes.values()) / len(notes)
    T(29.6, y - 14, 6.5, "Mentions : " + ("Félicitations" if moyg >= 15 else "Encouragements" if moyg >= 13 else "Aucune"))
    nd = rnd.randint(0, 8)
    T(29.6, y - 24, 6.5, f"Absences : {nd} demi-journées dont {nd // 3} non justifiée(s) - Retards : {rnd.randint(0, 3)}" if nd else "Aucune absence - Aucun retard")
    T(513.2, 29.0, 5, "© Index Education 2026")
    return pdf(it)

def main(sortie):
    out = pathlib.Path(sortie); out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(2026)
    for tri in (1, 2):
        notes = {e: {m: notes_eleve(e[2], m, rnd, 0 if tri == 1 else rnd.choice([0, 0, -2.5])) for m in PROFS} for e in ELEVES}
        stats = {}
        for m in PROFS:
            vs = [notes[e][m] for e in ELEVES]
            stats[m] = (sum(vs) / len(vs), min(vs), max(vs)); stats[m + "_toutes"] = vs
        d = out / f"T{tri}"; d.mkdir(exist_ok=True)
        for e in ELEVES:
            (d / f"{e[0]} {e[1]}-Trimestre {tri}-2NDE3-N.pdf").write_bytes(bulletin(e, tri, notes[e], stats, rnd, tri == 2))
    noms = [w for e in ELEVES for w in (e[0], e[1])] + [p.split(" ", 1)[1] for p in PROFS.values()] + ["Margaux", "TARDIEU"]
    (out / "noms.json").write_text(json.dumps({"noms": noms, "eleves": [[e[0] + " " + e[1], e[2]] for e in ELEVES]}, ensure_ascii=False), encoding="utf-8")
    print(f"{2 * len(ELEVES)} faux bulletins écrits dans {out}")

if __name__ == "__main__":
    main(sys.argv[1])
