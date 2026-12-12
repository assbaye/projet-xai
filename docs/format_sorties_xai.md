# Format des sorties XAI (blocs 5 et 6)

Chaque méthode écrit **un fichier JSON** dans `outputs/xai/`, avec une entrée par instance.
Les identifiants sont ceux de `outputs/instances/instances_evaluation.csv` (`E01` à `E15`) et
`instances_reglage.csv` (`R01` à `R03`). Les variables s'écrivent avec leur nom du dictionnaire
(`Curricular_units_2nd_sem_approved`, ...), et les valeurs avec leur code d'origine (non décodées).
Le décodage et le texte lisible sont faits ensuite par `src/xai_serialize.py`.

## shap.json (Halimatou) et lime.json (Halimatou)
Les 7 variables les plus importantes, triées par valeur absolue décroissante.
```json
{"E01": {"classe_expliquee": "Dropout",
         "top": [{"variable": "Curricular_units_2nd_sem_approved", "valeur": 0, "contribution": 0.412}]}}
```
`contribution` est positive si la variable pousse vers la classe expliquée (celle prédite par h).
Champs optionnels : `autres` (somme des contributions des variables hors top 7, imprimée en
« Autres variables : contribution totale ») et `unite` (imprimée telle quelle sous la liste).
`shap.json` ajoute `base` et `score_brut` (contrôle d'additivité, non imprimés).
LIME est écrit dans `lime_analyse.json` et non `lime.json` : il n'est pas transmis aux LLMs
(voir `docs/bloc5_shap_lime.md`).

## anchors.json (Djiby)
```json
{"E01": {"classe": "Dropout", "regle": ["Tuition_fees_up_to_date <= 0.50", "Curricular_units_2nd_sem_approved <= 1.00"],
         "precision": 0.96, "couverture": 0.12}}
```
Champs ajoutés au rendu (ignorés par la sérialisation, utiles au rapport) : `seuil_atteint` (précision
estimée >= 0,95), `precision_test`, `couverture_test` et `n_test` (règle réévaluée sur le jeu de test).
Les règles ont au plus 5 conditions ; voir `docs/bloc5_anchors.md`.

## dice.json (bayeass)
```json
{"E01": {"classe_cible": "Graduate", "trouve": true, "essais": 3,
         "changements": [{"variable": "Curricular_units_2nd_sem_approved", "avant": 0, "apres": 6}]}}
```

## Sérialisation
```python
from src.xai_serialize import serialiser_tout
serialiser_tout(ROOT / "outputs" / "xai", ids)   # écrit outputs/xai/E01.txt, ...
```
Une méthode manquante est simplement omise du texte.
