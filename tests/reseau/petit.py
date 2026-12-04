# Petit modèle (à embarquer éventuellement dans l'appli) : chaque mot est lu par ses caractères (CNN), puis la phrase
# par un LSTM bidirectionnel ; deux têtes (nie, att). Apprend des étiquettes des jeux ET des probabilités du grand
# modèle (distillation), ce qui donne aussi des étiquettes d'attente aux phrases qui n'en ont pas.
# Usage : python petit.py <dossier données> <dossier du grand modèle (pred_apprentissage.jsonl) ou -> <dossier sortie> [époques]
import json, sys, os, time, torch, torch.nn as nn

D, MAITRE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EPOQUES = int(sys.argv[4]) if len(sys.argv) > 4 else 12
os.makedirs(OUT, exist_ok=True)
torch.manual_seed(0)
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
lire = lambda p: [json.loads(l) for l in open(p, encoding='utf-8')]
A, V, T = (lire(os.path.join(D, n + '.jsonl')) for n in ('apprentissage', 'validation', 'test'))
M = lire(os.path.join(MAITRE, 'pred_apprentissage.jsonl')) if MAITRE != '-' else None

CAR = {c: i + 2 for i, c in enumerate(sorted({c for x in A for w in x['mots'] for c in w.lower()}))}   # 0 bourrage, 1 inconnu
MAXC = 20

def code(w):
    w = w.lower()[:MAXC]
    return [CAR.get(c, 1) for c in w] + [0] * (MAXC - len(w))

class Petit(nn.Module):
    def __init__(self, nc, dc=24, nf=96, h=96):
        super().__init__()
        self.emb = nn.Embedding(nc, dc, padding_idx=0)
        self.conv = nn.Conv1d(dc, nf, 3, padding=1)
        self.maj = nn.Embedding(2, 8)                   # majuscule initiale
        self.lstm = nn.LSTM(nf + 8, h, num_layers=2, bidirectional=True, batch_first=True, dropout=0.2)
        self.tete = nn.Linear(2 * h, 2)
    def forward(self, c, maj):
        B, L, C = c.shape
        e = self.emb(c.view(B * L, C)).transpose(1, 2)
        w = torch.relu(self.conv(e)).max(dim=2).values.view(B, L, -1)
        o, _ = self.lstm(torch.cat([w, self.maj(maj)], dim=2))
        return self.tete(o)

def lot(xs, ms=None):
    L = max(len(x['mots']) for x in xs)
    c = torch.zeros(len(xs), L, MAXC, dtype=torch.long); mj = torch.zeros(len(xs), L, dtype=torch.long)
    y = torch.full((len(xs), L, 2), -1.0); q = torch.full((len(xs), L, 2), -1.0)
    for b, x in enumerate(xs):
        for i, w in enumerate(x['mots']):
            c[b, i] = torch.tensor(code(w)); mj[b, i] = int(w[:1].isupper())
            y[b, i, 0] = x['nie'][i]
            if x['att'] is not None: y[b, i, 1] = x['att'][i]
            if ms is not None: q[b, i, 0], q[b, i, 1] = ms[b]['p_nie'][i], ms[b]['p_att'][i]
    return c, mj, y, q

m = Petit(len(CAR) + 2).to(dev)
print('paramètres :', sum(p.numel() for p in m.parameters()))
opt = torch.optim.AdamW(m.parameters(), lr=2e-3, weight_decay=1e-4)
bce = nn.BCEWithLogitsLoss(reduction='none')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesure import mesurer, afficher

def predire(xs):
    m.eval(); res = []
    with torch.no_grad():
        for i in range(0, len(xs), 256):
            c, mj, _, _ = lot(xs[i:i + 256])
            p = torch.sigmoid(m(c.to(dev), mj.to(dev))).cpu()
            for b, x in enumerate(xs[i:i + 256]):
                n = len(x['mots'])
                res.append({'nies': [x['mots'][k] for k in range(n) if p[b, k, 0] > 0.5],
                            'att': [x['mots'][k] for k in range(n) if p[b, k, 1] > 0.5 and p[b, k, 0] <= 0.5]})
    m.train(); return res

def ecrire(nom, P):
    with open(os.path.join(OUT, nom), 'w', encoding='utf-8') as o:
        for p in P: o.write(json.dumps(p, ensure_ascii=False) + '\n')

t0 = time.time(); g = torch.Generator().manual_seed(0); TAILLE = 64; meilleur = -1
for ep in range(EPOQUES):
    ordre = torch.randperm(len(A), generator=g).tolist()
    for i in range(0, len(A), TAILLE):
        idx = ordre[i:i + TAILLE]
        c, mj, y, q = lot([A[j] for j in idx], [M[j] for j in idx] if M else None)
        z = m(c.to(dev), mj.to(dev)); y, q = y.to(dev), q.to(dev)
        my, mq = (y >= 0).float(), (q >= 0).float()
        perte = (bce(z, y.clamp(min=0)) * my).sum() / my.sum().clamp(min=1)
        if M: perte = perte + 0.5 * (bce(z, q.clamp(min=0)) * mq).sum() / mq.sum().clamp(min=1)
        perte.backward(); nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); opt.zero_grad()
    ecrire('pred_validation.jsonl', predire(V))
    r = mesurer(os.path.join(D, 'validation.jsonl'), os.path.join(OUT, 'pred_validation.jsonl'))
    afficher(r, f'validation, époque {ep + 1} ({time.time() - t0:.0f} s)'); sys.stdout.flush()
    score = r['négations']['justes'] + r['attentes']['justes']
    if score > meilleur:
        meilleur = score; torch.save({'etat': m.state_dict(), 'car': CAR}, os.path.join(OUT, 'petit.pt'))
m.load_state_dict(torch.load(os.path.join(OUT, 'petit.pt'))['etat'])
ecrire('pred_test.jsonl', predire(T))   # mesuré une seule fois, plus tard, par final.py
