# Entraîne le modèle du relecteur : CamemBERT-base ré-entraîné à repérer les mots niés et les mots attendus.
# Même méthode que tests/reseau/grand.py (essai du 2026-12-04 : 97,8 % des attentes sur un jeu de test jamais vu),
# mais sur TOUTES les phrases étiquetées (apprentissage + validation + test), puisque la mesure est faite.
# Sortie : un dossier « modele » (encodeur en float16, tête, découpeur) d'environ 225 Mo.
# Usage (GPU) : python entrainer.py <dossier données (jsonl de tests/reseau/donnees.py)> <camembert-base> <sortie> [époques]
import json, sys, os, time, torch, torch.nn as nn
from transformers import AutoTokenizer, AutoModel

D, MOD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EPOQUES = int(sys.argv[4]) if len(sys.argv) > 4 else 3
torch.manual_seed(0)
tok = AutoTokenizer.from_pretrained(MOD)
A = [json.loads(l) for n in ('apprentissage', 'validation', 'test') for l in open(os.path.join(D, n + '.jsonl'), encoding='utf-8')]

enc = AutoModel.from_pretrained(MOD).cuda()
tete = nn.Linear(enc.config.hidden_size, 2).cuda()
params = list(enc.parameters()) + list(tete.parameters())
opt = torch.optim.AdamW(params, lr=3e-5, weight_decay=0.01)
TAILLE = 32
total = EPOQUES * (len(A) + TAILLE - 1) // TAILLE
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / 500) * max(0.0, 1 - s / total))
bce = nn.BCEWithLogitsLoss(reduction='none')

def lot(xs):
    e = tok([x['mots'] for x in xs], is_split_into_words=True, truncation=True, max_length=256, padding=True, return_tensors='pt')
    y = torch.full((len(xs), e['input_ids'].shape[1], 2), -1.0)
    for b, x in enumerate(xs):
        vus = set()
        for t, w in enumerate(e.word_ids(b)):
            if w is None or w in vus: continue
            vus.add(w); y[b, t, 0] = x['nie'][w]
            if x['att'] is not None: y[b, t, 1] = x['att'][w]
    return e['input_ids'], e['attention_mask'], y

t0 = time.time(); g = torch.Generator().manual_seed(0)
for ep in range(EPOQUES):
    ordre = torch.randperm(len(A), generator=g).tolist()
    for i in range(0, len(A), TAILLE):
        ids, mk, y = lot([A[j] for j in ordre[i:i + TAILLE]])
        z = tete(enc(input_ids=ids.cuda(), attention_mask=mk.cuda()).last_hidden_state); y = y.cuda()
        m = (y >= 0).float()
        perte = (bce(z, y.clamp(min=0)) * m).sum() / m.sum().clamp(min=1)
        perte.backward(); nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); opt.zero_grad()
    print(f'époque {ep + 1} : {time.time() - t0:.0f} s, dernière perte {perte.item():.4f}', flush=True)

os.makedirs(OUT, exist_ok=True)
enc.half().save_pretrained(OUT)
tok.save_pretrained(OUT)
torch.save(tete.half().state_dict(), os.path.join(OUT, 'tete.pt'))
json.dump({'phrases': len(A), 'epoques': EPOQUES, 'base': 'almanach/camembert-base a75967561c78f2aa81cc41045378d3b4ee25af9e',
           'mesure': "essai du 2026-12-04, jeu de test de 5 000 phrases : négations 100 %, attentes 97,8 % de phrases justes"},
          open(os.path.join(OUT, 'relecteur.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('modèle écrit dans', OUT)
