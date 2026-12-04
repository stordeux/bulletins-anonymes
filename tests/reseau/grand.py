# Grand modèle : CamemBERT-base ré-entraîné à repérer, mot par mot, les mots niés et les mots attendus.
# Deux têtes binaires (nie, att). La perte « att » est masquée pour les phrases dont le jeu n'étiquette pas les attentes.
# Usage (GPU) : python grand.py <dossier données> <dossier camembert-base> <dossier sortie> [époques]
#   écrit modele/, pred_validation.jsonl, pred_test.jsonl, pred_apprentissage.jsonl (étiquettes du maître pour le petit modèle)
import json, sys, os, time, torch, torch.nn as nn
from transformers import AutoTokenizer, AutoModel

D, MOD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EPOQUES = int(sys.argv[4]) if len(sys.argv) > 4 else 3
os.makedirs(OUT, exist_ok=True)
torch.manual_seed(0)
dev = 'cuda'
tok = AutoTokenizer.from_pretrained(MOD)
lire = lambda n: [json.loads(l) for l in open(os.path.join(D, n + '.jsonl'), encoding='utf-8')]
A, V, T = lire('apprentissage'), lire('validation'), lire('test')

class Modele(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = AutoModel.from_pretrained(MOD)
        self.tete = nn.Linear(self.enc.config.hidden_size, 2)
    def forward(self, ids, masque):
        return self.tete(self.enc(input_ids=ids, attention_mask=masque).last_hidden_state)

def lot(xs):
    enc = tok([x['mots'] for x in xs], is_split_into_words=True, truncation=True, max_length=256, padding=True, return_tensors='pt')
    L = enc['input_ids'].shape[1]
    y = torch.full((len(xs), L, 2), -1.0)               # -1 = ignoré
    premiers = []
    for b, x in enumerate(xs):
        vus, pos = set(), {}
        for t, w in enumerate(enc.word_ids(b)):
            if w is None or w in vus: continue
            vus.add(w); pos[w] = t
            y[b, t, 0] = x['nie'][w]
            if x['att'] is not None: y[b, t, 1] = x['att'][w]
        premiers.append(pos)
    return enc['input_ids'], enc['attention_mask'], y, premiers

m = Modele().to(dev)
opt = torch.optim.AdamW(m.parameters(), lr=3e-5, weight_decay=0.01)
TAILLE = 32
pas_total = EPOQUES * (len(A) + TAILLE - 1) // TAILLE
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / 500) * max(0.0, 1 - s / pas_total))
bce = nn.BCEWithLogitsLoss(reduction='none')

def predire(xs, seuil=0.5):
    m.eval(); res = []
    with torch.no_grad():
        for i in range(0, len(xs), 64):
            ids, mk, _, prem = lot(xs[i:i + 64])
            p = torch.sigmoid(m(ids.to(dev), mk.to(dev))).cpu()
            for b, x in enumerate(xs[i:i + 64]):
                pn, pa = [0.0] * len(x['mots']), [0.0] * len(x['mots'])
                for w, t in prem[b].items(): pn[w], pa[w] = float(p[b, t, 0]), float(p[b, t, 1])
                res.append({'nies': [x['mots'][w] for w in range(len(x['mots'])) if pn[w] > seuil],
                            'att': [x['mots'][w] for w in range(len(x['mots'])) if pa[w] > seuil and pn[w] <= seuil],
                            'p_nie': pn, 'p_att': pa})
    m.train(); return res

def ecrire(nom, P):
    with open(os.path.join(OUT, nom), 'w', encoding='utf-8') as o:
        for p in P: o.write(json.dumps(p, ensure_ascii=False) + '\n')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesure import mesurer, afficher
t0 = time.time(); g = torch.Generator().manual_seed(0)
for ep in range(EPOQUES):
    ordre = torch.randperm(len(A), generator=g).tolist()
    for i in range(0, len(A), TAILLE):
        ids, mk, y, _ = lot([A[j] for j in ordre[i:i + TAILLE]])
        z = m(ids.to(dev), mk.to(dev)); y = y.to(dev)
        msk = (y >= 0).float()
        perte = (bce(z, y.clamp(min=0)) * msk).sum() / msk.sum().clamp(min=1)
        perte.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); sched.step(); opt.zero_grad()
    ecrire('pred_validation.jsonl', predire(V))
    afficher(mesurer(os.path.join(D, 'validation.jsonl'), os.path.join(OUT, 'pred_validation.jsonl')), f'validation, époque {ep + 1} ({time.time() - t0:.0f} s)')
    sys.stdout.flush()

torch.save(m.state_dict(), os.path.join(OUT, 'grand.pt'))
ecrire('pred_apprentissage.jsonl', predire(A))
ecrire('pred_test.jsonl', predire(T))   # mesuré une seule fois, plus tard, par final.py (avec le petit modèle)
