# Bloc 7 – LLM-juge

Script : `src/juge.py`. Prompts : `prompts/juge_systeme.txt` et `prompts/juge_utilisateur.txt` (grille),
`prompts/theorie_domaine.txt` (référence pour `respect_theorie`), `prompts/description_modele.txt`.

## Principe

Chaque explication produite par un LLM générateur (`outputs/generations/*.jsonl`) est relue par un
quatrième LLM, le juge. Il reçoit la **référence objective** et l'explication :

| Champ du prompt | Contenu |
|---|---|
| `{modele}` | description de h et performances sur le test (même texte que pour le générateur) |
| `{instance}` | variables de l'étudiant, décodées (même texte que pour le générateur) |
| `{prediction}` | classe prédite par h et probabilités |
| `{xai}` | sortie XAI du **même type** que celle donnée au générateur (SHAP, Anchors ou DiCE) |
| `{theorie}` | théorie du domaine complète (immuables, bornes, dépendances) |
| `{profil_nom}` | destinataire visé : non-spécialiste (N1, N2) ou étudiant / parents / enseignant (N3) |
| `{explication}` | texte à évaluer |

Il découpe l'explication en affirmations, donne un verdict à chacune (`correcte`, `incorrecte`,
`non_verifiable`), note 5 critères de 1 à 5 avec une justification et liste les erreurs graves.

## Choix de protocole

- **Aveugle** : le prompt ne contient ni le nom du LLM générateur, ni le niveau de prompt (N1, N2, N3).
  Seul le destinataire est donné, sans quoi `adequation_profil` ne peut pas être noté. Le juge ne peut
  donc pas favoriser un modèle ou un niveau par son nom.
- **Le juge ne note pas ses propres textes** : une génération dont le fournisseur et le modèle sont ceux
  du juge est écartée automatiquement. Le juge doit en plus être d'une autre famille que les 3
  générateurs (choix d'équipe, pour éviter l'auto-préférence).
- **Température 0** : même entrée, même note ; le cache rend l'évaluation rejouable sans nouvel appel.
- **Même référence que le générateur** : le juge reçoit exactement la sortie XAI que le générateur a vue
  (pour `shap_lime`, SHAP seul : LIME n'est pas transmis, voir `docs/bloc5_shap_lime.md`).
  La fidélité est donc mesurée par rapport à ce que le générateur pouvait savoir.
- **Format contrôlé** : la réponse doit être un JSON avec une note entière de 1 à 5 pour chacun des 5
  critères. Les balises de code et le texte autour sont tolérés. Si la réponse n'est pas exploitable,
  une seconde demande est faite avec un rappel du format ; si elle échoue aussi, l'évaluation est gardée
  avec `"valide": false`, la raison et la réponse brute, pour être relancée ou exclue explicitement.
- **Version du prompt** : `juge_<hachage>` calculé sur les 4 fichiers utilisés, journalisé avec chaque appel.

Le champ `{modele}` a été ajouté à `juge_utilisateur.txt` après un premier essai : sans lui, le juge
comptait comme hallucination les performances de h (« il détecte 71 % des décrocheurs ») que le
générateur avait reçues et citait correctement.

## Sorties

`outputs/judge/<fournisseur>__<modele>.jsonl`, une ligne par évaluation :

- identification : `instance`, `type`, `niveau`, `profil`, `generateur_provider`, `generateur_model`,
  `generateur_prompt_version`, `juge_provider`, `juge_model`, `juge_prompt_version`, `date`,
  `classe_predite`, `classe_reelle` ;
- notes : `fidelite`, `absence_hallucination`, `respect_theorie`, `adequation_profil`, `actionnabilite`,
  et leur moyenne `score_moyen` ;
- affirmations : `n_correcte`, `n_incorrecte`, `n_non_verifiable` et
  `taux_affirmations_correctes` = correctes / (correctes + incorrectes) ;
- `n_erreurs_graves` ;
- `evaluation` : la réponse complète (affirmations, justifications, erreurs graves).

`outputs/judge/<fournisseur>__<modele>.csv` reprend les mêmes colonnes sans le détail : c'est la table
d'entrée du bloc 8 (comparaison des LLMs et des niveaux, accord avec les annotations humaines).

## Utilisation

```bash
python -m src.juge --provider <fournisseur> --model <modele> --dry-run
python -m src.juge --provider <fournisseur> --model <modele>
python -m src.juge --provider <fournisseur> --model <modele> --generations groq__qwen-qwen3.8-27b --types dice
```

Options : `--jeu`, `--instances`, `--types`, `--generations` (fichiers à évaluer, défaut : tous),
`--pause` (7 s par défaut), `--limite`. Une campagne complète fait 675 évaluations (3 générateurs
x 225). Le script s'arrête après 5 échecs consécutifs (modèle inconnu, clé invalide, quota épuisé) ;
relancer la même commande reprend depuis le cache.
