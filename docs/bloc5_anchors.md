# Bloc 5 – Explications Anchors

Responsable : Djiby · Étape 5 du pipeline (explications XAI)

Notebook : [`notebooks/06_anchors.ipynb`](../notebooks/06_anchors.ipynb)
Outils : [`src/anchors_utils.py`](../src/anchors_utils.py)
Sorties : `outputs/xai/anchors.json` (lu par `src/xai_serialize.py`), `outputs/xai/anchors_sans_limite.json`
(comparaison, non transmis aux LLMs), figure `outputs/figures/b5_anchors.png`.

## 1. La méthode

Une **ancre** est une règle *SI conditions ALORS classe* telle que, tant que les conditions sont vraies,
h prédit la même classe avec une forte probabilité, **quelles que soient les autres variables**
(Ribeiro, Singh et Guestrin, *Anchors: High-Precision Model-Agnostic Explanations*, AAAI 2018).

- **Précision** : parmi les étudiants qui vérifient la règle, part que h classe comme l'instance expliquée.
- **Couverture** : part des étudiants qui vérifient la règle (plus elle est grande, plus la règle est générale).
- **Recherche** : en faisceau (beam search), en ajoutant une condition à la fois ; un test statistique
  (KL-LUCB) décide quand la borne inférieure de la précision dépasse le seuil. Parmi les règles qui le
  dépassent, on garde celle de plus grande couverture.

Différence avec SHAP/LIME : SHAP et LIME donnent un **poids** à chaque variable ; Anchors donne une
**condition suffisante**, plus facile à formuler pour un non-expert (« comme tes frais ne sont pas à jour
et que tu as validé au plus 2 UE au S2, le modèle prédit un décrochage »).

## 2. Choix de mise en œuvre

| Choix | Valeur | Raison |
|---|---|---|
| Bibliothèque | `anchor-exp` (code des auteurs) | alibi n'est pas installable avec Python >= 3.13 (il impose numpy < 2 et blis < 0.8). Même algorithme. |
| Données de référence | train (3 096 étudiants) | Les exemples perturbés sont tirés dans le train, donc réalistes. Le test sert de contrôle. |
| Variables catégorielles | nominales et binaires, conditions d'égalité | Valeurs décodées (« Frais à jour = non »), recodées 0..k-1 pour anchor-exp par `EncodeurAnchors`. |
| Variables numériques | quartiles du train | Conditions de seuil (« UE validées au S2 <= 2 »). |
| Seuil de précision | 0,95 | Valeur de l'article. |
| delta, tau, faisceau | 0,1 ; 0,15 ; 4 | Valeurs par défaut de la méthode. |
| **Taille maximale** | **5 conditions** | Voir section 4. |
| Graine | 42 avant chaque instance | anchor-exp tire ses échantillons avec `np.random`. |

## 3. Résultats (18 instances)

| Classe prédite | Instances | Seuil 0,95 atteint | Conditions (moy.) | Précision Anchors | Précision test | Couverture test |
|---|---|---|---|---|---|---|
| Dropout | 4 | 4 / 4 | 2,8 | 0,97 | **1,00** | 0,027 |
| Graduate | 5 | 5 / 5 | 3,0 | 0,98 | **0,99** | 0,063 |
| Enrolled | 9 | **0 / 9** | 4,4 | 0,64 | 0,70 | 0,052 |

La précision « test » applique la règle telle quelle aux 1 328 étudiants du test et compte la part que h
classe comme l'instance : c'est un contrôle indépendant de l'estimation faite par Anchors sur le train.

Exemples de règles :

- **E01** (Dropout, correct et sûr) : *SI frais de scolarité à jour = non ET UE validées au S2 <= 2 ALORS
  Dropout*. Précision 0,99 ; sur le test, 91 étudiants vérifient la règle et h les prédit tous Dropout.
- **E12** (Graduate) : *SI UE validées au S2 > 5 ET moyenne au S2 > 13,33 ET boursier = oui ALORS
  Graduate*. 93 étudiants du test, précision 1,00.
- **E09** (Enrolled en réalité, prédit Graduate : une **erreur** de h) : *SI UE validées au S2 > 5 ET
  filière = Service social ET moyenne au S1 > 11 ALORS Graduate*. La règle explique bien pourquoi h se
  trompe : l'étudiant a le profil des diplômés de sa filière.
- **E07** (Enrolled) : *SI UE validées au S1 <= 5 ET plus de 8 évaluations au S2 ET âge <= 20 ET
  2 < UE validées au S2 <= 5 ALORS Enrolled*. Précision 0,69 seulement : règle **faible**.

