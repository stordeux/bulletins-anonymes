# Essai « réseau de neurones » (hors de l'appli) — journal

Accord de l'auteur : Q5 et Q6 du 2026-12-04 (essai sur PlaFRIM, téléchargement de CamemBERT, PyTorch, transformers).
Données : uniquement les phrases fictives écrites par des agents (`tests/genere/`, `tests/genere-test/`) ; aucune
donnée réelle n'est sortie du poste. Dossier de travail : `/beegfs/stordeux/college-nn` (≈ 11 Go).

## Composants externes
- PyTorch 2.15.0+cu132, transformers 5.26.0, sentencepiece, protobuf : `pip` dans `venv/` (module `python/3.12.12`).
  Le paquet `kernels` (téléchargé par transformers) a été retiré : il cherche Internet au démarrage.
- CamemBERT-base (`almanach/camembert-base`, révision a75967561c78f2aa81cc41045378d3b4ee25af9e, licence MIT) :
  `model.safetensors` 445 008 750 octets, sha256 486643fdcac936afc551aa4b0fedcd9f61c5f71f42b8333e07c709f38043475d,
  identique à l'empreinte publiée par Hugging Face. Le proxy de PlaFRIM refuse le CDN de Hugging Face : poids
  téléchargés sur maison puis relayés par le poste.
- GPU : PyTorch (glibc de Guix) ne trouve pas `libcuda` ; le dossier `cudalib/` ne contient que des liens vers
  les bibliothèques du pilote NVIDIA (`/usr/lib64/libcuda*`, `libnvidia-*`), mis devant `LD_LIBRARY_PATH`.

## Jobs
| Job | Quoi | Nœud | Cœurs | Durée | Heures·cœurs |
|---|---|---|---|---|---|
| 5028652 | petit modèle seul (sans GPU, voir ci-dessus) | sirocco08 | 4 | ≈ 20 min | ≈ 1,3 |
| 5028713 | grand modèle : échec, pas de pilote GPU | sirocco23 | 8 | < 1 min | ≈ 0,1 |
| 5028717 | grand modèle : échec, `kernels` hors ligne | sirocco23 | 8 | < 2 min | ≈ 0,3 |
| 5028721 | grand modèle (3 époques) puis petit élève (12 époques), A100 | sirocco23 | 8 | 10 min 01 s | ≈ 1,3 |

## Résultats sur le jeu de test (5 000 phrases jamais vues : primaire-collège, lycée professionnel), mesurés une fois

| Modèle | Négations : justes | Attentes : justes | Attentes : précision | Attentes : rappel |
|---|---|---|---|---|
| Règles de l'appli 1.4.1 | 99,8 % | 94,4 % | 98,0 % | 84,3 % |
| Petit réseau seul (≈ 390 000 paramètres) | 99,6 % | 92,1 % | 85,0 % | 88,8 % |
| **CamemBERT-base ré-entraîné (110 M paramètres)** | **100,0 %** | **97,8 %** | 95,2 % | **97,4 %** |
| Petit réseau élève de CamemBERT | 99,7 % | 92,9 % | 90,2 % | 84,9 % |

Ce jeu de test a désormais servi : toute nouvelle mesure demandera un jeu neuf.

## Deuxième jeu de test (tests/generateurs-test/test_avis.py, test_melange.py : 5 000 phrases), mesuré une fois

Relecteur = CamemBERT ré-entraîné sur toutes les phrases étiquetées, y compris le 1er jeu de test (job 5028802, A100,
5 min). Version compressée : ONNX, poids sur 8 bits, quantification par sortie (`relecteur/onnx_export.py`, 111 Mo).

| Modèle | Négations : justes | Attentes : justes | Attentes : précision | Attentes : rappel |
|---|---|---|---|---|
| Règles de l'appli 1.5.1 | 99,8 % | 95,6 % | 98,2 % | 83,8 % |
| Relecteur complet (PyTorch) | 99,7 % | 94,1 % | 97,5 % | 81,4 % |
| Relecteur compressé (navigateur) | 99,6 % | 92,5 % | 99,0 % | 74,9 % |

Sur ce 2e jeu, le relecteur fait moins bien que les règles : l'avantage mesuré sur le 1er jeu ne se généralise pas.
La compression coûte environ 1,5 point sur les attentes. Dans le navigateur, lectures identiques au relecteur Python
pour 854 phrases réelles sur 869 (98,3 %).

## Combinaison règles + modèle (relecteur/combiner.py), 3e jeu de test (test_trimestres.py, test_exigeant.py : 5 000 phrases)

Mot par mot : un mot que les règles lisent comme attendu (nié) le reste sauf si le modèle est très sûr du contraire
(logit < −4, resp. −6) ; un mot que les règles ne lisent pas le devient si le modèle est assez sûr (logit > 0, resp. > 4).
Seuils choisis sur le 2e jeu (devenu jeu de réglage), puis figés ; 3e jeu mesuré une seule fois.

| Lecture | Négations : justes | Attentes : justes | Attentes : précision | Attentes : rappel |
|---|---|---|---|---|
| Règles seules (appli 1.5.1) | 97,9 % | 92,0 % | 93,8 % | 80,4 % |
| Modèle seul (compressé, navigateur) | 99,7 % | 94,2 % | 98,7 % | 83,9 % |
| **Combinaison** | 99,1 % | **96,8 %** | 96,0 % | **93,8 %** |
