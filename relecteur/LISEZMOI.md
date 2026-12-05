# Relecteur (facultatif) — un modèle de langue relit la lecture des négations et des attentes

L'appli **Bulletins anonymes** reste **sans IA** : elle compte avec des règles fixes. Le relecteur est un outil
**séparé et facultatif**, qui tourne **sur le poste, hors ligne** (rien n'est envoyé) : un modèle de langue français
(CamemBERT, Inria ALMAnaCH, licence MIT), ré-entraîné sur des phrases fictives, relit les phrases d'appréciation et
**liste celles où il n'est pas d'accord avec l'appli**. Une personne tranche ; les chiffres de l'appli ne changent pas.

Mesures sur des phrases fictives jamais vues (phrases justes ; détail dans `tests/reseau/RUNS.md`) :

| | Négations | Attentes (reproches) |
|---|---|---|
| 1er jeu de test (primaire-collège, lycée pro) : règles de l'appli | 99,8 % | 94,4 % |
| 1er jeu de test : CamemBERT ré-entraîné (sans ce jeu) | 100 % | 97,8 % |
| 2e jeu de test (vie scolaire, appréciations réalistes) : règles de l'appli | 99,8 % | 95,6 % |
| 2e jeu de test : relecteur (entraîné sur toutes les phrases, y compris le 1er jeu) | 99,7 % | 94,1 % |
| 2e jeu de test : relecteur compressé, dans le navigateur | 99,6 % | 92,5 % |


| | Négations | Attentes (reproches) |
|---|---|---|
| 3e jeu de test (trimestres, lycée exigeant) : règles de l'appli | 97,9 % | 92,0 % |
| 3e jeu de test : modèle seul (compressé) | 99,7 % | 94,2 % |
| **3e jeu de test : lecture combinée (règles + modèle), celle du relecteur du navigateur** | 99,1 % | **96,8 %** |

Le modèle seul n'est donc **pas meilleur que les règles en général** : il l'est sur certains styles et pas sur d'autres.
Il sert à repérer les phrases où les deux lectures divergent, pour qu'une personne tranche.

## Relecteur dans le navigateur (publié depuis la 1.6.0)
`node outils/construire-relecteur.js` produit `dist/relecteur/relecteur.html` et `dist/relecteur/relecteur-modele/`
(modèle ONNX compressé sur 8 bits, 111 Mo, en morceaux) : la page s'ouvre en double-clic, hors ligne, sans Python
(ONNX Runtime Web 1.31.1, licence MIT). Modèle chargé en 1 à 2 s ; environ 50 à 80 ms par phrase sur un portable.
Testée sous Chrome, Edge et Firefox (`tests/relecteur-navigateur.js`). Archive publiée : `node outils/paquet-relecteur.js`
→ `dist/BulletinsAnonymes-Relecteur.zip` (installeur dans `installeur-relecteur/`, notice `web/LISEZMOI-relecteur.html`).
**Les données restent sur le poste** : la page interdit toute connexion réseau (Content-Security-Policy), le modèle est local.
Le modèle complet (PyTorch, fp16, pour `relecteur.py`) est joint à la version 1.6.0 : `Relecteur-modele-pytorch.zip`.

## Installation (une fois, environ 1 Go)
1. Python 3.12 ou plus récent.
2. Dans ce dossier : `python -m venv venv`, puis
   `venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu` et
   `venv\Scripts\python -m pip install transformers sentencepiece protobuf`.
3. Le modèle (dossier `modele`, environ 215 Mo) se place dans ce dossier : `Relecteur-modele-pytorch.zip` de la version 1.6.0
   (https://github.com/stordeux/bulletins-anonymes/releases/tag/v1.6.0), ou produit par `entrainer.py`
   (sur une grappe avec GPU) ; il n'est pas dans le dépôt.

## Utilisation
1. Dans l'appli (version 1.5.0 ou plus), exporter l'archive pseudonymisée : elle contient `lectures.csv`.
2. `venv\Scripts\python relecteur.py <archive .zip ou lectures.csv>`
3. Ouvrir `relecture.html` (écrit à côté de l'archive) : en tête, vos familles de mots par genre, selon l'appli et selon le relecteur (de combien l'écart filles − garçons change) ; puis les phrases en désaccord, mots niés en rouge, attendus en bleu.

Environ 30 secondes pour 900 phrases sur un portable.
