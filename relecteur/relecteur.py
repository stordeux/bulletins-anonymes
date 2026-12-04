# Relecteur « Bulletins anonymes » : un modèle de langue (CamemBERT ré-entraîné) relit la lecture faite par l'appli.
#
# L'appli reste sans IA : elle compte avec ses règles fixes. Le relecteur est un outil SÉPARÉ, installé sur le poste,
# qui tourne hors ligne (aucun envoi). Il lit le fichier lectures.csv de l'export de l'appli (déjà pseudonymisé),
# repère lui-même les mots niés et les mots attendus, et liste les phrases où il n'est pas d'accord avec l'appli,
# pour qu'une personne tranche. Il ne modifie aucun chiffre de l'appli.
#
# Usage : python relecteur.py <export .zip de l'appli, ou lectures.csv> [dossier du modèle] [dossier de sortie]
#   écrit relecture.html (à ouvrir dans le navigateur) et relecture.csv à côté de l'export (ou dans le dossier de sortie).
import csv, html, io, json, os, re, sys, zipfile
# Hors ligne, sans rien télécharger : ni modèle, ni « kernels » de Hugging Face.
for _k, _v in (('HF_HUB_OFFLINE', '1'), ('TRANSFORMERS_OFFLINE', '1'), ('USE_HUB_KERNELS', '0'), ('HF_HUB_DISABLE_TELEMETRY', '1')): os.environ.setdefault(_k, _v)

MOT = re.compile(r"[^\W_][\w-]*|[.,;:!?()]")
HYPHEN = re.compile(r"^(.+)-(vous|toi|nous|moi|le|la|les|lui|leur|en|y)$")

def mots(phrase):
    res = []
    for m in MOT.finditer(phrase.replace("’", "'")):
        w = m.group(0); h = HYPHEN.match(w)
        res += [h.group(1), h.group(2)] if h and not h.group(1).endswith('-t') else [w]
    return res

def lire_lectures(chemin):
    fam = None
    if chemin.lower().endswith('.zip'):
        with zipfile.ZipFile(chemin) as z:
            nom = next((n for n in z.namelist() if n.endswith('lectures.csv')), None)
            if not nom: sys.exit("Cette archive ne contient pas lectures.csv : refaites l'export avec l'appli 1.5.0 ou plus récente.")
            texte = z.read(nom).decode('utf-8-sig')
            nf = next((n for n in z.namelist() if n.endswith('familles.json')), None)
            if nf: fam = json.loads(z.read(nf).decode('utf-8'))
    else:
        texte = open(chemin, encoding='utf-8-sig').read()
        pf = os.path.join(os.path.dirname(os.path.abspath(chemin)), 'familles.json')
        if os.path.exists(pf): fam = json.load(open(pf, encoding='utf-8'))
    return list(csv.DictReader(io.StringIO(texte), delimiter=';')), fam

def compte_familles(lignes, lectures, fam):
    # % d'appréciations (lignes de notes.csv) où au moins un mot compte dans chaque famille, par genre,
    # comme le tableau 4a de l'appli : mot nié ou attendu → famille contraire (réglage « contraire » de l'appli).
    F = fam['familles']; mode = fam.get('negations', 'contraire')
    app = {}
    for l, (nies, att) in zip(lignes, lectures):
        g = l.get('genre_eleve')
        if g not in ('F', 'G'): continue
        cle = l.get('appreciation') or (l['eleve'], l.get('classe'), l.get('annee'), l.get('periode'), l.get('matiere'), l.get('profs'))
        a = app.setdefault(cle, {'g': g, 'k': set()})
        for e in (x.strip() for x in l.get('mots_familles', '').split('|') if x.strip()):
            mot, k = e.rsplit('>', 1)
            if k not in F: continue
            if mot in att: dans = F[k]['contraire'] or k
            elif mot in nies: dans = k if mode == 'garde' else (F[k]['contraire'] if mode == 'contraire' else None)
            else: dans = k
            if dans: a['k'].add(dans)
    n = {'F': 0, 'G': 0}; c = {k: {'F': 0, 'G': 0} for k in F}
    for a in app.values():
        n[a['g']] += 1
        for k in a['k']: c[k][a['g']] += 1
    return n, c

def charger(dossier):
    import torch, torch.nn as nn
    from transformers import AutoTokenizer, AutoModel
    tok = AutoTokenizer.from_pretrained(dossier)
    enc = AutoModel.from_pretrained(dossier, torch_dtype=torch.float32).eval()
    tete = nn.Linear(enc.config.hidden_size, 2)
    tete.load_state_dict({k: v.float() for k, v in torch.load(os.path.join(dossier, 'tete.pt'), map_location='cpu').items()})
    return tok, enc, tete.eval()

