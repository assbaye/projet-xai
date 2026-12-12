# Bloc 5 – Attribution de variables : SHAP et LIME (partie Halimatou)

Responsable : Halimatou · Étape 6.1 du sujet

Code : [`src/attribution.py`](../src/attribution.py) · Commande : `python -m src.attribution` (environ 1 min)
Sorties : `outputs/xai/shap.json`, `outputs/xai/lime_analyse.json`,
`outputs/xai/attribution_comparaison.csv`, `outputs/xai/shap_importance_globale.csv`,
`outputs/figures/b5_shap_importance.png`, et les `outputs/xai/<id>.txt` réécrits.

## 1. Ce qui est calculé

Pour les 18 instances (E01–E15 d'évaluation, R01–R03 de réglage), avec le modèle h du bloc 4
(`outputs/models/h_lightgbm.joblib`, LightGBM) :

| | SHAP | LIME |
|---|---|---|
| Méthode | `TreeExplainer` (TreeSHAP **exact**) sur le LightGBM | `LimeTabularExplainer`, 5 000 voisins, graine 42 |
| Classe expliquée | la classe **prédite** par h | la classe prédite par h |
| Espace | 117 colonnes one-hot, puis **somme par variable d'origine** → 36 variables | directement les 36 variables brutes (nominales et binaires déclarées catégorielles) |
| Unité | score interne du modèle (log-odds de la classe dans le softmax) | points de probabilité de la classe expliquée, selon un modèle linéaire local |
| Transmis au LLM | **oui** | **non** (analyse pour le rapport) |

Les deux sorties gardent les **7 variables les plus importantes** en valeur absolue, avec leur valeur
et le signe de leur contribution, et résument les 29 autres en une ligne (« autres variables :
contribution totale »), comme le demande le sujet (§ 6.1). La sérialisation précise aussi l'unité, pour
qu'un LLM ne lise pas « +1,087 » comme un pourcentage.

**Pourquoi sommer les colonnes one-hot ?** h voit `Course_9119`, `Course_171`… Le LLM et les
destinataires raisonnent sur « la filière ». Les valeurs de Shapley sont additives : la contribution de
la variable `Course` est exactement la somme de celles de ses colonnes.

**Contrôles automatiques** dans le script :
- h redonne exactement les classes prédites du bloc 4 (`instances_*.csv`) ;
- propriété d'efficacité de SHAP : valeur de base + somme des contributions = score brut du modèle,
  vérifiée pour les 18 instances et les 3 classes.

## 2. Résultats

### Importance globale (test, 1 328 étudiants)

![Importance SHAP](../outputs/figures/b5_shap_importance.png)

Les **UE validées au S2** dominent (1,69, presque trois fois la suivante), puis les UE validées au S1, la
filière et les frais de scolarité. C'est cohérent avec l'exploration du bloc 2 et avec la question 2.3 :
le modèle s'appuie surtout sur des informations connues en fin de première année.

### Explications locales

- Pour E01 (décrocheur prédit à 97 %), SHAP, LIME et Anchors s'accordent : **0 UE validée au S2** et
  **frais de scolarité non à jour**.
- La 1re variable SHAP est « UE validées au S2 » pour 9 instances sur 15, « évaluations passées au S2 »
  pour 5 : les explications changent bien d'un étudiant à l'autre.
- **L'âge** apparaît dans le top 7 SHAP de 12 instances sur 15 et le **genre** dans 1. Ce sont des
  variables immuables et sensibles : la théorie du domaine (bloc 6) interdit au LLM d'en faire une
  recommandation.
- Les « autres variables » peuvent peser lourd (E10 : +0,854 contre −0,451 pour la 1re variable) : pour
  les prédictions Enrolled, l'effet est dispersé sur beaucoup de variables.

### SHAP contre LIME (15 instances d'évaluation)

| Mesure | Valeur |
|---|---|
| Variables communes dans les deux top 7 | 3,8 sur 7 en moyenne (de 2 à 5) |
| Même signe sur ces variables communes | 55 sur 57 |
| Même 1re variable | 0 instance sur 15 |
| Stabilité de LIME (5 graines, part du top 7 retrouvée) | 0,87 en moyenne, 0,71 au pire |
| R² du modèle local de LIME | médiane 0,31 (de 0,21 à 0,77) |

Détail par instance : `outputs/xai/attribution_comparaison.csv`.

## 3. Pourquoi seul SHAP est transmis aux LLMs

1. **LIME met « frais de scolarité à jour » en 1re position pour les 15 étudiants**, quelle que soit
   leur situation, alors que SHAP varie. C'est un artefact connu de LIME sur les variables binaires :
   le poids mesure l'écart entre la valeur de l'étudiant et des voisins tirés au hasard, pas le
   raisonnement du modèle pour cet étudiant.
2. **Le modèle local de LIME explique mal h** (R² médian 0,31) : ses poids décrivent une approximation
   médiocre.
3. **LIME n'est pas stable** : changer la graine change environ 1 variable sur 7.
4. **SHAP est exact, déterministe et additif** pour un modèle à arbres (TreeSHAP) : c'est l'un des
   arguments du choix de h au bloc 4.
5. Donner deux classements contradictoires au LLM l'obligerait à arbitrer, ce qui augmente le risque
   d'hallucination et brouille l'évaluation de la fidélité par le juge.

Le sujet demande « SHAP et/ou LIME » : on transmet SHAP, et LIME sert dans le rapport à discuter la
stabilité des explications (critère cité au § 4.4). Pour transmettre aussi LIME, il suffirait de renommer
`lime_analyse.json` en `lime.json` : `src/generation.py` l'ajouterait automatiquement au type
`shap_lime`.

## 4. Limites

- Les valeurs SHAP sont en log-odds : elles se comparent entre variables mais ne se lisent pas comme
  des probabilités. L'unité est écrite dans chaque bloc transmis au LLM.
- TreeSHAP « chemin dépendant » attribue une partie de l'effet aux variables corrélées : S1 et S2 étant
  très corrélés (r = 0,84 à 0,94), leur importance est partagée et ne doit pas être présentée comme deux
  causes indépendantes (règle déjà notée au bloc 2).
- LIME échantillonne les variables indépendamment : ses voisins peuvent violer les contraintes du
  domaine (UE validées > UE inscrites).
- Le modèle a été enregistré avec scikit-learn 1.10 ; l'environnement local a 1.9.1. Les prédictions
  sont identiques (contrôle automatique), mais il faudra figer les versions dans `requirements.txt`.

## 5. Questions que le prof peut poser

- **Pourquoi expliquer la classe prédite ?** Le sujet le demande en multiclasse, et c'est ce que le
  destinataire reçoit : « le modèle pense que tu risques de décrocher, voici pourquoi ».
- **TreeSHAP ou KernelSHAP ?** TreeSHAP calcule les valeurs de Shapley exactement et vite pour les
  arbres ; KernelSHAP les approche par échantillonnage, plus lent et instable. h est un LightGBM, donc
  TreeSHAP.
- **Que signifie une contribution de +1,087 ?** Que la valeur de cette variable augmente de 1,087 le
  score interne de la classe Dropout par rapport à un étudiant moyen ; c'est la plus forte contribution
  de cet étudiant, pas une probabilité de 108 %.
- **SHAP et LIME ne sont pas d'accord : lequel croire ?** Ils mesurent des choses différentes. SHAP
  répartit exactement la prédiction de h ; LIME ajuste un modèle linéaire autour de l'étudiant, et ici
  cet ajustement est médiocre (R² 0,31). Leurs signes concordent presque toujours (55/57) ; c'est le
  classement qui diffère.
