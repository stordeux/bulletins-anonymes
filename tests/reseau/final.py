# Mesure unique du jeu de test pour les modèles entraînés (à lancer une seule fois, après tous les choix).
# Usage : python final.py <dossier données> <dossier sortie grand> <dossier sortie petit> [<dossier sortie petit sans maître>]
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesure import mesurer, afficher
D = sys.argv[1]
for titre, d in zip(['Grand modèle (CamemBERT)', 'Petit modèle (distillé)', 'Petit modèle (sans maître)'], sys.argv[2:]):
    p = os.path.join(d, 'pred_test.jsonl')
    if os.path.exists(p): afficher(mesurer(os.path.join(D, 'test.jsonl'), p), 'TEST — ' + titre)
