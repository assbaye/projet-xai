"""Bloc 7 – Évaluation des explications générées par un LLM-juge.

Le juge relit chaque explication de outputs/generations/*.jsonl et la compare à la référence
objective : la description de h et ses performances, l'instance, la prédiction de h, la sortie XAI du type d'explication concerné et la
théorie du domaine. Il rend un JSON (prompts/juge_systeme.txt) : affirmations vérifiées une à une,
5 notes de 1 à 5 justifiées et liste des erreurs graves.

Règles :
- évaluation à l'aveugle : le prompt ne contient ni le LLM générateur, ni le niveau de prompt ;
  seul le destinataire visé est indiqué (nécessaire au critère adequation_profil) ;
- température 0 ;
- le juge ne note jamais ses propres explications : une génération dont le fournisseur et le
  modèle sont ceux du juge est écartée (le juge doit en plus être d'une autre famille que les
  3 générateurs, ce que l'équipe vérifie au moment du choix) ;
- tous les appels passent par `src.llm_client.call_llm` (cache, retries, journal) : relancer la
  commande après une interruption reprend là où elle s'était arrêtée.

Si la réponse n'est pas un JSON conforme, une seconde demande est faite avec un rappel du format ;
si elle échoue aussi, l'évaluation est conservée avec "valide": false et la réponse brute.

Sorties :
    outputs/judge/<fournisseur>__<modele>.jsonl  une ligne par évaluation (détail complet)
    outputs/judge/<fournisseur>__<modele>.csv    une ligne par évaluation (notes à plat, pour le bloc 8)

Exemples :
    python -m src.juge --provider gemini --model gemini-2.5-flash-lite --dry-run
    python -m src.juge --provider groq --model openai/gpt-oss-120b --generations groq__qwen-qwen3.8-27b
    python -m src.juge --provider gemini --model gemini-2.5-flash-lite --jeu reglage --limite 5
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_dictionary import CLASSES                     # noqa: E402
from src.generation import TYPES, charger_instances, slug   # noqa: E402
from src.prompts import DOSSIER as PROMPTS, construire_juge  # noqa: E402
from src.xai_serialize import charger, decrire_instance, decrire_prediction, serialiser  # noqa: E402

GENERATIONS = ROOT / "outputs" / "generations"
XAI = ROOT / "outputs" / "xai"
SORTIE = ROOT / "outputs" / "judge"

CRITERES = ("fidelite", "absence_hallucination", "respect_theorie", "adequation_profil", "actionnabilite")
VERDICTS = ("correcte", "incorrecte", "non_verifiable")
TEMPERATURE = 0.0
MAX_ECHECS_CONSECUTIFS = 5
FICHIERS_JUGE = ("juge_systeme.txt", "juge_utilisateur.txt", "theorie_domaine.txt", "description_modele.txt")
RAPPEL_FORMAT = ("\n\nTa réponse précédente n'était pas exploitable. Réponds uniquement par l'objet JSON "
                 "demandé, sans balises de code, sans texte avant ni après, avec une note entière de 1 à 5 "
                 "pour chacun des 5 critères.")

# Destinataire indiqué au juge. N1 et N2 ne visent aucun profil : lecteur non spécialiste.
DESTINATAIRES = {
    None: "une personne non spécialiste (aucun profil particulier)",
    "etudiant": "l'étudiant concerné (aucune notion d'apprentissage automatique)",
    "parents": "les parents ou la famille de l'étudiant (aucune notion d'apprentissage automatique, "
               "pas forcément familiers du système universitaire)",
    "enseignant": "l'enseignant référent (connaît le contexte universitaire, aucune expertise en "
                  "apprentissage automatique)",
}


def version_juge() -> str:
    """Ex. "juge_1a2b3c4d" : change dès qu'un fichier du prompt du juge change."""
    h = hashlib.sha256()
    for nom in FICHIERS_JUGE:
        h.update((PROMPTS / nom).read_bytes())
    return f"juge_{h.hexdigest()[:8]}"


def extraire_json(texte: str) -> dict | None:
    """Premier objet JSON de la réponse (tolère les balises ```json et le texte autour)."""
    texte = re.sub(r"```(?:json)?", "", texte).strip()
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut < 0 or fin <= debut:
        return None
    try:
        return json.loads(texte[debut:fin + 1])
    except json.JSONDecodeError:
        return None