def relire(lignes, dossier, seuil=0.5):
    import torch
    torch.set_num_threads(max(1, (os.cpu_count() or 2) - 1))
    tok, enc, tete = charger(dossier)
    res = []
    with torch.no_grad():
        for i in range(0, len(lignes), 32):
            paquet = lignes[i:i + 32]
            ws = [mots(l['phrase']) or ['.'] for l in paquet]
            e = tok(ws, is_split_into_words=True, truncation=True, max_length=256, padding=True, return_tensors='pt')
            p = torch.sigmoid(tete(enc(input_ids=e['input_ids'], attention_mask=e['attention_mask']).last_hidden_state))
            for b, w in enumerate(ws):
                pn, pa, vus = {}, {}, set()
                for t, k in enumerate(e.word_ids(b)):
                    if k is None or k in vus: continue
                    vus.add(k); pn[k], pa[k] = float(p[b, t, 0]), float(p[b, t, 1])
                nies = [w[k] for k in sorted(pn) if pn[k] > seuil]
                att = [w[k] for k in sorted(pa) if pa[k] > seuil and pn[k] <= seuil]
                res.append((nies, att, pn, pa, w))
            print(f'\r{min(i + 32, len(lignes))}/{len(lignes)} phrases relues', end='', flush=True)
    print()
    return res

def ens(s): return set(x.strip().lower() for x in s.split('|') if x.strip())

