# Convertit le modèle du relecteur (dossier modele/) au format ONNX, puis le compresse (poids sur 8 bits),
# pour le faire tourner dans le navigateur (ONNX Runtime Web). Entrées : input_ids, attention_mask ;
# sortie : logits [lot, jetons, 2] (nie, att) avant sigmoïde.
# Usage : python onnx_export.py [dossier modele] [dossier sortie]
import os, sys, torch, torch.nn as nn
for _k, _v in (('HF_HUB_OFFLINE', '1'), ('TRANSFORMERS_OFFLINE', '1'), ('USE_HUB_KERNELS', '0')): os.environ.setdefault(_k, _v)
from transformers import AutoModel, AutoTokenizer

M = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modele')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'onnx')
os.makedirs(OUT, exist_ok=True)

class Complet(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = AutoModel.from_pretrained(M, torch_dtype=torch.float32, attn_implementation='eager')
        self.tete = nn.Linear(self.enc.config.hidden_size, 2)
        self.tete.load_state_dict({k: v.float() for k, v in torch.load(os.path.join(M, 'tete.pt'), map_location='cpu').items()})
    def forward(self, input_ids, attention_mask):
        return self.tete(self.enc(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state)

m = Complet().eval()
tok = AutoTokenizer.from_pretrained(M)
e = tok([['Il', 'ne', 'travaille', 'pas', 'assez', '.']], is_split_into_words=True, return_tensors='pt')
f32 = os.path.join(OUT, 'relecteur-f32.onnx')
torch.onnx.export(m, (e['input_ids'], e['attention_mask']), f32, input_names=['input_ids', 'attention_mask'], output_names=['logits'],
                  dynamic_axes={'input_ids': {0: 'lot', 1: 'jetons'}, 'attention_mask': {0: 'lot', 1: 'jetons'}, 'logits': {0: 'lot', 1: 'jetons'}},
                  opset_version=17, dynamo=False)
from onnxruntime.quantization import quantize_dynamic, QuantType
q8 = os.path.join(OUT, 'relecteur-int8.onnx')
quantize_dynamic(f32, q8, weight_type=QuantType.QInt8)
import onnxruntime as ort, numpy as np
with torch.no_grad(): ref = m(e['input_ids'], e['attention_mask']).numpy()
for p in (f32, q8):
    s = ort.InferenceSession(p, providers=['CPUExecutionProvider'])
    o = s.run(None, {'input_ids': e['input_ids'].numpy(), 'attention_mask': e['attention_mask'].numpy()})[0]
    print(os.path.basename(p), f'{os.path.getsize(p) / 1e6:.0f} Mo', 'écart max des logits', float(np.abs(o - ref).max()))