def valider(d: dict | None) -> tuple[dict | None, str]:
    """Contrôle le format rendu par le juge. Renvoie (évaluation normalisée, "") ou (None, raison)."""
    if not isinstance(d, dict):
        return None, "pas d'objet JSON"
    notes = d.get("notes")
    if not isinstance(notes, dict):
        return None, "champ notes absent"
    propres = {}
    for c in CRITERES:
        n = notes.get(c)
        valeur = n.get("note") if isinstance(n, dict) else n
        try:
            valeur = int(valeur)
        except (TypeError, ValueError):
            return None, f"note manquante pour {c}"
        if not 1 <= valeur <= 5:
            return None, f"note hors de 1..5 pour {c}"
        propres[c] = {"note": valeur, "justification": n.get("justification", "") if isinstance(n, dict) else ""}
    affirmations = [a for a in d.get("affirmations", []) if isinstance(a, dict)]
    for a in affirmations:
        v = str(a.get("verdict", "")).strip().lower().replace("-", "_").replace(" ", "_")
        a["verdict"] = v if v in VERDICTS else "non_verifiable"
    erreurs = [str(e) for e in d.get("erreurs_graves", []) if str(e).strip()]
    return {"affirmations": affirmations, "notes": propres, "erreurs_graves": erreurs}, ""


def resume(ev: dict) -> dict:
    """Indicateurs à plat : notes, score moyen, comptes d'affirmations, nombre d'erreurs graves."""
    lignes = {c: ev["notes"][c]["note"] for c in CRITERES}
    lignes["score_moyen"] = round(sum(lignes.values()) / len(CRITERES), 3)
    verdicts = [a["verdict"] for a in ev["affirmations"]]
    for v in VERDICTS:
        lignes[f"n_{v}"] = verdicts.count(v)
    verifiables = lignes["n_correcte"] + lignes["n_incorrecte"]
    lignes["taux_affirmations_correctes"] = round(lignes["n_correcte"] / verifiables, 3) if verifiables else None
    lignes["n_erreurs_graves"] = len(ev["erreurs_graves"])
    return lignes


