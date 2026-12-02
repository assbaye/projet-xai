# Bloc 3 – Comparaison de modèles (partie Halimatou : forêt, boosting, MLP)

Responsables : Djiby (arbre, régression logistique, KNN, SVM) et Halimatou (forêt aléatoire,
gradient boosting, MLP) · Étape 3 du pipeline · Échéance : 3 déc.

Notebook : [`notebooks/02_modeles_foret_boosting_mlp.ipynb`](../notebooks/02_modeles_foret_boosting_mlp.ipynb)
Protocole commun : [`src/model_eval.py`](../src/model_eval.py)
Résultats : `outputs/models/*.json`, `outputs/models/tableau_recapitulatif.csv`, figures `outputs/figures/b3_*.png`

## 1. Le protocole commun (à utiliser aussi par Djiby)

Pour que le tableau récapitulatif compare des choses comparables, chaque modèle passe par la même
fonction `evaluate_model(nom, pipeline, espace, X_train, y_train, ...)` :

1. **Recherche d'hyperparamètres** (grille ou aléatoire) en validation croisée **stratifiée 5 plis,
   graine 42**, critère **F1 macro**, sur le **train uniquement**.
2. Avec les meilleurs hyperparamètres, **prédictions hors pli** (`cross_val_predict`) : chacun des
   3 096 étudiants du train est prédit par un modèle entraîné sans lui. On en tire F1 macro, rappel et
   précision par classe, matrice de confusion, log loss et score de Brier (calibration).
3. **Temps** d'entraînement (moyenne par pli) et d'inférence (ms pour 1 000 étudiants).
4. Sauvegarde dans `outputs/models/<modele>.json` ; `summary_table()` fusionne tous les fichiers.

Le test n'est jamais utilisé (règle du sujet) : il est réservé au tirage des 15 instances (bloc 4).

Exemple pour Djiby :

```python
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from src.data_prep import load_split, make_preprocessor
from src.model_eval import evaluate_model, summary_table

X_train, _, y_train, _ = load_split()
pipe = Pipeline([("prep", make_preprocessor(scale=True)),
                 ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))])
evaluate_model("Régression logistique", pipe, {"clf__C": [0.01, 0.1, 1, 10]}, X_train, y_train,
               family="linéaire", interpretability="élevée (coefficients)")
summary_table()
```

## 2. Les trois modèles

| Modèle | Prétraitement | Déséquilibre | Espace exploré | Meilleurs paramètres |
|---|---|---|---|---|
| Forêt aléatoire | one-hot, sans normalisation | `class_weight="balanced"` | grille, 36 combinaisons : `n_estimators` {200, 500}, `max_depth` {None, 10, 20}, `min_samples_leaf` {1, 3, 5}, `max_features` {sqrt, 0,3} | 500 arbres, profondeur libre, 1 ex./feuille, sqrt |
| Gradient boosting (LightGBM) | one-hot, sans normalisation | `class_weight="balanced"` | aléatoire, 30 tirages parmi 2 916 : taux d'apprentissage, nb d'arbres, nb de feuilles, profondeur, ex./feuille, sous-échantillonnage lignes/colonnes, L2 | lr 0,02, 300 arbres, 15 feuilles, profondeur 8, 10 ex./feuille, subsample 0,8, colsample 0,8, L2 0 |
| MLP | one-hot + normalisation | poids d'échantillon équilibrés (`MLPClassifier` n'a pas `class_weight`) | grille, 18 combinaisons : couches {(32), (64), (64, 32)}, `alpha` {1e-4, 1e-3, 1e-2}, lr {1e-3, 1e-2}, arrêt précoce | 1 couche de 32, alpha 0,01, lr 0,001 |

Pourquoi LightGBM parmi les boostings ? Il accepte `class_weight="balanced"` directement et il est
géré par **TreeSHAP exact en multiclasse**, utile au bloc 5. Recherche aléatoire car la grille complète
(2 916 combinaisons × 5 plis) serait trop longue pour un gain marginal.

## 3. Résultats (hors pli, train)

| Modèle | F1 macro | ± plis | Rappel Dropout | Rappel Enrolled | Rappel Graduate | Précision Dropout | Log loss | Brier | Entraîn. (s/pli) |
|---|---|---|---|---|---|---|---|---|---|
| Gradient boosting (LightGBM) | **0,724** | 0,014 | 0,745 | **0,601** | 0,838 | 0,849 | **0,574** | **0,109** | 0,5 |
| Forêt aléatoire | 0,722 | 0,013 | **0,749** | 0,513 | **0,887** | 0,849 | 0,606 | 0,113 | 1,5 |
| MLP | 0,701 | 0,014 | 0,730 | 0,586 | 0,806 | 0,834 | 0,625 | 0,120 | 0,4 |
| *Rappel : régression logistique équilibrée (bloc 2)* | *0,704* | *0,019* | *0,734* | *0,595* | *0,805* | | | | |

