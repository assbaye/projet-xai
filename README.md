# Démocratiser l'explicabilité d'un modèle d'IA grâce aux LLMs

Projet du module Introduction à l'XAI (Master 1 Informatique, 2026-2027).
Prédire le décrochage étudiant, expliquer les prédictions (SHAP/LIME, Anchors, DiCE),
puis les traduire pour des non-experts avec 3 LLMs à API gratuite, évalués par un LLM-juge indépendant.

Équipe : bayeass, Halimatou, Djiby. Rendu : 17 décembre 2026.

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
6. Évaluation par le juge (bloc 7) : `src/juge.py`, à l'aveugle (ni le LLM générateur ni le niveau de prompt
   ne sont transmis), température 0. Le juge compare chaque explication à l'instance, à la prédiction, à la
   sortie XAI du type concerné et à la théorie du domaine, puis rend 5 notes de 1 à 5 (fidélité, absence
   d'hallucination, respect de la théorie, adéquation au profil, actionnabilité), le verdict de chaque
   affirmation et les erreurs graves. Il n'évalue jamais ses propres explications.
   ```bash
   python -m src.juge --provider <fournisseur> --model <modele> --dry-run    # plan, sans appel
   python -m src.juge --provider <fournisseur> --model <modele>              # toutes les générations
   python -m src.juge --provider <fournisseur> --model <modele> --generations groq__qwen-qwen3.8-27b
   ```
   Sorties : `outputs/judge/<fournisseur>__<modele>.jsonl` (détail) et `.csv` (notes à plat pour le bloc 8).
   Explications : `docs/bloc7_juge.md`.
7. Cas d'usage synthétique (bloc 10) : `src/cas_usage.py` déroule, pour une instance, l'explication reçue et
   trois questions de suivi pour l'étudiant, ses parents et son enseignant référent.
   ```bash
   python -m src.cas_usage --provider deepseek --model deepseek-flash --instance E02
   ```
   Sortie : `outputs/cas_usage/`. Explications : `docs/bloc10_cas_usage.md`.
8. Tableau de bord : à compléter

## Règles d'équipe

- Une branche par personne (`bayeass`, `halimatou`, `djiby`), fusion dans `main` par pull request.
- Aucune clé API dans le dépôt : vérifier `git status` avant chaque commit.
- Graine aléatoire fixée à 42 partout.
- Le jeu de test (30 %) ne sert jamais à l'entraînement ni à la sélection du modèle.
- Aucune donnée personnelle réelle envoyée aux API.