def charger_generations(noms: list[str] | None) -> list[dict]:
    fichiers = sorted(GENERATIONS.glob("*.jsonl"))
    if noms:
        voulus = {n.removesuffix(".jsonl") for n in noms}
        fichiers = [f for f in fichiers if f.stem in voulus]
        manquants = voulus - {f.stem for f in fichiers}
        if manquants:
            raise SystemExit(f"fichiers de générations introuvables : {', '.join(sorted(manquants))}")
    return [json.loads(l) for f in fichiers for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def cle(r: dict) -> tuple:
    return (r["provider"], r["model"], r["instance"], r["type"], r["niveau"])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", required=True, help="fournisseur du juge : groq, mistral, gemini, openrouter, cerebras")
    ap.add_argument("--model", required=True, help="identifiant exact du modèle juge")
    ap.add_argument("--generations", nargs="*",
                    help="fichiers de outputs/generations à évaluer, sans extension (défaut : tous)")
    ap.add_argument("--jeu", default="evaluation", choices=["evaluation", "reglage", "tout"])
    ap.add_argument("--instances", nargs="*", help="sous-ensemble d'identifiants (ex. E01 E02)")
    ap.add_argument("--types", nargs="*", default=list(TYPES), choices=list(TYPES))
    ap.add_argument("--pause", type=float, default=7.0,
                    help="secondes d'attente après chaque appel non mis en cache (quotas gratuits)")
    ap.add_argument("--limite", type=int, default=None, help="nombre maximal de nouvelles évaluations")
    ap.add_argument("--dry-run", action="store_true", help="affiche le plan sans appeler le juge")
    args = ap.parse_args(argv)

    var, meta = charger_instances(args.jeu)
    ids = set(args.instances or var.index)
    gens = [g for g in charger_generations(args.generations) if g["instance"] in ids and g["type"] in args.types]
    propres = [g for g in gens if (g["provider"], g["model"]) == (args.provider, args.model)]
    gens = [g for g in gens if (g["provider"], g["model"]) != (args.provider, args.model)]
    gens.sort(key=lambda g: (g["provider"], g["model"], g["instance"], g["type"], g["niveau"]))

    version = version_juge()
    par_modele = pd.Series([f"{g['provider']}/{g['model']}" for g in gens]).value_counts()
    print(f"juge {args.provider} / {args.model} ({version}) : {len(gens)} explications à évaluer")
    for nom, n in par_modele.items():
        print(f"  {nom} : {n}")
    if propres:
        print(f"  {len(propres)} explications écartées : produites par le juge lui-même")
    if not gens:
        return

    xai = {m: charger(XAI, m) for m in ("shap", "lime", "anchors", "dice")}
    modele = (PROMPTS / "description_modele.txt").read_text(encoding="utf-8").strip()

    def prompts(g: dict) -> tuple[str, str]:
        m = meta.loc[g["instance"]]
        champs = {
            "modele": modele,
            "instance": decrire_instance(var.loc[g["instance"]]),
            "prediction": decrire_prediction(m["classe_predite"], {c: m[f"proba_{c}"] for c in CLASSES}),
            "xai": serialiser(g["instance"], **{x: xai[x].get(g["instance"]) for x in TYPES[g["type"]]}),
            "profil_nom": DESTINATAIRES[g.get("profil")],
            "explication": g["explication"],
        }
        return construire_juge(champs)

    if args.dry_run:
        s, u = prompts(gens[0])
        print(f"  exemple ({gens[0]['instance']}, {gens[0]['type']}, {gens[0]['niveau']}) : "
              f"{len((s + u).split())} mots")
        return

    from src.llm_client import call_llm   # importé ici : --dry-run fonctionne sans clé ni réseau

    SORTIE.mkdir(parents=True, exist_ok=True)
    nom = f"{slug(args.provider)}__{slug(args.model)}"
    f_jsonl, f_csv = SORTIE / f"{nom}.jsonl", SORTIE / f"{nom}.csv"
    anciens = {}
    if f_jsonl.exists():
        for ligne in f_jsonl.read_text(encoding="utf-8").splitlines():
            r = json.loads(ligne)
            anciens[(r["generateur_provider"], r["generateur_model"], r["instance"], r["type"], r["niveau"])] = r

    nouveaux = echecs = invalides = consecutifs = 0
    for k, g in enumerate(gens, 1):
        if args.limite is not None and nouveaux >= args.limite:
            print(f"limite de {args.limite} nouvelles évaluations atteinte")
            break
        systeme, utilisateur = prompts(g)
        tag = f"juge;gen={g['provider']}/{g['model']};instance={g['instance']};type={g['type']};niveau={g['niveau']}"
        appels = 0
        try:
            rep = call_llm(args.provider, args.model, systeme, utilisateur, temperature=TEMPERATURE,
                           prompt_version=version, tag=tag)
            appels += not rep["cached"]
            ev, raison = valider(extraire_json(rep["text"]))
            if ev is None:
                if not rep["cached"]:
                    time.sleep(args.pause)
                rep = call_llm(args.provider, args.model, systeme, utilisateur + RAPPEL_FORMAT,
                               temperature=TEMPERATURE, prompt_version=version, tag=tag + ";rappel_format")
                appels += not rep["cached"]
                ev, raison = valider(extraire_json(rep["text"]))
        except Exception as e:                          # quota épuisé, erreur 5xx... : on continue
            echecs += 1
            consecutifs += 1
            print(f"[{k}/{len(gens)}] {tag} : ÉCHEC {type(e).__name__} : {str(e)[:150]}", flush=True)
            if consecutifs >= MAX_ECHECS_CONSECUTIFS:
                print(f"arrêt après {consecutifs} échecs consécutifs (modèle inconnu, clé ou quota ?)")
                break
            time.sleep(args.pause)
            continue
        consecutifs = 0

        r = {
            "instance": g["instance"], "type": g["type"], "niveau": g["niveau"], "profil": g.get("profil"),
            "generateur_provider": g["provider"], "generateur_model": g["model"],
            "generateur_prompt_version": g.get("prompt_version"),
            "juge_provider": args.provider, "juge_model": args.model, "juge_temperature": TEMPERATURE,
            "juge_prompt_version": version, "date": rep["record"]["date"],
            "classe_predite": g.get("classe_predite"), "classe_reelle": g.get("classe_reelle"),
            "valide": ev is not None,
        }
        if ev is None:
            invalides += 1
            r.update({"raison_invalide": raison, "reponse_brute": rep["text"]})
        else:
            r.update(resume(ev))
            r["evaluation"] = ev
        anciens[cle(g)] = r
        if appels:
            nouveaux += 1
            etat = f"score {r['score_moyen']}" if ev else f"INVALIDE ({raison})"
            print(f"[{k}/{len(gens)}] {tag} : {etat}", flush=True)
            time.sleep(args.pause)

    lignes = sorted(anciens.values(), key=lambda r: (r["generateur_provider"], r["generateur_model"],
                                                     r["instance"], r["type"], r["niveau"]))
    f_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lignes),
                                          encoding="utf-8")
    colonnes = list(dict.fromkeys(c for r in lignes for c in r if c not in ("evaluation", "reponse_brute")))
    pd.DataFrame([{c: r.get(c) for c in colonnes} for r in lignes]).to_csv(f_csv, index=False)
    print(f"{nouveaux} nouvelles évaluations, {echecs} échecs, {invalides} réponses invalides ; "
          f"{len(lignes)} évaluations dans {f_jsonl.relative_to(ROOT)}")
    if echecs or invalides:
        print("Relancer la même commande pour compléter (les réponses obtenues sont en cache).")


if __name__ == "__main__":
    main()