### Lecture

- **LightGBM et la forêt sont à égalité** : l'écart de F1 macro (0,002) est bien plus petit que
  l'écart-type entre plis (0,013). On ne peut pas dire que l'un est meilleur que l'autre sur ce critère.
- Ils ne se distinguent que par la **répartition des erreurs** : la forêt reconnaît mieux *Graduate*
  (0,89) mais moins bien *Enrolled* (0,51) ; LightGBM est plus équilibré (0,60 sur *Enrolled*).
  Avec des arbres très profonds, la forêt profite moins de `class_weight="balanced"`.
- Le **rappel Dropout** est quasiment le même pour les trois (0,73 à 0,75) : environ **3 décrocheurs
  sur 4** sont détectés. Les décrocheurs manqués sont surtout classés *Enrolled* (13 à 18 %), ce qui
  reste un signal d'alerte, ou *Graduate* (9 à 12 %), qui est l'erreur la plus grave.
- La **précision Dropout** est d'environ 0,85 : quand le modèle dit *Dropout*, il a raison 85 fois sur 100.
- Le **MLP** n'apporte rien : il fait comme la régression logistique (0,701 contre 0,704) en étant bien
  moins interprétable. Les meilleurs paramètres sont le plus petit réseau et la plus forte régularisation :
  les données ne demandent pas un modèle très complexe.
- **Calibration** (figure `b3_calibration_halimatou.png`) : les probabilités de *Dropout* sont bien
  calibrées pour les trois modèles ; *Enrolled* est surestimé et *Graduate* sous-estimé, effet attendu de
  `class_weight="balanced"` qui pousse volontairement vers les classes minoritaires. LightGBM a la meilleure
  log loss et le meilleur Brier.
- **Coût** : tous s'entraînent en moins de 2 s par pli ; rien de limitant ici.

### Remarques honnêtes sur les limites

- Plusieurs meilleurs paramètres sont **au bord de l'espace exploré** (forêt : profondeur libre et
  1 exemple par feuille ; MLP : `alpha` = 0,01 maximal). Élargir l'espace pourrait gagner un peu, mais
  l'écart avec les autres modèles est déjà dans le bruit.
- La recherche aléatoire de LightGBM ne teste que 30 combinaisons sur 2 916.
- Le F1 de la recherche et le F1 hors pli sont calculés sur les mêmes plis : ils sont légèrement
  optimistes ; l'important est que tous les modèles soient évalués de la même façon.

## 4. Ce que je transmets pour le choix de h (bloc 4, bayeass)

- Si l'on privilégie la **performance et la qualité des probabilités** : **LightGBM** (meilleur F1 macro,
  meilleure calibration, plus équilibré entre classes, TreeSHAP exact).
- Si l'on privilégie la **simplicité à expliquer** à un LLM : la régression logistique ne perd que
  **2 points de F1 macro** (0,704 contre 0,724) et **1 point de rappel Dropout** ; c'est l'exemple de
  justification « on perd peu en performance mais on gagne en interprétabilité » que le sujet attend.
- Le **MLP est à écarter** : pas de gain, explicable seulement par KernelSHAP (approché, lent, instable).
- À compléter avec les modèles de Djiby (arbre peu profond, KNN, SVM) dans le tableau récapitulatif.

## 5. Questions que le prof peut poser

- **Pourquoi des prédictions hors pli et pas le score du test ?** Le test ne doit pas servir à choisir le
  modèle ; sinon le choix serait optimisé pour ces 1 328 étudiants et le test ne mesurerait plus rien.
- **Qu'est-ce que le score de Brier ?** L'écart quadratique moyen entre la probabilité prédite et ce qui
  s'est passé (0 ou 1) ; 0 = parfait. La log loss pénalise plus fortement les erreurs très confiantes.
- **Pourquoi la calibration compte-t-elle ici ?** Les probabilités seront affichées aux étudiants et aux
  familles (« 70 % de risque ») : une probabilité mal calibrée serait une information fausse.
- **Bagging et boosting ?** La forêt (bagging) entraîne des arbres indépendants sur des échantillons tirés
  au hasard et fait voter ; le boosting entraîne des arbres l'un après l'autre, chacun corrigeant les
  erreurs des précédents.
