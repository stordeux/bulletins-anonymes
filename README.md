# Bulletins anonymes

Outil de **pseudonymisation de bulletins scolaires** Pronote (élèves → E1, E2… ; professeurs → P1, P2…), pour permettre le **traitement statistique des notes et des appréciations**.

Le logiciel **repère les différences entre filles et garçons sans proposer d'interprétation** : expliquer un écart, et décider s'il traduit un biais, reste profondément de l'ordre de l'humain et de la discussion en équipe.

Il permet toutefois d'observer, ou de ne pas observer, dans ses propres bulletins, des biais décrits par la recherche (voir [Ce que dit la recherche](#ce-que-dit-la-recherche)).

- **Aucune IA** : la lecture des PDF repose sur des règles fixes, les analyses sur des statistiques classiques. Le résultat est vérifiable et reproductible.
- **Aucune donnée ne quitte l'ordinateur** : tout se passe dans le navigateur, et la page interdit techniquement toute connexion réseau (règle de sécurité « Content-Security-Policy »).
- **Rien d'obligatoire à installer** : une seule page HTML, qui fonctionne hors ligne. L'installeur Windows ajoute seulement un raccourci.

## Installer

Pas de compte, pas de droits administrateur, pas besoin d'Internet pour s'en servir. Un seul fichier à télécharger (environ 3 Mo), toujours la dernière version :

**https://github.com/stordeux/bulletins-anonymes/releases/latest/download/BulletinsAnonymes.zip**

### Windows, avec l'installeur (recommandé)

1. Téléchargez `BulletinsAnonymes.zip` (lien ci-dessus) : il arrive dans le dossier **Téléchargements**.
2. Faites un clic droit sur l'archive, puis **« Extraire tout… »** et **« Extraire »**. Il faut extraire : lancé depuis l'intérieur du .zip, l'installeur ne trouve pas l'appli.
3. Dans le dossier extrait, double-cliquez sur **`installer.cmd`**. Si Windows affiche « Windows a protégé votre ordinateur », cliquez sur « Informations complémentaires », puis « Exécuter quand même ».
4. Une fenêtre noire indique où l'appli est copiée, puis l'appli s'ouvre dans le navigateur. Appuyez sur une touche pour fermer la fenêtre noire.
5. Ensuite, ouvrez l'appli par le raccourci **« Bulletins anonymes »** du Bureau ou du menu Démarrer.

L'appli est copiée dans `%LOCALAPPDATA%\Programs\BulletinsAnonymes` (le profil de l'utilisateur, rien ailleurs). L'archive et le dossier extrait peuvent ensuite être supprimés.

**Ordinateur d'établissement qui bloque l'installeur** (message « bloqué par votre administrateur », ou rien ne se passe) : ce n'est pas grave, utilisez l'appli sans installation, ci-dessous.

### Sans installation (Windows, Mac, Linux, clé USB)

1. Téléchargez et extrayez l'archive comme ci-dessus (sur Mac, un double-clic sur le .zip suffit).
2. Copiez le fichier **`bulletins.html`** (environ 2,7 Mo) où vous voulez : Documents, clé USB, dossier partagé. C'est toute l'appli.
3. Double-cliquez dessus : il s'ouvre dans le navigateur. Navigateurs testés : **Firefox, Chrome, Edge**. Safari (Mac) n'est pas testé : faites un clic droit, « Ouvrir avec », puis Firefox ou Chrome.

### Mettre à jour, désinstaller

- **Mettre à jour** : téléchargez la nouvelle archive et relancez `installer.cmd`, qui remplace l'ancienne version (ou remplacez simplement `bulletins.html`). Le numéro de version est écrit en bas de la page de l'appli. L'appli ne garde rien entre deux ouvertures : rien n'est perdu ; seules les tables de correspondance que vous avez téléchargées (.json) sont à conserver de votre côté.
- **Désinstaller** : lancez `desinstaller.cmd` dans `%LOCALAPPDATA%\Programs\BulletinsAnonymes` (collez ce chemin dans la barre d'adresse de l'Explorateur). Sans installation : supprimez `bulletins.html`.

## Utiliser

