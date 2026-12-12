# Bloc 6 – Théorie du domaine

Responsable : Djiby · Étape 6 du pipeline (prompts)

Texte : [`prompts/theorie_domaine.txt`](../prompts/theorie_domaine.txt) (versionné comme les autres prompts)
Chargement : `src/prompts.py` (`theorie_domaine()` ; injecté automatiquement dans N2, N3 et le juge si le
champ `{theorie}` n'est pas fourni)
Vérification : [`notebooks/07_theorie_domaine.ipynb`](../notebooks/07_theorie_domaine.ipynb)

## 1. Rôle

La théorie du domaine est la seule différence entre N1 et N2 : elle donne au LLM les connaissances
nécessaires pour **interpréter correctement** les variables et les sorties XAI, et pour **ne pas proposer
d'action impossible**. Elle sert aussi de référence au LLM-juge pour le critère `respect_theorie`
(« les affirmations et recommandations respectent-elles les variables immuables, les bornes et les
dépendances ? »).

## 2. Contenu (7 sections, environ 900 mots)

| Section | Contenu | Pourquoi |
|---|---|---|
| 1. Contexte | origine des données, moment de la mesure, définition des 3 classes, répartition | Sans elle, un LLM confond *Enrolled* (« toujours inscrit en fin de durée normale ») avec « inscrit », ou interprète *Dropout* comme un échec scolaire seulement. |
| 2. Sens des variables | UE, UE validées / créditées / sans évaluation, moyenne sur les UE validées, échelles (/20, /200), rang du vœu, variables macro-économiques | Les libellés seuls sont ambigus (« UE créditées » ≠ « UE validées »). |
| 3. Bornes | moyennes, notes, âge, nombre d'UE, rang du vœu | Le prompt N2 demande de respecter les bornes ; le juge les vérifie. |
| 4. Dépendances | UE validées <= inscrites, évaluations >= validées, moyenne = 0 si et seulement si aucune UE validée, corrélation S1/S2 | Évite les recommandations incohérentes et la lecture « 0/20 ». |
| 5. Immuables / actionnables | 21 variables immuables, 11 actionnables (mêmes que `ACTIONNABLES` de DiCE), recommandations tournées vers l'avenir | Règle centrale du prompt N2 : ne jamais recommander de changer une variable immuable. |
| 6. Associations observées | taux de décrochage selon frais, dette, bourse, UE validées au S2 ; variables sensibles | Donne des ordres de grandeur ; rappelle qu'association ≠ cause, et que genre, nationalité, âge, famille ne sont ni des causes ni des leviers. |
| 7. Lecture des sorties | probabilités = estimations, effet de `class_weight`, difficulté de la classe *Enrolled*, explications = raisonnement du modèle | Évite qu'un LLM présente une probabilité comme une certitude. |

## 3. Vérification sur les données

Chaque chiffre et chaque contrainte du texte est vérifié par une assertion dans le notebook (il échoue si
le texte ne correspond plus aux données) :

| Affirmation | Résultat |
|---|---|
| UE validées <= UE inscrites ; évaluations >= UE validées | 4 424 / 4 424, aux deux semestres |
| Moyenne = 0 si et seulement si aucune UE validée | 4 424 / 4 424 |
| UE sans évaluation <= UE inscrites | 3 exceptions au S2 (signalées dans le texte) |
| Moyenne 0 ou entre 10 et 20 | une seule exception (9,8 au S1) |
| 0 UE inscrite aux deux semestres | 180 étudiants, dont 75 diplômés |
| International <=> nationalité non portugaise | exact |
| Variables macro-économiques | 10 combinaisons seulement (une par année d'entrée) |
| Corrélation S1/S2 | UE validées 0,90 ; moyenne 0,84 |
| Taux de décrochage | frais non à jour 87 % (à jour 25 %), débiteur 62 % (28 %), boursier 12 % (39 %), aucune UE validée au S2 84 % |

Une première version reprenait « corrélation de 0,84 à 0,94 » de la doc du bloc 2 : la vérification a
montré que c'était vrai pour certaines mesures seulement (évaluations : 0,78). Le texte donne maintenant
les deux valeurs exactes utiles.

## 4. Confrontation avec les sorties XAI

- **DiCE** : les 17 contrefactuels trouvés ne modifient que des variables actionnables et respectent
  toutes les dépendances, grâce à la fonction `reparer` de `src/dice_utils.py`.
- **Anchors** : 12 règles sur 18 contiennent au moins une variable immuable (âge, profession ou diplôme
  d'un parent, filière, note du diplôme précédent). C'est normal : une ancre décrit le raisonnement du
  modèle. Mais c'est là que la règle « ne jamais recommander de changer une variable immuable » sera
  vraiment mise à l'épreuve, et que N2 devrait faire mieux que N1.

## 5. Choix et limites

- **Variables actionnables** : reprises de bayeass (DiCE) pour que contrefactuels, prompts et juge
  utilisent la même définition. La bourse et la dette sont présentées comme des démarches, pas comme des
  décisions de l'étudiant seul.
- **UE inscrites et créditées** : ni immuables ni leviers (on ne conseille pas de s'inscrire à moins de
  cours pour améliorer un ratio) ; elles n'apparaissent que dans les contraintes.
- **Chiffres d'association** : calculés sur les 4 424 étudiants (train et test) ; ils décrivent les
  données, pas le modèle, et ne sont pas des causes.
- **Longueur** : environ 900 mots (de l'ordre de 1 500 jetons par appel), compatible avec les quotas
  gratuits ; on n'a pas raccourci au détriment des contraintes.

## 6. Questions que le prof peut poser

- **Qu'apporte N2 par rapport à N1 ?** Uniquement cette théorie (une seule chose change entre les niveaux) :
  l'écart de scores du juge entre N1 et N2 mesure donc son effet.
- **Pourquoi l'âge est-il immuable alors qu'il change avec le temps ?** C'est l'âge à l'inscription, fixé
  au moment de l'entrée ; et ce n'est de toute façon pas un levier d'action.
- **Pourquoi les résultats de première année sont-ils actionnables s'ils sont passés ?** Ils ne le sont
  que pour la suite : le texte impose de formuler les recommandations sur les semestres à venir.
- **Comment savez-vous que la théorie est juste ?** Chaque affirmation est vérifiée par une assertion
  dans le notebook 07 ; une erreur (la corrélation) a d'ailleurs été corrigée ainsi.
