# Bloc 2 – Données et préparation

Responsable : Halimatou · Étapes 1 et 2 du pipeline · Échéance : 2 déc.

Notebook : [`notebooks/01_donnees_preparation.ipynb`](../notebooks/01_donnees_preparation.ipynb)
Code réutilisable : [`src/data_dictionary.py`](../src/data_dictionary.py), [`src/data_prep.py`](../src/data_prep.py)

## 1. Ce qui a été fait, dans l'ordre

| # | Tâche | Où | Résultat |
|---|---|---|---|
| 1 | Téléchargement de `data.csv` (UCI) dans `data/` | non versionné | 4 424 lignes, 37 colonnes |
| 2 | Nettoyage des noms de colonnes | `clean_column_name()` | BOM et tabulation retirés, format `Curricular_units_2nd_sem_approved` |
| 3 | Dictionnaire des variables et des codes, traduit en français | `src/data_dictionary.py` | 36 variables, toutes les tables de codes (filières, professions…) |
| 4 | Tableau récapitulatif des 36 variables | `outputs/data/variables.{csv,md}` | type, plage, signification |
| 5 | Analyse exploratoire | notebook § 2 | distribution de la cible, statistiques, corrélations, contraintes |
| 6 | Choix du prétraitement | `make_preprocessor()` | one-hot + regroupement des modalités rares, normalisation selon le modèle |
| 7 | Découpage 70/30 stratifié, graine 42 | `python -m src.data_prep` | 3 096 train / 1 328 test, identifiants dans `outputs/data/split.csv` |
| 8 | Comparaison des corrections du déséquilibre | notebook § 3.4 | `class_weight="balanced"` retenu |
| 9 | Question 2.3 | notebook § 4 | performance selon le moment de la prédiction |

## 2. Les données en bref

- 4 424 étudiants, 36 variables, **aucune valeur manquante, aucun doublon**.
- 9 variables **nominales** (des codes sans ordre : filière, nationalité, professions et diplômes des
  parents…), 8 **binaires** (0/1), 19 **numériques**.
- Cible : *Graduate* 2 209 (49,9 %), *Dropout* 1 421 (32,1 %), *Enrolled* 794 (17,9 %).
  Rapport majoritaire / minoritaire : **2,8** → déséquilibre modéré, qui pénalise surtout *Enrolled*.

### Observations utiles pour la suite du projet

1. **Une moyenne semestrielle de 0 n'est pas une note de 0/20.** Aucune moyenne n'est comprise entre
   0 et 10 : la moyenne ne porte que sur les UE validées, et 0 veut dire « aucune UE validée ».
   → À écrire dans la théorie du domaine (bloc 6), sinon un LLM dira « l'étudiant a eu 0/20 ».
2. **Contraintes vérifiées à 100 %** : UE validées ≤ UE inscrites (S1 et S2), moyennes dans [0, 20],
   notes d'admission dans [0, 200], âge entre 17 et 70. → Bornes et dépendances pour la théorie du
   domaine et pour vérifier que les contrefactuels DiCE sont plausibles.
3. **Les résultats S1 et S2 sont très corrélés** (r = 0,84 à 0,94 entre les mêmes mesures des deux
   semestres). → SHAP/LIME vont « partager » l'importance entre elles ; le LLM ne doit pas les présenter
   comme deux causes indépendantes.
4. **Variables les plus liées au décrochage** : frais de scolarité non à jour (86,6 % de décrochage
   contre 24,7 %), dette (62,0 % contre 28,3 %), absence de bourse (38,7 % contre 12,2 %), et les
   résultats académiques.
5. **Variables sensibles** : le genre (45,1 % de décrochage chez les hommes contre 25,1 % chez les
   femmes), la nationalité, l'âge, le statut de déplacé. Elles sont associées à la cible mais ne sont
   ni des causes démontrées ni des leviers d'action. → Règle éthique pour les prompts (bloc 6).

## 3. Les choix de prétraitement et leur justification

### Encodage : one-hot avec regroupement des modalités rares

- Les variables nominales sont des **codes** : `Course = 9119` (génie informatique) n'est pas « plus
  grand » que `Course = 171` (design multimédia). Les garder comme nombres inventerait un ordre et des
  distances fausses pour la régression logistique, le KNN, le SVM et le MLP.
- **One-hot** : une colonne 0/1 par modalité. Les modalités vues **moins de 20 fois** dans le train sont
  regroupées dans une colonne « infrequent » (option `min_frequency=20` de scikit-learn). Exemple : la
  profession du père a 46 codes, dont beaucoup ne concernent qu'1 ou 2 étudiants ; on passe à 13 colonnes.
  Sans regroupement, ces colonnes presque vides favorisent le surapprentissage.
- Résultat : 36 variables → **117 colonnes**.
- Pourquoi pas l'ordinal pour les diplômes des parents ? Les codes UCI ne sont pas rangés dans l'ordre
  des niveaux (44 = doctorat, 35 = ne sait pas lire) ; il faudrait réordonner à la main avec des choix
  discutables. Le one-hot est neutre.

### Normalisation : selon le modèle

- **Oui** (`StandardScaler`, `make_preprocessor(scale=True)`) pour la régression logistique, le MLP, le KNN
  et le SVM : ils dépendent de l'échelle des variables (régularisation, descente de gradient, distances).
  Sans elle, la note d'admission (sur 200) écraserait le nombre d'UE (0 à 26).
