# Relecteur (facultatif) — un modèle de langue relit la lecture des négations et des attentes

L'appli **Bulletins anonymes** reste **sans IA** : elle compte avec des règles fixes. Le relecteur est un outil
**séparé et facultatif**, qui tourne **sur le poste, hors ligne** (rien n'est envoyé) : un modèle de langue français
(CamemBERT, Inria ALMAnaCH, licence MIT), ré-entraîné sur des phrases fictives, relit les phrases d'appréciation et
**liste celles où il n'est pas d'accord avec l'appli**. Une personne tranche ; les chiffres de l'appli ne changent pas.

Mesure (essai du 2026-12-04, 5 000 phrases fictives jamais vues, `tests/reseau/RUNS.md`) :

| | Négations | Attentes (reproches) |
|---|---|---|
| Règles de l'appli | 99,8 % | 94,4 % |
| Relecteur | 100 % | 97,8 % |

## Installation (une fois, environ 1 Go)
1. Python 3.12 ou plus récent.
2. Dans ce dossier : `python -m venv venv`, puis
   `venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu` et
   `venv\Scripts\python -m pip install transformers sentencepiece protobuf`.
3. Le modèle (dossier `modele\`, environ 215 Mo) se place dans ce dossier. Il est produit par `entrainer.py`
   (sur une grappe avec GPU) ; il n'est pas dans le dépôt.

## Utilisation
1. Dans l'appli (version 1.5.0 ou plus), exporter l'archive pseudonymisée : elle contient `lectures.csv`.
2. `venv\Scripts\python relecteur.py <archive .zip ou lectures.csv>`
3. Ouvrir `relecture.html` (écrit à côté de l'archive) : en tête, vos familles de mots par genre, selon l'appli et selon le relecteur (de combien l'écart filles − garçons change) ; puis les phrases en désaccord, mots niés en rouge, attendus en bleu.

Environ 30 secondes pour 900 phrases sur un portable.
