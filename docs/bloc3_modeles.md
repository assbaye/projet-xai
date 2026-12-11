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

---

# Bloc 3 – Partie Djiby : arbre de décision, régression logistique, KNN, SVM

Notebook : [`notebooks/02_modeles_arbre_logreg_knn_svm.ipynb`](../notebooks/02_modeles_arbre_logreg_knn_svm.ipynb)
Même protocole (`evaluate_model`), même découpage, même graine. Résultats : `outputs/models/*.json`,
figures `outputs/figures/b3_*_djiby.png`, `b3_arbre_djiby.png`, `b3_coefficients_logreg.png`.
Environnement : scikit-learn 1.9.1 (même version que la partie Halimatou).

## 6. Les quatre modèles

| Modèle | Prétraitement | Déséquilibre | Espace exploré | Meilleurs paramètres |
|---|---|---|---|---|
| Arbre de décision | one-hot, sans normalisation | `class_weight="balanced"` | grille, 70 combinaisons : critère {gini, entropy}, `max_depth` {3, 4, 5, 6, 8, 10, None}, `min_samples_leaf` {1, 5, 10, 20, 50} | entropy, profondeur 8, 50 ex./feuille (42 feuilles) |
| Régression logistique | one-hot + normalisation | `class_weight="balanced"` | grille, 12 combinaisons : `C` {0,001 ... 100}, pénalité L2 ou L1 (`l1_ratio` {0, 1}), solveur saga | C = 0,1, pénalité L1 |
| KNN | one-hot + normalisation | pas de `class_weight` : SMOTE dans le pipeline ou rien (choisi par la grille) | grille, 40 combinaisons : SMOTE {oui, non}, `n_neighbors` {5, 11, 21, 31, 51}, `weights` {uniform, distance}, `p` {1, 2} | SMOTE, 31 voisins, pondération par la distance, distance de Manhattan |
| SVM (noyau RBF) | one-hot + normalisation | `class_weight="balanced"` | grille, 20 combinaisons : `C` {0,1, 0,3, 1, 3, 10}, `gamma` {scale, 0,003, 0,01, 0,03} | C = 3, gamma = 0,01 |

Points de méthode :

- **Régression logistique** : dans scikit-learn 1.9 le paramètre `penalty` est déprécié ; la pénalité
  se choisit par `l1_ratio` (0 = L2, 1 = L1). La L1 l'emporte et met à zéro **69 des 117 colonnes**
  après one-hot : le modèle n'utilise que 48 colonnes, ce qui le rend encore plus lisible.
- **SVM** : `SVC(probability=True)` est déprécié en 1.9. Les probabilités viennent de
  `CalibratedClassifierCV(SVC(), method="sigmoid", ensemble=False)` (calibration de Platt par validation
  croisée interne au pli d'entraînement). Le noyau linéaire n'est pas testé : une frontière linéaire est
  déjà couverte par la régression logistique.
- **KNN** : SMOTE est placé dans le pipeline `imblearn`, donc appliqué uniquement aux plis d'entraînement ;
  les plis de validation gardent la vraie distribution. La grille préfère SMOTE à l'absence de correction.

## 7. Résultats (hors pli, train) – les 7 modèles du groupe

| Modèle | F1 macro | ± plis | Rappel Dropout | Rappel Enrolled | Rappel Graduate | Précision Dropout | Log loss | Brier | Entraîn. (s/pli) | Inférence (ms/1000) |
|---|---|---|---|---|---|---|---|---|---|---|
| Gradient boosting (LightGBM) | **0,724** | 0,014 | 0,745 | 0,601 | 0,838 | 0,849 | **0,574** | **0,109** | 0,5 | 100 |
| Forêt aléatoire | 0,722 | 0,013 | **0,749** | 0,513 | **0,887** | 0,849 | 0,606 | 0,113 | 1,5 | 96 |
| SVM (noyau RBF) | 0,716 | 0,016 | **0,749** | 0,507 | 0,880 | 0,841 | 0,617 | 0,112 | 1,7 | 228 |
| Régression logistique (L1) | 0,714 | 0,013 | 0,731 | **0,622** | 0,812 | 0,840 | 0,625 | 0,118 | 3,6 | 23 |
| MLP | 0,701 | 0,014 | 0,730 | 0,586 | 0,806 | 0,834 | 0,625 | 0,120 | 0,4 | 18 |
| Arbre de décision | 0,669 | 0,009 | 0,668 | 0,599 | 0,766 | **0,855** | 1,046 | 0,139 | 0,04 | 19 |
| KNN | 0,641 | 0,026 | 0,560 | 0,550 | 0,822 | 0,833 | 0,893 | 0,141 | 0,03 | 139 |

### Lecture

- **Quatre modèles sont à égalité en tête** : LightGBM, forêt, SVM et régression logistique sont dans
  un intervalle de 0,010 de F1 macro, alors que l'écart-type entre plis est de 0,013 à 0,016. Le F1 macro
  ne permet pas de les départager.
- **La régression logistique est le meilleur compromis performance / interprétabilité** : elle ne perd
  que 1 point de F1 macro et 1,4 point de rappel *Dropout* face à LightGBM, a le **meilleur rappel
  *Enrolled* des 7 modèles** (0,62), et s'explique par ses coefficients. Avec la pénalité L1, elle fait
  un peu mieux que la version L2 du bloc 2 (0,714 contre 0,704).
- **Ce que disent ses coefficients** (figure `b3_coefficients_logreg.png`, classe *Dropout*) : être à jour
  des frais de scolarité est de loin le facteur le plus protecteur, suivi du nombre d'unités validées au
  2e semestre. À l'inverse, à unités validées égales, être inscrit à plus d'unités au 2e semestre augmente
  le risque (ce sont des échecs), comme un âge d'entrée plus élevé. C'est cohérent avec l'exploration du
  bloc 2 et sera à confronter aux explications SHAP du bloc 5.
- **Le SVM** n'apporte rien par rapport à LightGBM ou à la forêt (même profil d'erreurs que la forêt :
  bon sur *Graduate*, faible sur *Enrolled*), il est le plus lent en inférence, et ne s'explique que par
  KernelSHAP (approché). À écarter comme h.
