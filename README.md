# Démocratiser l'explicabilité d'un modèle d'IA grâce aux LLMs

Projet du module Introduction à l'XAI (Master 1 Informatique, 2026-2027).
Prédire le décrochage étudiant, expliquer les prédictions (SHAP/LIME, Anchors, DiCE),
puis les traduire pour des non-experts avec 3 LLMs de familles différentes (Meta, Google, DeepSeek), évalués par un LLM-juge indépendant.

Équipe : El Hadj Samba Syll, Alimatou Tall, Djiby Diop. Enseignant : Louenas Bounia.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner vos clés API (le fichier .env n'est jamais committé)
```

## Données

Jeu de données UCI *Predict Students' Dropout and Academic Success* (CC BY 4.0, DOI 10.24432/C5MC89).
Télécharger `data.csv` (séparateur `;`) depuis https://archive.ics.uci.edu/dataset/697/ et le placer dans `data/`.

## Organisation

| Dossier | Contenu |
|---|---|
| `notebooks/` | Notebooks des étapes 1 à 6 (données, modèles, choix de h, instances, XAI) |
| `src/` | Code partagé, dont `llm_client.py` (cache, retries 429, journal JSONL) |
| `prompts/` | Prompts versionnés (voir `prompts/README.md`) |
| `outputs/xai/` | Explications XAI sérialisées pour les 15 instances |
| `outputs/generations/` | Explications démocratisées (N1/N2/N3 × LLM) |
| `outputs/judge/` | Évaluations du juge |
| `logs/llm_calls.jsonl` | Journal complet des appels LLM (versionné) |
| `dashboard/` | Tableau de bord interactif |

## Étapes d'exécution

À compléter au fur et à mesure (une commande par étape, dans l'ordre du pipeline).

1. Données et exploration (bloc 2) :
   - `python -m src.data_prep` : découpage 70/30 stratifié (graine 42) → `data/train.csv`, `data/test.csv`
     (non versionnés, régénérés à l'identique) et `outputs/data/split.csv` (versionné) ;
   - `notebooks/01_donnees_preparation.ipynb` : tableau des 36 variables, exploration, prétraitement,
     question 2.3. Explications : `docs/bloc2_donnees.md`.
2. Comparaison de modèles (bloc 3) et choix de h (bloc 4) :
   - `notebooks/02_modeles_foret_boosting_mlp.ipynb` : forêt aléatoire, LightGBM, MLP ;
   - `notebooks/02_modeles_arbre_logreg_knn_svm.ipynb` : arbre de décision, régression logistique, KNN, SVM ;
   - protocole commun à tous les modèles : `src/model_eval.py` (`evaluate_model`, `summary_table`) ;
     tableau récapitulatif : `outputs/models/tableau_recapitulatif.csv`. Explications : `docs/bloc3_modeles.md`.
3. Instances et explications XAI (blocs 4 et 5) :
   - `notebooks/06_anchors.ipynb` : règles Anchors (au plus 5 conditions) → `outputs/xai/anchors.json`,
     puis réécriture de `outputs/xai/<id>.txt`. Outils : `src/anchors_utils.py`. Explications : `docs/bloc5_anchors.md`.
   - `python -m src.attribution` : SHAP (TreeSHAP exact, transmis aux LLMs) → `outputs/xai/shap.json`, et LIME
     pour comparaison (non transmis) → `outputs/xai/lime_analyse.json`, puis réécriture de `outputs/xai/<id>.txt`.
     Explications : `docs/bloc5_shap_lime.md`.
4. Théorie du domaine (bloc 6) : `prompts/theorie_domaine.txt`, injectée dans N2, N3 et le juge par
   `src/prompts.py` ; vérifiée sur les données par `notebooks/07_theorie_domaine.ipynb`.
   Explications : `docs/bloc6_theorie_domaine.md`.
5. Génération par les LLMs (bloc 7) : `src/generation.py`, une campagne par LLM
   (15 instances x 3 types d'explication x 5 niveaux = 225 appels), reprise automatique grâce au cache :
   ```bash
   python -m src.generation --provider gemini --model gemini-2.5-flash --dry-run   # plan, sans appel
   python -m src.generation --provider gemini --model gemini-2.5-flash             # campagne complète
   python -m src.generation --provider gemini --model gemini-2.5-flash --jeu reglage   # mise au point des prompts
   ```
   Sortie : `outputs/generations/<fournisseur>__<modele>.jsonl`. Le champ `{modele}` des prompts vient de
   `prompts/description_modele.txt` ; la version de chaque prompt (`n2_95e39d1f`...) est un hachage des
   fichiers utilisés, journalisé avec chaque appel.
6. Évaluation par le juge (bloc 7) : `src/judge.py`, à l'aveugle (ni le LLM générateur ni le niveau de prompt
   ne sont transmis), température 0. Le juge compare chaque explication à l'instance, à la prédiction, à la
   sortie XAI du type concerné et à la théorie du domaine, puis rend 5 notes de 1 à 5 (fidélité, absence
   d'hallucination, respect de la théorie, adéquation au profil, actionnabilité), le verdict de chaque
   affirmation et les erreurs graves. Le juge est d'une famille différente de celle des trois générateurs.
   ```bash
   python -m src.judge --provider nvidia --model z-ai/glm-5.3-flash --jeu evaluation --dry-run   # plan, sans appel
   python -m src.judge --provider nvidia --model z-ai/glm-5.3-flash --jeu evaluation \
       --generations outputs/generations/openrouter__meta-muse-ember-1.1-free.jsonl \
                     outputs/generations/gemini__gemini-2.5-flash.jsonl \
                     outputs/generations/deepseek__deepseek-flash.jsonl
   ```
   Options utiles : `--instances E01 E02` (sous-ensemble), `--essais N` (nombre de tentatives par appel),
   `--pause S` (pause entre appels). Les appels déjà réussis sont relus depuis le cache (`cache/llm/`) : relancer la
   même commande ne refait que les appels échoués. Sortie : `outputs/judge/<fournisseur>__<modele>.jsonl`.
   Explications : `docs/bloc7_juge.md`.
7. Validation humaine (bloc 8) : `python -m src.echantillon_humain` tire 30 explications (graine 42, 10 par
   générateur) et écrit `outputs/humain/relecture_30.csv` (feuille à noter, sans générateur ni notes du juge)
   et `cle_relecture.csv` (correspondance, jamais montrée aux annotateurs). Deux membres notent chacun leur copie ;
   `python -m src.accords --a outputs/humain/humain_alimatou.csv --b outputs/humain/humain_djiby.csv --juge outputs/judge/nvidia__z-ai-glm-5.3-flash.jsonl`
   calcule le kappa pondéré, le Spearman et le biais du juge, et écrit `outputs/humain/accords.csv`.
8. Tableau de bord : `streamlit run dashboard/app.py` (lecture seule des fichiers de `outputs/`). Onglets : vue
   d'ensemble, une instance, comparaison des LLM, juge. Le bouton « Recharger les fichiers » relit `outputs/`.

## Limites et choix assumés

- Sur les 675 explications prévues, le juge GLM en a évalué 528 (les autres ont échoué en erreur 429 : serveur
  gratuit saturé). Les moyennes portent sur ce sous-ensemble.
- La campagne du LLM Groq (Qwen) a été abandonnée (118 explications sur 225) ; son fichier est conservé dans
  `outputs/generations_abandonnees/` et n'est utilisé nulle part. Le générateur DeepSeek est une offre payante
  financée par un membre de l'équipe ; les autres modèles sont gratuits.
- Le juge est indulgent (effet plafond) : voir la section 6.4 du rapport.
- Les clés API ne sont jamais versionnées (`.env` est ignoré ; modèle dans `.env.example`).

## Règles d'équipe

- Une branche par personne (`bayeass`, `halimatou`, `djiby`), fusion dans `main` par pull request.
- Aucune clé API dans le dépôt : vérifier `git status` avant chaque commit.
- Graine aléatoire fixée à 42 partout.
- Le jeu de test (30 %) ne sert jamais à l'entraînement ni à la sélection du modèle.
- Aucune donnée personnelle réelle envoyée aux API.

Note sur les scripts du juge : `src/judge.py` est la version utilisée pour tous les résultats du rapport (juge GLM, 528 explications). `src/juge.py` est le premier prototype du Bloc 7 ; il est conservé parce que `src/cas_usage.py` en importe les constantes.
