# Prompts

Les prompts sont des fichiers texte versionnés, jamais écrits en dur dans le code.

Convention de nommage (une seule chose change à la fois entre deux niveaux) :

- `n1_systeme.txt`, `n1_utilisateur.txt` : niveau naïf
- `n2_systeme.txt`, `n2_utilisateur.txt` : N1 + théorie du domaine
- `n3_<profil>.txt` : N2 + fiche profil (`etudiant`, `parents`, `enseignant`)
- `juge_systeme.txt`, `juge_utilisateur.txt` : LLM-juge

Chaque modification se fait par commit, et le numéro de version utilisé est passé à
`call_llm(..., prompt_version="n2_v3")` pour apparaître dans le journal des appels.

Les prompts sont mis au point sur les 3 instances de mise au point, jamais sur les 15 d'évaluation.