def main():
    if len(sys.argv) < 2: sys.exit(__doc__ if __doc__ else 'Usage : python relecteur.py <export .zip ou lectures.csv> [modèle] [sortie]')
    source = sys.argv[1]
    dossier = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modele')
    sortie = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(source))
    lignes, fam = lire_lectures(source)
    print(f'{len(lignes)} phrases à relire')
    R = relire(lignes, dossier)
    # Lecture combinée (comme le relecteur du navigateur) : règles corrigées par le modèle quand il est très sûr.
    import math
    S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'combinaison.json')))
    lg = lambda p: math.log(max(p, 1e-9) / max(1 - p, 1e-9))
    C = []
    for l, (nies, att, pn, pa, w) in zip(lignes, R):
        rn, ra = ens(l['mots_nies']), ens(l['mots_attendus']); n2, a2 = [], []
        for k, m in enumerate(w):
            if k not in pn: continue
            if lg(pn[k]) > (S['n_oui'] if m.lower() in rn else S['n_non']): n2.append(m)
            elif lg(pa[k]) > (S['a_oui'] if m.lower() in ra else S['a_non']): a2.append(m)
        C.append((n2, a2, pn, pa, w))
    R = C
    desaccords, stats = [], {'F': [0, 0], 'G': [0, 0], '?': [0, 0]}
    for l, (nies, att, pn, pa, w) in zip(lignes, R):
        o_n, o_a = ens(l['mots_nies']), ens(l['mots_attendus'])
        r_n, r_a = set(x.lower() for x in nies), set(x.lower() for x in att)
        g = l.get('genre_eleve') or '?'; g = g if g in stats else '?'
        stats[g][0] += 1
        if (o_n, o_a) != (r_n, r_a):
            stats[g][1] += 1
            desaccords.append({**l, 'relecteur_nies': ' | '.join(nies), 'relecteur_attendus': ' | '.join(att),
                               'nies_outil_seul': ' | '.join(sorted(o_n - r_n)), 'nies_relecteur_seul': ' | '.join(sorted(r_n - o_n)),
                               'attendus_outil_seul': ' | '.join(sorted(o_a - r_a)), 'attendus_relecteur_seul': ' | '.join(sorted(r_a - o_a))})
    os.makedirs(sortie, exist_ok=True)
    cols = list(lignes[0].keys()) + ['relecteur_nies', 'relecteur_attendus', 'nies_outil_seul', 'nies_relecteur_seul', 'attendus_outil_seul', 'attendus_relecteur_seul'] if lignes else []
    with open(os.path.join(sortie, 'relecture.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=cols, delimiter=';'); wr.writeheader(); wr.writerows(desaccords)
    E = html.escape
    tableau_fam = ''
    if fam and lignes and 'mots_familles' in lignes[0]:
        nA, cA = compte_familles(lignes, [(ens(l['mots_nies']), ens(l['mots_attendus'])) for l in lignes], fam)
        nR, cR = compte_familles(lignes, [(set(x.lower() for x in r[0]), set(x.lower() for x in r[1])) for r in R], fam)
        p = lambda a, b: 100 * a / b if b else 0
        def cell(a, b): return f'{p(a, b):.0f} %'
        ecart = lambda c, n: p(c['F'], n['F']) - p(c['G'], n['G'])
        rangs = ''.join(f"<tr><td>{E(v['titre'])}</td><td>{cell(cA[k]['F'], nA['F'])}</td><td>{cell(cA[k]['G'], nA['G'])}</td><td>{ecart(cA[k], nA):+.0f} pts</td>"
                        f"<td>{cell(cR[k]['F'], nR['F'])}</td><td>{cell(cR[k]['G'], nR['G'])}</td><td>{ecart(cR[k], nR):+.0f} pts</td>"
                        f"<td><b>{ecart(cR[k], nR) - ecart(cA[k], nA):+.0f} pts</b></td></tr>" for k, v in fam['familles'].items())
        tableau_fam = (f"<h2>Vos familles de mots : filles et garçons, selon l'appli et selon le relecteur</h2>"
                       f"<p>Part des appréciations ({nA['F']} de filles, {nA['G']} de garçons) où au moins un mot compte dans la famille. "
                       f"Un mot nié ou attendu compte dans la famille contraire, comme dans l'appli. La dernière colonne dit de combien "
                       f"l'écart filles − garçons change quand on remplace la lecture de l'appli par celle du relecteur.</p>"
                       f"<table><tr><th>Famille</th><th>Filles (appli)</th><th>Garçons (appli)</th><th>Écart (appli)</th>"
                       f"<th>Filles (relecteur)</th><th>Garçons (relecteur)</th><th>Écart (relecteur)</th><th>Différence</th></tr>{rangs}</table>")
    def surligner(ph, rouges, bleus):
        out = []
        for m in re.finditer(r"[^\W_][\w-]*|\W+|_", ph):
            t = m.group(0); k = t.lower()
            out.append(f'<mark class="n">{E(t)}</mark>' if k in rouges else f'<mark class="a">{E(t)}</mark>' if k in bleus else E(t))
        return ''.join(out)
    lignes_html = ''.join(
        f"<tr><td>{E(d['eleve'])} ({E(d.get('genre_eleve') or '?')})</td><td>{E(d.get('matiere', ''))}<br><small>{E(d.get('periode', ''))}</small></td>"
        f"<td>{surligner(d['phrase'], ens(d['relecteur_nies']) | ens(d['mots_nies']), ens(d['relecteur_attendus']) | ens(d['mots_attendus']))}</td>"
        f"<td>{E(d['mots_nies']) or '—'}<br><span class='att'>{E(d['mots_attendus'])}</span></td>"
        f"<td>{E(d['relecteur_nies']) or '—'}<br><span class='att'>{E(d['relecteur_attendus'])}</span></td></tr>" for d in desaccords)
    pc = lambda a, b: f'{100 * b / a:.1f} %' if a else '—'
    page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Relecture des négations et des attentes</title><style>
body{{font:15px/1.45 system-ui,sans-serif;max-width:72rem;margin:auto;padding:1rem;color:#222;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ddd;padding:.4rem;vertical-align:top;text-align:left}}
mark.n{{background:#ffcdd2}}mark.a{{background:#bbdefb}}.att{{color:#1565c0}}.aide{{background:#f3f6fa;padding:.6rem 1rem;border-left:4px solid #3a6ea5}}
</style></head><body><h1>Relecture des négations et des attentes</h1>
<div class="aide"><p>L'appli compte avec des <b>règles fixes</b>. Le <b>relecteur</b> (un modèle de langue, CamemBERT ré-entraîné,
qui a tourné sur ce poste sans rien envoyer) a relu les mêmes phrases. Voici les phrases où ils ne sont pas d'accord :
c'est à vous de trancher. Les chiffres de l'appli ne changent pas.</p>
<p>En <mark class="n">rouge</mark>, un mot lu comme <b>nié</b> ; en <mark class="a">bleu</mark>, un mot lu comme <b>attendu</b> (un reproche),
par l'un ou par l'autre. Mesures sur des phrases fictives jamais vues : 1er jeu (primaire-collège, lycée pro) négations 100 %, attentes 97,8 % (règles : 99,8 % et 94,4 %) ; 2e jeu (vie scolaire, appréciations réalistes) négations 99,7 %, attentes 94,1 % (règles : 99,8 % et 95,6 %). Il peut se tromper aussi.</p></div>
<p><b>{len(lignes)}</b> phrases relues ; <b>{len(desaccords)}</b> désaccords ({pc(len(lignes), len(desaccords))}).
Filles : {stats['F'][1]} sur {stats['F'][0]} phrases ({pc(*stats['F'])}) ; garçons : {stats['G'][1]} sur {stats['G'][0]} ({pc(*stats['G'])}).</p>
{tableau_fam}<h2>Phrases en désaccord</h2><table><tr><th>Élève</th><th>Matière</th><th>Phrase</th><th>Appli (règles)</th><th>Relecteur</th></tr>{lignes_html}</table>
</body></html>"""
    open(os.path.join(sortie, 'relecture.html'), 'w', encoding='utf-8').write(page)
    print(f"{len(desaccords)} désaccords. Résultats : {os.path.join(sortie, 'relecture.html')} et relecture.csv")

if __name__ == '__main__':
    main()
