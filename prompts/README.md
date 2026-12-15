# Prompts

Les prompts sont des fichiers texte versionnés, jamais écrits en dur dans le code.

Convention de nommage (une seule chose change à la fois entre deux niveaux) :

- `n1_systeme.txt`, `n1_utilisateur.txt` : niveau naïf
- `n2_systeme.txt`, `n2_utilisateur.txt` : N1 + théorie du domaine
- `n3_<profil>.txt` : N2 + fiche profil (`etudiant`, `parents`, `enseignant`)
- `juge_systeme.txt`, `juge_utilisateur.txt` : LLM-juge (utilisés par `src/juge.py`, version `juge_<hachage>`)
- `suivi_systeme.txt`, `suivi_utilisateur.txt` : questions de suivi du cas d'usage (bloc 10), ajoutés au prompt
  N3 du profil par `src/cas_usage.py` (version `suivi_<profil>_<hachage>`)
- `description_modele.txt` : champ `{modele}` (modèle h et ses performances sur le test)
- `theorie_domaine.txt` : théorie du domaine (champ `{theorie}` de N2, N3 et du juge), chargée
  automatiquement par `src/prompts.py`

Chaque modification se fait par commit. `src/generation.py` calcule la version de chaque niveau
(ex. `n2_95e39d1f`) à partir du contenu des fichiers utilisés et la passe à `call_llm(..., prompt_version=...)` :
elle change automatiquement dès qu'un prompt est modifié.

Les prompts sont mis au point sur les 3 instances de mise au point, jamais sur les 15 d'évaluation.