1. **Exporter les bulletins depuis Pronote en PDF** : bulletins de notes, bulletins ou bilans de compétences, au collège comme au lycée. Il faut le PDF produit par Pronote : un bulletin **scanné** (photocopieuse, photo) ne contient pas de texte et ne peut pas être lu. L'appli le signale.
2. **Déposer les PDF** dans la page. Pour des comparaisons filles / garçons qui ont un sens, il faut au moins une classe entière.
3. **Vérifier les codes et le genre.** Le genre de l'élève est proposé d'après le prénom (statistiques publiques de l'INSEE) et les accords des appréciations ; à corriger si besoin.
4. **Contrôler les textes.** Les noms sont remplacés partout, avec ou sans accent. L'appli montre ensuite les mots qui pourraient encore être des noms : prénom mal orthographié, frère ou sœur, lieu.
5. **Lire les analyses** :
   - notes des filles et des garçons, par matière et par professeur, en moyenne sur 20 (par défaut) ou en écart à la moyenne de la classe ;
   - niveaux de compétences ;
   - vocabulaire des appréciations : familles de mots (liste par défaut provisoire, modifiable), **spécificités** (mots sur-employés pour les filles ou les garçons, test G² de Dunning, sans liste a priori, masculin et féminin regroupés : « sérieux·se », mots niés comptés à part : « pas sérieux·se » ; dans les familles, mot nié compté dans la famille contraire, au choix ; question préparée pour un agent IA, à copier) et **concordancier** (chaque mot dans son contexte) ;
   - mentions, orientation, élèves à suivre.
6. **Exporter** un .zip sans aucun nom. Il contient :
   - `rapport.html` (lisible et imprimable) ;
   - `bulletins-pseudonymises.html` ;
   - `notes.csv`, `eleves.csv` et `competences.csv` (s'ouvrent dans Excel) ;
   - `dictionnaire.html` (sens de chaque colonne) ;
   - `donnees.json`.

Pour retraiter plus tard d'autres bulletins avec les mêmes codes, téléchargez la **table de correspondance** (confidentielle) et rechargez-la à l'étape 1.

Le mode d'emploi détaillé est dans `LISEZMOI.html`. Les explications d'installation sont aussi dans l'appli, en bas de la page : « À propos ».

## Relecteur facultatif (modèle de langue, données gardées en local)

L'appli reste sans IA. Un **relecteur séparé et facultatif** relit la lecture des négations et des attentes avec un modèle de langue du français (CamemBERT ré-entraîné sur des phrases fictives) combiné aux règles de l'appli, et montre où les deux lectures diffèrent. **Il garde les données en local** : le modèle est dans les fichiers téléchargés et tourne dans le navigateur, sur le poste, hors ligne ; la page interdit toute connexion réseau, comme l'appli. Ce n'est pas une IA en ligne.

**Relecteur (environ 170 Mo) :** https://github.com/stordeux/bulletins-anonymes/releases/latest/download/BulletinsAnonymes-Relecteur.zip — extraire, puis `installer.cmd` ; notice `LISEZMOI-relecteur.html`.

## Ce que dit la recherche

Biais décrits par la recherche, que l'appli permet d'observer, ou de ne pas observer, dans ses propres bulletins :

**Notes**
- Lavy, V. (2008). Do gender stereotypes reduce girls' or boys' human capital outcomes? Evidence from a natural experiment. *Journal of Public Economics*, 92(10-11), 2083-2105. Les notes des professeurs, comparées à des examens anonymes, défavorisent les garçons.
- Terrier, C. (2020). Boys lag behind: How teachers' gender biases affect student achievement. *Economics of Education Review*, 77, 101981. Même constat sur des collèges français.
- Breda, T., & Ly, S. T. (2015). Professors in core science fields are not always biased against women: Evidence from France. *American Economic Journal: Applied Economics*, 7(4), 53-75. Le sens du biais dépend de la discipline.
- Falch, T., & Naper, L. R. (2013). Educational evaluation schemes and gender gaps in student achievement. *Economics of Education Review*, 36, 12-25.
- Cornwell, C., Mustard, D. B., & Van Parys, J. (2013). Noncognitive skills and the gender disparities in test scores and teacher assessments: Evidence from primary school. *Journal of Human Resources*, 48(1), 236-264. Le comportement en classe pèse dans la note.

**Vocabulaire : effort contre talent, « brillant » contre « sérieuse »** (familles de mots de l'appli)
- Leslie, S.-J., Cimpian, A., Meyer, M., & Freeland, E. (2015). Expectations of brilliance underlie gender distributions across academic disciplines. *Science*, 347(6219), 262-265.
- Bian, L., Leslie, S.-J., & Cimpian, A. (2017). Gender stereotypes about intellectual ability emerge early and influence children's interests. *Science*, 355(6323), 389-391.
- Madera, J. M., Hebl, M. R., & Martin, R. C. (2009). Gender and letters of recommendation for academia: Agentic and communal differences. *Journal of Applied Psychology*, 94(6), 1591-1599.
- Schmader, T., Whitehead, J., & Wysocki, V. H. (2007). A linguistic comparison of letters of recommendation for male and female chemistry and biochemistry job applicants. *Sex Roles*, 57, 509-514.

**Travaux français sur l'école et le jugement scolaire**
- Baudelot, C., & Establet, R. (1992). *Allez les filles !* Seuil.
- Duru-Bellat, M. (1990). *L'école des filles : quelle formation pour quels rôles sociaux ?* L'Harmattan.
- Mosconi, N. (1989). *La mixité dans l'enseignement secondaire : un faux-semblant ?* PUF.
- Merle, P. (1996). *L'évaluation des élèves. Enquête sur le jugement professoral.* PUF.
- DEPP, *Filles et garçons sur le chemin de l'égalité, de l'école à l'enseignement supérieur*, ministère de l'Éducation nationale (publication annuelle).

## Données personnelles (RGPD)

- Traitement 100 % local ; rien n'est conservé à la fermeture de l'onglet. Le relecteur facultatif aussi : son modèle de langue tourne sur le poste, hors ligne.
- Minimisation : ne sont pas repris la date de naissance, l'INE, l'adresse de l'établissement et les signatures.
- **Pseudonymisation, pas anonymisation** : les fichiers exportés restent des données personnelles. Diffusez-les seulement aux personnes concernées, et informez le DPO avant un usage en établissement.
- Un écart entre filles et garçons n'est pas à lui seul une preuve de discrimination : c'est un point de départ pour la discussion en équipe.

## Signaler un problème

Utilisez le bouton **« Signaler un problème »** en bas de la page. Il prépare un rapport technique sans aucune donnée personnelle et ouvre un e-mail vers l'auteur, que vous relisez et envoyez vous-même. Ne joignez jamais de bulletin.

## Validation

Le parcours utilisateur complet (36 vérifications) est testé sur une classe fictive de 24 élèves, avec des noms accentués et deux mises en page Pronote :

| Système | Navigateurs |
|---|---|
| Windows 11 | Chrome, Edge, Firefox |
| Ubuntu 26.04 | Firefox, Chromium |

Windows 10 et Mac (Safari) n'ont pas encore été testés.

## Pour la maintenance

| Dossier | Contenu |
|---|---|
| `src/moteur.js` | lecture des PDF (positions, couleurs des compétences), pseudonymisation, statistiques, exports |
| `src/app.js`, `src/page.html` | interface |
| `src/prenoms.js` | prénoms INSEE, produits par `outils/prenoms_insee.py` |
| `src/lexique.js` | extrait de Lexique 3.83 (CC BY-SA 4.0) : nature, forme de base ; produit par `python3 -I outils/lexique.py Lexique383.tsv` (source : http://www.lexique.org/databases/Lexique383/Lexique383.tsv, sha256 637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b) |
| `outils/` | `construire.js` (page unique), `paquet.js` (archive), `verifier-noms.js` (contrôle avant push) |
| `installeur/` | `installer.cmd`, `desinstaller.cmd`, licences des tiers |
| `installeur-relecteur/` | installeur, désinstalleur et licences du relecteur ; `outils/construire-relecteur.js` puis `outils/paquet-relecteur.js` produisent `dist/BulletinsAnonymes-Relecteur.zip` |
| `relecteur/` | facultatif : un modèle de langue (CamemBERT ré-entraîné) relit hors ligne la lecture des négations et des attentes (`lectures.csv` de l'export) et liste les désaccords ; voir `relecteur/LISEZMOI.md` |
| `tests/` | `unitaires.js`, `tester.js`, `navigateur.js`, `faux_bulletins.py`, `parcours.js`, `negations.js` (banc d'essai des négations : ~8 000 phrases par gabarits et 768 phrases écrites indépendamment, `negations-independantes*.json`, et 30 200 phrases de `generateurs/`) |

```
cd outils && npm install && cd ..       # pdf.js 3.11.174
node outils/construire.js               # produit bulletins.html
node outils/paquet.js                   # produit dist/BulletinsAnonymes.zip
node outils/construire-relecteur.js && node outils/paquet-relecteur.js   # dist/BulletinsAnonymes-Relecteur.zip (modèle relecteur/onnx/, local)
node tests/unitaires.js
for g in grammaire appreciations pieges style_libre conseils_classe attentes oral_ecrit comportement syntheses disciplines; do python -I tests/generateurs/gen_$g.py tests/genere/$g.json; done   # 30 200 phrases (facultatif)
node tests/negations.js                 # précision et rappel du repérage des négations
for g in jeunes pro; do python -I tests/generateurs-test/test_$g.py tests/genere-test/$g.json; done
node tests/negations-test.js            # JEU DE TEST (5 000 phrases, négations et attentes) : jamais utilisé pour corriger
python tests/faux_bulletins.py faux && node tests/parcours.js chrome faux sortie
```

## Licence

© 2026 Sébastien Tordeux, tous droits réservés. L'utilisation gratuite de l'application telle qu'elle est distribuée est autorisée. La modification et la redistribution nécessitent l'accord de l'auteur (voir `LICENCE.txt`).

Composants tiers : pdf.js (Mozilla, licence Apache 2.0), fichier des prénoms de l'INSEE (Licence Ouverte 2.0) et extrait de la base lexicale Lexique 3.83 (B. New, C. Pallier et al., http://www.lexique.org, licence CC BY-SA 4.0 ; `src/lexique.js` reste sous cette licence).
