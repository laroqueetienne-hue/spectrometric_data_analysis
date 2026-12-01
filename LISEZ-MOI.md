# Projet d'analyse de spectres

Ce projet lit des fichiers .txt de spectromètre, calcule la moyenne et l'écart
type de l'intensité pour chaque longueur d'onde, et produit un graphe et un
tableau (ouvrable dans Excel) par mesure.

## 1. Installation (une seule fois)

1. Installer Python 3.10 ou plus récent (https://www.python.org/downloads/).
   Sous Windows, cocher « Add Python to PATH » pendant l'installation.
2. Ouvrir un terminal dans le dossier du projet et taper :

       pip install -r requirements.txt

## 2. Organisation des dossiers

    projet_spectres/
    ├── config.json              réglages : quelles mesures, quels traitements
    ├── main.py                  le fichier à lancer
    ├── .gitignore               exclut les données locales et les résultats
    ├── donnees/
    │   ├── brutes/              VOS .txt ou .csv, non suivis par Git
    │   └── converties/          cache automatique, non suivi par Git
    ├── outils/lecture.py        lit les fichiers .txt et .csv Thorlabs
    ├── traitements/             un fichier = un calcul
    └── resultats/               graphes et tableaux, non suivis par Git

Le code, la configuration et la documentation restent dans Git. Les mesures
brutes, leur cache converti et les résultats restent dans les dossiers habituels
sur votre ordinateur, mais ne sont pas ajoutés aux prochains commits. Les
fichiers `.gitkeep` servent seulement à conserver ces dossiers vides dans Git.

## 3. Utilisation au quotidien

1. Après un clonage, copiez vos mesures dans `donnees/brutes/` et créez un
   sous-dossier par mesure (ex. `donnees/brutes/mesure_air/`) contenant les
   fichiers .txt.
2. Lancez le projet complet dans le terminal :

       python lancer_projet.py

   Le lanceur exécute `main.py`, puis annote les graphes moyens. Pour utiliser
   un autre fichier de configuration :

       python lancer_projet.py config_test.json

3. Récupérez les résultats dans `resultats/<nom_de_la_mesure>/`. Le graphe
   original `moyenne_ecart_type.png` est conservé ; le graphe avec les raies
   annotées est enregistré sous `moyenne_ecart_type_annotee.png`.

Vous pouvez aussi lancer les deux étapes séparément :

    python main.py
    python annoter_graphes.py

Les spectres exportés en `.txt` (format spectromètre existant) et en `.csv`
(format Thorlabs FTS) sont lus automatiquement, y compris dans un même dossier.
La première fois, la lecture des fichiers prend un peu de temps. Ensuite le
programme utilise une copie rapide (dans `donnees/converties/`). Si vous
ajoutez, retirez ou modifiez des fichiers `.txt` ou `.csv`, la copie est refaite
automatiquement.
Vous pouvez supprimer le dossier `converties` sans risque : il se recrée.
Les chemins de `config.json` restent relatifs à la racine du projet. Il n'est
donc pas nécessaire de modifier les scripts pour cette séparation.

> Les données présentes dans ce dépôt sont conservées sur votre poste mais
> retirées du suivi Git. Cette opération ne supprime pas les copies déjà
> présentes dans l'historique des commits.

## 4. Le fichier config.json

    {
      "dossier_donnees_brutes": "donnees/brutes",
      "dossier_donnees_converties": "donnees/converties",
      "dossier_resultats": "resultats",
      "mesures": [],
      "traitements": ["moyenne_ecart_type"]
    }

- `mesures` : liste vide = toutes les mesures présentes. Pour en choisir
  quelques-unes : `["mesure_air", "mesure_h2"]`.
- `traitements` : noms des fichiers de `traitements/`, sans le `.py`.
- Attention : chaque élément d'une liste est entouré de guillemets et séparé
  par une virgule, sauf le dernier. Une virgule oubliée provoque une erreur.
- Pour tester un autre réglage sans toucher à l'original :
  copiez `config.json` en `config_test.json`, puis
  `python lancer_projet.py config_test.json`.

## 5. Ajouter un nouveau traitement

1. Copiez `traitements/_modele_nouveau_traitement.py` et renommez la copie
   (ex. `spectre_maximum.py`, sans espace ni accent).
2. Écrivez votre calcul dans la fonction `executer`.
3. Ajoutez `"spectre_maximum"` à la liste `traitements` de `config.json`.
4. Lancez `python lancer_projet.py`.

Chaque traitement reçoit les spectres sous la forme d'un tableau
`mesure["intensites"]` (une ligne par fichier, une colonne par longueur d'onde)
et l'axe `mesure["longueurs_onde"]`. Si un traitement plante, les autres
continuent.

## 6. Ajouter de nouvelles données

Ajoutez simplement des fichiers `.txt` ou `.csv` pris en charge dans un
sous-dossier existant, ou créez un nouveau sous-dossier pour une nouvelle mesure.
Rien d'autre à modifier.

## 7. Problèmes fréquents

- « Fichier ignoré (axe de longueurs d'onde différent) » : ce spectre n'a pas
  la même calibration que les autres de sa mesure, il est exclu du calcul.
- « Marqueur de début de données introuvable » : le fichier n'a pas le format
  attendu (ligne `>>>>>Begin Spectral Data<<<<<`).
- Toute modification du format des .txt se règle uniquement dans
  `outils/lecture.py`.