Variables les plus présentes dans les 18 règles (figure `b5_anchors.png`) : UE validées au S2 (16 règles),
évaluations au S2, UE validées au S1, évaluations au S1, âge. Ce sont les mêmes variables que celles des
coefficients de la régression logistique et du premier niveau de l'arbre (bloc 3) : les explications
locales sont cohérentes avec le comportement global des modèles.

## 4. Pourquoi limiter les règles à 5 conditions

Sans limite (comportement par défaut, résultats dans `anchors_sans_limite.json`) :

- Dropout et Graduate : **règles identiques** (2 à 5 conditions), la limite ne change rien.
- Enrolled : la recherche atteint 0,95 dans la plupart des cas, mais avec **10 à 31 conditions**
  (nationalité, PIB, métier du père, ...) et une couverture d'**1 à 9 étudiants du test**. Pour E06 et E10,
  elle n'atteint même pas 0,95 avec 31 conditions (0,85 et 0,89).

Une règle de 31 conditions qui ne couvre qu'un étudiant ne généralise pas : elle décrit l'individu au lieu
d'expliquer la prédiction. Elle serait illisible pour un non-expert, et elle contient des variables
immuables (famille, nationalité) que les prompts interdisent de présenter comme des leviers d'action.

Avec la limite de 5, si aucune règle n'atteint 0,95, anchor-exp renvoie la plus précise trouvée, avec sa
vraie précision. Le texte transmis aux LLMs contient donc `precision="0.69"` : un LLM fidèle doit le
signaler, et le juge peut vérifier qu'il le fait.

**Interprétation** : *Enrolled* est une classe intermédiaire, sur laquelle h est lui-même incertain (8 des
9 instances Enrolled ont une probabilité maximale inférieure à 0,75). Aucune règle courte ne « verrouille »
une prédiction incertaine : l'échec d'Anchors est un **symptôme de l'incertitude du modèle**, et c'est une
limite connue de la méthode.

## 5. Stabilité

On relance la recherche avec 3 autres graines (0, 1, 2) et on compare l'ensemble des variables de chaque
règle à celui de la règle retenue (indice de Jaccard, 1 = mêmes variables).

- **Jaccard moyen : 0,65** ; mêmes variables exactement dans **31 %** des relances.
- Les règles les plus couvrantes sont les plus stables (E12 et R03 : 1,00 ; E11 : 0,83 ; E01 : 0,78).
- Les règles Enrolled et certaines règles Dropout de faible couverture changent d'une graine à l'autre
  (E03 : 0,33), même si la **première condition** (UE validées au S2) revient presque toujours.

Conséquence : une ancre est **une** règle suffisante parmi plusieurs possibles, pas **la** cause de la
prédiction. Le rapport et les LLMs doivent la présenter comme telle.

## 6. Limites

- **Précision et couverture estimées** par échantillonnage dans le train, sous l'hypothèse que les
  variables hors règle peuvent prendre n'importe quelle valeur observée ; le contrôle sur le test les
  confirme pour Dropout et Graduate.
- **Discrétisation en quartiles** : les seuils (2, 5, 13,33...) sont des bornes de quartiles, pas des
  seuils « naturels ». Une variable très concentrée (UE créditées, presque toujours 0) donne des
  conditions peu informatives (« UE créditées <= 0 »).
- **Couverture faible** pour toutes les classes (moins de 15 % du test) : chaque règle ne décrit qu'un
  petit groupe d'étudiants.
- Anchors explique la **prédiction de h**, pas la réalité : pour les erreurs (E04, E05, E09, E14, E15),
  la règle justifie une prédiction fausse.

## 7. Questions que le prof peut poser

- **Quelle différence avec LIME ?** Les deux sont locaux et agnostiques. LIME ajuste un modèle linéaire
  local et donne des poids, sans dire jusqu'où ils restent valables. Anchors donne une règle avec sa
  précision et sa couverture : on sait sur quel groupe d'étudiants elle s'applique.
- **Pourquoi la précision « test » est-elle parfois plus élevée que celle d'Anchors ?** Anchors estime une
  borne prudente sur des échantillons perturbés ; le test applique la règle à des étudiants réels.
  Pour les règles très peu couvrantes (1 à 5 étudiants), la précision test n'est pas fiable.
- **Pourquoi pas alibi ?** Non installable avec Python 3.13 ou 3.14 (dépendances figées : numpy < 2,
  blis < 0.8). anchor-exp est le code publié par les auteurs de la méthode.
- **Une règle faible est-elle inutile ?** Non : elle dit que la prédiction ne tient pas à quelques
  facteurs simples, ce qui est une information honnête à transmettre (« le modèle hésite »).