- **Non** (`scale=False`) pour l'arbre, la forêt, le boosting : un seuil « note ≤ 12 » reste le même
  seuil quelle que soit l'échelle, et garder les valeurs brutes rend les règles lisibles.
- Le prétraitement est **dans le Pipeline** : il est appris sur les données d'entraînement de chaque pli,
  jamais sur le test (pas de fuite). Le Pipeline accepte le DataFrame brut, ce que DiCE exige au bloc 5.

### Découpage : 70/30 stratifié, graine 42

Imposé par le sujet. Les proportions des classes sont identiques dans les deux ensembles (32,1 / 18,0 /
49,9 % au train ; 32,2 / 17,9 / 49,9 % au test). Le test n'est plus touché avant le bloc 4.

### Déséquilibre : `class_weight="balanced"`

Comparaison sur une régression logistique, validation croisée 5 plis sur le train :

| Correction | F1 macro | Rappel Dropout | Rappel Enrolled | Rappel Graduate |
|---|---|---|---|---|
| aucune | 0,700 ± 0,014 | 0,775 | 0,387 | 0,908 |
| `class_weight="balanced"` | **0,704 ± 0,019** | 0,734 | **0,595** | 0,805 |
| SMOTE | 0,701 ± 0,022 | 0,737 | 0,572 | 0,812 |

Ce qu'il faut savoir dire :
- La correction **ne change pas le F1 macro** (l'écart est dans le bruit) : elle **répartit les erreurs
  autrement**. Sans correction, 6 étudiants *Enrolled* sur 10 sont ignorés (classés *Graduate*).
- On choisit `balanced` car les *Enrolled* sont des étudiants **en retard** qui ont aussi besoin d'aide.
  Prix payé : le rappel *Dropout* baisse de 4 points (des décrocheurs passent en *Enrolled*, ils restent
  signalés comme « non diplômés à temps »). Ce compromis est revu pour chaque modèle au bloc 3.
- `balanced` plutôt que SMOTE : même performance, mais **aucun étudiant synthétique** (important pour
  DiCE, Anchors, LIME qui échantillonnent autour des données réelles), plus simple, plus rapide.

## 4. Question 2.3 – À quel moment la prédiction est-elle faite ?

| Moment de la prédiction | Variables | F1 macro | Rappel Dropout |
|---|---|---|---|
| à l'inscription | 24 | 0,574 | 0,598 |
| fin du S1 | 30 | 0,667 | 0,691 |
| fin du S2 (toutes) | 36 | 0,704 | 0,734 |

(régression logistique équilibrée, validation croisée sur le train)

**Réponse (à reprendre dans le rapport) :** la cible décrit la situation de l'étudiant à la fin de la
durée normale du cursus, mais les variables les plus prédictives (UE validées et moyenne du S2) ne sont
connues qu'à la fin de la première année. Un modèle qui les utilise ne fait pas une détection *précoce* :
quand il signale un étudiant, deux semestres sont passés, et un étudiant sans aucune UE évaluée au S2 a
souvent déjà décroché — le modèle constate plus qu'il ne prédit. Les performances avec toutes les
variables sont donc optimistes pour un usage de prévention. À l'inscription, la détection est nettement
moins bonne ; la fin du S1 est un bon compromis (trois quarts du gain). En pratique, il faudrait un
modèle par moment (alerte au S1, affinée au S2), et les explications doivent tenir compte du moment :
« valider plus d'UE au S2 » n'est plus une action possible pour l'année écoulée.
On garde toutes les variables pour suivre le sujet, et cette limite sera rappelée dans la discussion.

## 5. Pour le reste de l'équipe

```python
from src.data_prep import load_split, make_preprocessor
X_train, X_test, y_train, y_test = load_split()   # y : 0 = Dropout, 1 = Enrolled, 2 = Graduate
make_preprocessor(scale=True)    # régression logistique, MLP, KNN, SVM
make_preprocessor(scale=False)   # arbre, forêt, boosting

from src.data_dictionary import decode, label
decode("Course", 9119)   # 'Génie informatique'
label("Debtor")          # "Débiteur envers l'établissement"
```

## 6. Questions que le prof peut poser (et réponses courtes)

- **Pourquoi pas d'accuracy ?** Avec 50 % de *Graduate*, un modèle qui prédit toujours *Graduate* a 50 %
  d'exactitude sans rien détecter. Le F1 macro donne le même poids aux trois classes.
- **Le scaler n'a-t-il pas vu le test ?** Non : il est dans le Pipeline, ajusté sur le train (et, en
  validation croisée, sur les plis d'entraînement seulement).
- **Pourquoi SMOTE dans le pipeline imblearn ?** Pour ne créer des points synthétiques qu'à partir des plis
  d'entraînement ; sinon des informations des plis de validation fuiraient.
- **Pourquoi regrouper les modalités rares ?** Une colonne qui vaut 1 pour 2 étudiants n'apprend rien de
  généralisable et augmente le risque de surapprentissage ; une modalité inconnue au test ne fait pas
  planter le modèle.
- **Que veut dire GDP ?** Les valeurs vont de −4,06 à 3,51 : c'est un taux de croissance du PIB (%), pas
  un PIB en valeur. Les trois variables macro-économiques ne prennent que quelques valeurs (une par année
  d'inscription).