- **L'arbre de décision** perd 5,5 points de F1 macro. La performance plafonne dès la profondeur 8 ; un
  arbre réellement lisible (profondeur 3 ou 4) descend à 0,647. Sa log loss est la pire (1,05) : ses
  feuilles donnent des probabilités trop tranchées, ce qui serait trompeur si on les montrait aux familles.
  Son premier niveau (figure `b3_arbre_djiby.png`) coupe sur le nombre d'unités validées au 2e semestre
  (3,5), puis sur la note du 2e semestre et les frais de scolarité : mêmes variables que la régression.
- **Le KNN est le moins bon** (0,641) et le plus instable (± 0,026). Il ne détecte que 56 % des
  décrocheurs. En grande dimension (117 colonnes après one-hot), les distances deviennent peu
  informatives : c'est le résultat attendu.
- **Précision *Dropout*** : entre 0,83 et 0,86 pour tous les modèles. Les modèles diffèrent surtout par
  le nombre de décrocheurs qu'ils manquent, pas par leurs fausses alertes.
- **Calibration** (figure `b3_calibration_djiby.png`) : bonne sur *Dropout* pour les quatre modèles ;
  *Enrolled* est surestimé (effet de `class_weight="balanced"`, comme chez Halimatou). Le SVM, calibré
  par Platt, est le plus proche de la diagonale sur *Enrolled*.

### Limites

- Arbre : `min_samples_leaf` = 50 est au bord de la grille ; KNN : SMOTE n'a été comparé qu'à l'absence
  de correction (pas à d'autres méthodes de rééchantillonnage).
- Comme pour la partie Halimatou, le F1 de la recherche et le F1 hors pli utilisent les mêmes plis : ils
  sont légèrement optimistes, mais de la même façon pour tous les modèles.

## 8. Ce que je transmets pour le choix de h (bloc 4, bayeass)

Deux candidats sérieux, selon le critère qu'on privilégie :

1. **LightGBM** : meilleur F1 macro et meilleure calibration, TreeSHAP exact. Explications post hoc
   nécessaires (SHAP, LIME, Anchors, DiCE), ce qui correspond exactement au sujet.
2. **Régression logistique L1** : à 0,01 de F1 macro (dans le bruit), meilleur rappel *Enrolled*,
   intrinsèquement interprétable. Argument « on perd très peu en performance et on gagne en
   interprétabilité ». Inconvénient pour le projet : les explications SHAP d'un modèle linéaire sont
   presque une relecture des coefficients, donc moins intéressantes à démocratiser.

À écarter : SVM (pas de gain, explication seulement approchée), KNN et arbre (nettement moins
performants), MLP (voir partie Halimatou).

## 9. Questions que le prof peut poser (partie Djiby)

- **Pourquoi normaliser pour la régression logistique, le KNN et le SVM mais pas pour l'arbre ?** Les
  trois premiers reposent sur des distances ou des combinaisons linéaires sensibles à l'échelle des
  variables ; un arbre ne compare qu'une variable à un seuil, l'échelle ne change rien.
- **Pourquoi SMOTE pour le KNN et pas `class_weight` ?** `KNeighborsClassifier` n'accepte ni
  `class_weight` ni `sample_weight`. SMOTE crée des exemples synthétiques de la classe minoritaire,
  uniquement dans les plis d'entraînement, sinon la validation serait faussée.
- **Que fait la pénalité L1 ?** Elle ajoute la somme des valeurs absolues des coefficients à la perte, ce
  qui met exactement à zéro les coefficients des variables peu utiles (sélection de variables).
- **Pourquoi calibrer le SVM ?** Un SVM produit une distance à la frontière, pas une probabilité. La
  calibration de Platt ajuste une sigmoïde sur ces scores ; sans elle, pas de log loss ni de Brier, et
  DiCE/LIME ont besoin de `predict_proba`.
- **Pourquoi l'arbre a-t-il une si mauvaise log loss malgré une bonne précision *Dropout* ?** Ses feuilles
  pures donnent des probabilités proches de 0 ou 1 ; quand il se trompe, il se trompe avec une grande
  confiance, ce que la log loss pénalise fortement.
